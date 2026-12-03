// Makes small WebP thumbnails of every article's cover image, so article lists don't download
// full-size pictures. Runs automatically before `npm run dev` and `npm run build`.
//   public/images/articles/<slug>/photo.jpg  →  public/thumbs/articles/<slug>/photo.webp
// Thumbnails are generated files (git-ignored). Unchanged images are skipped on later runs.
import { readdir, readFile, stat, mkdir } from 'node:fs/promises';
import path from 'node:path';
import sharp from 'sharp';

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..');
const ARTICLES = path.join(ROOT, 'src/content/articles');
const PUBLIC = path.join(ROOT, 'public');
const WIDTH = 640;

/** Same rule as thumbUrl() in src/lib/url.ts. */
const thumbPath = (img) => '/thumbs' + img.replace(/^\/images/, '').replace(/\.[^./]+$/, '.webp');

const covers = new Set();
for (const file of await readdir(ARTICLES)) {
  if (!file.endsWith('.md')) continue;
  const text = await readFile(path.join(ARTICLES, file), 'utf8');
  const m = text.match(/^coverImage:\s*["']?(\/images\/[^"'\r\n]+?)["']?\s*$/m);
  if (m) covers.add(m[1]);
}

const mtime = (p) => stat(p).then((s) => s.mtimeMs, () => -1);
let made = 0, skipped = 0, failed = 0;
const queue = [...covers];
async function worker() {
  for (let img; (img = queue.shift()); ) {
    const src = path.join(PUBLIC, img);
    const out = path.join(PUBLIC, thumbPath(img));
    const [srcTime, outTime] = await Promise.all([mtime(src), mtime(out)]);
    if (srcTime < 0) { failed++; continue; }
    if (outTime >= srcTime) { skipped++; continue; }
    try {
      await mkdir(path.dirname(out), { recursive: true });
      await sharp(src).resize({ width: WIDTH, withoutEnlargement: true }).webp({ quality: 72 }).toFile(out);
      made++;
    } catch (e) {
      failed++;
      console.warn(`thumbs: could not process ${img}: ${e.message}`);
    }
  }
}
await Promise.all(Array.from({ length: 6 }, worker));
console.log(`thumbs: ${made} made, ${skipped} up to date${failed ? `, ${failed} missing/failed` : ''}`);
