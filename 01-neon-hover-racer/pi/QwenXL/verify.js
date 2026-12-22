// Verify index.html: module script syntax, CDN URL, no local node_modules.
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const os = require('os');

let failures = 0;
const fail = (msg) => { console.error('FAIL: ' + msg); failures++; };
const pass = (msg) => console.log('PASS: ' + msg);

const htmlPath = path.join(__dirname, 'index.html');
if (!fs.existsSync(htmlPath)) {
  fail('index.html not found');
  process.exit(1);
}
const html = fs.readFileSync(htmlPath, 'utf8');

// 1. Extract the <script type="module"> block to a temp .mjs file and run node --check.
const m = html.match(/<script\s+type="module">([\s\S]*?)<\/script>/);
if (!m) {
  fail('no <script type="module"> block found in index.html');
} else {
  const tmp = path.join(os.tmpdir(), 'neon-hover-check-' + Date.now() + '.mjs');
  fs.writeFileSync(tmp, m[1]);
  try {
    execFileSync('node', ['--check', tmp], { stdio: 'pipe' });
    pass('module script has zero ES-module syntax errors (node --check)');
  } catch (e) {
    fail('module script syntax error:\n' + ((e.stderr && e.stderr.toString()) || e.message));
  } finally {
    try { fs.unlinkSync(tmp); } catch (_) { /* already cleaned up */ }
    if (!fs.existsSync(tmp)) pass('temp file cleaned up');
  }
}

// 2. jsDelivr Three.js CDN URL present.
const CDN = 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js';
if (html.includes(CDN)) pass('jsDelivr Three.js CDN URL present: ' + CDN);
else fail('jsDelivr Three.js CDN URL missing from index.html');

// 3. No local node_modules created.
if (fs.existsSync(path.join(__dirname, 'node_modules'))) fail('node_modules directory exists');
else pass('no local node_modules directory');

if (failures > 0) {
  console.error('\nVerification FAILED (' + failures + ' issue(s))');
  process.exit(1);
}
console.log('\nAll checks passed.');