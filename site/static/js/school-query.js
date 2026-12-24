// Reads what someone types about schools: "french immersion hamilton", "catholic high school ottawa", "peel district school
// board", "schools near me", "best schools". It says what the words mean (a level, a program, a board, a guide) and leaves
// the rest as a name or a place for the search itself. It never orders schools: search.js does that, and never by results.
import { norm, gradesOffered, levelMatches } from "./lib.js";
import { closest, distance, ORDINARY } from "./spelling.js";

// program filters use flags from the search index: fi = French Immersion (Ministry list), fb = French Immersion
// (the board's own list), ef/eb = Extended French (Ministry / board list), sh = SHSM sectors
// ap/ib = AP courses (College Board Ledger) / IB programmes (IB Schools of Ontario), apb/ibb = the board's own list
export const PROGRAMS = { fi: (r) => r.fi || r.fb, ef: (r) => r.ef || r.eb, sh: (r) => r.sh, ap: (r) => r.ap || r.apb, ib: (r) => r.ib || r.ibb, cc: (r) => r.cc, ba: (r) => r.ba || r.bab, eo: (r) => r.eo };
/** The filters the search page also shows as buttons. */
export const FILTERS = {
  prog: (r, v) => !!PROGRAMS[v](r),
  grade: (r, v) => !!gradesOffered(r.g)?.includes(v),
  lang: (r, v) => r.lang === v,
  level: (r, v) => levelMatches(v, r.l),
};

const phrases = (pairs) => new Map(pairs.flatMap(([keys, v]) => keys.split("|").map((k) => [k, v])));

