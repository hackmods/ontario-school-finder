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

/** The word of `counts` (word -> how often it is used) closest to `word`, or `word` itself when none is close. */
export function closest(word, counts) {
  if (word.length < 4 || /\d/.test(word)) return word;
  const limit = word.length > 7 ? 2 : 1;
  let best = word, low = limit + 1, used = 0;
  for (const [w, n] of counts) {
    if (w.length < 4 || w[0] !== word[0]) continue;
    const d = distance(word, w, limit);
    if (d < low || (d === low && d <= limit && n > used)) [best, low, used] = [w, d, n];
  }
  return best;
}
