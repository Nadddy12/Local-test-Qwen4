#!/usr/bin/env node
/**
 * verify.js — static verification for the Neon Hover Racer game (index.html).
 *
 * 1. Extracts the <script type="module"> block from index.html into a temp .mjs file.
 * 2. Runs `node --check` on it (parse-only, zero execution) to prove there are
 *    no ES-module syntax errors.
 * 3. Cleans up the temp file.
 * 4. Asserts the jsDelivr Three.js CDN URL is present and wired via an importmap.
 * 5. Asserts no local node_modules / package.json were ever created.
 *
 * Exit code: 0 = all checks pass, 1 = any check failed.
 */
'use strict';

const fs = require('fs');
const path = require('path');
const os = require('os');
const { execFileSync } = require('child_process');

const ROOT = __dirname;
const INDEX_PATH = path.join(ROOT, 'index.html');
const CDN_URL = 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js';

let passed = 0;
let failed = 0;

function report(ok, name, detail) {
  if (ok) {
    passed++;
    console.log('  PASS  ' + name);
  } else {
    failed++;
    console.log('  FAIL  ' + name + (detail ? ' -- ' + detail : ''));
  }
  return ok;
}

function summary() {
  console.log('\n' + passed + ' passed, ' + failed + ' failed');
  if (failed > 0) {
    console.log('RESULT: FAIL');
    process.exitCode = 1;
  } else {
    console.log('RESULT: PASS');
    process.exitCode = 0;
  }
}

function main() {
  console.log('Neon Hover Racer -- verification\n');

  /* ---- 1. index.html exists and is readable ---- */
  let html = null;
  if (report(fs.existsSync(INDEX_PATH), 'index.html exists')) {
    html = fs.readFileSync(INDEX_PATH, 'utf8');
    report(html.length > 0, 'index.html is not empty (' + html.length + ' bytes)');
  }
  if (html === null) {
    summary();
    return;
  }

  /* ---- 2. jsDelivr Three.js CDN URL present ---- */
  report(html.includes(CDN_URL), 'jsDelivr Three.js CDN URL present', CDN_URL);

  /* ---- 3. importmap wires "three" to that exact URL ---- */
  const importMapMatch = html.match(/<script\s+type=["']importmap["']\s*>([\s\S]*?)<\/script>/i);
  if (report(Boolean(importMapMatch), 'importmap script block present')) {
    let mapOk = false;
    try {
      const map = JSON.parse(importMapMatch[1]);
      mapOk = Boolean(map.imports && map.imports.three === CDN_URL);
    } catch (e) {
      /* invalid JSON in importmap */
    }
    report(mapOk, 'importmap maps "three" -> jsDelivr 0.170.0 three.module.js');
  }

  /* ---- 4. extract module script, syntax-check with node --check ---- */
  const moduleMatch = html.match(/<script\s+type=["']module["']\s*>([\s\S]*?)<\/script>/i);
  if (report(Boolean(moduleMatch), '<script type="module"> block found')) {
    const code = moduleMatch[1];
    report(
      /import\s+\*\s+as\s+THREE\s+from\s+["']three["']/.test(code),
      "module block contains `import * as THREE from 'three'`"
    );

    const tmpPath = path.join(
      os.tmpdir(),
      'neon-hover-module-check-' + process.pid + '-' + Date.now() + '.mjs'
    );
    fs.writeFileSync(tmpPath, code, 'utf8');
    try {
      // --check on a .mjs file parses it as an ES module without executing it.
      execFileSync(process.execPath, ['--check', tmpPath], { stdio: 'pipe' });
      report(true, 'node --check: zero ES-module syntax errors');
    } catch (err) {
      const stderr = err.stderr ? err.stderr.toString() : String(err);
      const lines = stderr.trim().split('\n').slice(0, 8).join(' | ');
      report(false, 'node --check: zero ES-module syntax errors', lines);
    } finally {
      try { fs.unlinkSync(tmpPath); } catch (e) { /* already gone */ }
      report(!fs.existsSync(tmpPath), 'temp module file cleaned up');
    }
  }

  /* ---- 5. no local dependencies were installed ---- */
  report(!fs.existsSync(path.join(ROOT, 'node_modules')), 'no local node_modules directory');
  report(!fs.existsSync(path.join(ROOT, 'package.json')), 'no package.json');
  report(!fs.existsSync(path.join(ROOT, 'package-lock.json')), 'no package-lock.json');

  summary();
}

main();