// Words with a meaning of their own, written as norm() leaves them. The longest phrase wins, and only whole words count.
const SAYS = phrases([
  ["high school|high schools|highschool|highschools|secondary|secondary school|secondary schools|collegiate|collegiates|collegiate institute|ecole secondaire|ecoles secondaires|secondaire|secondaires", { level: "S" }],
  ["elementary|elementary school|elementary schools|primary|primary school|primary schools|grade school|grade schools|ecole elementaire|ecoles elementaires|elementaire|elementaires|ecole primaire|ecoles primaires|primaire|primaires", { level: "E" }],
  ["kindergarten|kindergartens|junior kindergarten|jk|maternelle|maternelles", { grade: "JK" }],
  ["senior kindergarten|sk|jardin denfants", { grade: "K" }],
  ...Array.from({ length: 12 }, (_, i) => [`grade ${i + 1}|gr ${i + 1}|${i + 1}e annee`, { grade: String(i + 1) }]),
  ["french immersion|immersion|immersion francaise|immersion en francais", { prog: "fi" }],
  ["extended french|francais intensif", { prog: "ef" }],
  ["shsm|specialist high skills major|specialist high skills|mhs|majeure haute specialisation", { prog: "sh" }],
  ["ap|advanced placement", { prog: "ap" }],
  ["ib|international baccalaureate|baccalaureat international", { prog: "ib" }],
  ["daycare|daycares|day care|child care|childcare|garderie|garderies|service de garde|services de garde", { prog: "cc" }],
  ["before and after school care|before and after school|after school care|before school care|after school program|garde avant et apres lecole", { prog: "ba" }],
  ["earlyon|early on|on y va", { prog: "eo" }],
  ["french|french school|french schools|french language|french language school|french language schools|francophone|francophones|ecole francaise|ecoles francaises|ecole de langue francaise|ecoles de langue francaise", { lang: "F" }],
  ["english school|english schools|english language school|english language schools|ecole anglaise|ecoles anglaises", { lang: "E" }],
  ["catholic|catholic school|catholic schools|roman catholic|separate school|separate schools|catholique|catholiques|ecole catholique|ecoles catholiques", { catholic: true }],
  ["gta|greater toronto area|greater toronto|rgt|region du grand toronto|grand toronto", { gta: true }],
  ["near me|nearby|close to me|around me|close by|closest to me|nearest to me|closest|nearest|in my area|my area|pres de moi|pres de chez moi|autour de moi|a proximite", { near: true }],
  // guides and lists, for what a search of school names can't answer
  ["school calendar|school calendars|school year calendar|school year|calendar|pa day|pa days|professional activity day|professional activity days|march break|winter break|christmas break|first day of school|last day of school|school holidays|snow day|snow days|school closures|bus cancellations|calendrier|calendrier scolaire|calendriers scolaires|annee scolaire|journee pedagogique|journees pedagogiques|conge de mars|semaine de relache|conges scolaires|rentree|rentree scolaire|premier jour decole|jour de neige|jours de neige|fermeture des ecoles", { topic: "dates" }],
  ["bullying|bullied|bully|harassment|complaint|complaints|concern|concerns|support office|student and family support office|suspension|intimidation|harcelement|plainte|plaintes|preoccupation|preoccupations|bureau dassistance", { topic: "concern" }],
  ["school board|school boards|school district|school districts|trustee|trustees|school trustee|school trustees|conseil scolaire|conseils scolaires|conseiller scolaire|conseillere scolaire|conseillers scolaires|school council|school councils|parent council|parent councils|conseil decole|conseils decole", { topic: "board" }],
  ["bell time|bell times|school hours|school start time|school start times|start time|start times|what time does school start|what time does school end|heures de classe|heures de cours|horaire|horaires|horaire scolaire|horaires scolaires|heure de debut des classes", { topic: "bells" }],
  ["osap|rafeo|student aid|student loan|student loans|student grant|student grants|financial aid|bursary|bursaries|scholarship|scholarships|aide financiere|pret etudiant|prets etudiants|bourse detudes|bourses detudes", { topic: "aid" }],
  ["ouac|ocas|ouinfo|college application|college applications|university application|university applications|apply to college|apply to university|college application deadline|college application deadlines|university application deadline|university application deadlines|application deadline|application deadlines|demande dadmission universite|demande dadmission a luniversite|demande dadmission college|demande dadmission au college|date limite dadmission universite|date limite dadmission a luniversite|date limite dadmission college|date limite dadmission au college|date limite dadmission|dates limites dadmission|demande dadmission|demandes dadmission", { topic: "apply" }],
  ["bus schedule|bus schedules|bus times|school bus schedule|school bus times|horaire autobus|horaire dautobus|horaires dautobus|horaire des autobus|horaires des autobus|horaire dautobus scolaire|horaire des autobus scolaires|bus|buses|school bus|school buses|busing|bussing|transportation|autobus|autobus scolaire|transport scolaire|bus stop|bus stops|bus route|bus routes|school bus route|school bus routes|school bus stop|school bus stops|arret dautobus|arrets dautobus|trajet dautobus|trajets dautobus", { topic: "bus" }],
  ["resultats oqre|resultats tpcl|resultats scolaires|eqao|osslt|eqao results|eqao scores|test scores|test results|oqre|tpcl", { topic: "eqao" }],
  ["best|best school|best schools|top school|top schools|top rated|ranking|rankings|ranked|school rankings|school ranking|ratings|fraser institute|good schools|meilleure ecole|meilleures ecoles|meilleures|classement|classements|palmares", { topic: "rank" }],
  ["private|private school|private schools|independent school|independent schools|montessori|waldorf|ecole privee|college prive|colleges prives|ecoles privees|privee|privees|ecole prive|ecoles prives|ecoles privee|ecole privees|ecoles prive", { topic: "private" }],
  ["doue|douee|doues|douees|eleves doues|gifted|special education|special ed|special needs|iep|autism|surdoue|surdoues|douance|enfance en difficulte|besoins particuliers|autisme|education specialisee|eleves en difficulte|difficultes dapprentissage", { topic: "sped" }],
  ["new to canada|new to ontario|newcomer|newcomers|new immigrant|new immigrants|immigrant|immigrants|refugee|refugees|nouvel arrivant|nouvelle arrivante|nouveaux arrivants|refugie|refugies|registration|register|enrol|enroll|enrolment|enrollment|sign up|inscription|inscriptions|inscrire", { topic: "register" }],
  ["zoned|zoned for|school zoning|zoning|secteur de frequentation|secteurs de frequentation|boundary|boundaries|catchment|catchment area|school zone|attendance area|attendance areas|designated school|zone de frequentation|zones de frequentation|secteur scolaire|secteurs scolaires|zone scolaire|zones scolaires|limites scolaires|limites de frequentation|ecole designee", { topic: "area" }],
  ["which school|what school|what school am i|my school|home school area|quelle ecole", { topic: "area" }],
  ["out of area|out of boundary|out of zone|out of district|out of catchment|cross boundary|optional attendance|school of choice|change school|change schools|changing schools|switch school|switch schools|transfer|transfers|transfer school|transfer schools|school transfer|hors secteur|hors zone|changer decole|changement decole|transfert", { topic: "move" }],
  ["admission committee|admissions committee|comite dadmission|comites dadmission|who can attend|who can enrol|who can enroll|who can go|non catholic|non catholics|not catholic|baptism|baptismal certificate|baptized|baptised|french language rights|french rights|rights holder|rights holders|non catholique|non catholiques|bapteme|certificat de bapteme|ayant droit|ayants droit|qui peut sinscrire", { topic: "enrol" }],
  // subjects of /guides/common-questions/. keep: the words stay in the search as well, because schools are named with them
  ["homeschool|homeschools|homeschooling|homeschooled|homeschooler|homeschoolers|home schooling|home schooled|home education|unschooling|ecole a la maison|ecole maison|scolarite a la maison|enseignement a la maison|enseignement a domicile|instruction a la maison|instruction en famille|scolarisation a la maison", { topic: "home" }],
  ["home school|home schools", { topic: ["home", "area"] }], // also what boards call the school your address gives you
  ["tutor|tuter|tutors|tuters|tutoring|free tutoring|homework|homework help|math help|math tutor|math tutoring|reading help|mathify|eureka|sos devoirs|tutorat|tuteur|tutrice|tuteurs|devoirs|aide aux devoirs|aide en math|aide en maths|aide en mathematiques|aide en lecture", { topic: "tutor" }],
  ["summer school|summer schools|summer course|summer courses|summer class|summer classes|summer credit|summer credits|night school|night schools|night class|night classes|night course|night courses|evening school|evening class|evening classes|evening course|evening courses|credit recovery|ecole dete|ecoles dete|cours dete|credit dete|credits dete|ecole du soir|ecole de soir|cours du soir|cours de soir|rattrapage|recuperation de credits", { topic: "summer" }],
  ["continuing education|con ed|education permanente|formation continue", { topic: "summer", keep: true }],
  ["ged|ged test|caec|tvo ilc|high school equivalency|high school equivalency certificate|high school diploma|adult high school diploma|high school diploma for adults|finish high school|finish my high school|ossd|plar|prior learning assessment|deso|rda|reconnaissance des acquis|certificat dequivalence detudes secondaires|ccea|certificat canadien deducation des adultes|equivalence detudes secondaires|diplome detudes secondaires|diplome detudes secondaire|finir mes etudes secondaires|terminer mes etudes secondaires|terminer ses etudes secondaires|finir mon secondaire|terminer mon secondaire", { topic: "adult" }],
  ["adult school|adult schools|adult high school|adult high schools|adult education|adult ed|adult learning|adult learning centre|adult classes|adult courses|online school|online schools|online high school|online high schools|online high school courses|online courses|online classes|online learning|virtual school|virtual schools|elearning|e learning|distance education|distance learning|ecole pour adultes|ecoles pour adultes|ecole des adultes|ecoles des adultes|ecole secondaire pour adultes|ecoles secondaires pour adultes|education des adultes|education des adulte|education aux adultes|cours pour adultes|ecole en ligne|ecoles en ligne|cours en ligne|apprentissage en ligne|ecole virtuelle|ecoles virtuelles|ecole virtuel|ecoles virtuels|ecole secondaire virtuel|ecole secondaire en ligne|ecole secondaire virtuelle|secondaire en ligne|cours secondaires en ligne|formation a distance", { topic: "adult", keep: true }],
  ["lunch|lunches|school lunch|school lunches|lunch program|lunch programs|hot lunch|hot lunches|breakfast|breakfasts|breakfast program|breakfast programs|breakfast club|breakfast clubs|snack|snacks|snack program|snack programs|meal|meals|school meals|meal program|student nutrition program|student nutrition programs|cafeteria|repas|repas a lecole|diner|diners|dejeuner|dejeuners|petit dejeuner|petits dejeuners|club des petits dejeuners|collation|collations|programme alimentaire|programme dalimentation saine|programme dalimentation saine pour les eleves", { topic: "meals" }],
  ["food program|food programs|nutrition program|nutrition programs|programme de nutrition|programme dalimentation", { topic: "meals", keep: true }], // colleges teach these too
  ["uniform|uniforms|school uniform|school uniforms|dress code|dress codes|school dress code|uniforme|uniformes|uniforme scolaire|uniformes scolaires|code vestimentaire|codes vestimentaires|tenue vestimentaire", { topic: "uniform" }],
  ["vaccine|vaccines|vaccination|vaccinations|vaccinated|vaccine exemption|vaccine exemptions|vaccination record|vaccination records|immunization|immunizations|immunized|immunization record|immunization records|immunisation|dossier dimmunisation|carnet dimmunisation|shot|shots|flu shot|flu shots|vaccin|vaccins|vacciner|carnet de vaccination|exemption de vaccination|exemption vaccinale", { topic: "vaccines" }],
  ["first nation|first nations|first nation school|first nation schools|first nations schools|indigenous|indigenous schools|premieres nations|premiere nation|autochtone|autochtones", { topic: "fn" }],
]);
// "l'uniforme scolaire" comes as "luniforme scolaire": looked up without its article too
// "apply to colleges" says what "apply to college" does
const one = (p) => p.replace(/\b(college|universite)s\b/g, "$1").replace(/\buniversities\b/g, "university");
const lookUp = (p) => SAYS.get(p) || SAYS.get(one(p)) || (/^[ld][aeiouh]\w{4}/.test(p) ? SAYS.get(p.slice(1)) : undefined);
const LONGEST = 6;
// every word of those phrases: spelled right, so never changed into a school's name ("registration date" is not "dame")
const SAID = new Set([...SAYS.keys()].flatMap((key) => key.split(" ")));
// slips that begin a school's or a town's name, so they would find that instead: St. Scholastica, Frechette, Borden. Only beside the
// words that show what was meant: "st schol" is a name.
const SLIPS = [
  [/\b(high|secondary|elementary|primary|catholic|middle|private|public|night|summer) schol\b/g, "$1 school"],
  [/\bfrech (?=schools?\b)/g, "french "],
  [/\bschool bord\b/g, "school board"],
];
// the subjects of that guide: their short words ("lunch", "shots", "tutor") are one letter from people's names and other words
const COMMON = new Set(["home", "tutor", "summer", "adult", "meals", "uniform", "vaccines"]);

