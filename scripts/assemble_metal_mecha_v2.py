#!/usr/bin/env python3
"""Assemble Tripo HD v3.5 17-part 4K PBR Real-Metal Mecha into 13 articulated rigid GLBs
with FULL 3-MAP PBR ATLASES (BaseColor + Normal + ORM Metallic/Roughness)!

NEVER inverts outward Tripo face normals during clean waist/elbow/knee bisects!
"""

import json
import math
import os
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRIPO_V2 = os.path.join(ROOT, "assets", "tripo_v2")
OUT_V2 = os.path.join(ROOT, "godot_project", "assets", "v2")
PARTS_V2 = os.path.join(OUT_V2, "parts")
os.makedirs(PARTS_V2, exist_ok=True)

IN_GLB = os.path.join(TRIPO_V2, "mecha_v2_completed_decoded.glb")

# 5x4 = 20 cells inside 1024x1024 (17 Tripo parts + 1 gunmetal inner socket swatch!)
ATLAS_W = 1024
ATLAS_H = 1024
COLS = 5
ROWS = 4
CELL_W = 204
CELL_H = 256
PAD = 6
IN_W = CELL_W - 2 * PAD
IN_H = CELL_H - 2 * PAD


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def dilate_bg(arr, iters=8, thresh=0.03):
    out = arr.copy()
    valid = out.max(axis=2) > thresh
    for _ in range(iters):
        if valid.all():
            break
        acc = np.zeros_like(out)
        cnt = np.zeros(valid.shape, dtype=np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            sv = np.roll(np.roll(valid, dy, axis=0), dx, axis=1)
            sc = np.roll(np.roll(out, dy, axis=0), dx, axis=1)
            if dy == 1: sv[0, :] = False
            elif dy == -1: sv[-1, :] = False
            if dx == 1: sv[:, 0] = False
            elif dx == -1: sv[:, -1] = False
            m = sv & (~valid)
            acc[m] += sc[m]
            cnt[m] += 1.0
        fill = cnt > 0
        out[fill] = acc[fill] / cnt[fill, None]
        valid[fill] = True
    return out


def resize_np(arr, oh, ow):
    h, w, _ = arr.shape
    ys = np.linspace(0, h - 1, oh)
    xs = np.linspace(0, w - 1, ow)
    y0 = np.floor(ys).astype(int)
    x0 = np.floor(xs).astype(int)
    y1 = np.minimum(y0 + 1, h - 1)
    x1 = np.minimum(x0 + 1, w - 1)
    fy = (ys - y0)[:, None, None]
    fx = (xs - x0)[None, :, None]
    return (
        (arr[y0[:, None], x0[None, :]] * (1 - fx) + arr[y0[:, None], x1[None, :]] * fx) * (1 - fy)
        + (arr[y1[:, None], x0[None, :]] * (1 - fx) + arr[y1[:, None], x1[None, :]] * fx) * fy
    )


def pad_edge(arr, p):
    return np.pad(arr, ((p, p), (p, p), (0, 0)), mode="edge")


def bisect_mesh_z(src_mesh, z_plane, keep_above=True):
    """Slice cleanly at z=z_plane and fill ONLY the cut cap without touching outward Tripo normals!"""
    bm = bmesh.new()
    bm.from_mesh(src_mesh)
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    ret = bmesh.ops.bisect_plane(
        bm,
        geom=geom,
        plane_co=(0.0, 0.0, z_plane),
        plane_no=(0.0, 0.0, 1.0),
        clear_inner=keep_above,
        clear_outer=(not keep_above),
        use_snap_center=False,
    )
    cut_edges = [e for e in ret["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    if cut_edges:
        fill_ret = bmesh.ops.edgeloop_fill(bm, edges=cut_edges)
        cap_dir = Vector((0.0, 0.0, -1.0 if keep_above else 1.0))
        for f in fill_ret.get("faces", []):
            if f.normal.dot(cap_dir) < 0.0:
                f.normal_flip()
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    out_m = bpy.data.meshes.new(src_mesh.name + ("_hi" if keep_above else "_lo"))
    bm.to_mesh(out_m)
    bm.free()
    return out_m


def append_mesh(bm, uv_l, src_mesh, pivot_bl, fallback_uv):
    src_uv = src_mesh.uv_layers.active.data if src_mesh.uv_layers.active else None
    vmap = {}
    for poly in src_mesh.polygons:
        fverts, fuvs = [], []
        for li in poly.loop_indices:
            vi = src_mesh.loops[li].vertex_index
            if vi not in vmap:
                vmap[vi] = bm.verts.new(src_mesh.vertices[vi].co - pivot_bl)
            fverts.append(vmap[vi])
            if src_uv is not None:
                uv = src_uv[li].uv
                fuvs.append(Vector(fallback_uv) if uv.length < 1e-6 else uv.copy())
            else:
                fuvs.append(Vector(fallback_uv))
        try:
            f = bm.faces.new(fverts)
            for lp, uv in zip(f.loops, fuvs):
                lp[uv_l].uv = uv
        except ValueError:
            pass


def add_drum(bm, uv_l, uv_pt, stype, center, dims):
    if stype == "sphere":
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=dims[0])
        for v in ret["verts"]:
            v.co += Vector(center)
    else:
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=14, radius1=dims[0], radius2=dims[0], depth=dims[1])
        axis = dims[2] if len(dims) > 2 else "Z"
        rm = Matrix.Rotation(math.pi / 2, 4, "Y") if axis == "X" else Matrix.Identity(4)
        for v in ret["verts"]:
            v.co = (rm @ v.co) + Vector(center)
    vs = set(ret["verts"])
    for f in bm.faces:
        if all(v in vs for v in f.verts):
            for lp in f.loops:
                lp[uv_l].uv = uv_pt


def export_part(bm, name):
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name + "_m")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(bpy.data.materials.new(name=name + "_mat"))
    bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    out = os.path.join(PARTS_V2, f"{name}.glb")
    bpy.ops.export_scene.gltf(
        filepath=out,
        export_format="GLB",
        use_selection=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="NONE",
        export_yup=True,
    )
    print(f"  Exported {name:16s}: tris={len(mesh.polygons):5d}  bytes={os.path.getsize(out):7d}")
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(mesh)


