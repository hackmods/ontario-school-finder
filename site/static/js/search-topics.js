// What a search of school names can't answer, and the page that does: school buses, EQAO, "best schools", homeschooling.
import { norm, t, u } from "./lib.js";

const common = (at) => u("/guides/common-questions/#" + at);
// each guide's link carries the rest of the words where the page can use them ("montessori toronto" -> the private school list)
const GUIDES = {
  dates: () => ({ icon: "info", href: u("/boards/"), title: t("School year calendars and PA days"), text: t("Each board’s page has its dates, for the boards we have read. For a closure today, see the board’s own site.") }),
  concern: () => ({ icon: "info", href: u("/boards/"), title: t("A concern at school"), text: t("Start with the school. If it isn’t settled there, your board’s page has its support office, where we found one.") }),
  board: () => ({ icon: "school", href: u("/boards/"), title: t("School boards"), text: t("Find your board, its schools and its own site.") }),
  bells: () => ({ icon: "info", href: u("/boards/"), title: t("School start and end times"), text: t("A school’s page has its bell times, for the few boards we have read. Otherwise ask the school, or find your board’s own site.") }),
  aid: () => ({ icon: "info", href: u("/postsecondary/costs/"), title: t("Costs and aid planner"), text: t("What college or university costs, and where OSAP, grants and loans fit in.") }),
  apply: () => ({ icon: "info", href: u("/postsecondary/dates/"), title: t("Postsecondary application dates"), text: t("Dates for colleges and universities, with each application centre’s own page.") }),
  bus: () => ({ icon: "pin", href: u("/boards/"), title: t("School buses"), text: t("The school board or its bus company decides who rides. Find your board to reach its site.") }),
  eqao: () => ({ icon: "info", href: u("/guides/reading-eqao-results/"), title: t("How to read EQAO results"), text: t("What the numbers mean, and what they leave out. Each school’s page has its own results.") }),
  rank: () => ({ icon: "info", href: u("/guides/comparing-schools-without-rankings/"), title: t("Why this site doesn’t rank schools"), text: t("How to compare schools on what matters to your family instead.") }),
  private: (rest) => ({ icon: "school", href: u(`/private-schools/${rest ? `?q=${encodeURIComponent(rest)}` : ""}`), title: t("Private schools"), text: t("They have their own list, by name and place. This search covers publicly funded schools.") }),
  sped: () => ({ icon: "info", href: u("/boards/"), title: t("Special education and gifted programs"), text: t("School boards decide on placements. Find your board for its own information.") }),
  register: (rest, read) => {
    const kg = { icon: "info", href: u("/guides/kindergarten-registration-by-board/"), title: t("Kindergarten registration by school board"), text: t("When each board opens registration for September, and its registration page.") };
    return read.grade === "JK" || read.grade === "K" ? kg : [{ icon: "info", href: u("/boards/"), title: t("Registering for school"), text: t("You register with the school or its board. Find your board for what it publishes.") }, ...(read.grade || read.level === "S" ? [] : [kg])];
  },
  area: () => ({ icon: "pin", href: u("/boards/"), title: t("Which school serves your address"), text: t("Only the board decides. Type your street address in the search box, or find your board.") }),
  move: () => ({ icon: "info", href: u("/guides/schools-outside-your-area/"), title: t("Going to a school outside your area"), text: t("How to ask your board for a different school, and what it says about dates and buses.") }),
  enrol: () => ({ icon: "info", href: u("/guides/who-can-enrol/"), title: t("Catholic and French-language schools: who can enrol"), text: t("Each board’s own rule, for elementary and high school.") }),
  home: () => ({ icon: "info", href: common("homeschooling"), title: t("Homeschooling"), text: t("Telling the school board, and what it means for credits and tests.") }),
  tutor: () => ({ icon: "info", href: common("tutoring"), title: t("Tutoring and homework help"), text: t("Free online math help in English, and homework help for French-language schools.") }),
  summer: () => ({ icon: "info", href: common("summer"), title: t("Summer and night school"), text: t("Who runs it, who can go and how to sign up.") }),
  adult: () => ({ icon: "info", href: common("adults"), title: t("High school courses online, or as an adult"), text: t("Courses from TVO ILC, the test that replaced the GED, and credit for what you know.") }),
  meals: () => ({ icon: "info", href: common("meals"), title: t("Breakfast and lunch at school"), text: t("Who to ask about meals at school.") }),
  uniform: () => ({ icon: "info", href: common("meals"), title: t("Uniforms and dress codes"), text: t("Who decides, and what happens when a rule conflicts with a religion.") }),
  vaccines: () => ({ icon: "info", href: common("vaccines"), title: t("Vaccines for school"), text: t("Which ones, who reports them, and exemptions.") }),
  fn: () => ({ icon: "school", href: u("/first-nation-schools/"), title: t("First Nation schools"), text: t("They have their own list, by community.") }),
  fi: () => ({ icon: "info", href: u("/guides/french-immersion-by-board/"), title: t("French Immersion by school board"), text: t("When it starts and how to apply, board by board.") }),
  sh: () => ({ icon: "info", href: u("/guides/shsm/"), title: t("Specialist High Skills Major by sector"), text: t("Every school on the Ministry’s list, sector by sector.") }),
  ap: () => ({ icon: "info", href: u("/guides/ap-ib-schools/"), title: t("AP and IB schools"), text: t("What the two programs are and where to find them.") }),
};
GUIDES.ib = GUIDES.ap;

const KIND = new Set(["private", "independent", "school", "schools", "ecole", "ecoles", "privee", "privees", "in", "near", "around", "a", "au", "dans", "pres", "de", "du", "d", "l", "the", "ontario",
  // and what is asked about them: their list is searched by name and place
  "for", "pour", "best", "top", "good", "meilleure", "meilleures", "application", "applications", "apply", "admission", "admissions", "deadline", "deadlines", "cost", "costs", "tuition", "fee", "fees", "list"]);
// words school-query.js reads as a kind of school that private schools do have in their names
const NAMES = new Set(["montessori", "waldorf", "catholic", "catholique", "adult", "online", "virtual", "christian", "islamic", "muslim", "jewish"]);
// their list has them in English only
const ENGLISH = { chretien: "christian", chretienne: "christian", chretiennes: "christian", islamique: "islamic", islamiques: "islamic", musulman: "islamic", musulmane: "islamic", musulmanes: "islamic", juif: "jewish", juive: "jewish", juives: "jewish", catholique: "catholic", catholiques: "catholic" };
/** The guides for a query read by school-query.js: [{ icon, href, title, text }]. `code`: the postal code typed beside the words. */
export function topics(read, q, code) {
  // what no guide or filter used up: "private school uniforms toronto" -> "toronto", "montessori toronto" -> both words
  const typed = norm(q).split(" ").map((w) => (read.topics.includes("private") && ENGLISH[w]) || w), kinds = typed.filter((w) => NAMES.has(w));
  // "montessori near L5B 3X1": the kind and the area
  const rest = code ? [...kinds, code.replace(/^(...)(...)$/, "$1 $2")].join(" ") : typed.filter((w) => !KIND.has(w) && (NAMES.has(w) || read.kept.includes(w))).join(" ");
  return [...read.topics, ...(GUIDES[read.prog] ? [read.prog] : [])].flatMap((k) => GUIDES[k](rest, read));
}
