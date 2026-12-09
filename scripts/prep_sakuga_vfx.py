#!/usr/bin/env python3
"""Prepare crisp pixel-art Sakuga + PixelFX laser beam, charge vortex, lightning arc & multi-layer explosion sheets!
Sources (all verified local KB assets):
  - KanaWorks Sakuga VFX (https://github.com/kanaworksai-hue/kanaworks-sakuga-vfx)
  - patch-gg-pixelfx (https://github.com/patch-gg/pixelfx)
"""
import json
import os
import numpy as np
from PIL import Image

KW = os.environ.get("KANAWORKS_ASSETS", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "third_party", "kanaworks-sakuga-vfx", "assets"))
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "godot_project", "assets", "vfx")


def load_json(p):
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def recolor_to_cyan(im: Image.Image) -> Image.Image:
    """Shift warm gold / magenta / violet Sakuga VFX cleanly into blazing White-Hot -> Electric Cyan -> Deep Cobalt!"""
    arr = np.asarray(im.convert("RGBA"), dtype=np.float32) / 255.0
    rgb = arr[..., :3]
    a = arr[..., 3:4]
    mx = np.max(rgb, axis=-1, keepdims=True)
    luma = 0.30 * rgb[..., 0:1] + 0.59 * rgb[..., 1:2] + 0.11 * rgb[..., 2:3]
    energy = np.clip(0.58 * mx + 0.42 * luma, 0.0, 1.0)
    c_deep = np.array([[[0.04, 0.34, 1.00]]], dtype=np.float32)
    c_mid  = np.array([[[0.18, 0.94, 1.00]]], dtype=np.float32)
    c_hot  = np.array([[[1.00, 1.00, 1.00]]], dtype=np.float32)
    t1 = np.clip(energy / 0.58, 0.0, 1.0)
    t2 = np.clip((energy - 0.58) / 0.34, 0.0, 1.0)
    out_rgb = c_deep * (1.0 - t1) + c_mid * t1
    out_rgb = out_rgb * (1.0 - t2) + c_hot * t2
    out_a = np.clip(a * 1.18, 0.0, 1.0)
    out = np.concatenate([np.clip(out_rgb, 0.0, 1.0), out_a], axis=-1)
    return Image.fromarray((out * 255.0).astype(np.uint8), "RGBA")


def boost_fire_explosion(im: Image.Image) -> Image.Image:
    """Keep authentic fiery orange-gold-white anime fireball + charred debris with crisp contrast!"""
    arr = np.asarray(im.convert("RGBA"), dtype=np.float32) / 255.0
    rgb = arr[..., :3]
    a = arr[..., 3:4]
    luma = 0.299 * rgb[..., 0:1] + 0.587 * rgb[..., 1:2] + 0.114 * rgb[..., 2:3]
    rgb = np.clip(luma + (rgb - luma) * 1.24, 0.0, 1.0)
    rgb = np.clip(rgb * 1.10, 0.0, 1.0)
    out = np.concatenate([rgb, a], axis=-1)
    return Image.fromarray((out * 255.0).astype(np.uint8), "RGBA")


def pack_frames(frames, cols, out_png):
    fw, fh = frames[0].size
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * fw, rows * fh), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        r, c = divmod(i, cols)
        sheet.paste(fr, (c * fw, r * fh))
    sheet.save(out_png, optimize=True)
    print(f"Saved {os.path.basename(out_png)}: {cols}x{rows} ({len(frames)} frames, cell={fw}x{fh}, {os.path.getsize(out_png)//1024}KB)")
    return {"cols": cols, "rows": rows, "frames": len(frames), "cell_w": fw, "cell_h": fh}


def slice_kw_sheet(rel_dir, name, target_cell, transform_fn, max_frames=None, rotate_cw90=False):
    json_path = os.path.join(KW, rel_dir, name, f"{name}.flipbook.json")
    png_path = os.path.join(KW, rel_dir, name, f"{name}.png")
    meta = load_json(json_path)
    im = Image.open(png_path).convert("RGBA")
    cols, rows = int(meta["grid"][0]), int(meta["grid"][1])
    cw, ch = int(meta["cell"][0]), int(meta["cell"][1])
    n_frames = int(meta["frames"])
    if max_frames:
        n_frames = min(n_frames, max_frames)
    frames = []
    for i in range(n_frames):
        r, c = divmod(i, cols)
        cell = im.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch))
        if rotate_cw90:
            # light_column_03 shoots UP from bottom -> rotate CW 90 (ROTATE_270) so base is LEFT and beam shoots RIGHT!
            cell = cell.transpose(Image.Transpose.ROTATE_270)
        cell = cell.resize(target_cell, Image.Resampling.BOX)
        if transform_fn:
            cell = transform_fn(cell)
        frames.append(cell)
    return frames