// little words between the others; "Ontario" says nothing here
const SKIP = new Set("in near around close next to beside at for with on by a an i want find my is are that have has offering autour proche dans pres avec pour au aux en et l d un une des les ontario".split(" "));
// the rest of a question ("how do I know which school my child goes to"): they count for nothing once a guide or "near me" is read
const ASK = new Set("how do does did to go goes going know can could should would will if it child children kid kids son daughter what which who when where there get me my we our you your am comment savoir mon ma enfant enfants quel quelle va aller est ce que qui peut je il elle son sa ou faire obtenir free gratuit gratuite gratuits gratuites student students eleve eleves date dates matin retard greve delai delais".split(" "));
// "ib program", "autism programs": the word adds nothing to a program already read
const PROGRAM_WORDS = new Set("program programs programme programmes".split(" "));
// "french school requirements": beside Catholic or French, these ask who can enrol
const NEEDS = new Set("requirement requirements eligibility eligible criteria admission admissions exigence exigences critere criteres condition conditions admissible admissibilite".split(" "));
// "math tutor", "tutorat en math": the subject is not a school's name
const SUBJECTS = new Set("math maths mathematiques reading lecture".split(" "));
// "kindergarten application deadline": beside a grade, a program or Catholic, these are about registering for school, not college
const APPLY = new Set("apply application applications deadline deadlines demande demandes dadmission".split(" "));
const AFTER_SCHOOL = /\b(colleges?|l?universit\w*|ouac|ocas|ouinfo)\b/;
// words so common in school names that they don't narrow anything
const PLAIN = new Set("school schools ecole ecoles the of and de du la le public publicly publique publiques publics".split(" "));

