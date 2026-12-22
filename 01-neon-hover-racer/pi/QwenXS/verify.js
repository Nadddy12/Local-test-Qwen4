#!/usr/bin/env node
// Verifies index.html: ES-module syntax, CDN presence, no local npm artifacts.
const fs = require('fs');
const path = require('path');
const os = require('os');
const { execFileSync } = require('child_process');

const ROOT = __dirname;
const htmlPath = path.join(ROOT, 'index.html');
let failures = 0;

function fail(msg) {
  console.error('  FAIL: ' + msg);
  failures++;
}
function ok(msg) {
  console.log('  OK:   ' + msg);
}

// 1. index.html exists
if (!fs.existsSync(htmlPath)) {
  console.error('FAIL: index.html not found');
  process.exit(1);
}
const html = fs.readFileSync(htmlPath, 'utf8');
console.log('[1] CDN + importmap checks');

// 2. jsDelivr Three.js CDN URL present
const CDN_URL = 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js';
if (html.includes(CDN_URL)) ok('jsDelivr three@0.170.0 CDN URL present');
else fail('jsDelivr three@0.170.0 CDN URL missing');

// 3. importmap maps "three" to the CDN URL
if (/<script\s+type="importmap">[\s\S]*?"three"\s*:\s*"https:\/\/cdn\.jsdelivr\.net\/npm\/three@0\.170\.0\/build\/three\.module\.js"[\s\S]*?<\/script>/.test(html))
  ok('importmap maps "three" -> CDN URL');
else fail('importmap mapping for "three" not found');

// 4. module script present and imports THREE
if (/<script\s+type="module">[\s\S]*?import\s+\*\s+as\s+THREE\s+from\s+'three';/.test(html))
  ok('module script imports * as THREE from "three"');
else fail('module script / THREE import not found');

// 5. extract module script -> temp .mjs -> node --check
console.log('[2] ES-module syntax check (node --check)');
const m = html.match(/<script\s+type="module">([\s\S]*?)<\/script>/);
if (!m) {
  fail('could not extract <script type="module"> block');
} else {
  const tmp = path.join(os.tmpdir(), 'neon-hover-check-' + Date.now() + '.mjs');
  fs.writeFileSync(tmp, m[1]);
  try {
    execFileSync(process.execPath, ['--check', tmp], { stdio: 'pipe' });
    ok('node --check passed (zero syntax errors)');
  } catch (e) {
    fail('node --check reported errors:\n' + (e.stderr ? e.stderr.toString() : e.message));
  } finally {
    try { fs.unlinkSync(tmp); } catch (e) { /* ignore */ }
    ok('temp file cleaned up');
  }
}

// 6. no local npm artifacts
console.log('[3] no local npm artifacts');
for (const p of ['node_modules', 'package.json', 'package-lock.json']) {
  if (fs.existsSync(path.join(ROOT, p))) fail('found local ' + p);
  else ok('no ' + p + ' in project folder');
}

console.log(failures === 0 ? '\nALL CHECKS PASSED' : '\n' + failures + ' CHECK(S) FAILED');
process.exit(failures === 0 ? 0 : 1);