def slice_aseprite_sheet(png_path, json_path, target_cell, max_frames=None, transform_fn=None):
    meta = load_json(json_path)
    im = Image.open(png_path).convert("RGBA")
    fr_list = meta["frames"]
    if max_frames:
        fr_list = fr_list[:max_frames]
    frames = []
    for item in fr_list:
        box = item["frame"]
        cell = im.crop((box["x"], box["y"], box["x"] + box["w"], box["y"] + box["h"]))
        if target_cell:
            cell = cell.resize(target_cell, Image.Resampling.NEAREST)
        if transform_fn:
            cell = transform_fn(cell)
        frames.append(cell)
    return frames


def main():
    meta_out = {}

    # 1. KanaWorks MEGA-PARTICLE CANNON BEAM (light_column_03 -> horizontal, electric cyan-white!)
    lc_frames = slice_kw_sheet("light", "light_column_03", (224, 112), recolor_to_cyan, max_frames=40, rotate_cw90=True)
    meta_out["sakuga_beam_cyan"] = pack_frames(lc_frames[4:36], 4, os.path.join(OUT, "sakuga_beam_cyan.png"))

    # 2. KanaWorks RAILGUN LIGHTNING ARCS (thunder_strike_03 -> blazing electric cyan-white!)
    ts_frames = slice_kw_sheet("thunder", "thunder_strike_03", (224, 112), recolor_to_cyan, max_frames=32, rotate_cw90=False)
    meta_out["sakuga_lightning_cyan"] = pack_frames(ts_frames, 4, os.path.join(OUT, "sakuga_lightning_cyan.png"))

    # 3. KanaWorks WHIRLING ENERGY CHARGE VORTEX + 8-POINT FLASH (thunder_charge_01 -> electric cyan!)
    tc_frames = slice_kw_sheet("thunder", "thunder_charge_01", (128, 128), recolor_to_cyan, max_frames=60, rotate_cw90=False)
    meta_out["sakuga_charge_cyan"] = pack_frames(tc_frames, 8, os.path.join(OUT, "sakuga_charge_cyan.png"))

    # 4. KanaWorks MASSIVE ANIME FIREBALL EXPLOSION + FLYING DEBRIS (fire_impact_03!)
    fi3_frames = slice_kw_sheet("fire", "fire_impact_03", (160, 160), boost_fire_explosion, max_frames=56, rotate_cw90=False)
    meta_out["sakuga_fire_explosion"] = pack_frames(fi3_frames, 8, os.path.join(OUT, "sakuga_fire_explosion.png"))

    # 5. KanaWorks ELECTRIC BLUE PLASMA SHATTER BURST (fire_impact_02!)
    fi2_frames = slice_kw_sheet("fire", "fire_impact_02", (144, 144), None, max_frames=48, rotate_cw90=False)
    meta_out["sakuga_blue_blast"] = pack_frames(fi2_frames, 8, os.path.join(OUT, "sakuga_blue_blast.png"))

    # 6. patch-gg-pixelfx BIG EXPLOSION (active roaring fireball + mushroom smoke frames 0..63!)
    be_frames = slice_aseprite_sheet(
        os.path.join(OUT, "pfx_big_explosion.png"),
        os.path.join(OUT, "pfx_big_explosion.json"),
        (180, 150),
        max_frames=64,
    )
    meta_out["pfx_big_explosion_trim"] = pack_frames(be_frames, 8, os.path.join(OUT, "pfx_big_explosion_trim.png"))

    # 7. patch-gg-pixelfx CRIT HIT STARBURST (repacked crisp 7x4 = 28 frames!)
    ch_frames = slice_aseprite_sheet(
        os.path.join(OUT, "pfx_crit_hit.png"),
        os.path.join(OUT, "pfx_crit_hit.json"),
        (160, 100),
        max_frames=28,
    )
    meta_out["pfx_crit_hit_clean"] = pack_frames(ch_frames, 7, os.path.join(OUT, "pfx_crit_hit_clean.png"))

    # 8. patch-gg-pixelfx ARCANE BEAM CYAN (clean horizontal beam frames -> 4x9 = 36!)
    ab_frames = slice_aseprite_sheet(
        os.path.join(OUT, "cyan_beam_sheet.png"),
        os.path.join(OUT, "cyan_beam_sheet.json"),
        (224, 96),
        max_frames=36,
    )
    meta_out["pfx_cyan_beam"] = pack_frames(ab_frames, 4, os.path.join(OUT, "pfx_cyan_beam.png"))

    with open(os.path.join(OUT, "sakuga_vfx_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta_out, f, indent=2)
    print("Saved sakuga_vfx_meta.json cleanly!")


if __name__ == "__main__":
    main()
