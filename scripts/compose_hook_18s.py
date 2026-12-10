#!/usr/bin/env python3
"""Composite Option-A 18.00s 1080p60 Viral-Hook Showcase Video (NON-DESTRUCTIVE).

Inputs:
  - frames/hook18_raw.rgb (+ .meta) rendered by Godot -- --hook-18s
  - assets/design_v2/design_v2_01_fighter_jet_metal.jpg
  - assets/design_v2/design_v2_02_mecha_metal.jpg
  - assets/design_v2/design_v2_03_transform_5steps.jpg
  - assets/showcase_hook_18s_sfx.wav

Outputs (ALL NEW — ZERO OVERWRITE of existing showcase MP4 / cover / posts):
  - valkyrie-transform-pixel-hook-18s.mp4
  - valkyrie-transform-pixel-hook-cover.jpg
  - frames/hook_cover_gerwalk.jpg
  - frames/hook_cover_laser.jpg
  - frames/hook_18s_verify_strip.jpg
"""

import math
import os
import shutil
import subprocess
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_PATH = os.path.join(ROOT, "frames", "hook18_raw.rgb")
META_PATH = RAW_PATH + ".meta"
SFX_PATH = os.path.join(ROOT, "assets", "showcase_hook_18s_sfx.wav")
OUT_MP4 = os.path.join(ROOT, "valkyrie-transform-pixel-hook-18s.mp4")
OUT_COVER = os.path.join(ROOT, "valkyrie-transform-pixel-hook-cover.jpg")
OUT_STRIP = os.path.join(ROOT, "frames", "hook_18s_verify_strip.jpg")

W, H = 1920, 1080
FPS = 60.0
TOTAL_FRAMES = 1080

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_MONO = "/System/Library/Fonts/SFNSMono.ttf"
if not os.path.exists(FONT_BOLD):
    FONT_BOLD = "/System/Library/Fonts/Helvetica.ttc"
if not os.path.exists(FONT_MONO):
    FONT_MONO = FONT_BOLD


def smoothstep(edge0, edge1, x):
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    u = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return u * u * (3.0 - 2.0 * u)


