// How far apart two words are: letters added, dropped, changed or swapped, up to a limit. Used by the school search and
// the college and university search, only when what was typed matches nothing.
export function distance(a, b, limit) {
  if (Math.abs(a.length - b.length) > limit) return limit + 1;
  let before = [], last = [...Array(b.length + 1).keys()];
  for (let i = 1; i <= a.length; i++) {
    const row = [i];
    for (let j = 1; j <= b.length; j++) {
      row[j] = Math.min(last[j] + 1, row[j - 1] + 1, last[j - 1] + (a[i - 1] !== b[j - 1]));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) row[j] = Math.min(row[j], before[j - 2] + 1);
    }
    if (Math.min(...row) > limit) return limit + 1;
    [before, last] = [last, row];
  }
  return last[b.length];
}

/** The typed words with each one that no text holds put right ("tornto" -> "toronto"), or null when that changes nothing.
    `texts` is what a list is searched by, each as norm() leaves it. */
export function respell(words, texts) {
  const counts = new Map();
  for (const text of texts) for (const w of text.split(" ")) counts.set(w, (counts.get(w) || 0) + 1);
  const out = words.map((w) => (texts.some((text) => text.includes(w)) ? w : closest(w, counts)));
  return out.some((w, i) => w !== words[i]) ? out : null;
}

// Everyday words that are spelled right and name no school or program here: they are never "corrected" into one ("lunch
// program" is not "launch program", and "does" is not "doués"). As norm() leaves them; three letters or fewer are never changed.
export const ORDINARY = new Set((
  "what when where which does have from start starts time times hour hours night summer online virtual lunch breakfast class classes "
  + "size sizes uniform uniforms tutor tutors tutoring report card cards kids child children jobs phone number coop bell bells closing closed "
  + "many much need needs letter letters store stores price prices order orders supervisor consent parent parents family families form forms rule rules "
  + "policy required mandatory book books cost costs fees combien coute couts besoin lettre lettres formulaire formulaires famille familles regle regles prix "
  + "page every college colleges ministry minister code read same grades file show share here source sources building part parts most send career line lines short left place places come match were "
  + "correction side open opens copy over test tests word words point points save plan plans region regions else again text registered register write starting wage wages map maps while decision "
  + "worker workers wide said centre centres kept paper move case steps plus back allow what enrolled religion system submit press score large view join hold content menu note food likely wait "
  + "worked risk real paid even normal went close stop stops route routes late pass passes driver drivers coffee training meme selon tous lien mais avons lire puis choix juin seconde mise tres "
  + "courte sante petite parce situe recent connexion bonne ordre sens lors grands finances barre fixe urbain court plage formations independant pris ministre cafe visiteur corps contre suite "
  + "superviseur garder courriel tard taille valeur montre cartes arret arrets trajet trajets "
  + "quel quelle quels quelles quand heure heures debut fin cours ete maison ligne bulletin bulletins uniforme uniformes horaire horaires diner enfant enfants "
  + "shoes shorts camp camps buying garcon garcons chandail data counts study like least place placed print point points distance distances national academic shares named says "
  + "campuses websites institutes province provinces provincial systeme depuis vers ville tout liens rien seule annees publie"
).split(" "));

/** The word of `counts` (word -> how often it is used) closest to `word`, or `word` itself when none is close. */
export function closest(word, counts) {
  if (word.length < 4 || /\d/.test(word) || ORDINARY.has(word)) return word;
  const limit = word.length > 7 ? 2 : 1;
  let best = word, low = limit + 1, used = 0;
  for (const [w, n] of counts) {
    if (w.length < 4 || w[0] !== word[0]) continue;
    const d = distance(word, w, limit);
    if (d < low || (d === low && d <= limit && n > used)) [best, low, used] = [w, d, n];
  }
  return best;
}
