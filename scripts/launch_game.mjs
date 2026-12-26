// Launches a 100% frameless fullscreen game window on Xvfb (:99) with ZERO tab/URL bar.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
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
  url = `http://127.0.0.1:${port}/snake_live.html?cam=${encodeURIComponent(camMode || 'follow')}&zoom=${encodeURIComponent(camZoom || '1.12')}`;
}

const exe = chromium.executablePath();
console.log(`[ZulunX Game] Launching frameless --app=${url} (${W}x${H})`);
const proc = spawn(exe, [
  `--app=${url}`,
  '--no-sandbox',
  '--disable-setuid-sandbox',
  '--disable-dev-shm-usage',
  '--no-first-run',
  '--no-default-browser-check',
  '--disable-infobars',
  '--disable-session-crashed-bubble',
  '--autoplay-policy=no-user-gesture-required',
  `--window-size=${W},${H}`,
  '--window-position=0,0',
  '--start-fullscreen',
  '--kiosk',
  '--user-data-dir=/tmp/zulunx_chrome_profile',
], { stdio: 'inherit' });

const cleanup = () => {
  try { proc.kill('SIGTERM'); } catch {}
  if (server) server.close();
  process.exit(0);
};
process.on('SIGTERM', cleanup);
process.on('SIGINT', cleanup);
proc.on('exit', (code) => {
  if (server) server.close();
  process.exit(code || 0);
});
