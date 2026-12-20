// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Sean Galliher. MIT; see LICENSE.
// Headless offline test of the click-through player (no npm packages; Chrome DevTools over a pipe).
//   node player_check.cjs P/player            (CHROME=/path/to/chrome-headless-shell to override)
// Checks: page loads offline, Start plays scene 1, every clip loads, Right/Left change scenes,
// F enters and leaves full-screen video, CC toggles, no network requests, no script errors.
// Writes check-cover.png and check-scene.png next to this run's player folder's parent.
'use strict';
const fs = require('node:fs'), path = require('node:path'), os = require('node:os');
const { spawn } = require('node:child_process'), { pathToFileURL } = require('node:url');
const dir = path.resolve(process.argv[2] || '.');
function findChrome() {
  if (process.env.CHROME) return process.env.CHROME;
  const base = '/opt/docgen-browsers';
  if (fs.existsSync(base)) for (const d of fs.readdirSync(base)) {
    const p = path.join(base, d, 'chrome-headless-shell-linux64', 'chrome-headless-shell');
    if (fs.existsSync(p)) return p;
    const q = path.join(base, d, 'chrome-linux64', 'chrome');
    if (fs.existsSync(q)) return q;
  }
  for (const p of ['/usr/bin/chromium', '/usr/bin/google-chrome', '/usr/bin/chromium-browser']) if (fs.existsSync(p)) return p;
  throw Error('No Chromium found; set CHROME=/path/to/chrome');
}
const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'player-check-'));
const env = { ...process.env, HOME: profile, TMPDIR: profile, XDG_CACHE_HOME: profile, XDG_CONFIG_HOME: profile };
const br = spawn(findChrome(), ['--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu',
  '--disable-background-networking', '--autoplay-policy=no-user-gesture-required', '--remote-debugging-pipe',
  '--user-data-dir=' + profile, 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe', 'pipe', 'pipe'], env });
let seq = 0, buf = '', ses; const pending = new Map(), net = [], errors = [], results = [];
br.stdio[4].on('data', ch => { buf += ch; for (let j; (j = buf.indexOf('\0')) >= 0;) { const m = JSON.parse(buf.slice(0, j)); buf = buf.slice(j + 1);
  if (m.id && pending.has(m.id)) { const [ok, no] = pending.get(m.id); pending.delete(m.id); m.error ? no(Error(m.error.message)) : ok(m.result); }
  if (m.method === 'Network.requestWillBeSent') net.push(m.params.request.url);
  if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.text); } });
const call = (method, params = {}, sessionId = ses) => new Promise((ok, no) => { const id = ++seq; pending.set(id, [ok, no]);
  br.stdio[3].write(JSON.stringify({ id, method, params, sessionId }) + '\0'); });
const wait = t => new Promise(r => setTimeout(r, t));
async function ev(e) { const r = await call('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw Error(r.exceptionDetails.text); return r.result.value; }
async function until(e, ms = 20000) { for (let t = 0; t < ms; t += 100) { if (await ev(e)) return true; await wait(100); } return false; }
async function key(k, code) { await call('Input.dispatchKeyEvent', { type: 'keyDown', key: k, code: code || k, text: k.length === 1 ? k : undefined });
  await call('Input.dispatchKeyEvent', { type: 'keyUp', key: k, code: code || k }); }
async function click(id) { const [x, y] = await ev(`(()=>{const r=document.getElementById('${id}').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()`);
  for (const type of ['mousePressed', 'mouseReleased']) await call('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 }); }
async function shot(name) { const r = await call('Page.captureScreenshot', { format: 'png' }); fs.writeFileSync(path.join(path.dirname(dir), name), Buffer.from(r.data, 'base64')); }
const check = (name, ok, detail = '') => { results.push({ check: name, status: ok ? 'PASS' : 'FAIL', detail }); };
const timer = setTimeout(() => { console.error('timed out'); br.kill(); process.exit(1); }, 240000);
(async () => {
  const { targetId } = await call('Target.createTarget', { url: 'about:blank' });
  ses = (await call('Target.attachToTarget', { targetId, flatten: true })).sessionId;
  for (const m of ['Network.enable', 'Runtime.enable', 'Page.enable']) await call(m);
  await call('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
  await call('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0 });
  await call('Page.navigate', { url: pathToFileURL(path.join(dir, 'index.html')).href });
  check('cover loads', await until("document.readyState==='complete' && !!document.getElementById('start')"));
  const n = await ev('window.__player.chapters.length'); check('scenes listed', n > 0, n + ' scenes');
  await shot('check-cover.png');
  await click('start');
  check('Start plays scene 1', await until('__player.page===1 && !__player.v.paused && __player.v.currentTime>0.1'));
  await shot('check-scene.png');
  let loaded = 0;
  for (let i = 1; i <= n; i++) { if (i > 1) await key('ArrowRight'); if (await until(`__player.page===${i} && __player.v.readyState>=2`)) loaded++; }
  check('every clip loads (Right arrow)', loaded === n, loaded + '/' + n);
  await key('ArrowLeft'); check('Left arrow goes back', await until(`__player.page===${Math.max(1, n - 1)}`, 5000));
  await key('f'); check('F enters full-screen video', await until('__player.large()', 5000));
  await key('f'); check('F leaves full-screen video', await until('!__player.large()', 5000));
  await click('cc'); check('CC toggles off', await until("document.getElementById('cc').getAttribute('aria-pressed')==='false'", 3000));
  await key('Home'); check('Home returns to cover', await until('__player.page===0', 3000));
  const remote = net.filter(u => !u.startsWith('file:') && !u.startsWith('data:') && !u.startsWith('about:'));
  check('no network requests', remote.length === 0, remote.slice(0, 3).join(' '));
  check('no script errors', errors.length === 0, errors.slice(0, 3).join(' | '));
  const ok = results.every(r => r.status === 'PASS');
  console.log(JSON.stringify({ status: ok ? 'PASS' : 'FAIL', results }, null, 1));
  clearTimeout(timer); br.kill(); fs.rmSync(profile, { recursive: true, force: true }); process.exitCode = ok ? 0 : 1;
})().catch(e => { console.error(e); br.kill(); process.exit(1); });
