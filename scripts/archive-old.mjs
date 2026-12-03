// Moves published articles older than 3 months from src/content/articles/ to src/content/archive/.
// The website treats both folders the same (same URLs, same images). This only keeps the newsroom
// editor fast: Decap loads the "Articles" list on open, and the "Archive" list only when clicked.
// Drafts are never moved. Runs monthly via .github/workflows/archive.yml, or by hand:
//   node scripts/archive-old.mjs            (add --dry-run to just list what would move)
import { readdir, readFile, rename, mkdir } from 'node:fs/promises';
import path from 'node:path';

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..');
const FROM = path.join(ROOT, 'src/content/articles');
const TO = path.join(ROOT, 'src/content/archive');
const MONTHS = 3;
const dryRun = process.argv.includes('--dry-run');

const cutoff = new Date();
cutoff.setUTCMonth(cutoff.getUTCMonth() - MONTHS);

await mkdir(TO, { recursive: true });
let moved = 0;
for (const file of (await readdir(FROM)).sort()) {
  if (!/\.mdx?$/.test(file)) continue;
  const text = await readFile(path.join(FROM, file), 'utf8');
  const front = text.match(/^---\r?\n([\s\S]*?)\r?\n---/)?.[1] ?? '';
  const date = new Date(front.match(/^pubDate:\s*["']?([^"'\r\n]+)/m)?.[1] ?? '');
  const draft = /^draft:\s*true\s*$/m.test(front);
  if (draft || Number.isNaN(date.getTime()) || date >= cutoff) continue;
  console.log(`archive: ${file} (${date.toISOString().slice(0, 10)})`);
  if (!dryRun) await rename(path.join(FROM, file), path.join(TO, file));
  moved++;
}
console.log(`${dryRun ? 'would move' : 'moved'} ${moved} article(s) older than ${cutoff.toISOString().slice(0, 10)}`);
