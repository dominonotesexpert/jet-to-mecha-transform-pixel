# Nano Banana 3 (`gemini-nano-banana-3`) Mechanical Design Prompts

Locking real aerospace metal surface detailing and exact 5-step folding kinematics **before** generating 3D meshes in Tripo Studio eliminates broken wing proportions, dangling arms, and muddy clay materials.

Use the prompts below in order (passing each previous sheet as an image reference to lock livery, panel seams, and proportions).

---

## Prompt 1 — Real-Metal Aerospace Variable Fighter Jet (Hero Reference Sheet)

```text
Professional Bandai Metal Build / Macross VF-1 + F-14 Tomcat aerospace industrial design reference sheet on dark slate blueprint background. 3 views: hero 3/4 dynamic angle, top orthographic view, and side profile view of a supersonic variable fighter jet. Real brushed pearl-white titanium alloy fuselage with crisp recessed panel lines, machined rivets, subtle weathering, royal cobalt-blue air intake shoulders, twin crimson-red dorsal stripes and crimson vertical tail-fin tips, dark charcoal gunmetal anti-glare radome nose mask, glossy dark smoked-teal bubble cockpit canopy, twin variable-sweep wings, and twin heat-blued vector exhaust nozzles with supersonic blue-violet Mach shock diamond afterburners. Ultra-crisp hard-surface mecha engineering illustration, realistic specular metal sheen, zero plastic toy look, 16:9 widescreen.
```

## Prompt 2 — Matching Real-Metal Battroid Mecha (Pass Prompt 1 as Reference)

```text
Using the exact same aircraft livery, brushed pearl-white titanium armor plates, royal cobalt-blue intake shoulder pauldrons, crimson-red twin stripes and tail-fin tips, glossy dark-teal cockpit chest canopy, and dark charcoal gunmetal inner frame from the reference fighter jet: create a Bandai Metal Build industrial mecha design turnaround sheet (hero 3/4 front pose holding a dark gunmetal twin-barrel electromagnetic rail rifle with glowing cyan coils, plus clean front orthographic and rear orthographic views) on a dark slate grid background. The fighter jet swept wings and twin crimson-tipped tail fins fold cleanly into a symmetrical V-wing backpack; cockpit canopy sits flush in the center chest; mechanical head has a sleek dual-antenna crest and glowing cyan optical visor; heavy articulated armored legs with recessed thrusters. Hard-surface metallic shading, crisp panel seams, 16:9 widescreen.
```

## Prompt 3 — 5-Step Rigid Transformation Blueprint (`01 Jet → 05 Battroid`, Pass Prompts 1 & 2 as Reference)

```text
Technical 5-step mechanical transformation sequence chart arranged horizontally from left to right labeled 01, 02, 03, 04, 05 on a dark blueprint grid, matching the exact real-metal pearl-white titanium, royal cobalt-blue, crimson-stripe, and gunmetal fighter jet and mecha references:
01: Sleek intact F-14 fighter jet in flight (zero dangling parts underneath).
02: Belly bay unlatches as articulated mecha legs hinge downward beneath the fuselage.
03: Classic Macross Gerwalk VTOL hover mode with intact fighter jet upper hull, reverse-knee bird-stance legs with downward ankle thrusters, and arms deploying beneath wing roots holding the rail rifle.
04: Radome nose folds 158 degrees downward into the chest spine while the torso swings upright and swept wings pivot onto the back.
05: Full upright heroic Battroid mecha with head popped up, symmetrical swept V-wing backpack, twin crimson tail fins standing behind shoulders, holding the rail rifle ready.
Crisp mechanical hinge diagrams, real brushed-metal shading, 16:9 widescreen.
```

## Prompt 4 — Clean Flame-Free Orthographic Inputs for Tripo Studio HD v3.5

Before calling Tripo Studio (`image_to_model` / `multiview_to_model` with `detailed` geometry, 4K PBR textures, and `delight=true`), generate clean neutral-studio orthographic shots **with ZERO afterburner flames, ZERO text labels, and ZERO ground shadows** so Tripo builds clean watertight 3D geometry:

- **Fighter Jet (clean studio)**: Same brushed-titanium F-14 jet from Prompt 1 in neutral bright studio lighting on a solid neutral grey backdrop, **engines OFF (no flames or smoke)**, level landing gear stowed, sharp symmetrical 3/4 view.
- **Battroid Mecha (A-pose clean studio)**: Same Battroid mecha from Prompt 2 in a symmetrical standing A-pose on a solid neutral grey backdrop, **without handheld weapon or back wingpack** (wings come directly from the sliced F-14 mesh!), crisp studio lighting so Tripo `segment` + `complete` cleanly splits all 13–17 watertight limbs.
- **Twin-Barrel Rail Rifle (clean side/3-4 studio)**: Dedicated isolated dark charcoal gunmetal twin-barrel electromagnetic plasma rifle with glowing cyan energy coils on a solid neutral grey backdrop.
