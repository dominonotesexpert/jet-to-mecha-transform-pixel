# Real-Metal F-14 Fighter Jet → Battroid Mecha 5-Step Transformation & 640×360 Pixel Art Pipeline (Godot 4.7 + WebGL2)

A complete, real-time 60 FPS pipeline that transforms a **brushed-titanium F-14 variable fighter jet** through a **5-step mechanical transformation (`01 Jet → 02 Belly Unlatch → 03 Gerwalk VTOL Hover → 04 Nose Fold & Wing Sweep → 05 Battroid Mecha`)**, performs an ankle-thruster hover-dash, fires a **razor-straight 3-layer Sakuga mega-plasma laser cannon** that shatters an armored target drone into burning debris inside a **4-layer anime fireball explosion**, and renders at crisp `640×360` pixel resolution (`3×` integer scale to `1080p`) — complete with a **zero-install single-file WebGL2 browser playground**.

**[Play Live Interactive WebGL2 Lab in Your Browser](https://dominonotesexpert.github.io/jet-to-mecha-transform-pixel/)** *(or double-click `index.html` locally — zero build, zero CDN, works 100% offline)*

![3 Static 2D Blueprints to 60 FPS Transforming Pixel Mecha & Straight Sakuga Laser](docs/hook_18s_cover.jpg)

## 18-Second Instant-Clarity Showcase (Left 2D Blueprints → Right Live 60 FPS Action)

![18-Second Hook Showcase 6-Panel Strip](docs/hook_18s_verify_strip.jpg)

| 3 Static 2D Inputs → Live Step 03 Gerwalk Hover | Original 22s 1080p60 F-14 Mach Hero Frame |
|---|---|
| ![Gerwalk Sync Highlight](docs/hook_18s_gerwalk.jpg) | ![Real-Metal 640x360 Pixel F-14 Valkyrie](preview.jpg) |

## Full 22-Second 4-Act Showcase Verification Strip

![6-Frame Pipeline Showcase Strip](docs/verify_strip.jpg)

1. **Act 1 (`00:00–00:05`)**: Real-metal 4K PBR F-14 cruise with live `3D PBR ◀▶ 640×360 Pixel` split wipe and twin 6-stage supersonic Mach shock diamond afterburners.
2. **Act 2 (`00:05–00:11`)**: Full 5-step rigid transformation (`01 Jet → 03 Gerwalk Ankle VTOL → 05 Battroid Lock-In`) + `0.35×` slow-motion mechanical joint replay.
3. **Act 3 (`00:11–00:16`)**: Hover-dash strafe, whirling Sakuga charge vortex, coaxial 3-layer mega-plasma laser cannon blast, armored drone hit-flash shatter into 14 flying shards, and 4-layer anime fireball + mushroom smoke explosion.
4. **Act 4 (`00:16–00:22`)**: Real-time PBR metal livery switching (Titanium VF-1 / Stealth Gold / Crimson Ace), 50% split-screen lab, and reverse transformation flyout.

---

## Stage-by-Stage Production Pipeline

### 1. Concept & Folding Kinematics Lock — Nano Banana 3 (`prompts/NB3_PROMPTS.md`)
Prompting a 3D generator directly with *"transforming jet mecha"* produces warped wings, dangling belly arms, and muddy clay surfaces. Instead, we locked **3 aerospace metal blueprints** first in Nano Banana 3:

| F-14 Fighter Jet Reference | Battroid Mecha Reference | 5-Step Folding Sequence |
|---|---|---|
| ![Jet Concept](docs/concept_jet.jpg) | ![Mecha Concept](docs/concept_mecha.jpg) | ![5-Step Transform](docs/concept_5steps.jpg) |

### 2. 4K PBR Segmented Assets — Tripo Studio HD v3.5 + Blender (`scripts/slice_metal_jet_v2.py`, `scripts/assemble_metal_mecha_v2.py`)
- Clean flame-free studio views were converted in Tripo Studio HD v3.5 (`detailed` geometry + 4K BaseColor/Normal/ORM maps + `delight=true`).
- Tripo semantic segmentation + watertight mesh completion split the Battroid mecha into cleanly capped limbs (`13` rigid mecha parts normalized in Blender with exact relative pivot JSON `godot_project/assets/v2/mecha_v2_meta.json`).
- Blender cleanly sliced the F-14 airframe along symmetry planes into **6 rigid aerospace modules** (`jet_v2_core`, `jet_v2_nose`, `jet_v2_wing_l/r`, `jet_v2_tail_l/r`) plus the intact jet mesh (`jet_v2_intact`) and standalone twin-barrel rail rifle (`rifle_v2`) — forming a **20-joint rigid hierarchy** driven by one master timeline parameter `tf ∈ [0.0, 1.0]` with 10 overlapping eased sub-curves and mechanical overshoot.

### 3. Hard-Won Visual Pitfalls We Solved (Proven Fixes)

1. **Pitfall #1 — Grey `白模` (White-Model) Color Washout in Godot `gl_compatibility` + WebGL2**
   - *Cause*: Applying manual `pow(albedo, 2.2)` inside an unshaded `SubViewport` crushed dark gunmetal and cobalt blue while adding high linear blue-grey environment specular before `pow(lit, 1/2.2)`, washing out vivid painted metal into flat pale grey.
   - *Fix (`godot_project/shaders/mecha_metal_pbr.gdshader`)*: Compute brushed-metal aerospace shading directly in perceptual display-sRGB space using real tangent-space Normal maps (`panel seams & rivets`) and ORM roughness/metallic channels, weighting studio softbox sheen by surface luma so **dark charcoal gunmetal stays deep dark metal**, **pearl-white titanium gleams**, and **royal cobalt shoulders & crimson stripes stay vivid**.

2. **Pitfall #2 — Bent / Split Dual-Streak Laser Beams**
   - *Cause*: Hardcoding target drone height (`Y=1.48`) below muzzle height (`Y≈1.66`) bent the beam ~10° downward out of a horizontal barrel; firing recoil pitched the rifle upward `-6°`; and `pfx_cyan_beam.png` had its sprite beam centerline shifted `+9.31%` vertically and flipped horizontally relative to `sakuga_beam_cyan.png`.
   - *Fix (`valkyrie_rig.gd`, `main_controller.gd`, `sakuga_flipbook_3d.gdshader`)*: Lock firing recoil strictly along `-Z` (zero upward pitch), lock the beam & target drone directly on the rifle barrel's exact `+Z` forward ray, set `cam_offset = 0.0` across all 3 beam ribbons ordered via `render_priority = 11, 12, 13`, and apply `flip_x = 1.0` + exact measured `offset_v = 0.0931` so all 3 beam layers fuse onto one razor-straight coaxial core.

3. **Pitfall #3 — Ugly Geometric Cone Afterburners & Plastic Cylinder Lasers**
   - *Fix (`pixel_post_v2_mach.gdshader`)*: Project 3D nozzle coordinates and thrust vectors directly onto the `640×360` pixel grid to synthesize electric blue-violet supersonic shear sheaths with **6 standing X-wave orange-gold/white Mach shock diamonds** and automatic hull occlusion (reused for both F-14 cruise and Gerwalk downward ankle VTOL jets).
   - *Fix (`sakuga_flipbook_3d.gdshader` + `prep_sakuga_vfx.py`)*: Render real **KanaWorks Sakuga VFX** + **patch-gg/pixelfx** flipbook ribbons & billboards inside an outline-free VFX `SubViewport` (charge vortex, 3-layer mega-plasma cannon, 14 shattering 3D shards, crit flare, plasma dome, anime fireball & rolling pixel smoke).

---

## Interactive Controls

### WebGL2 Browser Playground (`index.html`)
Open **[https://dominonotesexpert.github.io/jet-to-mecha-transform-pixel/](https://dominonotesexpert.github.io/jet-to-mecha-transform-pixel/)** or double-click `index.html`:
- **Mode Buttons / Keys**: `1 · F-14 Jet` / `2 · Gerwalk` (`G`) / `3 · Battroid Mecha` (`T`) or scrub the `0%–100%` Transform slider
- **Combat & Flight**: `WASD` fly / strafe, `E` hover-dash, `Space` or `FIRE LASER [Space]` for charge vortex → straight mega-plasma cannon → fireball explosion (with automatic cinematic framing)
- **Mecha Design Studio**: Live Wing Sweep & Wing Span sliders, **4 PBR Metal Liveries** (`Titanium VF-1`, `Stealth Gold`, `Crimson Ace`, `Naval Tactical`), **4 Plasma Laser Colors**, `0.35× Slow-Mo`, procedural WebAudio SFX toggle
- **Pixel Lab Controls**: `640×360 Pixel` toggle, `1px Outline` toggle, `Auto-Orbit`, `3D ◀▶ Pixel Wipe` split slider, Drag Orbit & Scroll Zoom

### Godot 4.7 Project (`godot_project/`)
Open `godot_project/project.godot` in Godot 4.3+ (verified on Godot 4.7.2 `gl_compatibility` / OpenGL 4.1) and run `scenes/main.tscn`:
- `T`: Toggle Fighter Jet ↔ Battroid Mecha
- `G`: Lock into Step 03 Gerwalk VTOL Hover
- `WASD`: Fly / Strafe with dynamic bank roll & ankle thrusters
- `Space`: Charge & fire 3-layer Sakuga mega-plasma laser cannon at target drone
- `P`: Cycle Pixel Art / 50% Split Wipe / Raw 3D PBR
- `C`: Cycle 4 PBR Metal Liveries
- `V`: Toggle Mecha Back-Wing Sweep Style
- `X`: Toggle `0.35×` Slow-Mo
- **CLI QA & Render Modes**:
  ```bash
  # Capture 8 verification key poses (frames/qa_v2/qa_01.png .. qa_08.png)
  godot --path godot_project --rendering-method gl_compatibility --resolution 1280x720 --quit-after 80 -- --qa

  # Render full 22.00s 60fps raw showcase frames
  godot --path godot_project --rendering-method gl_compatibility --resolution 1280x720 --quit-after 1450 -- --render --out=frames/raw.rgb

  # Render the 18.00s Option-A Hook video (Left 3x 2D Blueprint Cards -> Right Live 60 FPS Action -> Full-Screen Expansion)
  godot --path godot_project --rendering-method gl_compatibility --resolution 1280x720 --quit-after 1200 -- --hook-18s --out=frames/hook18_raw.rgb
  python3 scripts/generate_hook18_sfx.py
  python3 scripts/compose_hook_18s.py
  ```

---

## Repository Layout

- `index.html` — Self-contained offline-ready single-file WebGL2 Interactive Lab (`7.1 MB`, zero external dependencies)
- `godot_project/` — Complete runnable Godot 4.7 project (`project.godot`, `scenes/main.tscn`, `scripts/main_controller.gd`, `scripts/valkyrie_rig.gd`, all 4 active `.gdshader` shaders, 20 normalized 4K PBR GLB parts & maps in `assets/v2/`, and active Sakuga/PixelFX flipbooks in `assets/vfx/`)
- `scripts/` — Full pipeline automation scripts (`slice_metal_jet_v2.py`, `assemble_metal_mecha_v2.py`, `prep_sakuga_vfx.py`, `build_web_playground.py`, `generate_sfx.py`, `generate_hook18_sfx.py`, `compose_hook_18s.py`)
- `prompts/NB3_PROMPTS.md` — Copy-paste Nano Banana 3 prompts for designing your own transforming real-metal jet & mecha
- `preview.jpg` & `docs/` — 1080p hero covers, 18s Option-A hook previews & strip, 22s 6-panel verification strip, and Nano Banana 3 concept blueprints
- `requirements.txt` — Minimal Python dependency (`pillow`) for rebuilding the WebGL2 bundle or VFX sheets

## Credits & Open-Source VFX Attributions
- **Sakuga Anime VFX Flipbooks**: Adapted from [KanaWorks Sakuga VFX](https://github.com/kanaworksai-hue/kanaworks-sakuga-vfx)
- **Pixel Explosion & Beam Effects**: Adapted from [patch-gg/pixelfx](https://github.com/patch-gg/pixelfx)
