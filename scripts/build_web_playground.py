#!/usr/bin/env python3
"""Build a self-contained single-file WebGL2 interactive V2 Real-Metal Valkyrie VF-X Lab!

Embeds the EXACT SAME V2 4K PBR Tripo HD v3.5 real-metal assets as our Godot 4.7 showcase:
  - 6 symmetrically sliced F-14/VF-1 aerospace metal modules (core, nose, wing_l/r, tail_l/r)
  - 13 articulated Bandai Metal Build real-metal Mecha parts (zero-gap locked waist!)
  - 1 weathered gunmetal Twin-Barrel Rail Rifle
  - Full 3-map PBR textures (Albedo + Tangent Normal + ORM Roughness/Metallic) for Jet, Mecha & Rifle!
  - PROVEN 2026-12-07 Supersonic Mach Shock Diamond Afterburners on 640x360 pixel grid + smooth 3D wipe!
  - Live browser controls: Fighter Jet <-> Gerwalk <-> Battroid Mecha, 0..100% Scrub, Wing Sweep/Span,
    4 Metallic Liveries, 4 Plasma Laser Colors, Hover-Dash, 0.35x Slow-Mo, 3D <-> Pixel Split Wipe & WebAudio SFX!
"""

import base64
import io
import json
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2_ASSETS = os.path.join(ROOT, "godot_project", "assets", "v2")
VFX_DIR = os.path.join(ROOT, "godot_project", "assets", "vfx")
PARTS_DIR = os.path.join(V2_ASSETS, "parts")
OUT_HTML = os.path.join(ROOT, "index.html")
os.makedirs(os.path.dirname(OUT_HTML), exist_ok=True)

JET_PARTS = [
    "jet_v2_core", "jet_v2_nose",
    "jet_v2_wing_l", "jet_v2_wing_r",
    "jet_v2_tail_l", "jet_v2_tail_r",
]
MECHA_PARTS = [
    "mecha_pelvis", "mecha_torso", "mecha_head",
    "mecha_shoulder_r", "mecha_shoulder_l",
    "mecha_upper_arm_r", "mecha_upper_arm_l",
    "mecha_forearm_r", "mecha_forearm_l",
    "mecha_thigh_r", "mecha_thigh_l",
    "mecha_shin_r", "mecha_shin_l",
]
RIFLE_PARTS = ["rifle_v2"]
ALL_PARTS = JET_PARTS + MECHA_PARTS + RIFLE_PARTS


