// Reads what someone types about colleges and universities: everyday words ("psw", "hvac"), a credential ("diploma"),
// a campus city ("Toronto") and small spelling mistakes. Used by the program search, the subject directory and /search/.
// It only decides what matches. It never orders anything: these lists are A to Z or nearest.
import { norm } from "./lib.js";
import { closest } from "./spelling.js";

// Everyday words -> the words the Ministry's and Statistics Canada's lists use. Each side is written as norm() leaves it.
// A right-hand entry matches where a word starts with it, so "photograph" also finds "Photography"; one that ends in a
// space is a whole word, so "law " doesn't find "Lawrence".
const SAME = [
  ["psw|preposes aux beneficiaires|prepose aux beneficiaires|preposee aux beneficiaires|preposes|prepose|preposee", "personal support worker|preposes aux services de soutien"],
  ["rn|registered nurse|infirmiere autorisee|infirmier autorise", "registered nurs|science in nursing|sciences infirmieres"],
  ["rpn|lpn|practical nurse|infirmiere auxiliaire|infirmier auxiliaire", "practical nurs|soins infirmiers auxiliaires"],
  ["nurse|nurses|infirmiere|infirmier", "nursing|nurse|soins infirmiers|sciences infirmieres"],
  ["ece|daycare|day care|preschool|early childhood educator|garderie|educatrice|educateur", "early child|petite enfance"],
  ["ea|teachers aide|teaching assistant|education assistant", "educational assistant|educational support"],
  ["teacher|teachers|teaching|enseignant|enseignante", "teacher|teaching|education general|enseignement"],
  ["doctor|physician|medical school|medecin", "medicine|medecine"],
  ["premed|pre med", "premedic|biomedical|health sciences|biology general|biological and biomedical"],
  ["emt|ambulance|ambulancier", "paramedi|ambulanciers"],
  ["dentist|dentiste", "dentistry|dental"],
  ["dental hygienist|hygieniste dentaire", "dental hygiene|hygiene dentaire"],
  ["ultrasound|sonographer|echographie", "sonograph|ultrason"],
  ["x ray|xray|radiology|radiologist|mri", "medical radiation|radiograph|magnetic resonance"],
  ["lab tech|lab technician", "laboratory"],
  ["pharmacist|pharmacien", "pharmacy|pharmacie"],
  ["physio|physiotherapist|physiotherapy|physical therapy", "physiotherap|physical therap"],
  ["ot|occupational therapist", "occupational therap"],
  ["massage therapist|rmt", "massage therapy"],
  ["vet|veterinarian|vet tech|animal care|veterinaire", "veterinary|animal|veterinaire"],
  ["counsellor|counselor|counselling|counseling", "counsel|addiction|mental health"],
  ["social worker|travailleur social|travailleuse sociale", "social service|social work|travail social"],
  ["cyw|cyc|youth worker", "child and youth"],
  ["dsw", "developmental serv"],
  ["psychologist|psychologue", "psycholog"],
  ["lawyer|attorney|law school|avocat|avocate", "law |legal |droit "],
  ["paralegal|parajuriste", "paralegal|parajuri"],
  ["police foundations|police officer|policing|cop|policier|policiere|techniques policieres", "police |policier|policiere"],
  ["firefighter|firefighting|fire fighter|pompier|pompiere", "fire"],
  ["corrections officer|correctional officer|prison guard", "correction"],
  ["security guard|bodyguard", "security"],
  ["hvac|air conditioning|furnace|refrigeration mechanic|climatisation", "refrigeration|air conditioning"],
  ["electrician|electricien|electricienne", "electrician|electrical|electricite"],
  ["plumber|plombier|plombiere", "plumb|plomberie"],
  ["welder|soudeur|soudeuse", "weld|soudage"],
  ["carpenter|woodworking|charpentier|menuisier", "carpent|joinery|cabinet|charpenterie|menuiserie"],
  ["mechanic|car mechanic|auto mechanic|mecanicien|mecanicienne", "automotive|motive power|mechanic|mecanique"],
  ["car|cars|auto|automobile", "automotive|motive power|auto body|autobody|automobile"],
  ["truck driver|trucker|trucking|truck driving|camionneur", "truck|heavy equipment|commercial vehicle"],
  ["crane operator|crane", "crane|hoisting"],
  ["machinist|cnc", "machin|cnc|tool and die"],
  ["millwright", "millwright|industrial mechanic"],
  ["builder|contractor", "construction|building"],
  ["pilot|flying|flight school|pilote", "pilot|flight|aviation"],
  ["drone|drones", "remotely piloted|remote aircraft"],
  ["it|info tech|information tech|informatique", "information technology|computer|informatique"],
  ["computer science|comp sci|compsci|cs", "computer science|computer programming|computer and information|informatique"],
  ["software developer|software engineer|developer|web developer|coding|coder|programmer|programmeur|programmeuse", "software|computer program|web develop|programmation"],
  ["ai|machine learning|ia", "artificial intelligence|machine learning|intelligence artificielle"],
  ["cybersecurity|cyber security|hacking|cybersecurite", "cyber|information systems security|cybersecurite"],
  ["video games|video game|game developer|jeux video", "game|jeux"],
  ["ux|user experience", "user experience|interactive media|interaction design"],
  ["accountant|cpa|comptable", "accounting|comptabilite"],
  ["bookkeeper", "bookkeep|accounting"],
  ["hr|hr manager|rh", "human resources|ressources humaines"],
  ["secretary|receptionist|admin assistant|administrative assistant|secretaire", "office admin|administrative assistant|bureautique"],
  ["banker|banking", "financial|finance|banking"],
  ["entrepreneur|start a business", "entrepreneur|small business"],
  ["realtor|real estate agent", "real estate"],
  ["shipping|warehouse", "supply chain|logistics"],
  ["hairdresser|hairdressing|hair stylist|barber|barbering|cosmetology|hair|coiffeur|coiffeuse", "hair|coiffure"],
  ["makeup|make up|beauty|nails|esthetics|aesthetics|esthetique", "esthetic|aesthetic|makeup|esthetique"],
  ["cook|cooking|chef|cuisinier|cuisiniere", "culinary|cook|chef|culinaire|cuisine"],
  ["baker|pastry chef|patissier|boulanger", "baking|patisserie|boulangerie"],
  ["bartender|barista", "bartend|beverage"],
  ["brewing|beer|brewer", "brew|beer|biere"],
  ["travel agent", "travel|tourism"],
  ["wedding planner|event planner|event planning", "event"],
  ["photographer|photographe", "photograph|photo |photojournal"],
  ["filmmaker|movies|movie|cinema", "film|cinema"],
  ["actor|acting|actress|acteur|actrice", "acting|theatre"],
  ["musician|musicien", "music|musique"],
  ["reporter|journalist|journaliste", "journalis"],
  ["fashion designer", "fashion"],
  ["architect|architecte", "architect"],
  ["interior designer|decorator", "interior d"],
  ["farmer|farming|agriculteur", "agricult|agricole"],
  ["gardener|gardening|landscaper", "horticult|landscap"],
  ["park ranger|forest ranger|conservation officer", "fish and wildlife|parks|conservation|forest"],
  ["personal trainer|trainer|kinesiologist", "fitness|kinesiolog"],
  ["funeral director|mortician", "funeral"],
  ["asl|interpreter|sign language", "sign language|langue des signes|interpret"],
  ["esl|learn english", "english for academic|english as a second|second language"],
  ["upgrading|undecided|general studies", "general arts|liberal arts|academic foundations|preparatory"],
  ["part time|temps partiel", "p t |part time|temps partiel"],
  ["stem", "science|technology|engineering|mathemat"],
  ["engineer|ingenieur|ingenieure", "engineering|genie"],
  ["econ", "econom"], ["poli sci|polisci", "political"], ["math|maths", "mathemat"], ["bio", "biolog"], ["chem", "chemi"], ["psych", "psycholog"],
  // French names of subjects, for the lists that carry only the schools' English program names. A word that is also English
  // ("commerce", "finance") stays out: it would widen an English search too.
  ["soins infirmiers|sciences infirmieres", "nursing|soins infirmiers|sciences infirmieres"],
  ["soins infirmiers auxiliaires", "practical nurs|soins infirmiers auxiliaires"], ["soins", "nursing|care |personal support|soins"],
  ["sante", "health|sante"], ["sante mentale", "mental health|sante mentale"], ["sante publique", "public health|sante publique"],
  ["medecine", "medicine|medecine"], ["paramedical|soins paramedicaux", "paramedi|ambulanciers"], ["pharmacie", "pharmacy|pharmacie"],
  ["soins dentaires|hygiene dentaire", "dental|dentaire"], ["physiotherapie|physiotherapeute", "physiotherap|physical therap"],
  ["ergotherapie|ergotherapeute", "occupational therap|ergotherap"], ["massotherapie|massotherapeute", "massage|massotherap"],
  ["inhalotherapie|inhalotherapeute", "respiratory|inhalotherap"], ["kinesiologie|kinesiologue", "kinesiolog"], ["sage femme", "midwi|sage femme"],
  ["gerontologie", "gerontolog"], ["petite enfance", "early child|petite enfance"], ["jeunesse", "youth|jeunesse"],
  ["travail social|service social", "social work|social service|travail social|service social"], ["soudage", "weld|soudage"],
  ["plomberie", "plumb|plomberie"], ["electricite|electrique", "electric|electricite"], ["electronique", "electronic|electronique"],
  ["mecanique", "mechanic|automotive|motive power|mecanique"], ["charpenterie|menuiserie", "carpent|joinery|cabinet|charpenterie|menuiserie"],
  ["maconnerie|macon", "mason|bricklay|maconnerie"], ["usinage|machiniste", "machin|cnc|tool and die|usinage"], ["genie", "engineering|genie"],
  ["energie|energies", "energy|energie"], ["renouvelable|renouvelables", "renewable|renouvelable"], ["robotique", "robot|automation"],
  ["logiciel|logiciels", "software|logiciel"], ["reseaux|reseau", "network|reseau"], ["developpement web", "web develop|web design|developpement web"],
  ["technologie de linformation|technologies de linformation", "information technolog|technologie de linformation|technologies de linformation"],
  ["intelligence artificielle", "artificial intelligence|machine learning|intelligence artificielle"], ["affaires", "business|commerce|affaires"],
  ["gestion", "management|administration|gestion"], ["gestion de projet|gestion de projets", "project management|gestion de projet"],
  ["comptabilite", "accounting|comptabilite"], ["entrepreneuriat", "entrepreneur"], ["finances", "financ"], ["vente|ventes", "sales|retail|vente"],
  ["logistique", "logistic|supply chain|logistique"], ["assurance|assurances", "insurance|assurance"], ["immobilier", "real estate|immobili"],
  ["ressources humaines", "human resources|ressources humaines"], ["relations publiques", "public relations|relations publiques"],
  ["relations internationales", "international relations|relations internationales"], ["publicite", "advertis|publicite"], ["economie", "econom"],
  ["droit", "law |legal |droit "], ["parajuridique|technicien juridique", "paralegal|parajuri"], ["criminologie", "criminolog"],
  ["sciences politiques|science politique", "political|politique"], ["enseignement", "teach|education|enseignement"],
  ["education physique", "physical education|physical and health|education physique"], ["journalisme", "journalis"],
  ["traduction|traducteur|traductrice", "translat|traduction"], ["linguistique", "linguist"], ["langues", "language|langue"], ["anglais", "english|anglais"],
  ["francais", "french|francais"], ["litterature", "literat|litterature"], ["philosophie", "philosoph"], ["sociologie", "sociolog"],
  ["histoire", "history|histoire"], ["histoire de lart", "art history|history of art|histoire de lart"], ["archeologie", "archaeolog|archeolog"],
  ["geographie", "geograph"], ["urbanisme|amenagement urbain", "urban plan|urban and regional|regional plan|urbanisme"],
  ["developpement communautaire", "community develop|developpement communautaire"], ["visuels|visuel", "visual|visuel"],
  ["beaux arts", "fine art|beaux arts"], ["design graphique|graphisme|graphiste", "graphic|graphique"],
  ["design dinterieur|design interieur|decoration interieure", "interior d|design dinterieur"], ["dessin", "drawing|drafting|illustration|dessin"],
  ["musique", "music|musique"], ["danse", "dance|danse"], ["mode", "fashion|mode "], ["cuisine", "culinary|cook|chef|culinaire|cuisine"],
  ["patisserie|boulangerie", "baking|pastry|patisserie|boulangerie"], ["agroalimentaire|alimentation", "food|aliment"],
  ["hotellerie|hoteliere|hotelier", "hotel|hospitality"], ["tourisme", "touris|travel"], ["evenementiel|evenements", "event|evenement"],
  ["loisirs|loisir", "recreation|leisure|loisir"], ["coiffure", "hair|coiffure"], ["foresterie", "forest"], ["environnement", "environment|environnement"],
  ["amenagement paysager|paysagiste|paysagement", "landscap|amenagement paysager"],
  ["aerospatiale|aeronautique", "aerospace|aviation|aircraft|aeronaut|aerospat"], ["chimie|chimiste", "chemi|chimie"], ["biochimie", "biochemi|biochimi"],
  ["biologie|biologiste", "biolog"], ["physique", "physics|physique"], ["mathematiques", "mathemat"], ["statistique|statistiques", "statist"],
  ["psychologie", "psycholog"],
  ["biotechnologie", "biotechnolog"], ["photographie", "photograph"], ["securite", "security|securite"], ["anthropologie", "anthropolog"], ["astronomie", "astronom"],
  ["ecologie", "ecolog"], ["geologie", "geolog"], ["neurosciences", "neurosci"], ["zoologie", "zoolog"],
];

