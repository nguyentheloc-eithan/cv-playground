#!/usr/bin/env node
// Screenshots of the operator console (dark and light) for the portfolio and posts.
// Starts the detection service and the console if they are not running (build them first: RUN.md, step 1),
// opens the sample image and video in headless Chrome, saves 2880 x 1800 PNGs, and stops what it started.
// Usage, from apps/uav-defense:  node scripts/capture_ui.mjs [output folder]   (default ~/Desktop/uav-defense-screens)
// Needs Node 22 or newer and Google Chrome.
import { spawn } from 'node:child_process';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { homedir, tmpdir } from 'node:os';
import path from 'node:path';

const app = path.resolve(import.meta.dirname, '..');
const out = path.resolve(process.argv[2] ?? path.join(homedir(), 'Desktop', 'uav-defense-screens'));
const IMAGE = path.join(app, 'data/samples/panouav_small_drone.jpg'); // PanoUAV-AntiUAV-V1, Apache-2.0
const VIDEO = path.join(app, 'data/samples/antiuav_20190926_102042_1_5.mp4'); // Anti-UAV-RGBT, research use
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const CONSOLE = 'http://127.0.0.1:8310';
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const reachable = url => fetch(url).then(() => true, () => false);

async function until(check, what, seconds = 60) {
  for (const end = Date.now() + seconds * 1000; Date.now() < end; await sleep(250)) {
    if (await check()) return;
  }
  throw new Error(`Timed out waiting for ${what}`);
}

const started = [];
const start = (cwd, command, args) => started.push(spawn(command, args, { cwd, stdio: 'ignore' }));
const profile = mkdtempSync(path.join(tmpdir(), 'uavsd-shots-'));

try {
  if (!(await reachable(CONSOLE))) {
    start(path.join(app, '../../cores/object-detection'), './build/release/uavsd_detection_service', ['--device', 'coreml']);
    start(app, './build/release/apps/web/uavsd_web', []);
  }
  start(app, CHROME, ['--headless=new', '--remote-debugging-port=9340', `--user-data-dir=${profile}`, '--hide-scrollbars', 'about:blank']);
  await until(() => reachable(CONSOLE), 'the console on port 8310');
  let targets;
  await until(async () => (targets = await fetch('http://127.0.0.1:9340/json').then(r => r.json(), () => null)), 'Chrome');

  // Chrome DevTools Protocol over Node's built-in WebSocket.
  const ws = new WebSocket(targets.find(t => t.type === 'page').webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { ws.onopen = resolve; ws.onerror = reject; });
  let nextId = 0;
  const waiting = new Map();
  ws.onmessage = ({ data }) => {
    const message = JSON.parse(data);
    waiting.get(message.id)?.(message);
    waiting.delete(message.id);
  };
  const cdp = (method, params = {}) => new Promise((resolve, reject) => {
    waiting.set(++nextId, m => (m.error ? reject(new Error(`${method}: ${m.error.message}`)) : resolve(m.result)));
    ws.send(JSON.stringify({ id: nextId, method, params }));
  });
  const js = async expression =>
    (await cdp('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })).result.value;
  const shot = async name => {
    const { data } = await cdp('Page.captureScreenshot', { format: 'png' });
    writeFileSync(path.join(out, name), Buffer.from(data, 'base64'));
    console.log('Saved', path.join(out, name));
  };
  const open = async file => {
    const { root } = await cdp('DOM.getDocument');
    const { nodeId } = await cdp('DOM.querySelector', { nodeId: root.nodeId, selector: '#file-input' });
    await cdp('DOM.setFileInputFiles', { nodeId, files: [file] });
  };
  const theme = async name => {
    await js(`document.documentElement.dataset.theme !== '${name}' && document.getElementById('theme-btn').click()`);
    await sleep(400);
  };

  mkdirSync(out, { recursive: true });
  await cdp('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 2, mobile: false });
  await cdp('Page.navigate', { url: CONSOLE });
  await until(async () => (await js(`document.getElementById('detector-text')?.textContent ?? ''`)).includes('online'),
    'the detector (port 8300)');

  await open(IMAGE);
  await until(() => js(`document.getElementById('det-caption').textContent === 'Whole image'
    && !document.getElementById('det-count').textContent.startsWith('0')`), 'the image result');
  for (const name of ['dark', 'light']) { await theme(name); await shot(`console-image-${name}.png`); }

  await theme('dark');
  await open(VIDEO);
  await until(() => js(`document.getElementById('analysis-status').textContent.startsWith('Done')`), 'the video analysis', 300);
  await js(`document.getElementById('next-drone-btn').click()`);
  await until(() => js(`(v => v.readyState >= 2 && !v.seeking)(document.getElementById('video'))
    && document.getElementById('toast').hidden`), 'the video frame', 15);
  await sleep(500);
  for (const name of ['dark', 'light']) { await theme(name); await shot(`console-video-${name}.png`); }
  ws.close();
} finally {
  await Promise.all(started.filter(p => p.exitCode === null).map(p => new Promise((resolve) => {
    p.once('exit', resolve);
    p.kill();
  })));
  rmSync(profile, { recursive: true, force: true });
}