def fit_crop(img, crop_frac, target_w, target_h, fill_cover=True):
    iw, ih = img.size
    x0 = int(iw * crop_frac[0])
    y0 = int(ih * crop_frac[1])
    x1 = int(iw * crop_frac[2])
    y1 = int(ih * crop_frac[3])
    sub = img.crop((x0, y0, x1, y1))
    sw, sh = sub.size
    if fill_cover:
        scale = max(target_w / sw, target_h / sh)
        nw, nh = max(1, int(sw * scale)), max(1, int(sh * scale))
        res = sub.resize((nw, nh), Image.Resampling.LANCZOS)
        ox = (nw - target_w) // 2
        oy = (nh - target_h) // 2
        return res.crop((ox, oy, ox + target_w, oy + target_h))
    scale = min(target_w / sw, target_h / sh)
    nw, nh = max(1, int(sw * scale)), max(1, int(sh * scale))
    res = sub.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (target_w, target_h), (15, 25, 38))
    canvas.paste(res, ((target_w - nw) // 2, (target_h - nh) // 2))
    return canvas


def build_static_left_panel():
    """Pre-render the crisp 1080p left 2D Blueprint Input Column once (RGBA, 540x950)."""
    pw, ph = 500, 944
    panel = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(panel)

    # Outer sleek aerospace dark-glass frame
    d.rounded_rectangle((0, 0, pw - 1, ph - 1), radius=16, fill=(7, 14, 29, 232), outline=(44, 206, 250, 225), width=3)

    # Header bar
    f_hdr = ImageFont.truetype(FONT_MONO, 19)
    f_lbl = ImageFont.truetype(FONT_BOLD, 18)
    f_num = ImageFont.truetype(FONT_BOLD, 17)
    d.text((22, 16), "STATIC 2D INPUTS · NANO BANANA 3", font=f_hdr, fill=(92, 226, 255, 255))
    d.line((20, 48, pw - 20, 48), fill=(44, 150, 195, 140), width=2)

    def _pick_img(primary_rel, fallback_rel):
        p1 = os.path.join(ROOT, primary_rel)
        return Image.open(p1 if os.path.exists(p1) else os.path.join(ROOT, fallback_rel)).convert("RGB")

    img_jet = _pick_img(os.path.join("assets", "design_v2", "design_v2_01_fighter_jet_metal.jpg"), os.path.join("docs", "concept_jet.jpg"))
    img_mec = _pick_img(os.path.join("assets", "design_v2", "design_v2_02_mecha_metal.jpg"), os.path.join("docs", "concept_mecha.jpg"))
    img_5st = _pick_img(os.path.join("assets", "design_v2", "design_v2_03_transform_5steps.jpg"), os.path.join("docs", "concept_5steps.jpg"))

    # Tight hero crops so every card fills edge-to-edge BIG & unmistakable even on mobile feed!
    cards = [
        ("1", "2D FIGHTER JET", fit_crop(img_jet, (0.01, 0.10, 0.56, 0.89), 452, 268, True), 62),
        ("2", "2D BATTROID MECHA", fit_crop(img_mec, (0.02, 0.02, 0.55, 0.98), 452, 268, False), 352),
        ("3", "5-STEP FOLD BLUEPRINT", fit_crop(img_5st, (0.01, 0.16, 0.99, 0.80), 452, 268, False), 642),
    ]

    card_boxes = []
    for num, title, cimg, cy in cards:
        cx, cw, ch = 22, 456, 276
        # Card background & clipped image
        d.rounded_rectangle((cx, cy, cx + cw, cy + ch), radius=10, fill=(14, 23, 36, 255), outline=(56, 120, 155, 210), width=2)
        panel.paste(cimg.convert("RGBA"), (cx + 2, cy + 4))
        # Dynamically sized crisp dark pill tag badge (ZERO text overflow!)
        tw = d.textbbox((0, 0), title, font=f_lbl)[2]
        tag_w = max(210, tw + 64)
        d.rounded_rectangle((cx + 8, cy + 8, cx + 8 + tag_w, cy + 40), radius=7, fill=(6, 13, 27, 224), outline=(56, 215, 255, 195), width=1)
        d.ellipse((cx + 15, cy + 12, cx + 37, cy + 34), fill=(48, 218, 255, 255))
        d.text((cx + 21, cy + 14), num, font=f_num, fill=(5, 14, 28, 255))
        d.text((cx + 46, cy + 14), title, font=f_lbl, fill=(238, 248, 255, 255))
        card_boxes.append((cx, cy, cx + cw, cy + ch))

    return panel, card_boxes


def build_top_formula_bar():
    """Pre-render crisp phone-readable top formula pill for the 0-4.5s Hook Act."""
    f_big = ImageFont.truetype(FONT_BOLD, 30)
    f_arr = ImageFont.truetype(FONT_BOLD, 32)
    segments = [
        ("3 STATIC 2D IMAGES", (244, 250, 255, 255)),
        ("  →  ", (56, 224, 255, 255)),
        ("TRIPO 3D RIG", (244, 250, 255, 255)),
        ("  →  ", (56, 224, 255, 255)),
        ("60 FPS PIXEL MECHA", (112, 242, 255, 255)),
    ]
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tw = 0
    widths = []
    for txt, _ in segments:
        f = f_arr if "→" in txt else f_big
        bb = tmp.textbbox((0, 0), txt, font=f)
        w = bb[2] - bb[0]
        widths.append((w, f))
        tw += w

    pad_x, pad_y = 34, 14
    bw = tw + pad_x * 2
    bh = 64
    bar = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(bar)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=14, fill=(7, 15, 32, 232), outline=(56, 218, 255, 235), width=3)
    x = pad_x
    for (txt, col), (w, f) in zip(segments, widths):
        d.text((x, 15), txt, font=f, fill=col)
        x += w
    return bar


def build_act_pill(title, sub):
    f_t = ImageFont.truetype(FONT_BOLD, 25)
    f_s = ImageFont.truetype(FONT_MONO, 16)
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    w1 = tmp.textbbox((0, 0), title, font=f_t)[2]
    w2 = tmp.textbbox((0, 0), sub, font=f_s)[2]
    bw = max(w1, w2) + 42
    bh = 74
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=12, fill=(7, 14, 30, 214), outline=(52, 212, 255, 210), width=2)
    d.text((20, 11), title, font=f_t, fill=(242, 250, 255, 255))
    d.text((20, 43), sub, font=f_s, fill=(100, 224, 255, 255))
    return im