// Boards ---------------------------------------------------------------------------------------------------------------
// what the short names on this site stand for: "Peel DSB" is the Peel District School Board
const SHORT = { dsb: "district school board", cdsb: "catholic district school board", csb: "catholic school board", cs: "conseil scolaire", csdc: "conseil scolaire de district catholique", cep: "conseil des ecoles publiques", ssb: "secondary school board", dsab: "district school area board" };
const BOARD_WORDS = new Set("district school schools board boards catholic public separate education conseil conseils scolaire scolaires catholique catholiques publiques publique ecole ecoles dsb cdsb csb cs csdc cep ssb dsab county region area secondary of and the de du des la le l lest".split(" "));
const SAYS_BOARD = /\b(boards?|conseils?|c?dsb|csb|csdc|cs)\b/;
// names in use that the letters of the short name don't give
const ALIAS = {
  dsbn: "B66150", dsb1: "B28002", dsbone: "B28002", hpedsb: "B66222", cepeo: "B66311", cecce: "B67334", cspgno: "B28118", cspne: "B28100", csdceo: "B67326", nouvelon: "B29122", cscno: "B29122",
  cscdgr: "B29106", csviamonde: "B66303", cscprovidence: "B67300", cscmonavenir: "B67318", monavenir: "B67318", viamonde: "B66303", pvnc: "B67067", pvnccdsb: "B67067", ycdsb: "B67075", scdsb: "B66109", tvo: "B74900", ilc: "B74900",
};
const letters = (b) => {
  const words = norm(b.name).split(" ").filter((w) => !["of", "and", "de", "du", "des", "la", "le", "l"].includes(w));
  const last = words[words.length - 1];
  return SHORT[last] ? words.slice(0, -1).map((w) => w[0]).join("") + last : words.map((w) => w[0]).join("");
};
const without = (list, i) => list.filter((_, j) => j !== i);
const distinct = (b) => (b._d ||= norm(b.name).split(" ").flatMap((w) => (SHORT[w] || w).split(" ")).filter((w) => !BOARD_WORDS.has(w)));

