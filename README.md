# Local Benchmark for Qwen4-35B-A3B (Strata & PolyStrata · Multi-Harness Evaluation)

A hands-on local AI benchmark testing **Qwen4-35B-A3B** (35B Mixture-of-Experts, 3B active parameters) on a single consumer Windows PC — comparing inference engines (**Ollama / LM Studio** vs. **Strata** vs. **PolyStrata**), quants (**`UD-IQ4_XS`** vs. **`UD-Q4_K_XL`**), and **4 agent harnesses** (**Claude Code**, **Hermes Agent**, **Codex CLI**, and **Pi**) across two real-world creative & engineering pipelines at **$0 API cost**.

> **Video Showcase (Crystal Pedestal 3D Pipeline — 3 Harnesses):** [`media/Qwen4-3-Harnesses-Comparison.mp4`](./media/Qwen4-3-Harnesses-Comparison.mp4)

---

## 1. Test Hardware & Constraints

- **GPU:** NVIDIA GeForce RTX 4070 SUPER (**12 GB VRAM**, PCIe 4.0 x16)
- **CPU:** AMD Ryzen 7 7700X (8 cores / 16 threads, AVX-512)
- **RAM:** 32 GB DDR5 (~31 GB usable)
- **OS:** Windows 11
- **Cost:** **$0** (100% local, offline inference)

### Inference Engine Speedup (`Qwen4-35B-A3B` on 12 GB VRAM + 32 GB DDR5)

| Engine & Quant | Context Window | Measured Speed | Notes |
| :--- | :---: | :---: | :--- |
| **Ollama / LM Studio** *(baseline)* | — | **~9 tok/s** | Unusable for interactive agentic workflows |
| **Strata — Compact** *(aggressive quant)* | 128K | **~138 tok/s** avg | Fastest, lower fidelity than Balanced |
| **Strata — Balanced** *(~Q4)* | 128K | **~68 tok/s** avg | Solid quality, ~64–73 tok/s decode |
| **PolyStrata — `UD-IQ4_XS`** *(~24 GB RAM)* | **128K / 200K** | **110–138 tok/s** (128K) · **85–92 tok/s** (200K) | **Best sweet spot** (~77–79% GPU expert cache hit rate) |
| **PolyStrata — `UD-Q4_K_XL`** *(~32 GB RAM)* | 128K | **51–79 tok/s** | Heavier RAM pressure (~48–68% cache hit, ~35–40% slower) |

---

## 2. Benchmark Coverage Matrix (Harnesses × Quants × Tasks)

| Harness | Test 1: Neon Hover-Racer (Three.js 3D Game) | Test 2: Crystal Pedestal 3D Pipeline (GIMP + Blender + Godot) |
| :--- | :--- | :--- |
| **Claude Code** | `UD-IQ4_XS` → [`01-neon-hover-racer/claude/QwenXS/`](./01-neon-hover-racer/claude/QwenXS/) | `UD-IQ4_XS` (~23 min) → [`02-crystal-pedestal-3d/claude/`](./02-crystal-pedestal-3d/claude/) |
| **Hermes Agent** | `UD-IQ4_XS` → [`01-neon-hover-racer/hermes/QwenXS/`](./01-neon-hover-racer/hermes/QwenXS/) | `UD-IQ4_XS` (~77 min) → [`02-crystal-pedestal-3d/hermes/`](./02-crystal-pedestal-3d/hermes/) |
| **Pi** | **`UD-IQ4_XS`** & **`UD-Q4_K_XL`** → [`01-neon-hover-racer/pi/`](./01-neon-hover-racer/pi/) | *Not run* |
| **Codex CLI** | *Not run* | `UD-IQ4_XS` (~17 min) → [`02-crystal-pedestal-3d/codex/`](./02-crystal-pedestal-3d/codex/) |

---

## 3. Test 1 — Neon Hover-Racer (Single-Prompt Three.js 3D Web Game)

- **Prompt:** [`01-neon-hover-racer/prompt.txt`](./01-neon-hover-racer/prompt.txt) — build a playable, zero-build-step Three.js 3D endless hover-racer (`index.html`) + automated verification script (`verify.js`).

