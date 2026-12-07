// Timing helper supporting both array and object words.json formats + cut(i)
export const T = { dur: 0, lines: [], words: [] };
const norm = (w) => String(w).toLowerCase().replace(/[^a-z0-9']+/g, '');

export async function loadTiming() {
  const get = async (f) => {
    const r = await fetch(f, { cache: 'no-store' });
    if (!r.ok) throw new Error(`missing ${f}`);
    return r.json();
  };
  const linesData = await get('data/lines.json');
  const wordsData = await get('data/words.json');
  T.lines = linesData.lines || [];
  T.words = Array.isArray(wordsData) ? wordsData : (wordsData.words || []);
  T.dur = linesData.duration || 15.6;
  return T;
}
export const initTiming = loadTiming;
export const duration = () => T.dur;
export const lines = () => T.lines;
export const words = () => T.words;
export const L = (i) => (T.lines[i] ? T.lines[i].start : 0);
export const Le = (i) => (T.lines[i] ? T.lines[i].end : T.dur);
export const cut = (i) => (i === 0 ? 0 : Math.max(0, L(i) - 0.1));
export function Wd(word, line, which = 's') {
  const n = norm(word);
  const hit = T.words.find((w) => (line == null || w.line === line) && norm(w.w).startsWith(n));
  if (!hit) throw new Error(`word "${word}" not found`);
  return hit[which];
}
export const lineWords = (i) => T.words.filter((w) => w.line === i);
