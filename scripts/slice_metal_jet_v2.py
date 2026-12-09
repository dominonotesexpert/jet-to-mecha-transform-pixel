#!/usr/bin/env python3
"""Process Tripo HD v3.5 4K PBR Fighter Jet + 4K PBR Gunmetal Rifle into articulated Godot V2 assets.

Preserves ALL THREE Tripo PBR texture maps (BaseColor + Normal + ORM Metallic/Roughness)
for real aerospace brushed titanium sheen, recessed panel seams, and heat-blued exhaust bells!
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


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def save_image_npy(img, out_npy):
    w, h = img.size[0], img.size[1]
    arr = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, :3]
    np.save(out_npy, np.clip(arr, 0.0, 1.0))
    print(f"  Saved map buffer {os.path.basename(out_npy)} ({w}x{h})")


def extract_pbr_maps(prefix):
    """Find BaseColor, Normal, and Roughness/Metallic images loaded by glTF import."""
    found = {"albedo": None, "normal": None, "orm": None}
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image:
                iname = node.image.name.lower()
                # Check outgoing link socket names as well as image name
                linked_to = []
                for out_s in node.outputs:
                    for lk in out_s.links:
                        linked_to.append(lk.to_socket.name.lower() + ":" + lk.to_node.type.lower())
                lstr = " ".join(linked_to)
                if "base" in iname or "albedo" in iname or "base color" in lstr:
                    found["albedo"] = node.image
                elif "normal" in iname or "normal" in lstr:
                    found["normal"] = node.image
                elif "rm" in iname or "rough" in iname or "metal" in iname or "roughness" in lstr or "metallic" in lstr or "sepcolor" in lstr:
                    found["orm"] = node.image
    # Fallback by image list order if needed
    for im in bpy.data.images:
        n = im.name.lower()
        if found["albedo"] is None and ("base" in n or "color" in n):
            found["albedo"] = im
        elif found["normal"] is None and "norm" in n:
            found["normal"] = im
        elif found["orm"] is None and ("rm" in n or "rough" in n or "metal" in n or "orm" in n):
            found["orm"] = im
    for k, im in found.items():
        if im is not None:
            save_image_npy(im, os.path.join(TRIPO_V2, f"_{prefix}_{k}.npy"))
        else:
            print(f"  WARN: {prefix} missing PBR map '{k}' (images={[i.name for i in bpy.data.images]})")


def export_bm_glb(bm, name, out_path, smooth=True):
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name + "_m")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = smooth
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(bpy.data.materials.new(name=name + "_mat"))
    bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="NONE",
        export_yup=True,
    )
    print(f"  Exported {name:20s}: tris={len(mesh.polygons):5d}  bytes={os.path.getsize(out_path):7d}")
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(mesh)


def filter_faces_to_bm(src_mesh, pred_fn, pivot_bl):
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.verify()
    src_uv = src_mesh.uv_layers.active.data if src_mesh.uv_layers.active else None
    vmap = {}
    for poly in src_mesh.polygons:
        ctr = poly.center
        if not pred_fn(ctr):
            continue
        fverts, fuvs = [], []
        for li in poly.loop_indices:
            vi = src_mesh.loops[li].vertex_index
            if vi not in vmap:
                vmap[vi] = bm.verts.new(src_mesh.vertices[vi].co - pivot_bl)
            fverts.append(vmap[vi])
            fuvs.append(src_uv[li].uv.copy() if src_uv else Vector((0.5, 0.5)))
        try:
            f = bm.faces.new(fverts)
            for lp, uv in zip(f.loops, fuvs):
                lp[uv_l].uv = uv
        except ValueError:
            pass
    return bm


def process_jet():
    clear_scene()
    jet_glb = os.path.join(TRIPO_V2, "jet_v2_decoded.glb")
    bpy.ops.import_scene.gltf(filepath=jet_glb)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    print(f"Loaded Jet V2: {len(meshes)} meshes, images={[i.name for i in bpy.data.images]}")
    extract_pbr_maps("jet")

    # Join all jet submeshes into one clean normalized mesh
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    jet = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Auto-detect nose direction!
    # In a fighter jet, wingspan is wide along one horizontal axis (or slightly narrower than length),
    # and the TAIL end has the tall twin vertical tail fins (high Z!) while the NOSE end is pointy & narrow!
    pts = np.array([[v.co.x, v.co.y, v.co.z] for v in jet.data.vertices], dtype=np.float64)
    ext = pts.max(axis=0) - pts.min(axis=0)
    print(f"Jet raw bounds: X[{pts[:,0].min():.3f},{pts[:,0].max():.3f}] Y[{pts[:,1].min():.3f},{pts[:,1].max():.3f}] Z[{pts[:,2].min():.3f},{pts[:,2].max():.3f}]")

    # Test 4 yaw rotations (0, 90, 180, -90) and pick the one where:
    #   - Tall vertical tail fins (top 15% of Z) sit at +Y (BACK!)
    #   - Pointed narrow nose sits at -Y (FRONT = Godot +Z!)
    best_rot = 0.0
    best_score = -1e9
    for deg in (0.0, 90.0, 180.0, -90.0):
        rm = Matrix.Rotation(math.radians(deg), 4, "Z")
        rp = np.array([list(rm @ Vector(p)) for p in pts])
        z_hi = rp[:, 2] > (rp[:, 2].min() + 0.72 * (rp[:, 2].max() - rp[:, 2].min()))
        tail_y = float(rp[z_hi, 1].mean()) if z_hi.any() else 0.0
        # Also check bilateral symmetry in X (left/right mirror should be symmetric!)
        sym_err = abs(rp[:, 0].min() + rp[:, 0].max())
        # Front tip (-Y 10%) should be much narrower in X than mid-wings!
        y_lo = rp[:, 1] < (rp[:, 1].min() + 0.12 * (rp[:, 1].max() - rp[:, 1].min()))
        front_w = float(rp[y_lo, 0].max() - rp[y_lo, 0].min()) if y_lo.any() else 9.0
        mid_w = float(rp[:, 0].max() - rp[:, 0].min())
        score = tail_y * 4.0 - sym_err * 3.0 + (mid_w - front_w) * 1.5
        print(f"  rot {deg:+6.1f} deg: tail_y={tail_y:+.3f} sym_err={sym_err:.3f} front_w={front_w:.3f} score={score:+.3f}")
        if score > best_score:
            best_score = score
            best_rot = deg

    print(f"Selected Jet orientation: rot_z = {best_rot:+.1f} deg (Front = -Y -> Godot +Z!)")
    rm = Matrix.Rotation(math.radians(best_rot), 4, "Z")
    for v in jet.data.vertices:
        v.co = rm @ v.co
    jet.data.update()

    # Normalize length (Y span) to 3.05m, centered in X, Y=0 at fuselage CG, Z=0 at fuselage centerline!
    pts = np.array([[v.co.x, v.co.y, v.co.z] for v in jet.data.vertices], dtype=np.float64)
    sc = 3.05 / float(pts[:, 1].max() - pts[:, 1].min())
    cx = 0.5 * float(pts[:, 0].min() + pts[:, 0].max())
    cy = 0.5 * float(pts[:, 1].min() + pts[:, 1].max())
    # Put fuselage belly/wing plane around Z=0 (approx 32% up from bottom to top of tail fins)
    cz = float(pts[:, 2].min()) + 0.28 * float(pts[:, 2].max() - pts[:, 2].min())
    for v in jet.data.vertices:
        v.co = Vector(((v.co.x - cx) * sc, (v.co.y - cy) * sc, (v.co.z - cz) * sc))
    jet.data.update()

    # Gentle UV-preserving decimation to ~28k crisp triangles for buttery 60fps in Godot & WebGL2!
    n0 = len(jet.data.polygons)
    if n0 > 28000:
        mod = jet.modifiers.new(name="Dec", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = 28000.0 / float(n0)
        mod.use_collapse_triangulate = True
        mod.delimit = {"UV"}
        bpy.context.view_layer.objects.active = jet
        bpy.ops.object.modifier_apply(modifier=mod.name)
    print(f"Jet normalized: {n0} -> {len(jet.data.polygons)} tris")

    pts = np.array([[v.co.x, v.co.y, v.co.z] for v in jet.data.vertices], dtype=np.float64)
    jmin = pts.min(axis=0)
    jmax = pts.max(axis=0)
    print(f"Jet final Blender bounds: X[{jmin[0]:+.3f},{jmax[0]:+.3f}] Y[{jmin[1]:+.3f},{jmax[1]:+.3f}] Z[{jmin[2]:+.3f},{jmax[2]:+.3f}]")

    # Measure EXACT twin circular exhaust nozzle centers at the rear (+Y 8% of jet, mid Z)!
    rear_mask = (pts[:, 1] > jmax[1] - 0.14) & (pts[:, 2] < 0.28) & (pts[:, 2] > -0.22)
    rear_l = pts[rear_mask & (pts[:, 0] > 0.04)]
    rear_r = pts[rear_mask & (pts[:, 0] < -0.04)]
    noz_l_bl = Vector(rear_l.mean(axis=0).tolist()) if len(rear_l) > 10 else Vector((0.20, jmax[1], 0.0))
    noz_r_bl = Vector(rear_r.mean(axis=0).tolist()) if len(rear_r) > 10 else Vector((-0.20, jmax[1], 0.0))
    # Snap both nozzles exactly to rear exhaust plane & symmetrical X/Z!
    noz_x = 0.5 * (abs(noz_l_bl.x) + abs(noz_r_bl.x))
    noz_z = 0.5 * (noz_l_bl.z + noz_r_bl.z)
    noz_y = float(jmax[1]) - 0.02
    noz_l_bl = Vector((+noz_x, noz_y, noz_z))
    noz_r_bl = Vector((-noz_x, noz_y, noz_z))
    print(f"Exact Jet Twin Exhaust Bells (Blender): L={noz_l_bl}, R={noz_r_bl}")

    # Export 100% seamless intact 4K PBR Fighter Jet hull (for Step 01 Supersonic Cruise!)
    bm_full = filter_faces_to_bm(jet.data, lambda c: True, Vector((0, 0, 0)))
    export_bm_glb(bm_full, "jet_v2_intact", os.path.join(PARTS_V2, "jet_v2_intact.glb"))

    # Cleanly slice the real 4K PBR F-14 Fighter Jet into symmetrical folding aerospace modules:
    #   - Wing root cut at |X| = 0.56 (captures outer swept wings + wingtip missiles cleanly!)
    #   - Twin Tail Fin cut at Z > 0.22 and Y > 0.35 (captures both crimson-tipped vertical stabilizers cleanly!)
    #   - Nosecone + Canopy cut at Y < -0.42
    #   - Center dorsal fuselage spine = remainder!
    WING_X = 0.56
    TAIL_Z = 0.22
    TAIL_Y = 0.35
    NOSE_Y = -0.45

    def is_wing_l(c): return c.x > WING_X and c.y > -0.35 and c.y < 1.05
    def is_wing_r(c): return c.x < -WING_X and c.y > -0.35 and c.y < 1.05
    def is_tail_l(c): return c.z > TAIL_Z and c.y > TAIL_Y and c.x >= 0.0 and not is_wing_l(c)
    def is_tail_r(c): return c.z > TAIL_Z and c.y > TAIL_Y and c.x < 0.0 and not is_wing_r(c)
    def is_nose(c):   return c.y < NOSE_Y and not is_wing_l(c) and not is_wing_r(c)
    def is_core(c):   return not (is_wing_l(c) or is_wing_r(c) or is_tail_l(c) or is_tail_r(c) or is_nose(c))

    piv_wl = Vector((+WING_X, 0.10, 0.04))
    piv_wr = Vector((-WING_X, 0.10, 0.04))
    piv_tl = Vector((+0.26, 0.85, TAIL_Z))
    piv_tr = Vector((-0.26, 0.85, TAIL_Z))
    piv_nose = Vector((0.0, NOSE_Y, 0.02))
    piv_core = Vector((0.0, 0.0, 0.0))

    export_bm_glb(filter_faces_to_bm(jet.data, is_wing_l, piv_wl), "jet_v2_wing_l", os.path.join(PARTS_V2, "jet_v2_wing_l.glb"))
    export_bm_glb(filter_faces_to_bm(jet.data, is_wing_r, piv_wr), "jet_v2_wing_r", os.path.join(PARTS_V2, "jet_v2_wing_r.glb"))
    export_bm_glb(filter_faces_to_bm(jet.data, is_tail_l, piv_tl), "jet_v2_tail_l", os.path.join(PARTS_V2, "jet_v2_tail_l.glb"))
    export_bm_glb(filter_faces_to_bm(jet.data, is_tail_r, piv_tr), "jet_v2_tail_r", os.path.join(PARTS_V2, "jet_v2_tail_r.glb"))
    export_bm_glb(filter_faces_to_bm(jet.data, is_nose, piv_nose), "jet_v2_nose", os.path.join(PARTS_V2, "jet_v2_nose.glb"))
    export_bm_glb(filter_faces_to_bm(jet.data, is_core, piv_core), "jet_v2_core", os.path.join(PARTS_V2, "jet_v2_core.glb"))

    def to_gd(v): return [round(float(v.x), 4), round(float(v.z), 4), round(float(-v.y), 4)]
    return {
        "jet_bounds_bl": {"min": [round(float(x), 4) for x in jmin], "max": [round(float(x), 4) for x in jmax]},
        "nozzle_l_godot": to_gd(noz_l_bl),
        "nozzle_r_godot": to_gd(noz_r_bl),
        "pivots_godot": {
            "wing_l": to_gd(piv_wl),
            "wing_r": to_gd(piv_wr),
            "tail_l": to_gd(piv_tl),
            "tail_r": to_gd(piv_tr),
            "nose":   to_gd(piv_nose),
            "core":   to_gd(piv_core),
        },
    }


def process_rifle():
    clear_scene()
    rifle_glb = os.path.join(TRIPO_V2, "rifle_v2_decoded.glb")
    bpy.ops.import_scene.gltf(filepath=rifle_glb)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    print(f"Loaded Rifle V2: {len(meshes)} meshes, images={[i.name for i in bpy.data.images]}")
    extract_pbr_maps("rifle")

    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    rifle = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Orient rifle so barrel length runs along Y with MUZZLE pointing -Y (= Godot +Z forward!)
    pts = np.array([[v.co.x, v.co.y, v.co.z] for v in rifle.data.vertices], dtype=np.float64)
    ext = pts.max(axis=0) - pts.min(axis=0)
    rot_z = 90.0 if ext[0] > ext[1] else 0.0
    rm = Matrix.Rotation(math.radians(rot_z), 4, "Z")
    rpts = np.array([list(rm @ Vector(p)) for p in pts])
    # Check which Y end is the narrow twin barrel tip vs thicker rear stock (stock has bigger Z height!)
    y_lo = rpts[:, 1] < (rpts[:, 1].min() + 0.16 * (rpts[:, 1].max() - rpts[:, 1].min()))
    y_hi = rpts[:, 1] > (rpts[:, 1].max() - 0.16 * (rpts[:, 1].max() - rpts[:, 1].min()))
    h_lo = float(rpts[y_lo, 2].max() - rpts[y_lo, 2].min()) if y_lo.any() else 1.0
    h_hi = float(rpts[y_hi, 2].max() - rpts[y_hi, 2].min()) if y_hi.any() else 1.0
    if h_lo > h_hi:
        rot_z += 180.0
    print(f"Rifle orientation rot_z={rot_z:.1f} deg (barrel tip -> -Y = Godot +Z!)")
    rm = Matrix.Rotation(math.radians(rot_z), 4, "Z")
    for v in rifle.data.vertices:
        v.co = rm @ v.co
    rifle.data.update()

    # Scale rifle length to 1.32m and place grip pivot right at (0, 0, 0)!
    pts = np.array([[v.co.x, v.co.y, v.co.z] for v in rifle.data.vertices], dtype=np.float64)
    sc = 1.32 / float(pts[:, 1].max() - pts[:, 1].min())
    cx = 0.5 * float(pts[:, 0].min() + pts[:, 0].max())
    # Pistol grip sits approx 68% back from muzzle tip, near bottom 24% of Z!
    gy = float(pts[:, 1].min()) + 0.68 * float(pts[:, 1].max() - pts[:, 1].min())
    gz = float(pts[:, 2].min()) + 0.28 * float(pts[:, 2].max() - pts[:, 2].min())
    for v in rifle.data.vertices:
        v.co = Vector(((v.co.x - cx) * sc, (v.co.y - gy) * sc, (v.co.z - gz) * sc))
    rifle.data.update()

    n0 = len(rifle.data.polygons)
    if n0 > 6000:
        mod = rifle.modifiers.new(name="Dec", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = 6000.0 / float(n0)
        mod.use_collapse_triangulate = True
        mod.delimit = {"UV"}
        bpy.context.view_layer.objects.active = rifle
        bpy.ops.object.modifier_apply(modifier=mod.name)

    pts = np.array([[v.co.x, v.co.y, v.co.z] for v in rifle.data.vertices], dtype=np.float64)
    muzzle_mask = pts[:, 1] < (pts[:, 1].min() + 0.06)
    m_bl = Vector(pts[muzzle_mask].mean(axis=0).tolist()) if muzzle_mask.any() else Vector((0, pts[:, 1].min(), 0.1))
    m_bl.y = float(pts[:, 1].min()) - 0.03
    print(f"Rifle muzzle (Blender): {m_bl} -> Godot: {[round(float(m_bl.x),4), round(float(m_bl.z),4), round(float(-m_bl.y),4)]}")

    bm_r = filter_faces_to_bm(rifle.data, lambda c: True, Vector((0, 0, 0)))
    export_bm_glb(bm_r, "rifle_v2", os.path.join(PARTS_V2, "rifle_v2.glb"))
    return {"rifle_muzzle_local": [round(float(m_bl.x), 4), round(float(m_bl.z), 4), round(float(-m_bl.y), 4)]}


def main():
    meta = {}
    meta["jet"] = process_jet()
    meta["rifle"] = process_rifle()
    out_json = os.path.join(OUT_V2, "jet_rifle_meta.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print("Saved jet+rifle V2 metadata ->", out_json)


if __name__ == "__main__":
    main()