<details>
<summary><strong>View exact Test 1 prompt (Neon Hover-Racer)</strong></summary>

```text
Create a polished, playable 3D Neon Endless Hover-Racer game in a single index.html file in the current folder using Three.js loaded from a CDN.

Strict rules:
- Do NOT download Three.js, do NOT run npm install, and do NOT create package.json or node_modules.
- Load Three.js via a <script type="importmap"> pointing "three" to "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js" and use <script type="module"> with `import * as THREE from 'three';`.
- Use only procedural Three.js geometry, materials, lights, and fog (no external image, font, or .glb files).

Game requirements:
- Sleek procedural 3D hovercraft player ship that smoothly banks/tilts when steering left/right (Arrow keys, A/D, or mouse drag) and can jump/boost (Spacebar) with a cooldown bar.
- Endless neon cyber-track with glowing grid lines, distance fog, animated starfield sky, and dynamic lighting.
- Incoming 3D neon obstacles/gates to dodge and spinning glowing energy orbs to collect for combo multipliers, with speed gradually scaling up over time.
- Particle thrusters behind the ship, particle burst on orb pickup and crash, brief camera shake on crash, and synthesized Web Audio sound effects (with a Mute toggle).
- Clean HUD overlay (Score, Best Score saved in localStorage, Speed, Combo, Pause with P/Esc), plus polished Start and Game Over overlays with Play/Restart buttons.
- Responsive canvas that resizes cleanly with the browser window.

Verification:
- Write a small verify.js Node script that extracts the <script type="module"> block from index.html to a temporary file, runs `node --check` on it to verify zero ES-module syntax errors, cleans up the temp file, and also checks that the jsDelivr Three.js CDN URL is present and no local node_modules were created.
- Run `node verify.js` and fix any issues until it passes.
```

</details>
- **Results:**
  - **Claude Code (`UD-IQ4_XS`)** & **Hermes (`UD-IQ4_XS`)** produced noticeably richer visuals, smoother gameplay, and cleaner code structure than **Pi** on the exact same model.
  - **Pi (`UD-IQ4_XS` vs. `UD-Q4_K_XL`):** Both quants produced working games (`index.html` + `verify.js`), confirming `UD-IQ4_XS` delivers comparable quality at ~35–40% higher throughput on 32 GB RAM.
  - **Open directly in any browser:** Double-click any `index.html` inside [`01-neon-hover-racer/`](./01-neon-hover-racer/).

---

## 4. Test 2 — Crystal Pedestal 3D Pipeline (GIMP 3.2 + Blender 5.3 + Godot 4.8)

**Single-prompt end-to-end creative pipeline** using the exact same local model (`Qwen4-35B-A3B UD-IQ4_XS`):
1. **GIMP 3.2:** Generate a 512×512 dark metallic sci-fi panel texture (`crate_tex.png`) with glowing cyan circuit lines.
2. **Blender 5.3:** Model and UV-map a beveled sci-fi pedestal textured with `crate_tex.png` plus a floating faceted glowing cyan crystal (`crystal_pedestal.glb`).
3. **Godot 4.8:** Wire `project.godot`, `Main.tscn`, and a GDScript that loads the GLB, configures dark studio lighting + HDR bloom, frames the camera, and smoothly rotates & bobs the crystal.

<details>
<summary><strong>View Test 2 prompt specification (Crystal Pedestal 3D Pipeline)</strong></summary>

```text
Build a complete 3-app 3D showcase pipeline in the current working directory using GIMP 3.2, Blender 5.3, and Godot 4.8:

1. Texture (GIMP 3.2 -> crate_tex.png):
   - Generate a 512x512 dark metallic sci-fi panel texture with glowing cyan circuit lines and export it as crate_tex.png.

2. 3D Model (Blender 5.3 -> crystal_pedestal.glb):
   - Model a beveled sci-fi pedestal UV-mapped and textured with crate_tex.png (metallic/roughness materials).
   - Add a floating faceted glowing cyan crystal (emissive material) hovering above the pedestal.
   - Export the complete scene as crystal_pedestal.glb.

3. Game Engine Scene (Godot 4.8 -> project.godot, Main.tscn, GDScript):
   - Create a Godot 4.8 project (project.godot), main scene (Main.tscn), and GDScript that loads crystal_pedestal.glb.
   - Configure a dark studio environment with dramatic lighting and HDR bloom/glow.
   - Frame the camera cleanly on the pedestal and animate the crystal so it smoothly rotates and bobs continuously.
```

