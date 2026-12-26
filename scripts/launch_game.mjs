// Launches a full-screen game window on Xvfb display (:99) for ZulunX Live ffmpeg x11grab capture.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright';

const [mode, targetUrl, camMode, camZoom, widthStr, heightStr] = process.argv.slice(2);
const W = Number(widthStr || 1280);
const H = Number(heightStr || 720);

let server = null;
let url = targetUrl;

if (mode === 'snake' || !url) {
  const gamesDir = path.resolve('games');
  const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png' };
  server = http.createServer((req, res) => {
    const reqPath = (req.url || '/').split('?')[0];
    const file = path.join(gamesDir, reqPath === '/' ? 'snake_live.html' : reqPath);
    fs.readFile(file, (err, data) => {
      if (err) { res.writeHead(404); res.end('Not found'); return; }
      res.writeHead(200, { 'content-type': types[path.extname(file)] || 'application/octet-stream' });
      res.end(data);
    });
  }).listen(0, '127.0.0.1');
  await new Promise(resolve => server.once('listening', resolve));
  const port = server.address().port;
  url = `http://127.0.0.1:${port}/snake_live.html?cam=${encodeURIComponent(camMode || 'follow')}&zoom=${encodeURIComponent(camZoom || '1.22')}`;
}

console.log(`[ZulunX Game] Launching ${url} (${W}x${H})`);
const browser = await chromium.launch({
  headless: false, // Render straight onto Xvfb (:99) for ffmpeg x11grab!
  args: [
    '--no-sandbox',
    '--disable-setuid-sandbox',
    '--disable-dev-shm-usage',
    '--start-fullscreen', `--app=${url}`,
    `--window-size=${W},${H}`,
    '--window-position=0,0',
    '--autoplay-policy=no-user-gesture-required',
    '--disable-infobars',
  ],
});

const context = await browser.newContext({ viewport: { width: W, height: H } });
const page = await context.newPage();
await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
await page.addStyleTag({ content: '* { cursor: none !important; }' }).catch(() => {});
await page.mouse.move(0, 0).catch(() => {});
console.log('[ZulunX Game] Ready and streaming.');

const cleanup = async () => {
  await browser.close().catch(() => {});
  if (server) server.close();
  process.exit(0);
};
process.on('SIGTERM', cleanup);
process.on('SIGINT', cleanup);

// Keep alive until parent ffmpeg/stream_live.sh terminates us
await new Promise(() => {});