// words of boards' names that name no region by themselves: "north bay region" is not James Bay, "grand toronto" not Grand Erie
const VAGUE = new Set("bay grand greater near north east upper river valley sound island canada ontario".split(" "));
/** "peel region schools", "region of durham", "simcoe county": the public and Catholic boards named for it. Nothing when the English public
    board there has another name ("wellington county" is Upper Grand's): the Catholic board alone would be half an answer. */
function regionBoards(words, boards) {
  const at = words.findIndex((w) => /^(region|county)$/.test(w));
  if (at < 0 || words.some((w) => /^(college|universit)/.test(w))) return null;
  const from = /^(of|de|du)$/.test(words[at + 1]) ? at + 2 : at - 1, name = words[from];
  const hits = boards.filter((b) => /^english-/.test(b.sys) && distinct(b).includes(name) && (!VAGUE.has(name) || distinct(b).every((w) => words.includes(w))));
  if (!hits.some((b) => b.sys === "english-public")) return null;
  const used = new Set(hits.flatMap(distinct)); // "prince edward county"
  const rest = words.filter((w, i) => !used.has(w) && i !== at && !(from > at && i === at + 1));
  const more = regionBoards(rest, boards); // "peel region and york region"
  if (more) return { ...more, boards: [...hits, ...more.boards.filter((b) => !hits.includes(b))] };
  return { boards: hits, rest, region: true, orName: rest.some((w) => !PLAIN.has(w)) };
}

/** The boards the words name, and the words left over: "tdsb high schools", "peel district school board". */
function boardsIn(words, boards) {
  const none = { boards: [], rest: words };
  if (!boards?.length) return none;
  for (const [i, w] of words.entries()) {
    if (/^b\d{5}$/.test(w) && boards.some((b) => b.n === w.toUpperCase())) return { boards: boards.filter((b) => b.n === w.toUpperCase()), rest: without(words, i) };
    const hits = ALIAS[w] ? boards.filter((b) => b.n === ALIAS[w]) : w.length > 3 ? boards.filter((b) => letters(b) === w) : [];
    if (hits.length) return { boards: hits, rest: without(words, i).filter((x) => !["board", "conseil", "scolaire"].includes(x)) };
  }
  if (!SAYS_BOARD.test(words.join(" "))) return regionBoards(words, boards) || none;
  // what each word is in a board's name, when it is one letter off or cut short: with "carlton" passed over, "ottawa carlton district
  // school board" would name the Ottawa Catholic board. The words that end up outside the name stay as typed ("port perry durham dsb").
  const says = (boards._says ||= new Map([...BOARD_WORDS, ...boards.flatMap(distinct)].map((w) => [w, 0])));
  const meant = words.map((w) => (says.has(w) ? w : (w.length > 5 && [...says.keys()].find((x) => x.startsWith(w))) || closest(w, says)));
  const catholic = meant.some((w) => /^(catholi|separate|cdsb|csb|csdc)/.test(w));
  let best = [], most = 0;
  for (const b of boards) {
    const d = distinct(b);
    if (!d.length || !d.every((w) => meant.includes(w))) continue;
    const n = d.length - d.filter((w) => !words.includes(w)).length / 10; // a name typed in full before one put right
    if (n > most) [best, most] = [[b], n];
    else if (n === most) best.push(b);
  }
  if (!best.length) return none;
  const kind = best.filter((b) => /catholic/.test(b.sys) === catholic);
  best = kind.length ? kind : best;
  // the board's name runs from its first word to its last: what is outside it still counts ("... board high schools")
  const used = new Set(best.flatMap(distinct));
  const at = meant.flatMap((w, i) => (used.has(w) || SAYS_BOARD.test(w) || w === "education" ? [i] : []));
  const before = words.map((w, i) => (BOARD_WORDS.has(meant[i]) ? meant[i] : w)).slice(0, Math.min(...at)).join(" ").replace(/(^| )((the|catholic|public|separate|district|county)( |$))*((catholic|public|separate|district) school)?$/, "");
  return { boards: best, slip: most % 1 > 0 && meant.join(" "), rest: [...before.split(" "), ...words.slice(Math.max(...at) + 1)].filter(Boolean) };
}