// credential words -> the Ministry's credential names, as the program index lists them in English
const CREDENTIAL = [
  ["graduate certificate|postgraduate certificate|postgraduate|post graduate|certificat detudes superieures", ["Graduate Certificate"]],
  ["advanced diploma|diplome avance|niveau avance", ["Advanced Diploma"]],
  ["certificate|certificates|certificat", ["Certificate", "Graduate Certificate"]],
  ["diploma|diplomas|diplome", ["Diploma", "Advanced Diploma"]],
  ["degree|degrees|grade universitaire", ["Bachelor’s degree (Baccalaureate)", "Master’s degree"]],
  ["bachelor|bachelors|bachelors degree|baccalaureate|baccalaureat|bac", ["Bachelor’s degree (Baccalaureate)"]],
  ["masters|masters degree|maitrise", ["Master’s degree"]],
];

const SKIP = new Set("a an the of in at for to and or near with how become i want be program programs programme programmes course courses class classes requirement requirements admission admissions exigence exigences school schools college colleges university universities universite universites ontario de du des la le les l d en et au aux pour ou un une".split(" "));
const LONGEST = 4;

const table = (pairs, value) => new Map(pairs.flatMap(([keys, v]) => keys.split("|").map((k) => [k, value(v)])));
const WORDS = table(SAME, (v) => v.split("|"));
const CREDENTIALS = table(CREDENTIAL, (v) => v);

