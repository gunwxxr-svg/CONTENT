import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { spawn } from 'node:child_process';
import puppeteer from 'puppeteer';

const W = 1280, H = 720, FPS = 24;
const meta = JSON.parse(fs.readFileSync('out/audio/meta.json', 'utf8'));
const DUR = Math.max(10, Number(meta.duration_sec));
const N = Math.round(DUR * FPS);

const mime = { '.html': 'text/html', '.js': 'application/javascript', '.css': 'text/css', '.jpg': 'image/jpeg', '.png': 'image/png', '.json': 'application/json' };
const server = http.createServer((req, res) => {
  const urlPath = (req.url || '/').split('?')[0];
  const fileP = path.join(process.cwd(), urlPath === '/' ? 'scene_bazaar.html' : urlPath);
  if (fs.existsSync(fileP) && fs.statSync(fileP).isFile()) {
    res.writeHead(200, { 'Content-Type': mime[path.extname(fileP)] || 'application/octet-stream' });
    fs.createReadStream(fileP).pipe(res);
  } else {
    res.writeHead(404); res.end('not found');
  }
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const port = server.address().port;

const browser = await puppeteer.launch({
  headless: true,
  args: [
    '--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage',
    '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
    `--window-size=${W},${H}`,
  ],
});
const page = await browser.newPage();
page.on('pageerror', (e) => console.error('[PAGEERR]', e.message));
page.on('console', (m) => { if (m.type() === 'error') console.error('[CONSOLE ERR]', m.text()); });
await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
await page.goto(`http://127.0.0.1:${port}/`, { waitUntil: 'networkidle0' });
await new Promise((r) => setTimeout(r, 1800));

fs.mkdirSync('out/video', { recursive: true });
const outSilent = 'out/video/silent_bazaar.mp4';
const ff = spawn('ffmpeg', [
  '-y', '-v', 'error',
  '-f', 'image2pipe', '-vcodec', 'mjpeg', '-r', String(FPS), '-i', '-',
  '-vf', "tmix=frames=3:weights='0.18 0.30 0.52'",
  '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
  outSilent,
], { stdio: ['pipe', 'inherit', 'inherit'] });

console.log(`Rendering ${N} ULTRA BAZAAR frames (${DUR.toFixed(2)}s @ ${FPS}fps, PBR + Planar Canal Reflections + Bloom + Shadows + Humans + Animals + Motion Blur)...`);
for (let i = 0; i < N; i++) {
  const t = i / FPS;
  await page.evaluate((tt, tot) => window.renderAt(tt, tot), t, DUR);
  const buf = await page.screenshot({ type: 'jpeg', quality: 92 });
  if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
  if (i % 120 === 0 || i === N - 1) console.log(`  Frame ${i + 1}/${N} (${((i + 1) / N * 100).toFixed(0)}%)`);
}
ff.stdin.end();
await new Promise((res, rej) => ff.on('close', (c) => (c === 0 ? res() : rej(new Error(`ffmpeg ${c}`)))));
await browser.close();
server.close();
console.log('ULTRA BAZAAR render DONE ->', outSilent);