/**
 * What the words say.
 *   level, grade, prog, lang, catholic, gta   what to narrow to
 *   boards                                    the boards named
 *   near                                      "near me"
 *   both                                      the words are a subject and also part of schools' names ("adult high school"): show both
 *   topics                                    guides that answer it, by their name in search-topics.js
 *   slip                                      the words with the board's name put right ("simcoe school board")
 *   region                                    the boards are a region's ("peel region")
 *   orName                                    and the other words may make it a school's name
 *   rest                                      the words left for a name or a place
 */
export function readQuery(q, boards) {
  const all = SLIPS.reduce((text, [slip, right]) => text.replace(slip, right), norm(q)).split(" ").filter(Boolean);
  const named = boardsIn(all, boards);
  const words = named.rest, rest = [], says = {}, topics = [];
  for (let i = 0; i < words.length;) {
    let n = Math.min(LONGEST, words.length - i), hit;
    for (; n > 0; n--) if ((hit = lookUp(words.slice(i, i + n).join(" ")))) break;
    if (hit?.topic) {
      for (const k of [].concat(hit.topic)) if (!topics.includes(k)) topics.push(k);
      if (hit.keep) rest.push(...words.slice(i, i + n)), (says.both = true);
    }
    else if (hit) for (const [k, v] of Object.entries(hit)) says[k] ??= v;
    // "école secondaire française": the school's kind stands between; "Collège français" is a name
    else if (/^(francaises?|francophones?)$/.test(words[i]) && !says.lang && words.some((w) => /^(ecoles?|secondaires?|elementaires?|primaires?|maternelles?|garderies?)$/.test(w))) says.lang = "F";
    else rest.push(words[i]);
    i += n || 1;
  }
  // "french school board": "french school" was read first, and the word left over says it is a board they want
  if ((says.catholic || says.lang) && rest.some((w) => /^(boards?|conseils?)$/.test(w))) {
    rest.splice(0, rest.length, ...rest.filter((w) => !/^(boards?|conseils?)$/.test(w)));
    if (!topics.includes("board")) topics.push("board");
  }
  const school = says.grade || says.prog || says.catholic || says.lang || says.level;
  if (school && (topics.includes("apply") || rest.some((w) => APPLY.has(w))) && !AFTER_SCHOOL.test(all.join(" "))) {
    rest.splice(0, rest.length, ...rest.filter((w) => !APPLY.has(w)));
    if (topics.includes("apply")) topics.splice(topics.indexOf("apply"), 1);
    if (!topics.includes("register")) topics.push("register");
  }
  const needs = (says.catholic || says.lang === "F") && rest.some((w) => NEEDS.has(w));
  if (needs && !topics.includes("enrol")) topics.push("enrol");
  if (named.boards.some((b) => b.n === "B74900") && !topics.includes("adult")) topics.push("adult"); // TVO ILC: courses, not a neighbourhood's schools
  const asked = topics.length > 0 || says.near;
  const program = says.prog || topics.includes("sped");
  // a year beside a guide ("school calendar 2026-2027") is not a school's name either
  // ("st matin" is a saint's name)
  const said = rest.filter((w, i) => !SKIP.has(w) && !(asked && ((ASK.has(w) && rest[i - 1] !== "st") || /^20\d\d$/.test(w))) && !(program && PROGRAM_WORDS.has(w)) && !(topics.includes("tutor") && SUBJECTS.has(w)) && !(needs && NEEDS.has(w)));
  return { ...says, boards: named.boards, slip: named.slip || null, region: !!named.region, orName: !!named.orName, topics, rest: said.filter((w) => !PLAIN.has(w)), kept: said, any: Object.keys(says).length > 0 || topics.length > 0 || named.boards.length > 0 };
}