/** One typed word in a padded text (" practical nursing "). A short word must be a whole word ("ai" is not in "aide"), a longer one
    starts a word ("actor" is not in "factors") and a long one may sit anywhere ("styling" is in "hairstyling"). */
const has = (text, w, loose) => (w.length > 5 ? text.includes(w) : w.length > 3 || loose ? text.includes(` ${w}`) : text.includes(` ${w} `) || text.includes(` ${w}s `));

/**
 * rows: [{ text, topic?, credential?, cities? }], where text (and topic, the part that names the subject) come from pad().
 * Returns search(q) -> { hits, fixed, city, topical }:
 *   hits     the matching rows, in the order given
 *   fixed    the corrected words when only a spelling correction found anything
 *   city     the city typed, when it picked rows by campus
 */
export function searcher(rows) {
  const vocabulary = new Map();
  for (const r of rows) for (const w of r.text.split(" ")) if (w) vocabulary.set(w, (vocabulary.get(w) || 0) + 1);
  const cities = new Map();
  for (const r of rows) for (const c of r.cities || []) cities.set(norm(c), c);
  const credentials = new Set(rows.map((r) => r.credential).filter(Boolean));

  function terms(words) {
    const out = [];
    for (let i = 0; i < words.length;) {
      let n = Math.min(LONGEST, words.length - i), phrase;
      for (; n > 0; n--) {
        phrase = words.slice(i, i + n).join(" ");
        if (WORDS.has(phrase) || cities.has(phrase) || CREDENTIALS.has(phrase)) break;
      }
      if (n) out.push({ words: words.slice(i, i + n), same: WORDS.get(phrase) || [], city: cities.get(phrase), credential: CREDENTIALS.get(phrase) });
      else if (!SKIP.has(words[i])) out.push({ words: [words[i]], same: [] });
      i += n || 1;
    }
    if (!credentials.size) for (let i = out.length; i--;) if (out[i].credential) out.splice(i, 1);
    // a short word nobody uses whole is a word still being typed: "nur"
    for (const t of out) t.loose = !t.same.length && t.words.every((w) => !vocabulary.has(w) && !vocabulary.has(w + "s"));
    return out;
  }
  const names = (t, r) => t.words.every((w) => has(r.text, w, t.loose)) || about(t, r);
  const about = (t, r, text = r.topic || r.text) => t.words.every((w) => has(text, w, t.loose)) || t.same.some((s) => text.includes(` ${s}`));
  const fits = (t, r) => names(t, r) || !!t.credential?.includes(r.credential) || !!(t.city && r.cities?.includes(t.city));
  const find = (list) => (list.length ? rows.filter((r) => list.every((t) => fits(t, r))) : []);

  let spellings;
  const correct = (word) => {
    if (!spellings) {
      spellings = new Map(vocabulary);
      for (const key of [...WORDS.keys(), ...cities.keys(), ...CREDENTIALS.keys()]) for (const w of key.split(" ")) if (!spellings.has(w)) spellings.set(w, 0);
    }
    return closest(word, spellings);
  };

  return function search(q) {
    const words = norm(q).split(" ").filter(Boolean);
    let list = terms(words), hits = find(list), fixed = null;
    if (!hits.length && list.length) {
      const lost = new Set(list.filter((t) => !rows.some((r) => fits(t, r))).flatMap((t) => t.words));
      const mended = words.map((w) => (lost.has(w) ? correct(w) : w));
      if (mended.join(" ") !== words.join(" ")) {
        const again = terms(mended), found = find(again);
        if (found.length) [list, hits, fixed] = [again, found, mended.join(" ")];
      }
    }
    // about a subject, not only a place, a credential or a college's name
    const subject = list.filter((t) => !t.city && !t.credential);
    return { hits, fixed, asked: list.length > 0, city: list.find((t) => t.city)?.city || null, topical: hits.filter((r) => subject.some((t) => about(t, r))) };
  };
}