def build_end_cta():
    f_t = ImageFont.truetype(FONT_BOLD, 28)
    f_s = ImageFont.truetype(FONT_MONO, 18)
    t1 = "PLAY LIVE IN BROWSER · ZERO INSTALL"
    t2 = "GITHUB REPO + WEBGL2 DEMO LINK IN REPLY"
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bw = max(tmp.textbbox((0, 0), t1, font=f_t)[2], tmp.textbbox((0, 0), t2, font=f_s)[2]) + 56
    bh = 88
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=14, fill=(7, 15, 32, 228), outline=(58, 225, 255, 240), width=3)
    w1 = tmp.textbbox((0, 0), t1, font=f_t)[2]
    w2 = tmp.textbbox((0, 0), t2, font=f_s)[2]
    d.text(((bw - w1) // 2, 13), t1, font=f_t, fill=(245, 252, 255, 255))
    d.text(((bw - w2) // 2, 50), t2, font=f_s, fill=(96, 232, 255, 255))
    return im


def main():
    with open(META_PATH, "r", encoding="utf-8") as mf:
        cap_w, cap_h = map(int, mf.read().strip().split("x"))
    frame_bytes = cap_w * cap_h * 3
    print(f"Compositing {TOTAL_FRAMES} frames from {cap_w}x{cap_h} -> {W}x{H} @ 60fps...")

    left_panel_base, card_boxes = build_static_left_panel()
    top_formula = build_top_formula_bar()
    end_cta = build_end_cta()
    act_pills = {
        "slowmo": build_act_pill("0.35× SLOW-MO · 20-JOINT RIGID TRANSFORM", "01 Jet → 03 Gerwalk Ankle VTOL → 05 Battroid Lock-In"),
        "combat": build_act_pill("COAXIAL SAKUGA LASER + 4-LAYER EXPLOSION", "3-Layer Plasma Beam · Armored Drone Shatter · 14 Debris Shards"),
        "livery": build_act_pill("LIVE PBR METAL LIVERIES & 3D vs PIXEL WIPE", "Titanium VF-1 · Stealth Gold · Crimson Ace · 640×360 Nearest"),
        "flyout": build_act_pill("REVERSE TRANSFORM · MACH SHOCK DIAMONDS", "F-14 Afterburner Flyout · Open-Source Godot 4.7 + WebGL2"),
    }

    ffmpeg_cmd = [
        shutil.which("ffmpeg") or "ffmpeg", "-y",
        "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{W}x{H}", "-framerate", "60",
        "-i", "pipe:0",
        "-i", SFX_PATH,
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
        OUT_MP4,
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)

    # Save exact QA / cover inspection frames during the single pass!
    strip_frames = {27: None, 107: None, 215: None, 408: None, 665: None, 860: None}
    cover_gerwalk_idx = 107  # t = 1.78s (Left 3 2D Cards + Highlight Step 03 + Right Gerwalk Hover!)
    cover_laser_idx = 215    # t = 3.58s (Left 3 2D Cards + Right Straight Sakuga Laser + Giant Fireball!)
    f_step_lbl = ImageFont.truetype(FONT_BOLD, 16)

    with open(RAW_PATH, "rb") as rf:
        for fi in range(TOTAL_FRAMES):
            raw = rf.read(frame_bytes)
            if len(raw) < frame_bytes:
                raise RuntimeError(f"Short read at frame {fi}")
            t = fi / FPS
            base_rgb = Image.frombytes("RGB", (cap_w, cap_h), raw).resize((W, H), Image.Resampling.NEAREST)
            frame = base_rgb.convert("RGBA")

            # -----------------------------------------------------------------
            # 1. HOOK OVERLAY (0.00s - 4.75s): Left 3x 2D Blueprint Cards + Live Step Box + Glowing Arrow + Top Formula Bar
            # -----------------------------------------------------------------
            slide_out = smoothstep(4.15, 4.75, t)
            if slide_out < 0.999:
                x_shift = int(-620 * slide_out)
                px = 26 + x_shift
                py = 112

                # Composite left blueprint container
                pnl = left_panel_base.copy()
                pd = ImageDraw.Draw(pnl)

                # Active card border glow (follows current live action on the right!)
                if t < 0.95:
                    active_card = 0
                elif t < 2.75:
                    active_card = 2
                else:
                    active_card = 1
                bx0, by0, bx1, by1 = card_boxes[active_card]
                pd.rounded_rectangle((bx0, by0, bx1, by1), radius=10, outline=(72, 238, 255, 255), width=4)

                # Live glowing cyan highlight frame sliding across 01 -> 02 -> 03 -> 04 -> 05 inside Card 3!
                c3x0, c3y0, c3x1, c3y1 = card_boxes[2]
                if t < 0.95:
                    step_idx = 0
                elif t < 2.50:
                    u_tf = max(0.0, min(0.999, (t - 0.95) / 1.55))
                    step_idx = min(4, int(u_tf * 5.0))
                else:
                    step_idx = 4
                slot_w = (c3x1 - c3x0 - 14) / 5.0
                sx0 = int(c3x0 + 7 + step_idx * slot_w)
                sx1 = int(sx0 + slot_w)
                sy0 = c3y0 + 50
                sy1 = c3y1 - 32
                pd.rounded_rectangle((sx0, sy0, sx1, sy1), radius=6, outline=(66, 240, 255, 255), width=3)
                # Subtle translucent cyan fill tint inside active step slot
                hl = Image.new("RGBA", (sx1 - sx0, sy1 - sy0), (56, 224, 255, 34))
                pnl.alpha_composite(hl, (sx0, sy0))

                frame.alpha_composite(pnl, (px, py))

                # Glowing animated dashed arrow pointing from Left 2D Cards -> Right 60 FPS Live Canvas!
                arrow_x0 = px + 506
                arrow_x1 = px + 602
                arrow_y = 584
                if arrow_x1 > 0:
                    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    od = ImageDraw.Draw(ov)
                    dash_phase = int((t * 95.0) % 24)
                    # Outer soft glow dashes + crisp bright core dashes
                    for x in range(arrow_x0 - 24 + dash_phase, arrow_x1 - 24, 24):
                        x_a = max(arrow_x0, x)
                        x_b = min(arrow_x1 - 20, x + 13)
                        if x_b > x_a:
                            od.line((x_a, arrow_y, x_b, arrow_y), fill=(48, 215, 255, 95), width=11)
                            od.line((x_a, arrow_y, x_b, arrow_y), fill=(120, 245, 255, 255), width=5)
                    # Crisp arrowhead triangle
                    tip = (arrow_x1, arrow_y)
                    od.polygon([(arrow_x1 - 24, arrow_y - 17), (arrow_x1 + 4, arrow_y), (arrow_x1 - 24, arrow_y + 17)], fill=(48, 215, 255, 110))
                    od.polygon([(arrow_x1 - 20, arrow_y - 12), tip, (arrow_x1 - 20, arrow_y + 12)], fill=(150, 250, 255, 255))
                    # Tiny crisp "LIVE 60 FPS" badge right under the arrow
                    od.text((arrow_x0 + 2, arrow_y + 20), "LIVE 60 FPS", font=f_step_lbl, fill=(116, 238, 255, 235))
                    frame.alpha_composite(ov)

                # Top Formula Bar (slides up gently with slide_out)
                ty = 26 - int(110 * slide_out)
                tx = (W - top_formula.width) // 2
                frame.alpha_composite(top_formula, (tx, ty))

            # -----------------------------------------------------------------
            # 2. FULL-SCREEN ACT PILLS (4.80s - 18.00s) + END CTA
            # -----------------------------------------------------------------
            if t >= 4.75:
                fade_in = smoothstep(4.75, 5.05, t)
                if t < 8.80:
                    pill = act_pills["slowmo"]
                elif t < 13.40:
                    pill = act_pills["combat"]
                elif t < 15.40:
                    pill = act_pills["livery"]
                else:
                    pill = act_pills["flyout"]
                py_act = 24 - int(80 * (1.0 - fade_in))
                frame.alpha_composite(pill, (28, py_act))

                if t >= 15.65:
                    cta_in = smoothstep(15.65, 16.05, t)
                    cy_cta = H - 118 + int(110 * (1.0 - cta_in))
                    frame.alpha_composite(end_cta, ((W - end_cta.width) // 2, cy_cta))

            # Crisp minimal 4px bottom progress bar across full 18s runtime
            fd = ImageDraw.Draw(frame)
            prog_w = int(W * (fi / float(TOTAL_FRAMES - 1)))
            fd.rectangle((0, H - 5, W, H), fill=(12, 24, 48, 180))
            fd.rectangle((0, H - 5, prog_w, H), fill=(56, 224, 255, 245))

            out_rgb = frame.convert("RGB")
            if fi in strip_frames:
                strip_frames[fi] = out_rgb.copy()
            if fi == cover_gerwalk_idx:
                out_rgb.save(os.path.join(ROOT, "frames", "hook_cover_gerwalk.jpg"), "JPEG", quality=93)
            if fi == cover_laser_idx:
                out_rgb.save(os.path.join(ROOT, "frames", "hook_cover_laser.jpg"), "JPEG", quality=93)
                out_rgb.save(OUT_COVER, "JPEG", quality=93)

            proc.stdin.write(out_rgb.tobytes())
            if (fi + 1) % 180 == 0:
                print(f"Composited {fi + 1} / {TOTAL_FRAMES} frames ({100.0*(fi+1)/TOTAL_FRAMES:.0f}%)")

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg exited with code {ret}")

    # Build 6-panel 3x2 verification strip (1920x720)
    strip = Image.new("RGB", (640 * 3, 360 * 2), (8, 14, 28))
    keys = sorted(strip_frames.keys())
    for i, k in enumerate(keys):
        tile = strip_frames[k].resize((640, 360), Image.Resampling.LANCZOS)
        strip.paste(tile, ((i % 3) * 640, (i // 3) * 360))
    strip.save(OUT_STRIP, "JPEG", quality=92)
    print(f"DONE -> {OUT_MP4} ({os.path.getsize(OUT_MP4)/1024/1024:.2f} MB)")
    print(f"Saved cover -> {OUT_COVER} and 6-panel strip -> {OUT_STRIP}")


if __name__ == "__main__":
    main()
