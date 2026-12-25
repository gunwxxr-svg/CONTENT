// Headless frame-exact renderer for X D Films EP01 (reads timing.json)
// Usage:
//   node render.mjs stills <out_dir> <timing.json>
//   node render.mjs video <out.mp4> <timing.json> [fps]
import { chromium } from 'playwright';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const types = {
  '.html': 'text/html',
  '.js': 'text/javascript',
  '.css': 'text/css',
  '.woff2': 'font/woff2',
  '.json': 'application/json',
  '.png': 'image/png',
};

const server = http.createServer((req, res) => {
  let p;
  try {
    p = path.resolve(ROOT, '.' + path.posix.normalize('/' + decodeURIComponent(req.url.split('?')[0])));
  } catch {
    res.writeHead(400); res.end(); return;
  }
  if (p.includes('\0') || (p !== ROOT && !p.startsWith(ROOT + path.sep))) {
    res.writeHead(403); res.end(); return;
  }
  fs.readFile(p, (e, d) => {
    if (e) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { 'content-type': types[path.extname(p)] || 'application/octet-stream' });
    res.end(d);
  });
}).listen(0, '127.0.0.1');

if (!server.listening) await new Promise((ok, fail) => { server.once('listening', ok); server.once('error', fail); });
const port = server.address().port;

const GL = process.env.GL === 'swiftshader'
  ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu-sandbox']
  : ['--enable-gpu'];

const browser = await chromium.launch({
  args: [...GL, '--ignore-gpu-blocklist', '--no-sandbox'],
});
const page = await browser.newPage({ viewport: { width: 720, height: 1280 } });
page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') console.log('[page]', m.text()); });
page.on('pageerror', e => console.log('[pageerror]', e.message));

const [mode, outTarget, timingPath, fpsArg] = process.argv.slice(2);
const timing = JSON.parse(fs.readFileSync(timingPath, 'utf-8'));

await page.goto(`http://127.0.0.1:${port}/index.html?render=1`);
await page.waitForFunction(() => Boolean(window.initEpisode && window.renderAt));
await page.evaluate(t => window.initEpisode(t), timing);

const shot = () => page.screenshot({ clip: { x: 0, y: 0, width: 720, height: 1280 }, type: 'png' });

if (mode === 'stills') {
  fs.mkdirSync(outTarget, { recursive: true });
  const dur = timing.duration;
  const times = [];
  for (const seg of timing.segments) {
    times.push(Number((seg.start + seg.duration * 0.25).toFixed(2)));
    times.push(Number((seg.start + seg.duration * 0.72).toFixed(2)));
  }
  times.push(Number((dur - 0.25).toFixed(2)));

  for (let i = 0; i < times.length; i++) {
    const t = Math.min(times[i], dur - 0.05);
    const t0 = Date.now();
    await page.evaluate(val => window.renderAt(val), t);
    const fn = path.join(outTarget, `still_${String(i).padStart(2, '0')}_t${t.toFixed(2)}.png`);
    fs.writeFileSync(fn, await shot());
    console.log(`still ${i + 1}/${times.length} t=${t.toFixed(2)}s (${Date.now() - t0} ms)`);
  }
} else {
  const fps = Number(fpsArg || 30);
  const dur = timing.duration;
  const totalFrames = Math.ceil(dur * fps);
  fs.mkdirSync(path.dirname(path.resolve(outTarget)), { recursive: true });

  const ff = spawn('ffmpeg', [
    '-y', '-v', 'error',
    '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'png', '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
    outTarget,
  ], { stdio: ['pipe', 'inherit', 'inherit'] });

  const T0 = Date.now();
  for (let n = 0; n < totalFrames; n++) {
    const t = Math.min(n / fps, dur - 0.001);
    await page.evaluate(val => window.renderAt(val), t);
    const buf = await shot();
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (n % 30 === 0 || n === totalFrames - 1) {
      const avg = (Date.now() - T0) / (n + 1);
      console.log(`frame ${n + 1}/${totalFrames} (${((n + 1) / totalFrames * 100).toFixed(1)}%) ${avg.toFixed(0)} ms/f`);
    }
  }
  ff.stdin.end();
  await new Promise((resolve, reject) => {
    ff.on('close', code => code === 0 ? resolve() : reject(new Error(`ffmpeg exited ${code}`)));
  });
  console.log(`VIDEO DONE -> ${outTarget} (${totalFrames} frames @ ${fps} fps)`);
}

await browser.close();
server.close();
