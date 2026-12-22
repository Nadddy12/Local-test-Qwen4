#!/usr/bin/env node
/**
 * verify.js — validator for the single-file Neon Hover-Racer game.
 *
 * Checks:
 *  1. index.html exists.
 *  2. The jsDelivr Three.js CDN URL is present.
 *  3. An <script type="importmap"> maps "three" to that exact CDN module.
 *  4. The <script type="module"> block imports * as THREE from 'three'.
 *  5. That module block is extracted to a temp .mjs file and passes
 *     `node --check` (zero ES-module syntax errors). The temp file is
 *     removed afterwards.
 *  6. No local dependency artifacts were created (node_modules,
 *     package.json, package-lock.json).
 *
 * Exit code 0 = all checks passed, 1 = at least one failure.
 */
'use strict';

const fs = require('fs');
const os = require('os');
const path = require('path');
const { execFileSync } = require('child_process');

const ROOT = __dirname;
const INDEX = path.join(ROOT, 'index.html');
const CDN_URL = 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js';

let failures = 0;
const ok = (msg) => console.log('  [PASS] ' + msg);
const fail = (msg) => { failures++; console.error('  [FAIL] ' + msg); };

console.log('Verifying Neon Hover-Racer (index.html + constraints)...\n');

/* ---------- 1. index.html exists ---------- */
if (!fs.existsSync(INDEX)) {
  fail('index.html not found in ' + ROOT);
  console.log('\nVERIFY FAILED');
  process.exit(1);
}
ok('index.html exists');
const html = fs.readFileSync(INDEX, 'utf8');

/* ---------- 2. CDN URL present ---------- */
if (html.includes(CDN_URL)) ok('jsDelivr Three.js CDN URL present: ' + CDN_URL);
else fail('jsDelivr CDN URL missing: ' + CDN_URL);

/* ---------- 3. importmap maps "three" -> CDN ---------- */
const im = html.match(/<script type="importmap">([\s\S]*?)<\/script>/);
if (!im) {
  fail('no <script type="importmap"> block found');
} else {
  let map = null;
  try { map = JSON.parse(im[1]); } catch (e) { /* handled below */ }
  if (map && map.imports && map.imports.three === CDN_URL) {
    ok('importmap maps "three" to the CDN module build');
  } else {
    fail('importmap does not map "three" to ' + CDN_URL);
  }
}

/* ---------- 4/5. module block: import + syntax check ---------- */
const m = html.match(/<script type="module">([\s\S]*?)<\/script>/);
if (!m) {
  fail('no <script type="module"> block found');
} else {
  const code = m[1];
  if (/import\s+\*\s+as\s+THREE\s+from\s+['"]three['"]/.test(code)) {
    ok("module script contains: import * as THREE from 'three'");
  } else {
    fail('module script does not import * as THREE from "three"');
  }

  const tmp = path.join(os.tmpdir(), 'neon-hover-check-' + process.pid + '-' + Date.now() + '.mjs');
  fs.writeFileSync(tmp, code);
  try {
    execFileSync(process.execPath, ['--check', tmp], { stdio: 'pipe' });
    ok('node --check: extracted module has zero syntax errors');
  } catch (e) {
    const stderr = e.stderr ? e.stderr.toString() : String(e.message);
    fail('node --check reported syntax errors:\n' + stderr);
  } finally {
    try { fs.unlinkSync(tmp); } catch (e) { /* report below */ }
    if (!fs.existsSync(tmp)) ok('temporary check file cleaned up');
    else fail('temporary check file was not removed: ' + tmp);
  }
}

/* ---------- 6. no local dependency artifacts ---------- */
for (const artifact of ['node_modules', 'package.json', 'package-lock.json']) {
  const p = path.join(ROOT, artifact);
  if (fs.existsSync(p)) fail(artifact + ' exists (local dependencies are forbidden)');
  else ok('no ' + artifact + ' in project folder');
}

console.log('');
if (failures) {
  console.log('VERIFY FAILED — ' + failures + ' problem(s).');
  process.exit(1);
} else {
  console.log('VERIFY OK — all checks passed.');
  process.exit(0);
}