const KIND = /^(college|collegiale?|university|universite|polytechnic|polytechnique|of|the|de|d)$/;
/**
 * schoolNamed(schools, rows) -> (query) => { school, rest: the other words } for the school the query names, or undefined.
 * .respelled(query) is for a query that matched nothing: the same with `fixed`, the words put right ("mcmastr" -> "mcmaster");
 * .mend(query) gives those words alone, or null.
 * A school is { n: English name, nf: French name, a: [other names in use], u: its address when it has no rows, short: true }.
 * Its full name means that school alone: "University of Toronto" isn't Guelph for its Toronto campus. With `u` or `short`, its short
 * name counts too, so "mcmaster" isn't respelled "master"; not one that is also a place or a word in the rows ("Ottawa", "Northern").
 */
export function schoolNamed(schools, rows) {
  // looked up on every key pressed, so the places and words of over a thousand rows are read once
  const places = new Set([...new Set(rows.flatMap((r) => r.cities || []))].map(norm)), inRows = new Set(rows.flatMap((r) => r.text.split(" ")));
  const used = (words) => places.has(words) || (words.includes(" ") ? rows.some((r) => r.text.includes(` ${words} `)) : inRows.has(words));
  const keys = schools.flatMap((s) => {
    const full = [s.n, s.nf].filter(Boolean), other = s.a || [], whole = s.u || s.short; // whole: its own name has a short form too
    const out = s.u ? [new URL(s.u).hostname.split(".").at(-2)] : [];
    if (!whole) out.push(...full.map(norm));
    for (const name of [...(whole ? full : []), ...other].map(norm)) {
      const short = name.split(" ").filter((w) => !KIND.test(w)).join(" ").replace(/^d(?=ottawa$)/, "");
      out.push(name, `${short} college`, `${short} university`, ...(short.length > 3 && !used(short) ? [short] : []));
    }
    return out.map((key) => [key, s]);
  });
  keys.sort((a, b) => b[0].length - a[0].length);
  const find = (query) => {
    const q = ` ${norm(query)} `;
    const [key, school] = keys.find(([k]) => q.includes(` ${k} `)) || [];
    return school && { school, rest: q.replace(` ${key} `, " ").trim() };
  };
  const words = new Map([...keys.flatMap(([key]) => key.split(" ")).filter((w) => w.length > 3 && !KIND.test(w)), "university", "universite", "college", "polytechnic", ...[...places].flatMap((p) => p.split(" ")).filter((w) => w.length > 3)].map((w) => [w, 0]));
  // the query with the words of the schools' names put right, or null: "univeristy of tornto"
  find.mend = (query) => {
    const typed = norm(query).split(" ").filter(Boolean);
    const fixed = typed.map((w) => (words.has(w) || KIND.test(w) || used(w) ? w : closest(w, words))).join(" ");
    return fixed === typed.join(" ") ? null : fixed;
  };
  find.respelled = (query) => {
    const fixed = find.mend(query), hit = fixed && find(fixed);
    return hit ? { ...hit, fixed } : undefined;
  };
  return find;
}