def b64_file(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


def encode_jpg(path: str, size: int = 512, quality: int = 88) -> str:
    im = Image.open(path).convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=quality, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def encode_png(path: str, size: tuple) -> str:
    im = Image.open(path).convert("RGBA").resize(size, Image.Resampling.BOX)
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def build_payload() -> dict:
    with open(os.path.join(V2_ASSETS, "jet_rifle_meta.json"), "r", encoding="utf-8") as f:
        jet_meta = json.load(f)
    with open(os.path.join(V2_ASSETS, "mecha_v2_meta.json"), "r", encoding="utf-8") as f:
        mecha_meta = json.load(f)

    mats = {}
    for key in ("jet", "mecha", "rifle"):
        mats[key] = {
            "albedo": encode_jpg(os.path.join(V2_ASSETS, f"{key}_albedo_raw.png"), 512, 90),
            "normal": encode_jpg(os.path.join(V2_ASSETS, f"{key}_normal.png"), 512, 88),
            "orm": encode_jpg(os.path.join(V2_ASSETS, f"{key}_orm.png"), 512, 86),
        }

    vfx_sheets = {
        "beam": encode_png(os.path.join(VFX_DIR, "sakuga_beam_cyan.png"), (512, 512)),
        "lightning": encode_png(os.path.join(VFX_DIR, "sakuga_lightning_cyan.png"), (512, 512)),
        "charge": encode_png(os.path.join(VFX_DIR, "sakuga_charge_cyan.png"), (512, 512)),
        "expl": encode_png(os.path.join(VFX_DIR, "sakuga_fire_explosion.png"), (640, 560)),
    }

    return {
        "jetMeta": jet_meta,
        "mechaMeta": mecha_meta,
        "parts": {name: b64_file(os.path.join(PARTS_DIR, f"{name}.glb")) for name in ALL_PARTS},
        "mats": mats,
        "vfx": vfx_sheets,
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no" />
<link rel="icon" href="data:," />
<title>Valkyrie VF-X V2 · Real-Metal Jet → Mecha 640×360 Pixel Lab</title>
<style>
  :root {
    --bg: #070d1c;
    --panel: rgba(8, 16, 34, 0.84);
    --border: rgba(56, 224, 255, 0.38);
    --accent: #38e4ff;
    --text: #eaf6ff;
    --muted: #8cb2d4;
  }
  * { box-sizing: border-box; user-select: none; -webkit-user-select: none; }
  html, body {
    margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden;
    background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  }
  #glCanvas {
    position: fixed; inset: 0; width: 100%; height: 100%;
    display: block; cursor: grab; image-rendering: pixelated;
  }
  #glCanvas:active { cursor: grabbing; }
  .hud-top {
    position: fixed; top: 14px; left: 14px; right: 14px;
    display: flex; justify-content: space-between; align-items: flex-start;
    gap: 10px; pointer-events: none; z-index: 20; flex-wrap: wrap;
  }
  .hud-bottom {
    position: fixed; bottom: 14px; left: 14px; right: 14px;
    display: flex; justify-content: space-between; align-items: flex-end;
    gap: 10px; pointer-events: none; z-index: 20; flex-wrap: wrap;
  }
  .panel {
    pointer-events: auto;
    background: var(--panel);
    border: 1.5px solid var(--border);
    border-radius: 10px;
    padding: 8px 11px;
    backdrop-filter: blur(8px);
    box-shadow: 0 8px 26px rgba(0, 0, 0, 0.45);
  }
  .brand-title { font-weight: 800; font-size: 14.5px; letter-spacing: 0.6px; color: #f2faff; }
  .brand-sub { font-size: 11px; color: var(--accent); margin-top: 2px; }
  .row { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
  .row + .row { margin-top: 6px; }
  .btn {
    background: rgba(18, 34, 68, 0.82); color: #dceeff;
    border: 1px solid rgba(90, 175, 255, 0.34);
    border-radius: 7px; padding: 6px 10px; font-size: 12px; font-weight: 700;
    cursor: pointer; transition: 0.12s all;
  }
  .btn:hover { border-color: var(--accent); color: #fff; background: rgba(24, 52, 102, 0.92); }
  .btn.active {
    background: linear-gradient(135deg, #1698d8, #32dcff);
    color: #031322; border-color: #aef6ff;
    box-shadow: 0 0 14px rgba(56, 228, 255, 0.42);
  }
  .btn.fire {
    background: linear-gradient(135deg, #0ea8e8, #58f4ff);
    color: #031322; border-color: #c8fdff; padding: 7px 14px;
  }
  .btn.fire:active { transform: scale(0.96); }
  .slider-box {
    display: flex; align-items: center; gap: 7px; font-size: 11.5px; color: var(--muted);
    padding: 2px 4px;
  }
  .slider-box strong { color: #e8f8ff; min-width: 36px; text-align: right; font-variant-numeric: tabular-nums; }
  input[type="range"] { width: 104px; accent-color: var(--accent); cursor: pointer; }
  .swatch {
    width: 22px; height: 22px; border-radius: 50%; border: 2px solid rgba(255,255,255,0.35);
    cursor: pointer; transition: transform 0.12s;
  }
  .swatch:hover { transform: scale(1.12); }
  .swatch.active { border-color: #fff; box-shadow: 0 0 10px var(--accent); transform: scale(1.14); }
  .tag {
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 11px; color: #9be8ff;
  }
  .drawer {
    position: fixed; right: 14px; top: 82px; width: 262px; z-index: 20;
    pointer-events: auto;
  }
  .drawer h4 {
    margin: 0 0 7px 0; font-size: 11px; text-transform: uppercase; letter-spacing: 0.9px;
    color: var(--accent); display: flex; justify-content: space-between; align-items: center;
  }
  .sep { height: 1px; background: rgba(90, 175, 255, 0.22); margin: 8px 0; }
  @media (max-width: 820px) {
    .drawer { position: fixed; top: auto; bottom: 118px; right: 10px; width: 224px; padding: 7px 9px; }
    input[type="range"] { width: 82px; }
  }
</style>
</head>
<body>
<canvas id="glCanvas"></canvas>

<div class="hud-top">
  <div class="panel">
    <div class="brand-title">VALKYRIE VF-X · REAL-METAL JET → MECHA PIXEL LAB</div>
    <div class="brand-sub">NB3 Concept → Tripo 4K PBR Metal → 640×360 Mach-Diamond WebGL2</div>
  </div>
  <div class="panel">
    <div class="row">
      <button class="btn active" id="btnJet">1 · F-14 Jet</button>
      <button class="btn" id="btnGer">2 · Gerwalk</button>
      <button class="btn" id="btnMecha">3 · Battroid Mecha</button>
      <button class="btn fire" id="btnLaser">⚡ FIRE LASER [Space]</button>
    </div>
  </div>
</div>

<div class="panel drawer" id="designPanel">
  <h4><span>MECHA DESIGN STUDIO</span><span id="formBadge">JET 0%</span></h4>
  <div class="slider-box">
    <span>Transform</span>
    <input id="tfSlider" type="range" min="0" max="100" value="0" />
    <strong id="tfVal">0%</strong>
  </div>
  <div class="slider-box">
    <span>Wing Sweep</span>
    <input id="wingSlider" type="range" min="-48" max="24" value="-34" />
    <strong id="wingVal">-34°</strong>
  </div>
  <div class="slider-box">
    <span>Wing Span</span>
    <input id="spanSlider" type="range" min="75" max="125" value="96" />
    <strong id="spanVal">0.96×</strong>
  </div>
  <div class="sep"></div>
  <h4><span>PBR METAL LIVERY</span><span id="paintLabel">Titanium VF-1</span></h4>
  <div class="row" id="paintSwatches">
    <div class="swatch active" data-paint="0" title="Titanium VF-1" style="background:linear-gradient(135deg,#c9d6e4 45%,#c72a2e 46%,#2a5ca8 78%)"></div>
    <div class="swatch" data-paint="1" title="Stealth Gold" style="background:linear-gradient(135deg,#1d222e 55%,#f2bc2e 56%)"></div>
    <div class="swatch" data-paint="2" title="Crimson Ace" style="background:linear-gradient(135deg,#c92c30 55%,#f5e2ad 56%)"></div>
    <div class="swatch" data-paint="3" title="Naval Tactical" style="background:linear-gradient(135deg,#4f6c78 55%,#f09e29 56%)"></div>
  </div>
  <div class="sep"></div>
  <h4><span>PLASMA LASER COLOR</span></h4>
  <div class="row" id="laserSwatches">
    <div class="swatch active" data-lcol="0" title="Electric Cyan" style="background:#34ebff"></div>
    <div class="swatch" data-lcol="1" title="Crimson Nova" style="background:#ff3b5c"></div>
    <div class="swatch" data-lcol="2" title="Solar Gold" style="background:#ffca3a"></div>
    <div class="swatch" data-lcol="3" title="Neon Violet" style="background:#b85cff"></div>
  </div>
  <div class="sep"></div>
  <div class="row">
    <button class="btn" id="btnDash">Hover-Dash [E]</button>
    <button class="btn" id="btnSlow">0.35× Slow-Mo</button>
    <button class="btn active" id="btnSfx">SFX On</button>
  </div>
</div>

<div class="hud-bottom">
  <div class="panel">
    <div class="row">
      <button class="btn active" id="btnPixel">640×360 Pixel</button>
      <button class="btn active" id="btnOutline">1px Outline</button>
      <button class="btn" id="btnOrbit">Auto-Orbit</button>
      <div class="slider-box">
        <span>3D ◀▶ Pixel Wipe</span>
        <input id="wipeSlider" type="range" min="0" max="100" value="100" />
        <strong id="wipeVal">100%</strong>
      </div>
    </div>
  </div>
  <div class="panel">
    <span class="tag">Drag Orbit · Scroll Zoom · [T] Transform · [G] Gerwalk · [WASD] Move · [Space] Laser</span>
  </div>
</div>

<script id="valkyrie-payload" type="application/json">__PAYLOAD_JSON__</script>
<script>
(() => {
  "use strict";
  const PAYLOAD = JSON.parse(document.getElementById("valkyrie-payload").textContent);
  const JP = PAYLOAD.jetMeta.jet.pivots_godot;
  const JNOZ_L = PAYLOAD.jetMeta.jet.nozzle_l_godot;
  const JNOZ_R = PAYLOAD.jetMeta.jet.nozzle_r_godot;
  const RIFLE_MUZZLE = PAYLOAD.jetMeta.rifle.rifle_muzzle_local;
  const REL = PAYLOAD.mechaMeta.rel_godot;
  const MP = PAYLOAD.mechaMeta.pivots_godot;
  const NATIVE_W = 640, NATIVE_H = 360;
  const DEG = Math.PI / 180;

  const canvas = document.getElementById("glCanvas");
  const gl = canvas.getContext("webgl2", { antialias: false, alpha: false, preserveDrawingBuffer: false });
  if (!gl) {
    document.body.innerHTML = "<div style='padding:40px;font-size:18px;color:#fff'>WebGL2 is required.</div>";
    return;
  }

  // --- Lightweight WebAudio Procedural Transformers + Afterburner + Laser SFX ---
  let audioCtx = null;
  let sfxEnabled = true;
  function ensureAudio() {
    if (!sfxEnabled) return null;
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    if (audioCtx.state === "suspended") audioCtx.resume();
    return audioCtx;
  }
  function playTransformSfx() {
    const ctx = ensureAudio(); if (!ctx) return;
    const now = ctx.currentTime;
    [0.0, 0.14, 0.34, 0.56, 0.82, 1.04].forEach((dt, i) => {
      const osc = ctx.createOscillator(), gain = ctx.createGain();
      osc.type = i % 2 === 0 ? "sawtooth" : "triangle";
      const f0 = [420, 280, 560, 220, 480, 190][i];
      osc.frequency.setValueAtTime(f0, now + dt);
      osc.frequency.exponentialRampToValueAtTime(f0 * (i % 2 === 0 ? 0.55 : 1.75), now + dt + 0.14);
      gain.gain.setValueAtTime(0.001, now + dt);
      gain.gain.linearRampToValueAtTime(0.11, now + dt + 0.015);
      gain.gain.exponentialRampToValueAtTime(0.001, now + dt + 0.16);
      osc.connect(gain).connect(ctx.destination);
      osc.start(now + dt); osc.stop(now + dt + 0.17);
    });
  }
  function playLaserSfx() {
    const ctx = ensureAudio(); if (!ctx) return;
    const now = ctx.currentTime;
    const ch = ctx.createOscillator(), chG = ctx.createGain();
    ch.type = "sine";
    ch.frequency.setValueAtTime(220, now);
    ch.frequency.exponentialRampToValueAtTime(1450, now + 0.42);
    chG.gain.setValueAtTime(0.01, now);
    chG.gain.linearRampToValueAtTime(0.12, now + 0.40);
    chG.gain.exponentialRampToValueAtTime(0.001, now + 0.45);
    ch.connect(chG).connect(ctx.destination);
    ch.start(now); ch.stop(now + 0.46);
    const b1 = ctx.createOscillator(), bG = ctx.createGain();
    b1.type = "sawtooth";
    b1.frequency.setValueAtTime(155, now + 0.42);
    b1.frequency.exponentialRampToValueAtTime(52, now + 1.25);
    bG.gain.setValueAtTime(0.001, now + 0.42);
    bG.gain.linearRampToValueAtTime(0.18, now + 0.45);
    bG.gain.exponentialRampToValueAtTime(0.001, now + 1.28);
    b1.connect(bG).connect(ctx.destination);
    b1.start(now + 0.42); b1.stop(now + 1.30);
  }

  // --- Minimal Matrix Math (Column-Major OpenGL) ---
  function m4Id() { const m = new Float32Array(16); m[0]=m[5]=m[10]=m[15]=1; return m; }
  function m4Mul(a, b) {
    const o = new Float32Array(16);
    for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++)
      o[c*4+r] = a[r]*b[c*4] + a[4+r]*b[c*4+1] + a[8+r]*b[c*4+2] + a[12+r]*b[c*4+3];
    return o;
  }
  function m4T(x, y, z) { const m = m4Id(); m[12]=x; m[13]=y; m[14]=z; return m; }
  function m4S(x, y, z) { const m = m4Id(); m[0]=x; m[5]=y; m[10]=z; return m; }
  function m4Rx(a) { const c=Math.cos(a), s=Math.sin(a), m=m4Id(); m[5]=c; m[9]=-s; m[6]=s; m[10]=c; return m; }
  function m4Ry(a) { const c=Math.cos(a), s=Math.sin(a), m=m4Id(); m[0]=c; m[8]=s; m[2]=-s; m[10]=c; return m; }
  function m4Rz(a) { const c=Math.cos(a), s=Math.sin(a), m=m4Id(); m[0]=c; m[4]=-s; m[1]=s; m[5]=c; return m; }
  function m4TRS(p, rxDeg, ryDeg, rzDeg, sc = 1.0) {
    let m = m4T(p[0], p[1], p[2]);
    if (ryDeg) m = m4Mul(m, m4Ry(ryDeg * DEG));
    if (rxDeg) m = m4Mul(m, m4Rx(rxDeg * DEG));
    if (rzDeg) m = m4Mul(m, m4Rz(rzDeg * DEG));
    if (Array.isArray(sc)) m = m4Mul(m, m4S(sc[0], sc[1], sc[2]));
    else if (sc !== 1.0) m = m4Mul(m, m4S(sc, sc, sc));
    return m;
  }
  function m4Persp(fovDeg, aspect, near, far) {
    const f = 1.0 / Math.tan(fovDeg * DEG * 0.5), nf = 1.0 / (near - far), m = new Float32Array(16);
    m[0]=f/aspect; m[5]=f; m[10]=(far+near)*nf; m[11]=-1; m[14]=2*far*near*nf; return m;
  }
  function vNorm(v) { const l = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0]/l, v[1]/l, v[2]/l]; }
  function vCross(a, b) { return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]; }
  function vDot(a, b) { return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]; }
  function vLerp(a, b, t) { return [a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t, a[2]+(b[2]-a[2])*t]; }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function clamp(x, lo, hi) { return Math.max(lo, Math.min(hi, x)); }
  function m4Pt(m, p) {
    return [
      m[0]*p[0] + m[4]*p[1] + m[8]*p[2] + m[12],
      m[1]*p[0] + m[5]*p[1] + m[9]*p[2] + m[13],
      m[2]*p[0] + m[6]*p[1] + m[10]*p[2] + m[14],
    ];
  }
  function m4Dir(m, d) {
    return vNorm([
      m[0]*d[0] + m[4]*d[1] + m[8]*d[2],
      m[1]*d[0] + m[5]*d[1] + m[9]*d[2],
      m[2]*d[0] + m[6]*d[1] + m[10]*d[2],
    ]);
  }
  function projectToGrid(vp, p, gridW, gridH) {
    const x = vp[0]*p[0] + vp[4]*p[1] + vp[8]*p[2] + vp[12];
    const y = vp[1]*p[0] + vp[5]*p[1] + vp[9]*p[2] + vp[13];
    const w = vp[3]*p[0] + vp[7]*p[1] + vp[11]*p[2] + vp[15];
    if (w <= 0.05) return null;
    return [((x / w) * 0.5 + 0.5) * gridW, ((y / w) * 0.5 + 0.5) * gridH, w];
  }
  function m4LookAt(eye, tgt, up) {
    const z = vNorm([eye[0]-tgt[0], eye[1]-tgt[1], eye[2]-tgt[2]]);
    const x = vNorm(vCross(up, z)), y = vCross(z, x);
    const m = m4Id();
    m[0]=x[0]; m[4]=x[1]; m[8]=x[2];  m[12]=-vDot(x, eye);
    m[1]=y[0]; m[5]=y[1]; m[9]=y[2];  m[13]=-vDot(y, eye);
    m[2]=z[0]; m[6]=z[1]; m[10]=z[2]; m[14]=-vDot(z, eye);
    return m;
  }
  function m4AlignY(pos, dir, rad, len) {
    const y = vNorm(dir);
    const ref = Math.abs(y[1]) < 0.94 ? [0, 1, 0] : [1, 0, 0];
    const x = vNorm(vCross(ref, y)), z = vCross(y, x);
    const m = m4Id();
    m[0]=x[0]*rad; m[1]=x[1]*rad; m[2]=x[2]*rad;
    m[4]=y[0]*len; m[5]=y[1]*len; m[6]=y[2]*len;
    m[8]=z[0]*rad; m[9]=z[1]*rad; m[10]=z[2]*rad;
    m[12]=pos[0];  m[13]=pos[1];  m[14]=pos[2];
    return m;
  }
  function m4Ribbon(sPt, ePt, h, eye) {
    const dx = ePt[0]-sPt[0], dy = ePt[1]-sPt[1], dz = ePt[2]-sPt[2];
    const len = Math.max(Math.hypot(dx, dy, dz), 0.25);
    const x = [dx/len, dy/len, dz/len];
    const mid = [(sPt[0]+ePt[0])*0.5, (sPt[1]+ePt[1])*0.5, (sPt[2]+ePt[2])*0.5];
    const toCam = vNorm([eye[0]-mid[0], eye[1]-mid[1], eye[2]-mid[2]]);
    let y = vCross(x, toCam);
    y = Math.hypot(y[0], y[1], y[2]) > 1e-4 ? vNorm(y) : [0, 1, 0];
    const z = vNorm(vCross(x, y));
    const L = len * 1.08, m = m4Id();
    m[0]=x[0]*L; m[1]=x[1]*L; m[2]=x[2]*L;
    m[4]=y[0]*h; m[5]=y[1]*h; m[6]=y[2]*h;
    m[8]=z[0];   m[9]=z[1];   m[10]=z[2];
    m[12]=mid[0]; m[13]=mid[1]; m[14]=mid[2];
    return m;
  }
  function m4Billboard(pos, w, h, eye) {
    const z = vNorm([eye[0]-pos[0], eye[1]-pos[1], eye[2]-pos[2]]);
    const x = vNorm(vCross([0, 1, 0], z));
    const y = vNorm(vCross(z, x));
    const m = m4Id();
    m[0]=x[0]*w; m[1]=x[1]*w; m[2]=x[2]*w;
    m[4]=y[0]*h; m[5]=y[1]*h; m[6]=y[2]*h;
    m[8]=z[0];   m[9]=z[1];   m[10]=z[2];
    m[12]=pos[0]; m[13]=pos[1]; m[14]=pos[2];
    return m;
  }
  function stage(t, t0, t1) {
    const u = clamp((t - t0) / Math.max(t1 - t0, 1e-4), 0, 1);
    return u * u * (3 - 2 * u);
  }
  function stageOver(t, t0, t1, ov = 0.07) {
    if (t <= t0) return 0; if (t >= t1) return 1;
    const u = (t - t0) / (t1 - t0);
    return u * u * (3 - 2 * u) + Math.sin(u * Math.PI) * Math.pow(u, 1.6) * ov * 2.2;
  }

  // --- Shaders ---
  function mkSh(type, src) {
    const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    return s;
  }
  function mkProg(vs, fs) {
    const p = gl.createProgram();
    gl.attachShader(p, mkSh(gl.VERTEX_SHADER, vs));
    gl.attachShader(p, mkSh(gl.FRAGMENT_SHADER, fs));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    return p;
  }

  const VS_OBJ = `#version 300 es
  precision highp float;
  layout(location=0) in vec3 a_pos;
  layout(location=1) in vec3 a_nrm;
  layout(location=2) in vec2 a_uv;
  uniform mat4 u_model, u_view, u_proj;
  out vec3 v_wpos, v_wnrm;
  out vec2 v_uv;
  void main() {
    vec4 wp = u_model * vec4(a_pos, 1.0);
    v_wpos = wp.xyz;
    v_wnrm = normalize(mat3(u_model) * a_nrm);
    v_uv = a_uv;
    gl_Position = u_proj * u_view * wp;
  }`;

  // V2 REAL-METAL AEROSPACE PBR FRAGMENT SHADER (Albedo + Cotangent Normal Map + ORM Roughness/Metallic!)
  const FS_MECHA = `#version 300 es
  precision highp float;
  in vec3 v_wpos, v_wnrm;
  in vec2 v_uv;
  uniform sampler2D u_albedo, u_normal, u_orm;
  uniform float u_pixel_mode, u_normal_str, u_beam_power, u_visor_boost, u_ab_glow;
  uniform int u_paint_mode;
  uniform vec3 u_cam_pos, u_beam_pos, u_beam_col, u_ab_pos;
  out vec4 outColor;

  vec3 remapPaint(vec3 c, int mode) {
    if (mode == 0) return c;
    float luma = dot(c, vec3(0.299, 0.587, 0.114));
    float mx = max(c.r, max(c.g, c.b)), mn = min(c.r, min(c.g, c.b));
    float sat = mx > 0.001 ? (mx - mn) / mx : 0.0;
    bool isCyan = c.g > 0.48 && c.b > 0.54 && c.r < 0.40;
    bool isRed = c.r > 0.44 && c.r > c.g * 1.32 && c.r > c.b * 1.32;
    bool isBlue = c.b > 0.36 && c.b > c.r * 1.22 && !isCyan;
    bool isLight = luma > 0.54 && sat < 0.20;
    if (mode == 1) {
      if (isLight) return c * vec3(0.22, 0.24, 0.30);
      if (isRed) return vec3(0.95, 0.72, 0.16);
      if (isBlue) return vec3(0.14, 0.17, 0.24);
    } else if (mode == 2) {
      if (isLight) return c * vec3(0.86, 0.20, 0.22);
      if (isRed) return vec3(0.96, 0.88, 0.64);
      if (isBlue) return vec3(0.20, 0.22, 0.28);
    } else if (mode == 3) {
      if (isLight) return c * vec3(0.46, 0.56, 0.62);
      if (isRed) return vec3(0.94, 0.56, 0.14);
      if (isBlue) return vec3(0.18, 0.24, 0.30);
    }
    return c;
  }

  vec3 perturbNormal(vec3 N, vec3 p, vec2 uv, vec3 nmSample, float str) {
    vec3 dp1 = dFdx(p), dp2 = dFdy(p);
    vec2 duv1 = dFdx(uv), duv2 = dFdy(uv);
    vec3 dp2p = cross(dp2, N), dp1p = cross(N, dp1);
    vec3 T = dp2p * duv1.x + dp1p * duv2.x;
    vec3 B = dp2p * duv1.y + dp1p * duv2.y;
    float invmax = inversesqrt(max(dot(T, T), dot(B, B)) + 1e-8);
    vec3 mN = nmSample * 2.0 - 1.0;
    mN.xy *= str;
    return normalize(mat3(T * invmax, B * invmax, N) * mN);
  }

  void main() {
    // V3.1 TRUE-COLOR REAL-METAL sRGB SHADER (matches Godot V3.1 1-for-1 — ZERO white-model washout!)
    vec3 raw = texture(u_albedo, v_uv).rgb;
    vec3 col = remapPaint(raw, u_paint_mode);
    float luma = dot(col, vec3(0.299, 0.587, 0.114));
    col = clamp(mix(vec3(luma), col, 1.28), vec3(0.0), vec3(1.0));
    if (u_paint_mode == 0 && col.r > 0.38 && col.r > col.g * 1.24 && col.r > col.b * 1.24) {
      col = clamp(col * vec3(1.22, 0.78, 0.78), vec3(0.0), vec3(1.0));
    }
    bool isCyanRaw = (raw.g > 0.44 && raw.b > 0.48 && raw.r < 0.38);
    if (u_paint_mode == 0 && !isCyanRaw && col.b > 0.36 && col.b > col.r * 1.18 && luma < 0.68) {
      col = clamp(col * vec3(0.84, 0.94, 1.20), vec3(0.0), vec3(1.0));
    }
    float contrastMul = smoothstep(0.14, 0.74, luma);
    col *= mix(0.80, 1.15, contrastMul);

    vec3 N = normalize(v_wnrm);
    if (!gl_FrontFacing) N = -N;
    vec3 nmS = texture(u_normal, v_uv).rgb;
    N = perturbNormal(N, v_wpos, v_uv, nmS, u_normal_str);

    vec3 orm = texture(u_orm, v_uv).rgb;
    float roughness = clamp(orm.g, 0.14, 0.86);
    float metallic  = clamp(orm.b, 0.12, 0.90);

    bool isEmisCyan  = (raw.b > 0.62 && raw.g > 0.60 && raw.r < 0.42);
    bool isCyanGlass = (!isEmisCyan && raw.b > 0.36 && raw.g > 0.34 && raw.r < 0.32 && (raw.b + raw.g) > raw.r * 2.7);

    vec3 L = normalize(vec3(0.42, 0.66, 0.72));
    vec3 V = normalize(u_cam_pos - v_wpos);
    vec3 H = normalize(L + V);
    vec3 R = reflect(-V, N);
    float ndl = dot(N, L);
    float ndv = max(dot(N, V), 0.001);
    float ndh = max(dot(N, H), 0.0);

    float diffSm = clamp(ndl * 0.50 + 0.72, 0.30, 1.24);
    float diffSt = ndl > 0.35 ? 1.24 : (ndl > -0.02 ? 1.04 : (ndl > -0.36 ? 0.72 : 0.48));
    vec3 shTint = ndl < -0.02 ? vec3(0.88, 0.92, 1.04) : vec3(1.02, 1.01, 0.99);
    float diff = mix(diffSm, diffSt, u_pixel_mode * 0.65);
    vec3 lit = col * diff * shTint;

    float envBand = smoothstep(0.45, 0.86, R.y) * 0.65 + smoothstep(-0.08, 0.14, R.y) * smoothstep(0.32, 0.06, R.y) * 0.45;
    float fresnel = pow(1.0 - ndv, 3.8);
    float metalVis = mix(0.18, 0.72, metallic) * mix(1.0, 0.25, roughness);
    vec3 sheenTint = mix(vec3(0.95, 0.97, 1.0), col + vec3(0.18), 0.55);
    lit += sheenTint * envBand * metalVis * (0.35 + 0.65 * luma) * 0.42;

    float rawSp = pow(ndh, mix(64.0, 14.0, roughness)) * max(ndl + 0.15, 0.0);
    float stepSp = step(0.24, rawSp) * 0.34 + step(0.58, rawSp) * 0.48;
    float specVal = mix(rawSp * 0.95, stepSp, u_pixel_mode * 0.58);
    lit += mix(vec3(1.0, 0.99, 0.96), col + vec3(0.35), metallic * 0.5) * specVal * (0.28 + 0.62 * metallic);

    vec3 Lrim = normalize(vec3(-0.68, 0.40, -0.58));
    float rimM = fresnel * (0.25 + 0.75 * max(dot(N, Lrim), 0.0));
    lit += vec3(0.55, 0.76, 1.0) * mix(rimM * 0.22, step(0.36, rimM) * 0.16, u_pixel_mode * 0.6) * (0.45 + 0.55 * luma);

    if (isCyanGlass) {
      float gg = pow(ndh, 54.0) * 0.95 + fresnel * 0.35;
      vec3 smoked = vec3(0.07, 0.20, 0.28) + vec3(0.45, 0.88, 1.0) * gg + vec3(0.22, 0.34, 0.42) * envBand;
      lit = mix(lit, smoked, 0.72);
    } else if (isEmisCyan) {
      lit = u_beam_col * (1.08 + u_visor_boost * 0.55);
    }

    if (u_ab_glow > 0.01) {
      vec3 tab = u_ab_pos - v_wpos;
      float dab = length(tab);
      float att = u_ab_glow / (1.0 + 2.2 * dab * dab);
      float abn = max(dot(N, tab / max(dab, 0.001)), 0.0);
      lit += mix(vec3(0.24, 0.48, 1.0), vec3(1.0, 0.60, 0.24), smoothstep(1.0, 0.25, dab)) * att * (0.20 + 0.80 * abn) * 0.42;
    }

    if (u_beam_power > 0.001) {
      vec3 tl = u_beam_pos - v_wpos;
      float d = length(tl);
      float att = u_beam_power / (1.0 + 1.1 * d * d);
      float bn = max(dot(N, tl / max(d, 0.001)), 0.0);
      lit += u_beam_col * clamp(att * mix(bn, step(0.18, bn) * 0.72 + 0.10, u_pixel_mode) * 0.36, 0.0, 0.45);
    }

    outColor = vec4(clamp(lit, vec3(0.0), vec3(1.0)), 1.0);
  }`;

  const FS_VFX = `#version 300 es
  precision highp float;
  in vec3 v_wpos, v_wnrm;
  in vec2 v_uv;
  uniform vec3 u_core_col, u_outer_col, u_cam_pos;
  uniform float u_time, u_intensity, u_pulse;
  out vec4 outColor;
  void main() {
    vec3 N = normalize(v_wnrm);
    vec3 V = normalize(u_cam_pos - v_wpos);
    float facing = abs(dot(N, V));
    float w = 0.5 + 0.35 * sin(v_uv.y * 36.0 - u_time * u_pulse) + 0.15 * sin(v_uv.y * 72.0 - u_time * u_pulse * 1.6);
    float band = step(0.24, facing + w * 0.25);
    vec3 col = mix(u_outer_col * 1.15, u_core_col * 1.3, band);
    outColor = vec4(clamp(col * max(u_intensity, 0.85), 0.0, 1.4), clamp((0.68 + 0.32 * band) * u_intensity, 0.0, 1.0));
  }`;

  const FS_FLIP = `#version 300 es
  precision highp float;
  in vec2 v_uv;
  uniform sampler2D u_sheet;
  uniform vec2 u_grid;
  uniform float u_frame, u_inten;
  uniform vec3 u_tint;
  out vec4 outColor;
  void main() {
    float fi = floor(u_frame + 0.001);
    float col = mod(fi, u_grid.x);
    float row = floor(fi / u_grid.x);
    vec2 uv = (vec2(col, row) + vec2(v_uv.x, 1.0 - v_uv.y)) / u_grid;
    vec4 t = texture(u_sheet, uv);
    if (t.a < 0.03) discard;
    outColor = vec4(clamp(t.rgb * u_tint * u_inten, 0.0, 1.8), clamp(t.a * 1.15, 0.0, 1.0));
  }`;

  const VS_QUAD = `#version 300 es
  precision highp float;
  out vec2 v_uv;
  void main() {
    vec2 p = vec2((gl_VertexID == 1) ? 3.0 : -1.0, (gl_VertexID == 2) ? 3.0 : -1.0);
    v_uv = p * 0.5 + 0.5;
    gl_Position = vec4(p, 0.0, 1.0);
  }`;

  // V2 MASTER COMPOSITE: 640x360 Metal Pixel + PROVEN 2026-12-07 Mach Shock Diamond Afterburners + Live Split Wipe!
  const FS_POST = `#version 300 es
  precision highp float;
  in vec2 v_uv;
  uniform sampler2D u_pix_mecha, u_pix_vfx, u_hd_mecha;
  uniform vec2 u_grid, u_dir0, u_dir1, u_occ;
  uniform vec4 u_noz0, u_noz1;
  uniform float u_time, u_speed, u_yaw, u_pitch, u_wipe, u_pixel_on, u_outline_on, u_flash;
  uniform vec3 u_beam_col;
  out vec4 outColor;

  float hash21(vec2 p) {
    p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y);
  }
  float hash11(float p) {
    p = fract(p * 0.1031); p *= p + 33.33; p *= p + p; return fract(p);
  }
  float vnoise(vec2 p) {
    vec2 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x),
               mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x), u.y);
  }
  float fbm2(vec2 p) {
    return (vnoise(p) * 0.65 + vnoise(p * 2.13 + vec2(17.3, 9.1)) * 0.35) * 2.0 - 1.0;
  }

  vec3 sheathRamp(int idx) {
    if (idx <= 0) return vec3(0.118, 0.184, 0.541);
    if (idx == 1) return vec3(0.200, 0.345, 0.910);
    if (idx == 2) return vec3(0.361, 0.388, 1.000);
    if (idx == 3) return vec3(0.541, 0.329, 0.949);
    return vec3(0.745, 0.337, 0.831);
  }
  vec3 diamondRamp(int idx) {
    if (idx <= 0) return vec3(0.765, 0.345, 0.840);
    if (idx == 1) return vec3(0.945, 0.435, 0.560);
    if (idx == 2) return vec3(1.000, 0.612, 0.388);
    if (idx == 3) return vec3(1.000, 0.820, 0.541);
    if (idx == 4) return vec3(1.000, 0.935, 0.820);
    return vec3(1.000, 0.990, 0.965);
  }

  void evalMach(vec2 px, vec4 noz, vec2 dir, float seedOff, float t, float isHull, float occFlag,
                inout vec3 colBuf, inout vec3 lightBuf) {
    if (noz.z <= 0.05) return;
    vec2 dn = normalize(dir);
    vec2 perp = vec2(-dn.y, dn.x);
    vec2 rel = px - noz.xy;
    float u = dot(rel, dn), vp = dot(rel, perp);
    float fr = floor(t * 30.0);
    float flick = 0.96 + 0.03 * sin(t * 34.0 + seedOff) + 0.025 * (hash11(fr * 1.37 + seedOff) - 0.5);
    float L = 108.0 * noz.z * flick, wSc = noz.w;
    if (u < -14.0 || u > L + 34.0 || abs(vp) > 40.0 * wSc) return;

    if (u >= -10.0 && u <= L + 20.0) {
      float qg = clamp(u / max(1.0, L), 0.0, 1.0);
      float dAxis = abs(vp) / max(1.0, mix(22.0, 12.0, qg) * wSc);
      if (dAxis < 1.0) {
        float axEnv = smoothstep(-10.0, 3.0, u) * pow(1.0 - smoothstep(0.45, 1.15, u / max(1.0, L)), 1.35);
        lightBuf += vec3(0.24, 0.44, 1.00) * pow(1.0 - dAxis, 2.1) * axEnv * 0.42;
      }
    }
    float dNoz = length(rel - dn * 2.5);
    if (dNoz < 26.0 * wSc) lightBuf += vec3(0.34, 0.52, 1.00) * pow(1.0 - dNoz / (26.0 * wSc), 2.0) * 0.44;
    if (occFlag > 0.5 && isHull > 0.5 && u > 6.0) return;

    if (u >= -2.5 && u <= L * 1.04) {
      float q = clamp(u / max(1.0, L), 0.0, 1.04), qm = min(q, 1.0);
      float w = (9.2 * (1.0 - 0.38 * qm - 0.36 * qm * qm * qm)) * wSc;
      w = max(1.5, w * (1.0 + 0.05 * sin(q * 34.0 - t * 18.0 + seedOff) * (1.0 - q * 0.5)));
      float n = fbm2(vec2(vp * 0.28 + seedOff * 3.1, u * 0.15 - t * 48.0));
      float rq = abs(vp) / w + n * mix(0.045, 0.22, q);
      float tipAlpha = pow(max(0.0, 1.0 - smoothstep(0.48, 1.04, q)), 1.55);
      if (rq <= 1.12 && tipAlpha > 0.04) {
        float streak = 0.5 + 0.5 * sin(vp * 1.35 + seedOff + n * 2.0);
        float nearNoz = 1.0 - smoothstep(0.0, 0.26, q);
        float iz = clamp(1.0 - rq * 1.22 + nearNoz * 0.14 * streak, 0.0, 1.0);
        int sIdx = iz > 0.66 ? 4 : (iz > 0.44 ? 3 : (iz > 0.24 ? 2 : (iz > 0.09 ? 1 : 0)));
        if (q < 0.48 && rq > 0.54 && rq < 1.04) sIdx = rq > 0.80 ? 1 : 2;
        vec3 plume = sheathRamp(sIdx);
        float rawA = clamp(tipAlpha * mix(0.34, 0.94, clamp((1.12 - rq) / 0.34, 0.0, 1.0)) * mix(0.88, 1.0, nearNoz), 0.0, 0.96);
        float shA = floor(rawA * 5.0 + 0.35) / 5.0;

        float shock = 0.0;
        for (int di = 0; di < 6; di++) {
          float fd = float(di);
          float du = (7.6 + fd * 15.6 - fd * fd * 0.28 + sin(t * 30.0 + fd * 1.7 + seedOff) * 0.45) * noz.z;
          if (du > L * 0.90) break;
          float dx = (u - du) / max(1.0, (8.8 - fd * 0.40) * noz.z);
          float dy = abs(vp) / max(1.0, (6.6 - fd * 0.44) * wSc);
          float adx = abs(dx);
          if (adx < 1.08 && dy < 1.08) {
            float amp = max(0.32, 1.04 - fd * 0.105);
            float core = max(0.0, 1.0 - (adx * 1.08 + dy * 1.26)) * 1.24;
            float xArm = max(0.0, 1.0 - abs(dy - adx * 0.80) / 0.32) * (1.0 - adx * 0.38) * step(dy, 0.95) * 0.84;
            shock = max(shock, max(core, xArm) * amp * (0.94 + 0.12 * n));
          }
        }
        if (u >= -2.0 && u < 7.5 && rq < 0.70) shock = max(shock, (1.0 - rq / 0.70) * (0.82 + 0.22 * streak));
        if (shock > 0.18) {
          int dIdx = shock > 0.94 ? 5 : (shock > 0.74 ? 4 : (shock > 0.54 ? 3 : (shock > 0.36 ? 2 : (shock > 0.24 ? 1 : 0))));
          plume = diamondRamp(dIdx);
          shA = floor(max(shA, clamp(shock * 1.28 * tipAlpha, 0.25, 1.0)) * 5.0 + 0.45) / 5.0;
          lightBuf += mix(vec3(0.45, 0.48, 1.0), vec3(1.0, 0.74, 0.48), clamp(shock, 0.0, 1.0)) * shock * 0.22;
        }
        colBuf = mix(colBuf, plume, shA);
      }
    }
  }

  vec3 spaceDeckBg(vec2 uv, bool px) {
    vec2 su = px ? (floor(uv * u_grid) + 0.5) / u_grid : uv;
    float hy = clamp(0.36 - u_pitch * 0.28, 0.18, 0.62);
    vec3 col;
    if (su.y > hy) {
      float t = clamp((1.0 - su.y) / (1.0 - hy), 0.0, 1.0);
      float st = px ? floor(t * 10.0) / 10.0 : t;
      col = mix(vec3(0.025, 0.042, 0.095), vec3(0.055, 0.095, 0.195), smoothstep(0.0, 0.65, st));
      col = mix(col, vec3(0.115, 0.210, 0.365), smoothstep(0.55, 1.0, st));
      vec2 sc = floor(vec2(su.x * u_grid.x + u_yaw * 130.0 + u_time * 34.0 * u_speed, su.y * u_grid.y));
      float r = hash21(sc);
      if (r > 0.9945) col += mix(vec3(0.55, 0.72, 0.95), vec3(0.85, 0.98, 1.0), step(0.998, r)) * (0.65 + 0.35 * sin(u_time * 5.0 + r * 90.0));
      vec2 mp = su - vec2(0.82 - u_yaw * 0.08, 0.80); mp.x *= 1.777;
      float md = length(mp);
      if (md < 0.075) col += vec3(0.12, 0.22, 0.36) * smoothstep(0.055, 0.075, md) * smoothstep(-0.02, 0.06, mp.x + mp.y * 0.45) * 0.55;
    } else {
      float dy = max(hy - su.y, 0.004);
      float depth = 0.14 / dy;
      float gx = (su.x - 0.5) * depth * 2.2 + u_yaw * 1.4;
      float gz = depth + u_time * 3.2 * u_speed;
      float fade = exp(-depth * 0.14);
      col = mix(vec3(0.065, 0.125, 0.235), vec3(0.030, 0.050, 0.102), clamp(dy * 2.6, 0.0, 1.0));
      float line = max(smoothstep(0.46, 0.495, abs(fract(gx) - 0.5)), smoothstep(0.46, 0.495, abs(fract(gz) - 0.5)));
      col += vec3(0.10, 0.38, 0.64) * line * fade * 0.75;
      col += u_beam_col * smoothstep(0.09, 0.04, abs(gx)) * step(0.5, fract(gz * 0.5)) * fade * 0.28;
    }
    col += vec3(0.16, 0.46, 0.75) * exp(-abs(su.y - hy) * 42.0) * 0.65;
    col += u_beam_col * u_flash * 0.22;
    return col;
  }

  void main() {
    vec2 px = 1.0 / u_grid;
    vec2 puv = (floor(v_uv * u_grid) + 0.5) / u_grid;
    vec2 pxCoord = floor(v_uv * u_grid);

    vec3 bgPx = spaceDeckBg(v_uv, true);
    vec4 mc = texture(u_pix_mecha, puv);
    vec4 vf = texture(u_pix_vfx, puv);
    float na = max(
      max(texture(u_pix_mecha, puv + vec2(-px.x, 0.0)).a, texture(u_pix_mecha, puv + vec2(px.x, 0.0)).a),
      max(texture(u_pix_mecha, puv + vec2(0.0, -px.y)).a, texture(u_pix_mecha, puv + vec2(0.0, px.y)).a)
    );
    vec3 pxRgb = bgPx;
    if (mc.a > 0.5) pxRgb = mc.rgb;
    else if (u_outline_on > 0.5 && na > 0.5) pxRgb = vec3(0.04, 0.055, 0.125);

    vec3 lightPx = vec3(0.0);
    evalMach(pxCoord, u_noz0, u_dir0, 1.3, u_time, step(0.5, mc.a), u_occ.x, pxRgb, lightPx);
    evalMach(pxCoord, u_noz1, u_dir1, 4.7, u_time, step(0.5, mc.a), u_occ.y, pxRgb, lightPx);

    vec4 vb = (
      texture(u_pix_vfx, puv + vec2(px.x, 0.0)) + texture(u_pix_vfx, puv - vec2(px.x, 0.0)) +
      texture(u_pix_vfx, puv + vec2(0.0, px.y)) + texture(u_pix_vfx, puv - vec2(0.0, px.y))
    ) * 0.25;
    pxRgb = mix(pxRgb, vf.rgb * 1.15, vf.a) + vb.rgb * vb.a * 0.55 + lightPx;

    // Smooth 3D PBR side (with matching supersonic Mach shock diamond plumes!)
    vec3 bgHd = spaceDeckBg(v_uv, false);
    vec4 hc = texture(u_hd_mecha, v_uv);
    vec3 hdRgb = mix(bgHd, hc.rgb, hc.a);
    vec3 lightHd = vec3(0.0);
    evalMach(v_uv * u_grid, u_noz0, u_dir0, 1.3, u_time, step(0.5, hc.a), u_occ.x, hdRgb, lightHd);
    evalMach(v_uv * u_grid, u_noz1, u_dir1, 4.7, u_time, step(0.5, hc.a), u_occ.y, hdRgb, lightHd);
    hdRgb = mix(hdRgb, vf.rgb * 1.15, vf.a) + vb.rgb * vb.a * 0.45 + lightHd;

    bool usePx = (u_pixel_on > 0.5) && (v_uv.x <= u_wipe);
    vec3 fin = usePx ? pxRgb : hdRgb;
    if (u_pixel_on > 0.5 && u_wipe > 0.01 && u_wipe < 0.99) {
      float dx = abs(v_uv.x - u_wipe);
      fin += u_beam_col * exp(-dx * dx * 3200.0) * 0.55 + vec3(1.0) * exp(-dx * dx * 240000.0) * 0.95;
    }
    outColor = vec4(clamp(fin, 0.0, 1.0), 1.0);
  }`;

  const progMecha = mkProg(VS_OBJ, FS_MECHA);
  const progVfx = mkProg(VS_OBJ, FS_VFX);
  const progFlip = mkProg(VS_OBJ, FS_FLIP);
  const progPost = mkProg(VS_QUAD, FS_POST);
  const quadVao = gl.createVertexArray();

  function createFbo(w, h, filter) {
    const fbo = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
    const tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
    const rbo = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, rbo);
    gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, rbo);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    return { fbo, tex, rbo, w, h };
  }
  const fboPix = createFbo(NATIVE_W, NATIVE_H, gl.NEAREST);
  const fboVfx = createFbo(NATIVE_W, NATIVE_H, gl.NEAREST);
  let fboHd = createFbo(1280, 720, gl.LINEAR);

  // --- GLB Loader & Procedural Plasma Laser Meshes ---
  function b64ToBuf(b64) {
    const bin = atob(b64), u = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
    return u.buffer;
  }
  function readAcc(gltf, bin, idx) {
    const acc = gltf.accessors[idx], bv = gltf.bufferViews[acc.bufferView];
    const off = (bv.byteOffset || 0) + (acc.byteOffset || 0);
    const nc = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[acc.type];
    const Ctor = acc.componentType === 5126 ? Float32Array : (acc.componentType === 5125 ? Uint32Array : Uint16Array);
    const stride = bv.byteStride || 0, bpe = Ctor.BYTES_PER_ELEMENT;
    if (!stride || stride === nc * bpe) return new Ctor(bin, off, acc.count * nc);
    const out = new Ctor(acc.count * nc), dv = new DataView(bin);
    for (let i = 0; i < acc.count; i++) for (let c = 0; c < nc; c++) {
      const o = off + i * stride + c * bpe;
      out[i*nc+c] = acc.componentType === 5126 ? dv.getFloat32(o, true) : (acc.componentType === 5125 ? dv.getUint32(o, true) : dv.getUint16(o, true));
    }
    return out;
  }
  function uploadMesh(pos, nrm, uv, idx) {
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    const mkBuf = (loc, sz, arr) => {
      const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b);
      gl.bufferData(gl.ARRAY_BUFFER, arr, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, sz, gl.FLOAT, false, 0, 0);
    };
    mkBuf(0, 3, pos); mkBuf(1, 3, nrm); mkBuf(2, 2, uv);
    const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, idx, gl.STATIC_DRAW);
    gl.bindVertexArray(null);
    return { vao, count: idx.length };
  }
  function loadGlbB64(b64) {
    const buf = b64ToBuf(b64), dv = new DataView(buf);
    let off = 12, gltf = null, bin = null;
    while (off < buf.byteLength) {
      const len = dv.getUint32(off, true), typ = dv.getUint32(off + 4, true); off += 8;
      if (typ === 0x4e4f534a) gltf = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, off, len)));
      else if (typ === 0x004e4942) bin = buf.slice(off, off + len);
      off += len;
    }
    const P = [], N = [], U = [], I = []; let vOff = 0;
    for (const m of gltf.meshes || []) for (const pr of m.primitives || []) {
      const p = readAcc(gltf, bin, pr.attributes.POSITION);
      const nv = p.length / 3;
      const n = pr.attributes.NORMAL !== undefined ? readAcc(gltf, bin, pr.attributes.NORMAL) : new Float32Array(nv * 3);
      const u = pr.attributes.TEXCOORD_0 !== undefined ? readAcc(gltf, bin, pr.attributes.TEXCOORD_0) : new Float32Array(nv * 2);
      const ix = pr.indices !== undefined ? readAcc(gltf, bin, pr.indices) : Uint32Array.from({ length: nv }, (_, i) => i);
      for (let i = 0; i < p.length; i++) P.push(p[i]);
      for (let i = 0; i < n.length; i++) N.push(n[i]);
      for (let i = 0; i < u.length; i++) U.push(u[i]);
      for (let i = 0; i < ix.length; i++) I.push(ix[i] + vOff);
      vOff += nv;
    }
    return uploadMesh(new Float32Array(P), new Float32Array(N), new Float32Array(U), new Uint32Array(I));
  }
  function makeCylMesh(rTop, rBot, segs = 12) {
    const P = [], N = [], U = [], I = [];
    for (let i = 0; i <= segs; i++) {
      const a = (i / segs) * Math.PI * 2, ca = Math.cos(a), sa = Math.sin(a);
      P.push(ca * rBot, 0, sa * rBot, ca * rTop, 1, sa * rTop);
      N.push(ca, 0, sa, ca, 0, sa);
      U.push(i / segs, 0, i / segs, 1);
    }
    for (let i = 0; i < segs; i++) { const k = i * 2; I.push(k, k+1, k+2, k+1, k+3, k+2); }
    return uploadMesh(new Float32Array(P), new Float32Array(N), new Float32Array(U), new Uint32Array(I));
  }
  function makeSphereMesh(segs = 10, rings = 6) {
    const P = [], N = [], U = [], I = [];
    for (let r = 0; r <= rings; r++) {
      const phi = (r / rings) * Math.PI, sp = Math.sin(phi), cp = Math.cos(phi);
      for (let s = 0; s <= segs; s++) {
        const th = (s / segs) * Math.PI * 2, x = sp * Math.cos(th), y = cp, z = sp * Math.sin(th);
        P.push(x, y, z); N.push(x, y, z); U.push(s / segs, r / rings);
      }
    }
    for (let r = 0; r < rings; r++) for (let s = 0; s < segs; s++) {
      const a = r * (segs + 1) + s, b = a + segs + 1;
      I.push(a, b, a+1, b, b+1, a+1);
    }
    return uploadMesh(new Float32Array(P), new Float32Array(N), new Float32Array(U), new Uint32Array(I));
  }

  function makeQuadMesh() {
    return uploadMesh(
      new Float32Array([-0.5,-0.5,0,  0.5,-0.5,0,  0.5,0.5,0,  -0.5,0.5,0]),
      new Float32Array([0,0,1, 0,0,1, 0,0,1, 0,0,1]),
      new Float32Array([0,0, 1,0, 1,1, 0,1]),
      new Uint32Array([0,1,2, 0,2,3])
    );
  }
  const meshes = {};
  for (const [k, b64] of Object.entries(PAYLOAD.parts)) meshes[k] = loadGlbB64(b64);
  const meshQuad = makeQuadMesh();
  const meshBeamCyl = makeCylMesh(1.0, 1.0, 12);
  const meshSphere = makeSphereMesh(10, 6);
  const SHARD_DIRS = [
    [1.2,1.8,-0.6],[-1.4,1.6,0.5],[0.8,2.2,0.9],[-0.9,2.0,-1.0],[1.8,0.7,0.3],[-1.7,0.9,-0.4],
    [0.4,1.4,-1.6],[-0.5,1.5,1.5],[1.3,-0.3,1.1],[-1.2,-0.2,-1.2],[0.2,2.6,-0.2],[-1.6,1.9,0.8]
  ];

  function loadTex(dataUrl, nearest, fallbackRgb) {
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(fallbackRgb));
    const img = new Image();
    img.onload = () => {
      gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, nearest ? gl.NEAREST : gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, nearest ? gl.NEAREST : gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    };
    img.src = dataUrl;
    return t;
  }
  const pbrMats = {};
  for (const key of ["jet", "mecha", "rifle"]) {
    pbrMats[key] = {
      albedo: loadTex(PAYLOAD.mats[key].albedo, true, [185, 195, 205, 255]),
      normal: loadTex(PAYLOAD.mats[key].normal, false, [128, 128, 255, 255]),
      orm: loadTex(PAYLOAD.mats[key].orm, false, [255, 96, 165, 255]),
      nStr: key === "jet" ? 0.72 : (key === "mecha" ? 0.36 : 0.55),
    };
  }

  const vfxTex = {
    beam: loadTex(PAYLOAD.vfx.beam, true, [0,0,0,0]),
    lightning: loadTex(PAYLOAD.vfx.lightning, true, [0,0,0,0]),
    charge: loadTex(PAYLOAD.vfx.charge, true, [0,0,0,0]),
    expl: loadTex(PAYLOAD.vfx.expl, true, [0,0,0,0]),
  };

  // --- Interactive State ---
  const LASER_COLS = [
    [[0.86, 0.99, 1.0], [0.12, 0.84, 1.0]],
    [[1.0, 0.88, 0.92], [1.0, 0.16, 0.34]],
    [[1.0, 0.98, 0.82], [1.0, 0.72, 0.12]],
    [[0.96, 0.86, 1.0], [0.68, 0.24, 1.0]],
  ];
  const PAINT_NAMES = ["Titanium VF-1", "Stealth Gold", "Crimson Ace", "Naval Tactical"];

  const st = {
    tf: 0.0, targetTf: 0.0, manualScrub: false,
    time: 0.0, slowMo: false, paint: 0, laserCol: 0,
    wingSweep: -34, wingSpan: 0.96,
    pixelOn: true, outlineOn: true, autoOrbit: false, wipe: 1.0,
    yaw: 0.72, pitch: 0.28, dist: 5.25,
    posX: 0.0, velX: 0.0, velZ: 0.0, dashTimer: -1,
    laserTimer: -1, aimBlend: 0.0, recoil: 0.0, charge: 0.0, landingSq: 0.0,
    keys: {},
  };

  function setForm(v) {
    st.manualScrub = false;
    if (Math.abs(v - st.targetTf) > 0.15) playTransformSfx();
    st.targetTf = v;
    document.getElementById("btnJet").classList.toggle("active", v < 0.2);
    document.getElementById("btnGer").classList.toggle("active", v >= 0.2 && v <= 0.8);
    document.getElementById("btnMecha").classList.toggle("active", v > 0.8);
  }
  function triggerLaser() {
    if (st.laserTimer >= 0 && st.laserTimer < 1.1) return;
    if (st.tf < 0.75) setForm(1.0);
    st.laserTimer = 0.0;
    playLaserSfx();
  }

  document.getElementById("btnJet").onclick = () => setForm(0.0);
  document.getElementById("btnGer").onclick = () => setForm(0.5);
  document.getElementById("btnMecha").onclick = () => setForm(1.0);
  document.getElementById("btnLaser").onclick = triggerLaser;
  document.getElementById("btnDash").onclick = () => { st.dashTimer = 0.0; playTransformSfx(); };
  document.getElementById("btnSlow").onclick = (e) => { st.slowMo = !st.slowMo; e.target.classList.toggle("active", st.slowMo); };
  document.getElementById("btnSfx").onclick = (e) => { sfxEnabled = !sfxEnabled; e.target.textContent = sfxEnabled ? "SFX On" : "SFX Off"; e.target.classList.toggle("active", sfxEnabled); };
  document.getElementById("btnPixel").onclick = (e) => { st.pixelOn = !st.pixelOn; e.target.classList.toggle("active", st.pixelOn); };
  document.getElementById("btnOutline").onclick = (e) => { st.outlineOn = !st.outlineOn; e.target.classList.toggle("active", st.outlineOn); };
  document.getElementById("btnOrbit").onclick = (e) => { st.autoOrbit = !st.autoOrbit; e.target.classList.toggle("active", st.autoOrbit); };

  const tfSlider = document.getElementById("tfSlider");
  tfSlider.oninput = () => { st.manualScrub = true; st.tf = Number(tfSlider.value) / 100; st.targetTf = st.tf; };
  document.getElementById("wingSlider").oninput = (e) => { st.wingSweep = Number(e.target.value); document.getElementById("wingVal").textContent = st.wingSweep + "°"; };
  document.getElementById("spanSlider").oninput = (e) => { st.wingSpan = Number(e.target.value) / 100; document.getElementById("spanVal").textContent = st.wingSpan.toFixed(2) + "×"; };
  document.getElementById("wipeSlider").oninput = (e) => { st.wipe = Number(e.target.value) / 100; document.getElementById("wipeVal").textContent = e.target.value + "%"; };
  document.querySelectorAll("#paintSwatches .swatch").forEach(el => {
    el.onclick = () => {
      st.paint = Number(el.dataset.paint);
      document.getElementById("paintLabel").textContent = PAINT_NAMES[st.paint];
      document.querySelectorAll("#paintSwatches .swatch").forEach(x => x.classList.toggle("active", x === el));
    };
  });
  document.querySelectorAll("#laserSwatches .swatch").forEach(el => {
    el.onclick = () => {
      st.laserCol = Number(el.dataset.lcol);
      document.querySelectorAll("#laserSwatches .swatch").forEach(x => x.classList.toggle("active", x === el));
    };
  });

  let dragging = false, lx = 0, ly = 0;
  canvas.addEventListener("pointerdown", e => { dragging = true; lx = e.clientX; ly = e.clientY; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener("pointerup", () => { dragging = false; });
  canvas.addEventListener("pointermove", e => {
    if (!dragging) return;
    st.yaw -= (e.clientX - lx) * 0.008;
    st.pitch = clamp(st.pitch + (e.clientY - ly) * 0.006, -0.30, 1.15);
    lx = e.clientX; ly = e.clientY;
  });
  canvas.addEventListener("wheel", e => { st.dist = clamp(st.dist + e.deltaY * 0.004, 2.8, 9.0); }, { passive: true });
  window.addEventListener("keydown", e => {
    st.keys[e.code] = true;
    if (e.code === "KeyT") setForm(st.targetTf < 0.5 ? 1.0 : 0.0);
    else if (e.code === "KeyG" || e.code === "Digit2") setForm(0.5);
    else if (e.code === "Digit1") setForm(0.0);
    else if (e.code === "Digit3") setForm(1.0);
    else if (e.code === "Space") { e.preventDefault(); triggerLaser(); }
    else if (e.code === "KeyE") { st.dashTimer = 0.0; playTransformSfx(); }
  });
  window.addEventListener("keyup", e => { st.keys[e.code] = false; });

  // --- Exact 1:1 Mirror of Verified V2 Godot valkyrie_rig.gd (01 Jet -> 03 Gerwalk -> 05 Battroid Mecha!) ---
  function computeRigMatrices() {
    const tf = st.tf, t = st.time;
    const sLegsEmerge = stage(tf, 0.05, 0.17);
    const sLegsDrop   = stageOver(tf, 0.08, 0.44, 0.05);
    const sArmsDeploy = stageOver(tf, 0.28, 0.54, 0.05);
    const sTorsoUp    = stageOver(tf, 0.54, 0.86, 0.06);
    const sNoseFold   = stage(tf, 0.54, 0.82);
    const sCorePack   = stage(tf, 0.56, 0.88);
    const sWingsFold  = stageOver(tf, 0.56, 0.90, 0.07);
    const sLegsLock   = stageOver(tf, 0.58, 0.92, 0.06);
    const sHeadPop    = stageOver(tf, 0.76, 0.97, 0.14);
    const sRifleGrab  = stage(tf, 0.36, 0.62);

    const ld = clamp(sLegsDrop, 0, 1);
    const ll = clamp(sLegsLock, 0, 1);
    const wf = clamp(sWingsFold, 0, 1);
    const tu = clamp(sTorsoUp, 0, 1);
    const mechaW = ll;
    const hoverBob = Math.sin(t * 3.1) * 0.04 * (1 - mechaW * 0.88);
    const breath = Math.sin(t * 2.7) * 0.014 * mechaW;
    const gerLift = Math.sin(clamp(tf, 0, 1) * Math.PI) * 0.38;
    const baseY = lerp(1.40, 0.0, mechaW) + gerLift + hoverBob - st.landingSq * 0.18;
    const flipPitch = -Math.sin(clamp(tf, 0, 1) * Math.PI) * 14.0;
    const bankRoll = -st.velX * 12.0 + Math.sin(t * 1.4) * 10.0 * (1 - mechaW) - 8.0 * (1 - mechaW);
    const chM = m4TRS([st.posX, baseY, 0], flipPitch + st.velZ * 8.0 * (1 - mechaW * 0.4), 0, bankRoll);

    const torYaw = st.aimBlend * 14 * mechaW - st.recoil * 7.5;
    const torPitchRec = -st.recoil * 7.0 + st.landingSq * 9.0;

    const list = [];

    // 1. Jet Core & Folding Radome Nose
    const corePos = vLerp(vLerp([0, 0, 0], [0, 0.24, 0.08], ld), [0, 1.56 + breath, -0.46], sCorePack);
    const coreRx = lerp(lerp(0, -7, ld), -86, sCorePack) + torPitchRec * 0.6 * mechaW;
    const coreFade = stage(sCorePack, 0.34, 0.66);
    const cSc = [lerp(1, 0.44, sCorePack) * lerp(1, 0.02, coreFade), lerp(1, 0.48, sCorePack) * lerp(1, 0.02, coreFade), lerp(1, 0.34, sCorePack) * lerp(1, 0.02, coreFade)];
    const coreM = m4Mul(chM, m4TRS(corePos, coreRx, torYaw * sCorePack, 0, cSc));
    if (coreFade < 0.95) list.push(["jet_v2_core", coreM, "jet"]);

    const noseTuck = stage(sNoseFold, 0.42, 0.78);
    const noseM = m4Mul(coreM, m4TRS(vLerp(JP.nose, [0, -0.06, 0.08], sNoseFold), lerp(0, 158, sNoseFold), 0, 0, lerp(1, 0.02, noseTuck)));
    if (noseTuck < 0.95) list.push(["jet_v2_nose", noseM, "jet"]);

    // 2. Real-Metal F-14 Swept Wings & Twin Crimson-Tipped Tail Fins -> Heroic Mecha Wingpack!
    const wpPos = vLerp(vLerp([0, 0, 0], [0, 0.24, 0.08], ld), [0, 1.78 + breath, -0.22], wf);
    const wpRx = lerp(lerp(0, -7, ld), -84, wf) + torPitchRec * 0.6 * mechaW;
    const wpM = m4Mul(chM, m4TRS(wpPos, wpRx, torYaw * wf, 0));

    const flutter = Math.sin(t * 3.6 - 0.5) * 1.4 * mechaW + st.recoil * 4.0;
    const wRy = lerp(0, st.wingSweep, wf);
    const wRz = lerp(0, 32, wf) + flutter;
    const wRx = lerp(0, -4, wf);
    const wSc = [lerp(1.0, st.wingSpan, wf), lerp(1.0, 0.94, wf), lerp(1.0, 0.94, wf)];
    const wingLM = m4Mul(wpM, m4TRS(vLerp(JP.wing_l, [0.20, 0.08, 0.16], wf), wRx, wRy, wRz, wSc));
    const wingRM = m4Mul(wpM, m4TRS(vLerp(JP.wing_r, [-0.20, 0.08, 0.16], wf), wRx, -wRy, -wRz, wSc));
    const tailLM = m4Mul(wpM, m4TRS(vLerp(JP.tail_l, [0.24, 0.08, 0.24], wf), lerp(0, 72, wf), lerp(0, 14, wf), lerp(0, -10, wf), lerp(1, 0.94, wf)));
    const tailRM = m4Mul(wpM, m4TRS(vLerp(JP.tail_r, [-0.24, 0.08, 0.24], wf), lerp(0, 72, wf), lerp(0, -14, wf), lerp(0, 10, wf), lerp(1, 0.94, wf)));
    list.push(["jet_v2_wing_l", wingLM, "jet"], ["jet_v2_wing_r", wingRM, "jet"], ["jet_v2_tail_l", tailLM, "jet"], ["jet_v2_tail_r", tailRM, "jet"]);

    // 3. Real-Metal Mecha Pelvis & Legs (100% hidden in Step 01 Jet -> Reverse-Knee Gerwalk -> Upright Mecha!)
    const pelPos = vLerp(vLerp([0, -0.06, -0.20], [0, 0.05, -0.08], ld), [MP.pelvis[0], MP.pelvis[1] + breath * 0.4, MP.pelvis[2]], ll);
    const pelRx = lerp(lerp(86, 8, ld), 0, ll) + st.landingSq * 8;
    const pelM = m4Mul(chM, m4TRS(pelPos, pelRx, 0, 0, lerp(0.32, 1.0, sLegsEmerge)));

    const stride = Math.sin(t * 7.5) * clamp(Math.hypot(st.velX, st.velZ), 0, 1) * mechaW;
    const thRx = lerp(lerp(-4, -46, ld), -4 - st.landingSq * 28 + st.velZ * 14 * mechaW, ll);
    const knRx = lerp(lerp(0, 68, ld), 4 + st.landingSq * 54, ll);
    const splay = lerp(0, 5.5, ll);
    const thRM = m4Mul(pelM, m4TRS(REL.thigh_r_from_pelvis, thRx + stride * 24, -splay, -splay * 0.45));
    const thLM = m4Mul(pelM, m4TRS(REL.thigh_l_from_pelvis, thRx - stride * 24, splay, splay * 0.45));
    const shRM = m4Mul(thRM, m4TRS(REL.shin_r_from_thigh_r, knRx + Math.max(0, -stride) * 28, 0, 0));
    const shLM = m4Mul(thLM, m4TRS(REL.shin_l_from_thigh_l, knRx + Math.max(0, stride) * 28, 0, 0));
    if (tf >= 0.05) {
      list.push(["mecha_pelvis", pelM, "mecha"], ["mecha_thigh_r", thRM, "mecha"], ["mecha_thigh_l", thLM, "mecha"], ["mecha_shin_r", shRM, "mecha"], ["mecha_shin_l", shLM, "mecha"]);
    }

    // 4. Real-Metal Mecha Torso, Head & Arms (Zero-gap locked to live pelPos! Hidden in Step 01-02!)
    const torConn = [pelPos[0] + REL.torso_from_pelvis[0], pelPos[1] + REL.torso_from_pelvis[1] + breath * 0.6, pelPos[2] + REL.torso_from_pelvis[2]];
    const torPos = vLerp([0, 0.02, -0.02], torConn, tu);
    const torRx = lerp(-22, 0, tu) + torPitchRec;
    const torScXZ = lerp(0.68, 1.0, stage(tf, 0.26, 0.44));
    const torScY = lerp(0.55, 1.0, stage(tf, 0.46, 0.78));
    const torM = m4Mul(chM, m4TRS(torPos, torRx, torYaw, 0, [torScXZ, torScY, torScXZ]));

    const hp = clamp(sHeadPop, 0, 1);
    const headM = m4Mul(torM, m4TRS([REL.head_from_torso[0], REL.head_from_torso[1] + lerp(-0.32, 0, sHeadPop), REL.head_from_torso[2] + lerp(-0.08, 0, hp)], lerp(20, 0, hp), -st.aimBlend * 10 * mechaW, 0, lerp(0.45, 1.0, hp)));

    const armDep = clamp(sArmsDeploy, 0, 1);
    const armSc = lerp(0.05, 1.0, armDep);
    const armYComp = lerp(1.0 / Math.max(torScY, 0.50), 1.0, tu);
    const shLift = st.aimBlend * 16 * mechaW + st.recoil * 8.5;
    const shRPos = [REL.shoulder_r_from_torso[0] - 0.20*(1-tu), REL.shoulder_r_from_torso[1] - 0.30*(1-tu), REL.shoulder_r_from_torso[2] + 0.14*(1-tu)];
    const shLPos = [REL.shoulder_l_from_torso[0] + 0.20*(1-tu), REL.shoulder_l_from_torso[1] - 0.30*(1-tu), REL.shoulder_l_from_torso[2] + 0.14*(1-tu)];
    const shRM_a = m4Mul(torM, m4TRS(shRPos, 0, 0, lerp(-12, -shLift, tu), [armSc, armSc * armYComp, armSc]));
    const shLM_a = m4Mul(torM, m4TRS(shLPos, 0, 0, lerp(12, 6, tu), [armSc, armSc * armYComp, armSc]));

    const vibX = Math.sin(t * 95) * st.charge * 1.4;
    const uaRRx = lerp(-38, lerp(-14, -78, st.aimBlend), tu) + st.recoil * 18 + vibX;
    const uaLRx = lerp(-24, lerp(-10, -28, st.aimBlend), tu) - stride * 18;
    const uaRM = m4Mul(shRM_a, m4TRS(REL.upper_arm_r_from_sh_r, uaRRx, lerp(0, -10*st.aimBlend, tu), lerp(-8, lerp(-4, -8, st.aimBlend), tu)));
    const uaLM = m4Mul(shLM_a, m4TRS(REL.upper_arm_l_from_sh_l, uaLRx, 0, lerp(10, lerp(6, 14, st.aimBlend), tu)));
    const faRM = m4Mul(uaRM, m4TRS(REL.forearm_r_from_ua_r, lerp(-42, lerp(-24, -14, st.aimBlend), tu) + st.recoil * 12, 0, 0));
    const faLM = m4Mul(uaLM, m4TRS(REL.forearm_l_from_ua_l, lerp(-46, lerp(-26, -48, st.aimBlend), tu), 0, 0));

    if (tf >= 0.25) {
      list.push(["mecha_torso", torM, "mecha"]);
      if (sHeadPop > 0.05) list.push(["mecha_head", headM, "mecha"]);
      if (armDep > 0.04) {
        list.push(["mecha_shoulder_r", shRM_a, "mecha"], ["mecha_shoulder_l", shLM_a, "mecha"],
                  ["mecha_upper_arm_r", uaRM, "mecha"], ["mecha_upper_arm_l", uaLM, "mecha"],
                  ["mecha_forearm_r", faRM, "mecha"], ["mecha_forearm_l", faLM, "mecha"]);
      }
    }

    // 5. Real-Metal Weathered Gunmetal Twin-Barrel Rail Rifle
    const handWorld = m4Pt(faRM, [REL.hand_r_from_forearm_r[0], REL.hand_r_from_forearm_r[1] + 0.02, REL.hand_r_from_forearm_r[2] + 0.05]);
    const bellyWorld = m4Pt(chM, [-0.34, -0.22, 0.20]);
    const rPos = vLerp(bellyWorld, [handWorld[0], handWorld[1], handWorld[2] - st.recoil * 0.14], sRifleGrab);
    // Keep rifle barrel 100% level horizontal along +Z during firing (kick straight back, ZERO upward pitch bend!)
    const rRx = lerp(0, lerp(44, 0, st.aimBlend), tu);
    const rM = m4TRS(rPos, rRx, 0, 0, lerp(0.35, 1.0, sRifleGrab));
    if (sRifleGrab > 0.06) list.push(["rifle_v2", rM, "rifle"]);

    // Exhaust Markers for Supersonic Mach Shock Diamonds!
    const jetNozL = m4Pt(coreM, JNOZ_L);
    const jetNozR = m4Pt(coreM, JNOZ_R);
    const jetDir  = m4Dir(coreM, [0, 0, -1]);
    const ankNozL = m4Pt(shLM, [0.02, -0.78, -0.18]);
    const ankNozR = m4Pt(shRM, [-0.02, -0.78, -0.18]);
    const chBack  = m4Dir(chM, [0, 0, -1]);
    const vtolDir = vNorm([chBack[0]*0.44, -0.90 + chBack[1]*0.44, chBack[2]*0.44]);
    const muzzleWorld = m4Pt(rM, RIFLE_MUZZLE);

    return { list, muzzleWorld, jetNozL, jetNozR, jetDir, ankNozL, ankNozR, vtolDir };
  }

  let lastTs = performance.now();
  function frame(now) {
    requestAnimationFrame(frame);
    const rawDt = Math.min((now - lastTs) / 1000, 0.05);
    lastTs = now;
    const dt = rawDt * (st.slowMo ? 0.35 : 1.0);
    st.time += dt;

    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const cw = Math.max(2, Math.floor(canvas.clientWidth * dpr));
    const ch = Math.max(2, Math.floor(canvas.clientHeight * dpr));
    if (canvas.width !== cw || canvas.height !== ch) {
      canvas.width = cw; canvas.height = ch;
      gl.deleteFramebuffer(fboHd.fbo); gl.deleteTexture(fboHd.tex); gl.deleteRenderbuffer(fboHd.rbo);
      fboHd = createFbo(Math.min(cw, 1600), Math.min(ch, 900), gl.LINEAR);
    }

    const prevTf = st.tf;
    if (!st.manualScrub) {
      const diff = st.targetTf - st.tf;
      if (Math.abs(diff) > 0.002) st.tf += Math.sign(diff) * Math.min(Math.abs(diff), dt * 0.62);
      else st.tf = st.targetTf;
      tfSlider.value = String(Math.round(st.tf * 100));
    }
    if (prevTf < 0.96 && st.tf >= 0.96) st.landingSq = 0.85;
    st.landingSq = Math.max(0, st.landingSq - dt * 2.8);

    const pct = Math.round(st.tf * 100);
    document.getElementById("tfVal").textContent = pct + "%";
    document.getElementById("formBadge").textContent = (pct < 15 ? "JET " : (pct < 85 ? "GERWALK " : "MECHA ")) + pct + "%";

    let mx = (st.keys.KeyD || st.keys.ArrowRight ? 1 : 0) - (st.keys.KeyA || st.keys.ArrowLeft ? 1 : 0);
    let mz = (st.keys.KeyW || st.keys.ArrowUp ? 1 : 0) - (st.keys.KeyS || st.keys.ArrowDown ? 1 : 0);
    if (st.dashTimer >= 0) {
      st.dashTimer += dt;
      mx = Math.cos(st.dashTimer * Math.PI * 2) * -1.15;
      mz = 0.4;
      if (st.dashTimer > 1.0) st.dashTimer = -1;
    }
    st.velX = lerp(st.velX, mx, clamp(dt * 8, 0, 1));
    st.velZ = lerp(st.velZ, mz, clamp(dt * 8, 0, 1));
    st.posX = clamp(st.posX + st.velX * dt * 1.9, -1.8, 1.8);
    if (st.autoOrbit) st.yaw += dt * 0.65;

    let chargeU = 0, fireU = 0, blastU = 0;
    if (st.laserTimer >= 0) {
      st.laserTimer += dt;
      st.aimBlend = Math.min(1, st.aimBlend + dt * 6.5);
      if (st.laserTimer < 0.48) { chargeU = st.laserTimer / 0.48; st.charge = chargeU; st.recoil = 0; }
      else if (st.laserTimer < 1.85) {
        fireU = clamp((st.laserTimer - 0.48) / 0.90, 0, 1);
        blastU = clamp((st.laserTimer - 0.52) / 1.32, 0, 1);
        st.charge = 0;
        st.recoil = Math.exp(-(st.laserTimer - 0.48) * 6.0) * 0.95;
      }
      else if (st.laserTimer < 2.15) { st.recoil = Math.max(0, st.recoil - dt * 4); }
      else { st.laserTimer = -1; }
    } else {
      st.aimBlend = Math.max(0, st.aimBlend - dt * 3.0);
      st.recoil = Math.max(0, st.recoil - dt * 4.0);
      st.charge = 0;
    }

    const rigData = computeRigMatrices();
    const [coreCol, outerCol] = LASER_COLS[st.laserCol];
    const shake = fireU > 0.01 ? 0.05 * Math.sin(fireU * Math.PI) : (chargeU * 0.015);
    const combatF = st.aimBlend;
    const tgt = [st.posX - 0.18 * combatF, lerp(1.40, 1.38, st.tf), lerp(lerp(-0.20, 0.05, st.tf), 1.82, combatF)];
    const effDist = st.dist + combatF * 2.15;
    const effYaw = lerp(st.yaw, 1.24, combatF * 0.80);
    const cp = Math.cos(st.pitch);
    const eye = [
      tgt[0] + Math.sin(effYaw) * cp * effDist + Math.sin(st.time * 93) * shake,
      tgt[1] + Math.sin(st.pitch) * effDist + Math.cos(st.time * 117) * shake,
      tgt[2] + Math.cos(effYaw) * cp * effDist,
    ];
    const view = m4LookAt(eye, tgt, [0, 1, 0]);
    const proj = m4Persp(35, cw / ch, 0.08, 120);
    const vp = m4Mul(proj, view);

    // Project Twin Supersonic Mach Shock Diamond Nozzles onto 640x360 grid!
    function projNoz(pW, dW, pwr, wSc, forceOcc = -1) {
      if (pwr <= 0.05) return { noz: [0, 0, 0, 1], dir: [-1, 0], occ: 1 };
      const p0 = projectToGrid(vp, pW, NATIVE_W, NATIVE_H);
      const p1 = projectToGrid(vp, [pW[0]+dW[0]*1.15, pW[1]+dW[1]*1.15, pW[2]+dW[2]*1.15], NATIVE_W, NATIVE_H);
      if (!p0 || !p1) return { noz: [0, 0, 0, 1], dir: [-1, 0], occ: 1 };
      const dx = p1[0] - p0[0], dy = p1[1] - p0[1], dl = Math.hypot(dx, dy);
      const dir = dl > 0.5 ? [dx / dl, dy / dl] : [-0.85, 0.4];
      const fore = clamp((dl / 1.15) / 95.0, 0.42, 1.38);
      const toCam = vNorm([eye[0]-pW[0], eye[1]-pW[1], eye[2]-pW[2]]);
      const occ = forceOcc >= 0 ? forceOcc : (vDot(dW, toCam) < 0.15 ? 1.0 : 0.0);
      return { noz: [p0[0], p0[1], pwr * fore, wSc], dir, occ };
    }

    let n0 = { noz: [0,0,0,1], dir: [-1,0], occ: 1 }, n1 = { noz: [0,0,0,1], dir: [-1,0], occ: 1 };
    let abMid = [0, 1.4, -1.5], abGlow = 0.0;
    if (st.tf < 0.36) {
      n0 = projNoz(rigData.jetNozL, rigData.jetDir, 1.22, 1.05);
      n1 = projNoz(rigData.jetNozR, rigData.jetDir, 1.22, 1.05);
      abMid = vLerp(rigData.jetNozL, rigData.jetNozR, 0.5);
      abGlow = 1.15;
    } else if (st.tf < 0.82) {
      n0 = projNoz(rigData.ankNozL, rigData.vtolDir, 0.92, 0.82, 1.0);
      n1 = projNoz(rigData.ankNozR, rigData.vtolDir, 0.92, 0.82, 1.0);
      abMid = vLerp(rigData.ankNozL, rigData.ankNozR, 0.5);
      abGlow = 0.85;
    } else if (Math.hypot(st.velX, st.velZ) > 0.15) {
      n0 = projNoz(rigData.ankNozL, rigData.vtolDir, 0.78, 0.75, 1.0);
      n1 = projNoz(rigData.ankNozR, rigData.vtolDir, 0.78, 0.75, 1.0);
      abMid = vLerp(rigData.ankNozL, rigData.ankNozR, 0.5);
      abGlow = 0.75;
    }

    const beamPower = fireU > 0.01 ? 1.55 * Math.pow(Math.sin(fireU * Math.PI), 0.35) : chargeU * 1.4;
    const visorBoost = fireU > 0.01 ? 1.2 : chargeU * 1.3;

    function renderMechaPass(fbo, pxMode) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, fbo.fbo);
      gl.viewport(0, 0, fbo.w, fbo.h);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.disable(gl.BLEND);
      gl.useProgram(progMecha);
      gl.uniform1i(gl.getUniformLocation(progMecha, "u_albedo"), 0);
      gl.uniform1i(gl.getUniformLocation(progMecha, "u_normal"), 1);
      gl.uniform1i(gl.getUniformLocation(progMecha, "u_orm"), 2);
      gl.uniformMatrix4fv(gl.getUniformLocation(progMecha, "u_view"), false, view);
      gl.uniformMatrix4fv(gl.getUniformLocation(progMecha, "u_proj"), false, proj);
      gl.uniform1f(gl.getUniformLocation(progMecha, "u_pixel_mode"), pxMode);
      gl.uniform1i(gl.getUniformLocation(progMecha, "u_paint_mode"), st.paint);
      gl.uniform3fv(gl.getUniformLocation(progMecha, "u_cam_pos"), eye);
      gl.uniform3fv(gl.getUniformLocation(progMecha, "u_beam_pos"), rigData.muzzleWorld);
      gl.uniform3fv(gl.getUniformLocation(progMecha, "u_beam_col"), outerCol);
      gl.uniform1f(gl.getUniformLocation(progMecha, "u_beam_power"), beamPower);
      gl.uniform1f(gl.getUniformLocation(progMecha, "u_visor_boost"), visorBoost);
      gl.uniform3fv(gl.getUniformLocation(progMecha, "u_ab_pos"), abMid);
      gl.uniform1f(gl.getUniformLocation(progMecha, "u_ab_glow"), abGlow);

      const uModel = gl.getUniformLocation(progMecha, "u_model");
      const uNStr = gl.getUniformLocation(progMecha, "u_normal_str");
      let activeMat = "";
      for (const [name, mat, mKey] of rigData.list) {
        const m = meshes[name]; if (!m) continue;
        if (mKey !== activeMat) {
          activeMat = mKey;
          const pm = pbrMats[mKey];
          gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, pm.albedo);
          gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, pm.normal);
          gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, pm.orm);
          gl.uniform1f(uNStr, pm.nStr);
        }
        gl.uniformMatrix4fv(uModel, false, mat);
        gl.bindVertexArray(m.vao);
        gl.drawElements(gl.TRIANGLES, m.count, gl.UNSIGNED_INT, 0);
      }
    }

    renderMechaPass(fboPix, 1.0);
    if (!st.pixelOn || st.wipe < 0.995) renderMechaPass(fboHd, 0.0);

    // Outline-Free Sakuga Mega-Plasma Beam + Charge Vortex + Target Drone Shatter + Giant Fireball Explosion!
    gl.bindFramebuffer(gl.FRAMEBUFFER, fboVfx.fbo);
    gl.viewport(0, 0, fboVfx.w, fboVfx.h);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE);
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);

    const targetPt = [rigData.muzzleWorld[0], rigData.muzzleWorld[1], rigData.muzzleWorld[2] + 2.95];

    // Draw Armored Sci-Fi Target Drone before detonation + 12 Shattering Burning Debris Shards after detonation!
    gl.useProgram(progVfx);
    gl.uniformMatrix4fv(gl.getUniformLocation(progVfx, "u_view"), false, view);
    gl.uniformMatrix4fv(gl.getUniformLocation(progVfx, "u_proj"), false, proj);
    gl.uniform3fv(gl.getUniformLocation(progVfx, "u_cam_pos"), eye);
    gl.uniform1f(gl.getUniformLocation(progVfx, "u_time"), st.time);
    const uVMod = gl.getUniformLocation(progVfx, "u_model");
    const uVC = gl.getUniformLocation(progVfx, "u_core_col");
    const uVO = gl.getUniformLocation(progVfx, "u_outer_col");
    const uVI = gl.getUniformLocation(progVfx, "u_intensity");
    const uVP = gl.getUniformLocation(progVfx, "u_pulse");
    function drawVfx(mesh, mat, cc, oc, inten, pulse) {
      gl.uniformMatrix4fv(uVMod, false, mat);
      gl.uniform3fv(uVC, cc); gl.uniform3fv(uVO, oc);
      gl.uniform1f(uVI, inten); gl.uniform1f(uVP, pulse);
      gl.bindVertexArray(mesh.vao);
      gl.drawElements(gl.TRIANGLES, mesh.count, gl.UNSIGNED_INT, 0);
    }
    if (st.laserTimer >= 0 && blastU < 0.14) {
      const jit = blastU > 0.01 ? Math.sin(st.time * 160) * 0.09 : 0;
      const dp = [targetPt[0] + jit, targetPt[1] - jit * 0.7, targetPt[2]];
      const isFlash = blastU > 0.01;
      drawVfx(meshSphere, m4TRS(dp, 0, st.time * 75, 0, [0.34, 0.28, 0.34]), isFlash ? [1.6,1.8,2.0] : [0.35,0.42,0.52], isFlash ? [1.4,1.6,1.8] : [0.16,0.20,0.28], 1.0, 4);
      drawVfx(meshSphere, m4TRS(dp, 72, st.time * 95, 18, [0.56, 0.05, 0.56]), [1.0, 0.35, 0.22], [1.0, 0.16, 0.12], 1.05, 12);
    }
    if (blastU >= 0.12 && blastU < 0.98) {
      const dtSh = (blastU - 0.12) * 1.15;
      const scSh = clamp(1.0 - Math.max(0, (blastU - 0.55) / 0.43), 0.05, 1.0);
      SHARD_DIRS.forEach((v, i) => {
        const sp = [targetPt[0] + v[0]*2.1*dtSh, targetPt[1] + v[1]*2.1*dtSh - 2.9*dtSh*dtSh, targetPt[2] + v[2]*2.1*dtSh];
        const em = i >= 6;
        drawVfx(meshSphere, m4TRS(sp, i*40 + dtSh*280, i*25, dtSh*240, em ? 0.055*scSh : 0.09*scSh), em ? [1.2,0.85,0.25] : [0.45,0.52,0.62], em ? [1.0,0.32,0.08] : [0.22,0.26,0.34], 1.0, 16);
      });
    }

    // Draw Real Sakuga Flipbook VFX Ribbons & Billboards (Charge Vortex -> 2-Layer Plasma Beam -> Giant Fireball Explosion!)
    gl.useProgram(progFlip);
    gl.uniformMatrix4fv(gl.getUniformLocation(progFlip, "u_view"), false, view);
    gl.uniformMatrix4fv(gl.getUniformLocation(progFlip, "u_proj"), false, proj);
    gl.uniform1i(gl.getUniformLocation(progFlip, "u_sheet"), 0);
    const uFM = gl.getUniformLocation(progFlip, "u_model");
    const uFG = gl.getUniformLocation(progFlip, "u_grid");
    const uFF = gl.getUniformLocation(progFlip, "u_frame");
    const uFT = gl.getUniformLocation(progFlip, "u_tint");
    const uFI = gl.getUniformLocation(progFlip, "u_inten");
    function drawFlip(tex, cols, rows, fIdx, mat, tint, inten) {
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.uniformMatrix4fv(uFM, false, mat);
      gl.uniform2f(uFG, cols, rows);
      gl.uniform1f(uFF, fIdx);
      gl.uniform3fv(uFT, tint);
      gl.uniform1f(uFI, inten);
      gl.bindVertexArray(meshQuad.vao);
      gl.drawElements(gl.TRIANGLES, meshQuad.count, gl.UNSIGNED_INT, 0);
    }

    // Recolor Sakuga beam cleanly to match user's chosen Plasma Laser Color swatch!
    const beamTint = st.laserCol === 0 ? [0.42, 0.96, 1.15] : [outerCol[0]*1.1 + 0.25, outerCol[1]*1.1 + 0.25, outerCol[2]*1.1 + 0.25];
    if (chargeU > 0.01 && fireU <= 0.01) {
      drawFlip(vfxTex.charge, 8, 8, Math.min(59, Math.floor(chargeU * 59)), m4Billboard(rigData.muzzleWorld, 1.85, 1.85, eye), beamTint, 1.25);
    }
    if (fireU > 0.01 && fireU < 0.99) {
      const pulseH = 0.94 + 0.12 * Math.sin(st.time * 68);
      const bStart = [rigData.muzzleWorld[0], rigData.muzzleWorld[1], rigData.muzzleWorld[2] - 0.16];
      const bEnd   = [targetPt[0], targetPt[1], targetPt[2] + 0.12];
      drawFlip(vfxTex.beam, 4, 8, Math.min(31, Math.floor(fireU * 31)), m4Ribbon(bStart, bEnd, 1.52 * pulseH, eye), beamTint, 1.05);
      drawFlip(vfxTex.lightning, 4, 8, Math.floor(st.time * 42) % 32, m4Ribbon(bStart, bEnd, 1.45 * pulseH, eye), beamTint, 1.25);
    }
    if (blastU > 0.04 && blastU < 0.99) {
      const eFrame = Math.min(55, Math.floor(((blastU - 0.04) / 0.95) * 55));
      drawFlip(vfxTex.expl, 8, 7, eFrame, m4Billboard([targetPt[0], targetPt[1] + 0.08, targetPt[2]], 3.15, 3.15, eye), [1.08, 1.04, 1.0], 1.18);
    }

    // Master Screen Composite (640x360 Pixel + Mach Shock Diamonds + 1px Indigo Contour + Live Split Wipe!)
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, cw, ch);
    gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND);
    gl.useProgram(progPost);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, fboPix.tex);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, fboVfx.tex);
    gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, fboHd.tex);
    gl.uniform1i(gl.getUniformLocation(progPost, "u_pix_mecha"), 0);
    gl.uniform1i(gl.getUniformLocation(progPost, "u_pix_vfx"), 1);
    gl.uniform1i(gl.getUniformLocation(progPost, "u_hd_mecha"), 2);
    gl.uniform2f(gl.getUniformLocation(progPost, "u_grid"), NATIVE_W, NATIVE_H);
    gl.uniform4fv(gl.getUniformLocation(progPost, "u_noz0"), n0.noz);
    gl.uniform4fv(gl.getUniformLocation(progPost, "u_noz1"), n1.noz);
    gl.uniform2fv(gl.getUniformLocation(progPost, "u_dir0"), n0.dir);
    gl.uniform2fv(gl.getUniformLocation(progPost, "u_dir1"), n1.dir);
    gl.uniform2f(gl.getUniformLocation(progPost, "u_occ"), n0.occ, n1.occ);
    gl.uniform1f(gl.getUniformLocation(progPost, "u_time"), st.time);
    gl.uniform1f(gl.getUniformLocation(progPost, "u_speed"), lerp(2.2, 0.3, st.tf));
    gl.uniform1f(gl.getUniformLocation(progPost, "u_yaw"), st.yaw);
    gl.uniform1f(gl.getUniformLocation(progPost, "u_pitch"), st.pitch);
    gl.uniform1f(gl.getUniformLocation(progPost, "u_wipe"), st.wipe);
    gl.uniform1f(gl.getUniformLocation(progPost, "u_pixel_on"), st.pixelOn ? 1.0 : 0.0);
    gl.uniform1f(gl.getUniformLocation(progPost, "u_outline_on"), st.outlineOn ? 1.0 : 0.0);
    gl.uniform1f(gl.getUniformLocation(progPost, "u_flash"), fireU > 0.01 ? 0.45 * Math.sin(fireU * Math.PI) : 0.0);
    gl.uniform3fv(gl.getUniformLocation(progPost, "u_beam_col"), outerCol);
    gl.bindVertexArray(quadVao);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  requestAnimationFrame(frame);
})();
</script>
</body>
</html>
"""


def main():
    payload = build_payload()
    blob = json.dumps(payload, separators=(",", ":"))
    html = HTML_TEMPLATE.replace("__PAYLOAD_JSON__", blob)
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Built V2 Real-Metal WebGL2 Valkyrie Lab -> {OUT_HTML} ({os.path.getsize(OUT_HTML)/1024/1024:.2f} MB)")


if __name__ == "__main__":
    main()