def main():
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=IN_GLB)
    meshes = {int(o.name.split("_")[-1]): o for o in bpy.context.scene.objects if o.type == "MESH"}
    assert len(meshes) == 17, f"Expected 17 parts, got {len(meshes)}"

    # 1. Normalize: rotZ = -90 deg (Front = -Y -> Godot +Z!), height = 2.25m, feet on Z = 0
    rot = Matrix.Rotation(math.radians(-90.0), 4, "Z")
    all_pts = []
    for o in meshes.values():
        m = rot @ o.matrix_world
        for v in o.data.vertices:
            all_pts.append(list(m @ v.co))
    pts = np.array(all_pts, dtype=np.float64)
    sc = 2.25 / float(pts[:, 2].max() - pts[:, 2].min())
    pts *= sc
    min_z = float(pts[:, 2].min())
    pts[:, 2] -= min_z
    feet = pts[pts[:, 2] < 0.18]
    cx = 0.5 * float(feet[:, 0].min() + feet[:, 0].max())
    cy = 0.5 * float(feet[:, 1].min() + feet[:, 1].max())

    for pid, o in meshes.items():
        m = rot @ o.matrix_world
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
        for v in o.data.vertices:
            p = (m @ v.co) * sc
            v.co = Vector((p.x - cx, p.y - cy, p.z - min_z))
        o.data.update()

    # 2. Pack ALL 3 PBR Atlases (Albedo + Normal + ORM Metallic/Roughness) across 17 Tripo parts!
    atl_alb = np.full((ATLAS_H, ATLAS_W, 3), 0.22, dtype=np.float32)
    atl_nrm = np.full((ATLAS_H, ATLAS_W, 3), [0.5, 0.5, 1.0], dtype=np.float32)
    atl_orm = np.full((ATLAS_H, ATLAS_W, 3), [1.0, 0.42, 0.58], dtype=np.float32)

    img_by_key = {im.name.lower(): im for im in bpy.data.images}
    for pid in range(17):
        col = pid % COLS
        row = pid // COLS
        x0 = col * CELL_W
        y0 = row * CELL_H

        def find_im(suffix):
            for k, im in img_by_key.items():
                if f"tripo_part_{pid}_{suffix}" in k:
                    return im
            return None

        im_a = find_im("basecolor")
        im_n = find_im("normal")
        im_r = find_im("rm")

        if im_a:
            arr = np.array(im_a.pixels[:], dtype=np.float32).reshape(im_a.size[1], im_a.size[0], 4)[:, :, :3]
            arr = dilate_bg(arr, iters=8, thresh=0.03)
            atl_alb[y0:y0+CELL_H, x0:x0+CELL_W] = pad_edge(resize_np(arr, IN_H, IN_W), PAD)
        if im_n:
            arr = np.array(im_n.pixels[:], dtype=np.float32).reshape(im_n.size[1], im_n.size[0], 4)[:, :, :3]
            atl_nrm[y0:y0+CELL_H, x0:x0+CELL_W] = pad_edge(resize_np(arr, IN_H, IN_W), PAD)
        if im_r:
            arr = np.array(im_r.pixels[:], dtype=np.float32).reshape(im_r.size[1], im_r.size[0], 4)[:, :, :3]
            atl_orm[y0:y0+CELL_H, x0:x0+CELL_W] = pad_edge(resize_np(arr, IN_H, IN_W), PAD)

        # Remap mesh UVs into exact padded cell
        uv_l = meshes[pid].data.uv_layers.active.data
        us = IN_W / float(ATLAS_W)
        vs = IN_H / float(ATLAS_H)
        uo = (x0 + PAD) / float(ATLAS_W)
        vo = (y0 + PAD) / float(ATLAS_H)
        for luv in uv_l:
            luv.uv.x = uo + max(0.0, min(1.0, float(luv.uv.x))) * us
            luv.uv.y = vo + max(0.0, min(1.0, float(luv.uv.y))) * vs

    # Cell 17: dark brushed gunmetal titanium inner joint drum swatch!
    c17_x0 = (17 % COLS) * CELL_W
    c17_y0 = (17 // COLS) * CELL_H
    atl_alb[c17_y0:c17_y0+CELL_H, c17_x0:c17_x0+CELL_W] = [0.22, 0.25, 0.30]
    atl_nrm[c17_y0:c17_y0+CELL_H, c17_x0:c17_x0+CELL_W] = [0.50, 0.50, 1.00]
    atl_orm[c17_y0:c17_y0+CELL_H, c17_x0:c17_x0+CELL_W] = [1.00, 0.32, 0.85]
    uv_gunmetal = ((c17_x0 + CELL_W * 0.5) / float(ATLAS_W), (c17_y0 + CELL_H * 0.5) / float(ATLAS_H))

    np.save(os.path.join(TRIPO_V2, "_mecha_albedo.npy"), np.clip(atl_alb, 0, 1))
    np.save(os.path.join(TRIPO_V2, "_mecha_normal.npy"), np.clip(atl_nrm, 0, 1))
    np.save(os.path.join(TRIPO_V2, "_mecha_orm.npy"), np.clip(atl_orm, 0, 1))
    print("Saved 3 unified PBR mecha atlas buffers (albedo, normal, orm)!")

    # 3. Gentle UV-preserving decimation (keep shins, chest, head ultra-crisp!)
    for pid, o in meshes.items():
        n0 = len(o.data.polygons)
        if n0 > 1800:
            target = 5400 if pid in (0, 1, 2) else (2400 if pid in (3, 4, 6, 10) else 1500)
            mod = o.modifiers.new(name="Dec", type="DECIMATE")
            mod.decimate_type = "COLLAPSE"
            mod.ratio = max(0.20, min(0.85, target / float(n0)))
            mod.use_collapse_triangulate = True
            mod.delimit = {"UV"}
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=mod.name)

    # 4. Clean mechanical bisects WITHOUT inverting outward Tripo normals!
    waist_z = 1.40
    elbow_z = 1.52
    knee_z = 0.88

    torso_m = bisect_mesh_z(meshes[0].data, waist_z, keep_above=True)
    pelvis_m = bisect_mesh_z(meshes[0].data, waist_z, keep_above=False)
    ua_r_m = bisect_mesh_z(meshes[3].data, elbow_z, keep_above=True)
    fa_r_m = bisect_mesh_z(meshes[3].data, elbow_z, keep_above=False)
    ua_l_m = bisect_mesh_z(meshes[4].data, elbow_z, keep_above=True)
    fa_l_m = bisect_mesh_z(meshes[4].data, elbow_z, keep_above=False)
    thigh_r_m = bisect_mesh_z(meshes[2].data, knee_z, keep_above=True)
    shin_r_m = bisect_mesh_z(meshes[2].data, knee_z, keep_above=False)
    thigh_l_m = bisect_mesh_z(meshes[1].data, knee_z, keep_above=True)
    shin_l_m = bisect_mesh_z(meshes[1].data, knee_z, keep_above=False)

    def bctr(md, zlo=None, zhi=None):
        a = np.array([[v.co.x, v.co.y, v.co.z] for v in md.vertices])
        if zlo is not None: a = a[a[:, 2] >= zlo]
        if zhi is not None: a = a[a[:, 2] <= zhi]
        return Vector(0.5 * (a.min(axis=0) + a.max(axis=0)))

    head_c = bctr(meshes[6].data)
    hand_r_c = bctr(meshes[9].data)
    sh_r_c = bctr(meshes[7].data)
    sh_l_c = bctr(meshes[5].data)
    ua_r_c = bctr(ua_r_m)
    ua_l_c = bctr(ua_l_m)
    fa_r_c = bctr(fa_r_m)
    fa_l_c = bctr(fa_l_m)
    hip_r_c = bctr(thigh_r_m, 1.12, 1.32)
    hip_l_c = bctr(thigh_l_m, 1.12, 1.32)
    kn_r_c = bctr(meshes[2].data, knee_z - 0.04, knee_z + 0.04)
    kn_l_c = bctr(meshes[1].data, knee_z - 0.04, knee_z + 0.04)

    sh_x = 0.5 * (abs(sh_r_c.x) + abs(sh_l_c.x)) - 0.06
    sh_y = 0.5 * (sh_r_c.y + sh_l_c.y)
    ua_x = 0.5 * (abs(ua_r_c.x) + abs(ua_l_c.x))
    ua_y = 0.5 * (ua_r_c.y + ua_l_c.y)
    el_x = 0.5 * (abs(fa_r_c.x) + abs(fa_l_c.x)) - 0.01
    el_y = 0.5 * (fa_r_c.y + fa_l_c.y)
    hip_x = 0.5 * (abs(hip_r_c.x) + abs(hip_l_c.x))
    hip_y = 0.5 * (hip_r_c.y + hip_l_c.y)
    kn_x = 0.5 * (abs(kn_r_c.x) + abs(kn_l_c.x))
    kn_y = 0.5 * (kn_r_c.y + kn_l_c.y)

    PIV = {
        "pelvis":      Vector((0.0, 0.05, 1.24)),
        "torso":       Vector((0.0, 0.05, waist_z)),
        "head":        Vector((0.0, float(head_c.y), 1.88)),
        "shoulder_r":  Vector((-sh_x, sh_y, 1.79)),
        "shoulder_l":  Vector((+sh_x, sh_y, 1.79)),
        "upper_arm_r": Vector((-ua_x, ua_y, 1.72)),
        "upper_arm_l": Vector((+ua_x, ua_y, 1.72)),
        "forearm_r":   Vector((-el_x, el_y, elbow_z)),
        "forearm_l":   Vector((+el_x, el_y, elbow_z)),
        "thigh_r":     Vector((-hip_x, hip_y, 1.18)),
        "thigh_l":     Vector((+hip_x, hip_y, 1.18)),
        "shin_r":      Vector((-kn_x, kn_y, knee_z)),
        "shin_l":      Vector((+kn_x, kn_y, knee_z)),
        "hand_r":      Vector((float(hand_r_c.x), float(hand_r_c.y) - 0.02, float(hand_r_c.z))),
    }

    specs = [
        ("mecha_pelvis",      [pelvis_m, meshes[13].data, meshes[14].data],
         [("cyl", (0.0, 0.0, 0.14), (0.14, 0.22, "Z")),
          ("sphere", (-hip_x, hip_y - 0.05, -0.06), (0.10,)),
          ("sphere", (+hip_x, hip_y - 0.05, -0.06), (0.10,))]),
        ("mecha_torso",       [torso_m, meshes[16].data],
         [("cyl", (0.0, float(head_c.y) - 0.05, 0.48), (0.085, 0.14, "Z"))]),
        ("mecha_head",        [meshes[6].data, meshes[15].data], []),
        ("mecha_shoulder_r",  [meshes[7].data], []),
        ("mecha_shoulder_l",  [meshes[5].data], []),
        ("mecha_upper_arm_r", [ua_r_m], [("cyl", (0.0, 0.0, elbow_z - 1.72), (0.068, 0.13, "X"))]),
        ("mecha_upper_arm_l", [ua_l_m], [("cyl", (0.0, 0.0, elbow_z - 1.72), (0.068, 0.13, "X"))]),
        ("mecha_forearm_r",   [fa_r_m, meshes[9].data], []),
        ("mecha_forearm_l",   [fa_l_m, meshes[8].data], []),
        ("mecha_thigh_r",     [thigh_r_m], [("cyl", (0.0, 0.0, knee_z - 1.18), (0.09, 0.17, "X"))]),
        ("mecha_thigh_l",     [thigh_l_m], [("cyl", (0.0, 0.0, knee_z - 1.18), (0.09, 0.17, "X"))]),
        ("mecha_shin_r",      [shin_r_m, meshes[10].data], []),
        ("mecha_shin_l",      [shin_l_m, meshes[11].data, meshes[12].data], []),
    ]

    print("Exporting 13 real-metal 4K PBR Mecha parts:")
    for gname, mlist, drums in specs:
        bm = bmesh.new()
        uv_l = bm.loops.layers.uv.verify()
        piv = PIV[gname.replace("mecha_", "")]
        for sm in mlist:
            append_mesh(bm, uv_l, sm, piv, uv_gunmetal)
        for stype, pos, dims in drums:
            add_drum(bm, uv_l, uv_gunmetal, stype, pos, dims)
        export_part(bm, gname)

    # Measure exact rear ankle heat-blued thruster bell center on p12 (left ankle thruster!)
    p12_c = bctr(meshes[12].data)
    ankle_r_rel = Vector((-abs(p12_c.x), p12_c.y, p12_c.z)) - PIV["shin_r"]
    ankle_l_rel = Vector((+abs(p12_c.x), p12_c.y, p12_c.z)) - PIV["shin_l"]

    def to_gd(v): return [round(float(v.x), 4), round(float(v.z), 4), round(float(-v.y), 4)]
    meta = {
        "mecha_height": 2.25,
        "pivots_godot": {k: to_gd(v) for k, v in PIV.items()},
        "rel_godot": {
            "torso_from_pelvis":     to_gd(PIV["torso"] - PIV["pelvis"]),
            "head_from_torso":       to_gd(PIV["head"] - PIV["torso"]),
            "shoulder_r_from_torso": to_gd(PIV["shoulder_r"] - PIV["torso"]),
            "shoulder_l_from_torso": to_gd(PIV["shoulder_l"] - PIV["torso"]),
            "upper_arm_r_from_sh_r": to_gd(PIV["upper_arm_r"] - PIV["shoulder_r"]),
            "upper_arm_l_from_sh_l": to_gd(PIV["upper_arm_l"] - PIV["shoulder_l"]),
            "forearm_r_from_ua_r":   to_gd(PIV["forearm_r"] - PIV["upper_arm_r"]),
            "forearm_l_from_ua_l":   to_gd(PIV["forearm_l"] - PIV["upper_arm_l"]),
            "thigh_r_from_pelvis":   to_gd(PIV["thigh_r"] - PIV["pelvis"]),
            "thigh_l_from_pelvis":   to_gd(PIV["thigh_l"] - PIV["pelvis"]),
            "shin_r_from_thigh_r":   to_gd(PIV["shin_r"] - PIV["thigh_r"]),
            "shin_l_from_thigh_l":   to_gd(PIV["shin_l"] - PIV["thigh_l"]),
            "hand_r_from_forearm_r": to_gd(PIV["hand_r"] - PIV["forearm_r"]),
        },
        "ankle_nozzle_r_local": to_gd(ankle_r_rel),
        "ankle_nozzle_l_local": to_gd(ankle_l_rel),
    }
    out_json = os.path.join(OUT_V2, "mecha_v2_meta.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print("Saved V2 mecha metadata ->", out_json)


if __name__ == "__main__":
    main()