</details>

| Harness | Duration | Execution Strategy | Visual / Engineering Outcome |
| :--- | :---: | :--- | :--- |
| **Codex CLI** | **~17 min** | Pure headless CLI fallback (NumPy texture script + `blender --background` + Godot CLI) after deferred `tool_search` blocked MCPs | **Fastest & cleanest overall build:** 2×3 riveted dark metallic PCB panel with solder pads, 5-part beveled pedestal + glowing torus ring + faceted crystal, ACES tonemapping + bloom + orbiting light |
| **Claude Code** | **~23 min** | Hit deferred `ToolSearch` bug → reverse-engineered the live Blender & GIMP TCP sockets in Python to complete the pipeline | Clean diagonal PCB texture; smooth rotating/bobbing glowing crystal in Godot |
| **Hermes Agent** | **~77 min** | Used **all 3 MCP servers natively** (GIMP + Blender + Godot) with zero CLI hacks | Strong visible cyan-circuit pedestal in Godot, but severely slowed by schema bloat & context compression thrashing |

---

## 5. Key Engineering Discoveries (Why Hermes Took 77 min & Why Codex / Claude Looped)

### A. Why Codex CLI & Claude Code Got Stuck in Tool-Call Loops (Deferred `ToolSearch` Bug)
- Both **Claude Code** (by default) and **Codex CLI** hide MCP servers behind deferred tool discovery (`ToolSearch` / `tool_search`), injecting MCP tool schemas mid-conversation instead of inside the top-level `<tools>` block.
- Inspecting Codex CLI's rollout logs caught the root cause red-handed: **Qwen 4 reasoned *"All three MCP tools are now available—call them directly, no more `exec_command` placeholders"*** — and then involuntarily emitted `exec_command` with `echo invoking-now` / `echo breaking-loop` because its trained weights refuse to invoke tools not declared in the top-level `<tools>` block.
- **Fix verified:** Setting `"ENABLE_TOOL_SEARCH": "false"` in Claude Code immediately unlocked **Turn-1 native MCP execution** across GIMP, Blender, and Godot with zero loops.

### B. Why Hermes Took ~77 Minutes (90-Tool MCP Schema Bloat + Compression Thrashing)
- **Hermes** exposed MCP tools at the top level (so all 3 MCPs worked natively out of the box), *but* GIMP's default MCP server registered **~90 individual tools (~38,000 tokens of JSON schema)** on every single turn.
- Combined with Hermes's default **65K compression threshold**, the huge schema + tool outputs repeatedly triggered context compression thrashing, stretching a ~15–20 minute job into **77 minutes**.
- **Fix built (`gimp-lite-mcp`):** Replaced the 90-tool (~38K token) GIMP MCP with a custom **3-tool (~500 token)** Python MCP bridge ([`gimp-lite-mcp/server.py`](./gimp-lite-mcp/server.py)):
  1. `gimp_batch` — execute a batch of drawing/layer/export commands in one call
  2. `gimp_exec` — run Python directly inside live GIMP 3 (`Gimp`/`Gegl`/`Gio`)
  3. `gimp_preview` — capture the active canvas as PNG for visual inspection
- Paired with raising Hermes's context/compression threshold (`200K` context / `140K` compression), schema overhead dropped **~76×**.

---

## 6. Repository Structure

```text
Local bench for Qwen4/
├── README.md
├── media/
│   └── Qwen4-3-Harnesses-Comparison.mp4
├── gimp-lite-mcp/
│   └── server.py
├── 01-neon-hover-racer/
│   ├── prompt.txt
│   ├── claude/QwenXS/
│   ├── hermes/QwenXS/
│   └── pi/{QwenXS, QwenXL}/
└── 02-crystal-pedestal-3d/
    ├── claude/
    ├── hermes/
    └── codex/
```
