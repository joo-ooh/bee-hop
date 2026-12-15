// Renders the artwork in scripts/art/scene.html to PNG files:
//   resources/art/icon.png, icon-bg.png, icon-fg.png, splash.png, feature.png   (used by scripts/make_art.py)
//   store/app-store-art/header-3840x1646.png, search-3840x2560.png, universal-5244x2950.png
// The App Store art has no text, so one set serves every language; the key scene sits inside Apple's
// "art safe area" for each size and only sky, clouds and hills lie outside it.
// Run from the project root: node scripts/render_art.mjs   (npm run art also runs make_art.py afterwards)
import { mkdir } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { chromium } from 'playwright';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const page = pathToFileURL(join(root, 'scripts/art/scene.html')).href;
const art = join(root, 'resources/art'), banners = join(root, 'store/app-store-art');
await mkdir(art, { recursive: true }); await mkdir(banners, { recursive: true });

const JOBS = [
  ['icon', 1024, 1024, join(art, 'icon.png')],
  ['icon-bg', 2048, 2048, join(art, 'icon-bg.png')],
  ['icon-fg', 2048, 2048, join(art, 'icon-fg.png')],
  ['splash', 2732, 2732, join(art, 'splash.png')],
  ['feature', 2048, 1000, join(art, 'feature.png')],
  // safe areas (x, y, w, h) from App Store Connect's creative asset specifications
  ['banner', 3840, 1646, join(banners, 'header-3840x1646.png'), '1097,493,1646,661'],
  ['banner', 3840, 2560, join(banners, 'search-3840x2560.png'), '836,765,2168,1030'],
  ['banner', 5244, 2950, join(banners, 'universal-5244x2950.png'), '1921,660,1402,962'],
];

const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined, args: ['--allow-file-access-from-files'] });
const errors = [];
for (const [view, w, h, out, safe] of JOBS) {
  const tab = await browser.newPage({ viewport: { width: Math.min(w, 1600), height: Math.min(h, 1600) } });
  tab.on('pageerror', e => errors.push(`${view}: ${e.message}`));
  await tab.goto(`${page}?view=${view}&w=${w}&h=${h}${safe ? `&safe=${safe}` : ''}`);
  await tab.waitForFunction(() => document.title === 'ready');
  // read the canvas pixels directly, so the size is exact and the icon layers keep their transparency
  const data = await tab.evaluate(() => document.getElementById('c').toDataURL('image/png'));
  const { writeFile } = await import('node:fs/promises');
  await writeFile(out, Buffer.from(data.split(',')[1], 'base64'));
  console.log('wrote', out.replace(root + '/', ''));
  await tab.close();
}
await browser.close();
if (errors.length) { console.error(errors.join('\n')); process.exit(1); }