const KINDS = ["level", "grade", "prog", "lang", "catholic", "gta", "near"];
/**
 * The query with its misspelled words put right, or null. A word may be wrong only when no school's name and no place starts with it.
 *   1. the words that say what is asked ("tutering", "kindergarden", "nigth school"), each only if it then means something
 *   2. what is left: a place first ("vaccines hamiltn"), unless a school's name is nearer ("eqao markvile") or the other words are part
 *      of one ("bus st veronca"). Beside a subject of the common questions guide only a long name counts ("uniforms brebuf") or one of
 *      two words ("uniform st jamea"): a short word there was an ordinary one ("how many vaccines").
 */
export function mendQuery(rows, boards, q) {
  const texts = (r) => r._w || (r._w = [...new Set(`${r._n} ${r._c} ${r._a}`.split(" "))]);
  const has = (r, w) => texts(r).some((x) => x.startsWith(w));
  const known = (w) => rows.some((r) => has(r, w)), whole = (w) => rows.some((r) => texts(r).includes(w));
  const said = (w) => SAID.has(w) && words[words.indexOf(w) - 1] !== "st"; // "st mars" is St. Mary's, not "congé de mars"
  const lost = (w) => !known(w) && !said(w);
  const count = (list, of) => { const m = new Map(); for (const r of list) for (const w of of(r)) m.set(w, (m.get(w) || 0) + 1); return m; };
  const named = count(rows, texts), every = new Map(named), short = new Map();
  for (const [key, { topic }] of SAYS) for (const w of key.split(" ")) {
    if (!every.has(w)) (w.length > 5 || ![].concat(topic || []).some((k) => COMMON.has(k)) ? every : short).set(w, 0);
  }
  let words = norm(q).split(" ").filter(Boolean), read = readQuery(q, boards);
  const typed = words.join(" ");
  if (read.slip) return read.slip;
  const swap = (from, to) => words.map((w) => (w === from ? to : w));
  const use = (list) => { words = list; read = readQuery(list.join(" "), boards); };
  const says = (r) => r.topics.length + r.boards.length + KINDS.filter((k) => r[k]).length;
  // a short word of that guide only as part of a phrase it knows: "lunh program", never "lynch"
  const inPhrase = (list, w) => list.some((_, i) => [2, 3, 4].some((n) => list.slice(i, i + n).length === n && list.slice(i, i + n).includes(w) && SAYS.has(list.slice(i, i + n).join(" "))));
  // "blly green" is Billy Green, not "bully", and "st ocar romero" isn't "ocas": another word as near makes a school's name with the rest
  const inName = (w, to) => {
    const others = read.rest.filter((x) => x !== w), limit = distance(w, to, 2);
    return others.length > 0 && rows.some((r) => {
      const name = `${r._n} ${r._a}`.split(" ");
      return others.every((x) => name.includes(x)) && name.some((x) => x !== to && x.length > 3 && x[0] === w[0] && distance(w, x, limit) <= limit);
    });
  };
  const subjects = () => {
    for (const w of read.rest) {
      if (whole(w)) continue; // not known(): "privat" begins a name and is still "private", when that means something
      const better = (x) => { // it names a subject, or finishes one: "eqao resluts"
        const now = readQuery(swap(w, x).join(" "), boards);
        return says(now) > says(read) || (read.topics.length > 0 && now.topics.length >= read.topics.length && now.rest.length < read.rest.length);
      };
      const first = closest(w, every), phrase = closest(w, short), limit = w.length > 7 ? 2 : 1;
      // then every word of the subjects as near: "clases" is one letter from "classe" and from "classes"
      const near = first === w ? [] : [...SAID].filter((x) => x.length > 3 && x[0] === w[0] && every.has(x) && !SKIP.has(x) && !ASK.has(x)).map((x) => [distance(w, x, limit), x]).filter(([d]) => d <= limit).sort((a, b) => a[0] - b[0]).map(([, x]) => x);
      const to = [first, ...near, ...(inPhrase(swap(w, phrase), phrase) ? [phrase] : [])].find((x) => x !== w && better(x));
      if (to && !(inName(w, to) && !read.topics.length)) use(swap(w, to));
    }
  };
  const names = (from) => {
    for (const w of read.rest) { // "anna mcrea": the schools that match the other words first
      if (said(w)) continue;
      const others = read.rest.filter((x) => x !== w);
      if (!others.length) break;
      const near = rows.filter((r) => others.every((x) => has(r, x)));
      const better = near.length ? closest(w, count(near, texts)) : w;
      if (better !== w) return use(swap(w, better));
    }
    for (const w of read.rest) if (lost(w)) use(swap(w, closest(w, from)));
  };
  subjects();
  if (!read.topics.length) {
    const before = words;
    names(every);
    if (words.some((w, i) => w !== before[i])) subjects(); // "lunh progam": with "program" put right, "lunh" can be read
  } else if (read.rest.length && !rows.some((r) => read.rest.every((w) => has(r, w)))) {
    const places = count(rows, (r) => r._c.split(" "));
    places.set("ontario", 0);
    const before = words, common = read.topics.some((k) => COMMON.has(k));
    const isTown = (list) => rows.some((r) => r._c && r._c === list.join(" "));
    const slips = read.rest.filter(lost), put = slips.map((w) => closest(w, places));
    const asNear = slips.every((w, i) => { const name = closest(w, named); return name === w || distance(w, put[i], 2) <= distance(w, name, 2); });
    const withTown = words.map((w) => (slips.includes(w) ? put[slips.indexOf(w)] : w));
    use(withTown);
    const town = isTown(read.rest);
    if (!town || !asNear) {
      use(before);
      names(named); // the subject is known, so only a name can be left
      const schools = rows.some((r) => read.rest.every((w) => has(r, w)));
      const long = read.rest.some((w) => w.length > 5) && rows.some((r) => read.rest.every((w) => ` ${r._n} ${r._a}`.includes(` ${w}`))) && !words.some((w, i) => w !== before[i] && w + "s" === before[i]);
      const full = read.rest.length > 1 && rows.some((r) => ` ${r._n} `.includes(` ${read.rest.join(" ")} `)); // "uniform st jamea"
      if (!schools || (common && !long && !full)) use(town || isTown(put) ? withTown : before);
    }
  }
  // "Barre", "note dame", "jeanne save": an ordinary word, so left alone above. It is a slip when that makes the rest a whole town, or
  // makes two words side by side that a school's name has.
  if (words.join(" ") === typed && !rows.some((r) => read.rest.every((w) => has(r, w)))) {
    const towns = count(rows, (r) => r._c.split(" "));
    const near = (w, from) => [...from].map(([x, n]) => [x[0] === w[0] && x.length > 3 ? distance(w, x, 1) : 2, -n, x]).filter(([d]) => d === 1).sort((a, b) => a[0] - b[0] || a[1] - b[1]).map(([, , x]) => x);
    for (const [i, w] of read.rest.entries()) {
      if (!(ORDINARY.has(w) || SAID.has(w)) || w.length < 4) continue;
      const put = (x) => read.rest.map((y, j) => (j === i ? x : y));
      const pair = (x) => { const now = put(x); return [now.slice(i - 1, i + 1), now.slice(i, i + 2)].some((two) => two.length === 2 && rows.some((r) => ` ${r._n} | ${r._a} `.includes(` ${two.join(" ")} `))); };
      const to = near(w, towns).find((x) => rows.some((r) => r._c && r._c === put(x).join(" "))) || (!read.topics.length && near(w, named).find((x) => pair(x) && rows.some((r) => put(x).every((y) => has(r, y)))));
      if (to) { use(swap(w, to)); break; }
    }
  }
  return words.join(" ") === typed ? null : words.join(" ");
}

/** Ten digits written like a phone number, or null. */
export function phoneIn(q) {
  if (!/^[\d\s().+-]+$/.test(q)) return null;
  const d = q.replace(/\D/g, "").replace(/^1(?=\d{10}$)/, "");
  return d.length === 10 ? d : null;
}