/** schoolNamed for the site search's own list of colleges and universities (loadPostSecondary). */
export const collegeNamed = (list) => schoolNamed(list.map((x) => ({ n: x.n, nf: x.nf, a: x.a?.split(" · "), short: true, r: x })), list.map((x) => ({ text: "", cities: x.p })));

/** What was found about studying, once a college's name is put right in the query: the results the same correction gives stay
    ("carlton engineering"), others go ("brook university" is Brock, not "book university"). { study, fixed: both corrections }. */
export function sameCorrection(study, q, fixed) {
  const typed = norm(q).split(" "), name = fixed.split(" ");
  let both = name;
  const keep = (x) => {
    if (!x?.fixed) return x;
    const words = x.fixed.split(" ");
    // "fanshaw" begins "fanshawe", so the program search took it as it is
    if (words.length !== typed.length || !typed.every((w, i) => name[i] === w || words[i] === name[i] || (words[i] === w && name[i].startsWith(w)))) return undefined;
    both = typed.map((w, i) => (name[i] === w ? words[i] : name[i]));
    return { ...x, fixed: null };
  };
  const kept = Object.fromEntries(Object.entries(study || {}).map(([k, x]) => [k, keep(x)]));
  return { study: kept, fixed: both.join(" ") };
}

/** What was found about studying, beside a college that is spelled right: a correction of its name goes ("mcmaster" isn't "master"),
    one of the other words stays ("seneca nurssing"). `rest`: those other words. */
export function besideName(study, q, rest = "") {
  const typed = norm(q).split(" "), others = rest.split(" ");
  const right = (x) => !x?.fixed || (x.fixed.split(" ").length === typed.length && x.fixed.split(" ").every((w, i) => w === typed[i] || (others.includes(typed[i]) && !KIND.test(w))));
  return Object.fromEntries(Object.entries(study || {}).map(([k, x]) => [k, right(x) ? x : undefined]));
}

export const pad = (...parts) => ` ${norm(parts.filter(Boolean).join(" "))} `;
