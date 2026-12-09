extends Node3D
class_name ValkyrieRig

# V2 REAL-METAL 4K PBR VALKYRIE VF-X TRANSFORMABLE RIG
# Matches user-approved NB3 Design Sheets 01 -> 05:
#   Step 01 (tf = 0.00): Pure sleek 4K PBR F-14/VF-1 Fighter Jet (ZERO dangling arms, ZERO plastic slabs!)
#   Step 02 (tf = 0.25): Twin armored Mecha legs unlatch & drop cleanly out of underbelly engine bays
#   Step 03 (tf = 0.50): Iconic Gerwalk Hover (intact F-14 upper fuselage + reverse-knee legs + ankle VTOL + arms)
#   Step 04 (tf = 0.78): Nose folds into chest, Mecha torso swings upright, F-14 swept wings & crimson tails lock onto back
#   Step 05 (tf = 1.00): Battroid Mecha hero stance + telescopic head pop + weathered gunmetal twin-barrel rail rifle!

var jet_meta: Dictionary = {}
var mecha_meta: Dictionary = {}

# 3 dedicated real-metal PBR ShaderMaterials (Jet, Mecha, Rifle — each with Albedo + Normal + ORM!)
var jet_mat: ShaderMaterial
var mecha_mat: ShaderMaterial
var rifle_mat: ShaderMaterial
var all_mats: Array[ShaderMaterial] = []

var _tex_bank: Dictionary = {}  # key -> {raw, pix, normal, orm}

# Dynamic state inputs
var tf: float = 0.0                    # Master transformation progress [0.0..1.0]
var anim_time: float = 0.0
var move_vel: Vector2 = Vector2.ZERO   # X=strafe, Y=forward
var aim_yaw: float = 0.0               # Upper body aim yaw (rad)
var aim_pitch: float = 0.0             # Cannon arm elevation (rad)
var aim_blend: float = 0.0             # 0=idle stance, 1=raised combat laser aim
var charge_level: float = 0.0          # 0..1 laser charge vibration & visor flare
var recoil: float = 0.0                # 0..1 cannon + torso firing kickback
var landing_squash: float = 0.0        # 0..1 heavy landing knee compression
var flip_pitch: float = 0.0            # Mid-air acrobatic pitch (deg)
var bank_roll: float = 0.0             # Flight / hover-dash banking roll (deg)
var wing_sweep_style: float = 0.0      # 0.0 = Design Sheet swept-down tactical wings | 1.0 = classic heroic V-wing

# World VFX tracking markers
var muzzle_marker: Node3D
var jet_noz_l: Node3D
var jet_noz_r: Node3D
var ankle_noz_l: Node3D
var ankle_noz_r: Node3D

# Master chassis & Jet airframe nodes
var chassis: Node3D
var jet_intact_node: Node3D
var jet_core_piv: Node3D
var jet_nose_piv: Node3D
var wingpack_piv: Node3D
var wing_l_piv: Node3D
var wing_r_piv: Node3D
var tail_l_piv: Node3D
var tail_r_piv: Node3D

# Articulated 13-part Real-Metal Mecha skeleton
var pelvis_piv: Node3D
var torso_piv: Node3D
var head_piv: Node3D
var sh_r_piv: Node3D
var sh_l_piv: Node3D
var ua_r_piv: Node3D
var ua_l_piv: Node3D
var fa_r_piv: Node3D
var fa_l_piv: Node3D
var thigh_r_piv: Node3D
var thigh_l_piv: Node3D
var shin_r_piv: Node3D
var shin_l_piv: Node3D
var rifle_piv: Node3D


func _load_tex(res_path: String) -> ImageTexture:
	var abs_path := ProjectSettings.globalize_path(res_path)
	var img := Image.new()
	var err := img.load(abs_path)
	if err != OK:
		push_error("Failed loading V2 PBR texture: " + abs_path)
		return ImageTexture.new()
	return ImageTexture.create_from_image(img)


func _make_pbr_mat(shader: Shader, prefix: String) -> ShaderMaterial:
	var raw_t := _load_tex("res://assets/v2/%s_albedo_raw.png" % prefix)
	var pix_t := _load_tex("res://assets/v2/%s_albedo_pix.png" % prefix)
	var nrm_t := _load_tex("res://assets/v2/%s_normal.png" % prefix)
	var orm_t := _load_tex("res://assets/v2/%s_orm.png" % prefix)
	_tex_bank[prefix] = {"raw": raw_t, "pix": pix_t, "normal": nrm_t, "orm": orm_t}

	var m := ShaderMaterial.new()
	m.shader = shader
	m.set_shader_parameter("albedo_tex", raw_t)
	m.set_shader_parameter("normal_tex", nrm_t)
	m.set_shader_parameter("orm_tex", orm_t)
	m.set_shader_parameter("has_pbr_maps", true)
	m.set_shader_parameter("u_normal_strength", 0.72 if prefix == "jet" else (0.38 if prefix == "mecha" else 0.55))
	m.set_shader_parameter("u_pixel_mode", 1.0)
	m.set_shader_parameter("u_paint_mode", 0)
	all_mats.append(m)
	return m


func setup(shader: Shader, layer_mask: int = 1) -> void:
	var fj := FileAccess.open("res://assets/v2/jet_rifle_meta.json", FileAccess.READ)
	jet_meta = JSON.parse_string(fj.get_as_text())
	fj.close()

	var fm := FileAccess.open("res://assets/v2/mecha_v2_meta.json", FileAccess.READ)
	mecha_meta = JSON.parse_string(fm.get_as_text())
	fm.close()

	jet_mat = _make_pbr_mat(shader, "jet")
	mecha_mat = _make_pbr_mat(shader, "mecha")
	rifle_mat = _make_pbr_mat(shader, "rifle")

	chassis = Node3D.new()
	chassis.name = "Chassis"
	add_child(chassis)

	# -------------------------------------------------------------------------
	# 1. REAL-METAL 4K PBR F-14/VF-1 JET AIRFRAME (Intact + 6 Symmetrical Folding Modules)
	# -------------------------------------------------------------------------
	jet_intact_node = _load_glb("res://assets/v2/parts/jet_v2_intact.glb", jet_mat, layer_mask)
	jet_intact_node.name = "jet_v2_intact"
	chassis.add_child(jet_intact_node)

	jet_core_piv = _make_piv("jet_core", chassis)
	jet_core_piv.add_child(_load_glb("res://assets/v2/parts/jet_v2_core.glb", jet_mat, layer_mask))

	jet_nose_piv = _make_piv("jet_nose", jet_core_piv)
	jet_nose_piv.add_child(_load_glb("res://assets/v2/parts/jet_v2_nose.glb", jet_mat, layer_mask))

	# Wingpack carries the ACTUAL sculpted 4K PBR F-14 swept wings & twin crimson-tipped tail fins
	# continuously from Step 01 Jet -> Step 03 Gerwalk -> Step 05 Battroid Mecha backpack!
	wingpack_piv = _make_piv("wingpack", chassis)
	wing_l_piv = _make_piv("jet_wing_l", wingpack_piv)
	wing_r_piv = _make_piv("jet_wing_r", wingpack_piv)
	tail_l_piv = _make_piv("jet_tail_l", wingpack_piv)
	tail_r_piv = _make_piv("jet_tail_r", wingpack_piv)

	wing_l_piv.add_child(_load_glb("res://assets/v2/parts/jet_v2_wing_l.glb", jet_mat, layer_mask))
	wing_r_piv.add_child(_load_glb("res://assets/v2/parts/jet_v2_wing_r.glb", jet_mat, layer_mask))
	tail_l_piv.add_child(_load_glb("res://assets/v2/parts/jet_v2_tail_l.glb", jet_mat, layer_mask))
	tail_r_piv.add_child(_load_glb("res://assets/v2/parts/jet_v2_tail_r.glb", jet_mat, layer_mask))

	# Exact twin heat-blued F-14 exhaust nozzle markers (for Step 01-02 horizontal Mach diamonds!)
	jet_noz_l = Node3D.new()
	jet_noz_l.position = _v3(jet_meta["jet"]["nozzle_l_godot"])
	jet_core_piv.add_child(jet_noz_l)

	jet_noz_r = Node3D.new()
	jet_noz_r.position = _v3(jet_meta["jet"]["nozzle_r_godot"])
	jet_core_piv.add_child(jet_noz_r)

	# -------------------------------------------------------------------------
	# 2. REAL-METAL 4K PBR 13-PART BATTROID MECHA RIG
	# -------------------------------------------------------------------------
	pelvis_piv = _make_piv("mecha_pelvis", chassis)
	torso_piv = _make_piv("mecha_torso", chassis)
	head_piv = _make_piv("mecha_head", torso_piv)

	sh_r_piv = _make_piv("mecha_shoulder_r", torso_piv)
	sh_l_piv = _make_piv("mecha_shoulder_l", torso_piv)
	ua_r_piv = _make_piv("mecha_upper_arm_r", sh_r_piv)
	ua_l_piv = _make_piv("mecha_upper_arm_l", sh_l_piv)
	fa_r_piv = _make_piv("mecha_forearm_r", ua_r_piv)
	fa_l_piv = _make_piv("mecha_forearm_l", ua_l_piv)

	thigh_r_piv = _make_piv("mecha_thigh_r", pelvis_piv)
	thigh_l_piv = _make_piv("mecha_thigh_l", pelvis_piv)
	shin_r_piv = _make_piv("mecha_shin_r", thigh_r_piv)
	shin_l_piv = _make_piv("mecha_shin_l", thigh_l_piv)

	var mecha_parts := [
		["mecha_pelvis", pelvis_piv],
		["mecha_torso", torso_piv],
		["mecha_head", head_piv],
		["mecha_shoulder_r", sh_r_piv],
		["mecha_shoulder_l", sh_l_piv],
		["mecha_upper_arm_r", ua_r_piv],
		["mecha_upper_arm_l", ua_l_piv],
		["mecha_forearm_r", fa_r_piv],
		["mecha_forearm_l", fa_l_piv],
		["mecha_thigh_r", thigh_r_piv],
		["mecha_thigh_l", thigh_l_piv],
		["mecha_shin_r", shin_r_piv],
		["mecha_shin_l", shin_l_piv],
	]
	for item in mecha_parts:
		var pname: String = item[0]
		var parent_node: Node3D = item[1]
		parent_node.add_child(_load_glb("res://assets/v2/parts/%s.glb" % pname, mecha_mat, layer_mask))

	# Exact bottom-rear ankle heat-blued VTOL thruster markers (for Step 03 Gerwalk downward Mach flames!)
	ankle_noz_r = Node3D.new()
	ankle_noz_r.position = Vector3(-0.02, -0.78, -0.18)
	shin_r_piv.add_child(ankle_noz_r)

	ankle_noz_l = Node3D.new()
	ankle_noz_l.position = Vector3(0.02, -0.78, -0.18)
	shin_l_piv.add_child(ankle_noz_l)

	# -------------------------------------------------------------------------
	# 3. REAL-METAL 4K PBR TWIN-BARREL RAIL RIFLE (Stowed under Jet -> Right Hand!)
	# -------------------------------------------------------------------------
	rifle_piv = _make_piv("rifle_v2", chassis)
	rifle_piv.add_child(_load_glb("res://assets/v2/parts/rifle_v2.glb", rifle_mat, layer_mask))

	muzzle_marker = Node3D.new()
	muzzle_marker.position = _v3(jet_meta["rifle"]["rifle_muzzle_local"])
	rifle_piv.add_child(muzzle_marker)

	update_pose(0.0)


func _make_piv(key: String, parent: Node3D) -> Node3D:
	var n := Node3D.new()
	n.name = key + "_piv"
	parent.add_child(n)
	return n


func _v3(arr: Array) -> Vector3:
	return Vector3(float(arr[0]), float(arr[1]), float(arr[2]))


func _load_glb(res_path: String, mat: Material, layer_mask: int) -> Node3D:
	var abs_path := ProjectSettings.globalize_path(res_path)
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var err := doc.append_from_file(abs_path, state)
	if err != OK:
		push_error("Failed loading V2 GLB: " + abs_path)
		return Node3D.new()
	var root := doc.generate_scene(state)
	_apply_mat_recursive(root, mat, layer_mask)
	return root


func _apply_mat_recursive(node: Node, mat: Material, layer_mask: int) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		mi.layers = layer_mask
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if mi.mesh:
			for s in range(mi.mesh.get_surface_count()):
				mi.set_surface_override_material(s, mat)
	for c in node.get_children():
		_apply_mat_recursive(c, mat, layer_mask)


func set_render_style(pixel_mode: float, paint_mode: int) -> void:
	var pairs := [["jet", jet_mat], ["mecha", mecha_mat], ["rifle", rifle_mat]]
	for p in pairs:
		var key: String = p[0]
		var m: ShaderMaterial = p[1]
		m.set_shader_parameter("u_pixel_mode", pixel_mode)
		m.set_shader_parameter("u_paint_mode", paint_mode)
		# Use crisp 1024px PBR albedo on 640x360 pixel grid so panel seams & red stripes stay razor-clean!
		m.set_shader_parameter("albedo_tex", _tex_bank[key]["raw"])


func set_beam_lighting(world_pos: Vector3, power: float, visor_boost: float) -> void:
	for m in all_mats:
		m.set_shader_parameter("u_beam_light_pos", world_pos)
		m.set_shader_parameter("u_beam_light_power", power)
		m.set_shader_parameter("u_visor_boost", visor_boost)


func set_afterburner_glow(world_pos: Vector3, glow_power: float) -> void:
	for m in all_mats:
		m.set_shader_parameter("u_afterburner_pos", world_pos)
		m.set_shader_parameter("u_afterburner_glow", glow_power)


static func stage(t: float, t0: float, t1: float) -> float:
	if t1 <= t0:
		return 1.0 if t >= t1 else 0.0
	var u := clampf((t - t0) / (t1 - t0), 0.0, 1.0)
	return u * u * (3.0 - 2.0 * u)


static func stage_overshoot(t: float, t0: float, t1: float, ov: float = 0.07) -> float:
	if t <= t0:
		return 0.0
	if t >= t1:
		return 1.0
	var u := (t - t0) / (t1 - t0)
	var s := u * u * (3.0 - 2.0 * u)
	var bump := sin(u * PI) * pow(u, 1.6) * ov * 2.2
	return s + bump


func update_pose(dt: float) -> void:
	anim_time += dt
	var jp: Dictionary = jet_meta["jet"]["pivots_godot"]
	var rel: Dictionary = mecha_meta["rel_godot"]
	var mp: Dictionary = mecha_meta["pivots_godot"]

	# =========================================================================
	# USER-APPROVED 5-STEP TRANSFORMATION TIMELINE (01 Jet -> 03 Gerwalk -> 05 Mecha)
	# =========================================================================
	var s_legs_emerge := stage(tf, 0.05, 0.17)                  # Legs slide cleanly out of belly bay
	var s_legs_drop   := stage_overshoot(tf, 0.08, 0.44, 0.05)  # Step 02-03: Reverse-knee Gerwalk drop!
	var s_arms_deploy := stage_overshoot(tf, 0.28, 0.54, 0.05)  # Step 03: Arms slide out under wing roots!
	var s_torso_up    := stage_overshoot(tf, 0.54, 0.86, 0.06)  # Step 04: Mecha chest swings upright (-75 -> 0 deg)!
	var s_nose_fold   := stage(tf, 0.54, 0.82)                  # Step 04: F-14 radome folds 155 deg into chest spine!
	var s_core_pack   := stage(tf, 0.56, 0.88)                  # Step 04: F-14 fuselage compacts into dorsal thruster pack!
	var s_wings_fold  := stage_overshoot(tf, 0.56, 0.90, 0.07)  # Step 04-05: F-14 wings & crimson tails sweep onto back!
	var s_legs_lock   := stage_overshoot(tf, 0.58, 0.92, 0.06)  # Step 05: Legs straighten & lock on deck!
	var s_head_pop    := stage_overshoot(tf, 0.76, 0.97, 0.14)  # Step 05: Mecha head telescopes up with hero snap!
	var s_rifle_grab  := stage(tf, 0.36, 0.62)                  # Step 03-05: Rifle deploys cleanly into right hand!

	var mecha_w := clampf(s_legs_lock, 0.0, 1.0)
	var hover_bob := sin(anim_time * 3.1) * 0.04 * (1.0 - mecha_w * 0.88)
	var breath := sin(anim_time * 2.7) * 0.014 * mecha_w
	var speed_mag := move_vel.length()

	# Altitude arc: Jet cruises at Y=1.42, arcs softly through Gerwalk hover (Y=1.50), lands at Y=0.00!
	var ger_lift := sin(clampf(tf, 0.0, 1.0) * PI) * 0.38
	var squash_y := -landing_squash * 0.18
	var base_y := lerpf(1.40, 0.0, mecha_w) + ger_lift + hover_bob + squash_y
	chassis.position = Vector3(0.0, base_y, 0.0)
	chassis.rotation_degrees = Vector3(
		flip_pitch + move_vel.y * 8.0 * (1.0 - mecha_w * 0.4),
		0.0,
		bank_roll - move_vel.x * 11.0
	)

	var torso_yaw_deg := rad_to_deg(aim_yaw) * 0.65 * mecha_w + aim_blend * 14.0 * mecha_w - recoil * 7.5
	var torso_pitch_recoil := -recoil * 7.0 + landing_squash * 9.0

	# =========================================================================
	# 1. STEP 01 PURE SLEEK F-14 AIRFRAME vs SLICED FOLDING MODULES
	# =========================================================================
	var use_intact := tf < 0.035
	jet_intact_node.visible = use_intact
	jet_core_piv.visible = not use_intact
	wingpack_piv.visible = not use_intact

	# Jet Core Fuselage: Horizontal in Step 01-03 -> compacts cleanly behind dorsal backpack spine before Step 04!
	var core_jet_pos := Vector3(0.0, 0.0, 0.0)
	var core_ger_pos := Vector3(0.0, 0.24, 0.08)
	var core_mec_pos := Vector3(0.0, 1.56 + breath, -0.46)
	var core_pos := core_jet_pos.lerp(core_ger_pos, clampf(s_legs_drop, 0.0, 1.0)).lerp(core_mec_pos, s_core_pack)
	var core_rx := lerpf(0.0, -7.0, clampf(s_legs_drop, 0.0, 1.0))
	core_rx = lerpf(core_rx, -86.0, s_core_pack) + torso_pitch_recoil * 0.6 * mecha_w
	jet_core_piv.position = core_pos
	jet_core_piv.rotation_degrees = Vector3(core_rx, torso_yaw_deg * s_core_pack, 0.0)
	var core_sc := Vector3(
		lerpf(1.0, 0.44, s_core_pack),
		lerpf(1.0, 0.48, s_core_pack),
		lerpf(1.0, 0.34, s_core_pack)
	)
	# Retract compacted fuselage cleanly inside Mecha spine by tf=0.74 so ZERO belly clipping occurs in Step 04!
	var core_fade := stage(s_core_pack, 0.34, 0.66)
	jet_core_piv.scale = core_sc * lerpf(1.0, 0.02, core_fade)
	if not use_intact:
		jet_core_piv.visible = core_fade < 0.95

	# Jet Pointed Nosecone: Flush in Step 01-03 -> folds 158 deg downward/inward into Mecha chest in Step 04!
	var nose_rest := _v3(jp["nose"])
	jet_nose_piv.position = nose_rest.lerp(Vector3(0.0, -0.06, 0.08), s_nose_fold)
	jet_nose_piv.rotation_degrees = Vector3(lerpf(0.0, 158.0, s_nose_fold), 0.0, 0.0)
	var nose_tuck := stage(s_nose_fold, 0.42, 0.78)
	jet_nose_piv.scale = Vector3.ONE * lerpf(1.0, 0.02, nose_tuck)
	jet_nose_piv.visible = (not use_intact) and (nose_tuck < 0.95)

	# =========================================================================
	# 2. REAL-METAL F-14 SWEPT WINGS & TWIN CRIMSON TAIL FINS -> HEROIC MECHA WINGPACK!
	# =========================================================================
	var wp_jet_pos := Vector3(0.0, 0.0, 0.0)
	var wp_ger_pos := Vector3(0.0, 0.24, 0.08)
	var wp_mec_pos := Vector3(0.0, 1.78 + breath, -0.22)
	var wp_pos := wp_jet_pos.lerp(wp_ger_pos, clampf(s_legs_drop, 0.0, 1.0)).lerp(wp_mec_pos, clampf(s_wings_fold, 0.0, 1.0))
	var wp_rx := lerpf(0.0, -7.0, clampf(s_legs_drop, 0.0, 1.0))
	wp_rx = lerpf(wp_rx, -84.0, clampf(s_wings_fold, 0.0, 1.0)) + torso_pitch_recoil * 0.6 * mecha_w
	wingpack_piv.position = wp_pos
	wingpack_piv.rotation_degrees = Vector3(wp_rx, torso_yaw_deg * clampf(s_wings_fold, 0.0, 1.0), 0.0)

	# Swept F-14 Metal Wings mounted high behind shoulder blades (symmetrical heroic V-wing silhouette!):
	var wf := clampf(s_wings_fold, 0.0, 1.0)
	var wing_flutter := sin(anim_time * 3.6 - 0.5) * 1.4 * mecha_w + recoil * 4.0
	var wl_rest := _v3(jp["wing_l"])
	var wr_rest := _v3(jp["wing_r"])
	var wl_mec := Vector3(0.20, 0.08, 0.16)
	var wr_mec := Vector3(-0.20, 0.08, 0.16)
	wing_l_piv.position = wl_rest.lerp(wl_mec, wf)
	wing_r_piv.position = wr_rest.lerp(wr_mec, wf)

	# Local wingpack axes at wp_rx=-84: +X = left, +Y = backward (-Z world), +Z = upward (+Y world)
	# Rot Y negative lifts wingtips UP into heroic Macross/Gundam V-wing; Rot Z positive sweeps them cleanly back!
	var w_ry_target := lerpf(-34.0, 12.0, wing_sweep_style)
	var w_rz_target := lerpf(32.0, 26.0, wing_sweep_style) + wing_flutter
	var w_rx_target := lerpf(-4.0, -8.0, wing_sweep_style)
	wing_l_piv.rotation_degrees = Vector3(lerpf(0.0, w_rx_target, wf), lerpf(0.0, w_ry_target, wf), lerpf(0.0, w_rz_target, wf))
	wing_r_piv.rotation_degrees = Vector3(lerpf(0.0, w_rx_target, wf), lerpf(0.0, -w_ry_target, wf), lerpf(0.0, -w_rz_target, wf))
	var w_sc := lerpf(1.0, 0.94, wf)
	wing_l_piv.scale = Vector3.ONE * w_sc
	wing_r_piv.scale = Vector3.ONE * w_sc

	# Twin Crimson-Tipped Vertical Tail Fins standing proud symmetrically right behind shoulders!
	var tl_rest := _v3(jp["tail_l"])
	var tr_rest := _v3(jp["tail_r"])
	var tl_mec := Vector3(0.24, 0.08, 0.24)
	var tr_mec := Vector3(-0.24, 0.08, 0.24)
	tail_l_piv.position = tl_rest.lerp(tl_mec, wf)
	tail_r_piv.position = tr_rest.lerp(tr_mec, wf)
	tail_l_piv.rotation_degrees = Vector3(lerpf(0.0, 72.0, wf), lerpf(0.0, 14.0, wf), lerpf(0.0, -10.0, wf))
	tail_r_piv.rotation_degrees = Vector3(lerpf(0.0, 72.0, wf), lerpf(0.0, -14.0, wf), lerpf(0.0, 10.0, wf))
	var t_sc := lerpf(1.0, 0.94, wf)
	tail_l_piv.scale = Vector3.ONE * t_sc
	tail_r_piv.scale = Vector3.ONE * t_sc

	# =========================================================================
	# 3. STEP 02-05 REAL-METAL MECHA PELVIS & REVERSE-KNEE / UPRIGHT LEGS
	#    100% hidden inside Jet belly during Step 01 (ZERO clutter!)
	# =========================================================================
	var show_legs := tf >= 0.05
	pelvis_piv.visible = show_legs

	var pel_bay_pos := Vector3(0.0, -0.06, -0.20)
	var pel_ger_pos := Vector3(0.0, 0.05, -0.08)
	var pel_mec_pos := _v3(mp["pelvis"]) + Vector3(0.0, breath * 0.4, 0.0)
	var pel_pos := pel_bay_pos.lerp(pel_ger_pos, clampf(s_legs_drop, 0.0, 1.0)).lerp(pel_mec_pos, mecha_w)
	var pel_rx := lerpf(86.0, 8.0, clampf(s_legs_drop, 0.0, 1.0))
	pel_rx = lerpf(pel_rx, 0.0, mecha_w)
	pelvis_piv.position = pel_pos
	pelvis_piv.rotation_degrees = Vector3(pel_rx + landing_squash * 8.0, 0.0, 0.0)
	pelvis_piv.scale = Vector3.ONE * lerpf(0.32, 1.0, s_legs_emerge)

	thigh_r_piv.position = _v3(rel["thigh_r_from_pelvis"])
	thigh_l_piv.position = _v3(rel["thigh_l_from_pelvis"])
	shin_r_piv.position = _v3(rel["shin_r_from_thigh_r"])
	shin_l_piv.position = _v3(rel["shin_l_from_thigh_l"])

	var stride := sin(anim_time * 7.5) * clampf(speed_mag, 0.0, 1.0) * mecha_w
	var dash_tilt := move_vel.y * 14.0 * mecha_w

	# Thigh angle: Stowed backward (0) -> Gerwalk reverse-knee bird hip (-46 deg) -> Heroic Mecha stance (-4 deg)!
	var th_rx := lerpf(-4.0, -46.0, clampf(s_legs_drop, 0.0, 1.0))
	th_rx = lerpf(th_rx, -4.0 - landing_squash * 28.0 + dash_tilt, mecha_w)

	# Shin knee bend: Stowed straight (0) -> Iconic Gerwalk reverse-knee Z-bend (+68 deg!) -> Upright Mecha (+4 deg)!
	var kn_rx := lerpf(0.0, 68.0, clampf(s_legs_drop, 0.0, 1.0))
	kn_rx = lerpf(kn_rx, 4.0 + landing_squash * 54.0, mecha_w)

	var lag_l := sin(clampf(tf, 0.0, 1.0) * PI) * 4.5
	var stance_splay := lerpf(0.0, 5.5, mecha_w)
	thigh_r_piv.rotation_degrees = Vector3(th_rx + stride * 24.0, -stance_splay, -stance_splay * 0.45)
	thigh_l_piv.rotation_degrees = Vector3(th_rx - stride * 24.0 + lag_l, stance_splay, stance_splay * 0.45)
	shin_r_piv.rotation_degrees = Vector3(kn_rx + maxf(0.0, -stride) * 28.0, 0.0, 0.0)
	shin_l_piv.rotation_degrees = Vector3(kn_rx + maxf(0.0, stride) * 28.0, 0.0, 0.0)

	# =========================================================================
	# 4. STEP 03-05 REAL-METAL MECHA TORSO, HEAD & ARMS
	#    100% hidden inside Jet fuselage during Step 01-02 (ZERO arms dangling under Jet!)
	# =========================================================================
	var show_upper := tf >= 0.25
	torso_piv.visible = show_upper

	# Anchor torso directly onto live pelvis_piv position so the waist NEVER separates by even 1mm mid-transform!
	var tor_emerge := stage(tf, 0.26, 0.44)
	var tor_ger_pos := Vector3(0.0, 0.02, -0.02)
	var tor_connected := pel_pos + _v3(rel["torso_from_pelvis"]) + Vector3(0.0, breath * 0.6, 0.0)
	torso_piv.position = tor_ger_pos.lerp(tor_connected, clampf(s_torso_up, 0.0, 1.0))

	# Keep torso horizontal/low during Gerwalk (-16 deg tilted slightly forward so arms drop below wings!),
	# then swing upright into heroic upright Mecha chest (0 deg) in Step 04-05!
	var tor_rx := lerpf(-22.0, 0.0, clampf(s_torso_up, 0.0, 1.0)) + torso_pitch_recoil
	torso_piv.rotation_degrees = Vector3(tor_rx, torso_yaw_deg, 0.0)

	# Scale torso body cleanly from compact inside belly during Gerwalk -> full heroic armor in Step 04-05!
	var tor_sc_y := lerpf(0.35, 1.0, stage(tf, 0.48, 0.78))
	var tor_sc_xz := lerpf(0.68, 1.0, tor_emerge)
	torso_piv.scale = Vector3(tor_sc_xz, lerpf(0.55, 1.0, stage(tf, 0.46, 0.78)), tor_sc_xz)

	# Head: Hidden until Step 05 -> telescopes UP out of collar with snappy bounce!
	var head_base := _v3(rel["head_from_torso"])
	head_piv.position = head_base + Vector3(0.0, lerpf(-0.32, 0.0, s_head_pop), lerpf(-0.08, 0.0, clampf(s_head_pop, 0.0, 1.0)))
	head_piv.scale = Vector3.ONE * lerpf(0.45, 1.0, clampf(s_head_pop, 0.0, 1.0))
	head_piv.visible = show_upper and (s_head_pop > 0.05)
	var head_yaw_deg := rad_to_deg(aim_yaw) * 0.35 * mecha_w - aim_blend * 10.0 * mecha_w
	var head_pitch_deg := lerpf(20.0, 0.0, clampf(s_head_pop, 0.0, 1.0)) + rad_to_deg(aim_pitch) * 0.3 * mecha_w
	head_piv.rotation_degrees = Vector3(head_pitch_deg, head_yaw_deg, 0.0)

	# Shoulders & Arms (emerge cleanly beneath F-14 wing roots at Step 03 Gerwalk -> Battroid Combat!)
	var sh_r_base := _v3(rel["shoulder_r_from_torso"])
	var sh_l_base := _v3(rel["shoulder_l_from_torso"])
	var ua_r_base := _v3(rel["upper_arm_r_from_sh_r"])
	var ua_l_base := _v3(rel["upper_arm_l_from_sh_l"])
	var fa_r_base := _v3(rel["forearm_r_from_ua_r"])
	var fa_l_base := _v3(rel["forearm_l_from_ua_l"])

	var arm_dep := clampf(s_arms_deploy, 0.0, 1.0)
	var arm_mec := clampf(s_torso_up, 0.0, 1.0)
	# Compensate torso_piv non-uniform scale on arms during Gerwalk so shoulders sit cleanly under wing roots!
	var sh_ger_off_r := Vector3(-0.20, -0.30, 0.14) * (1.0 - arm_mec)
	var sh_ger_off_l := Vector3(0.20, -0.30, 0.14) * (1.0 - arm_mec)
	sh_r_piv.position = sh_r_base + sh_ger_off_r
	sh_l_piv.position = sh_l_base + sh_ger_off_l

	var sh_r_lift := aim_blend * 16.0 * mecha_w + recoil * 8.5
	sh_r_piv.rotation_degrees = Vector3(0.0, 0.0, lerpf(-12.0, -sh_r_lift, arm_mec))
	sh_l_piv.rotation_degrees = Vector3(0.0, 0.0, lerpf(12.0, 6.0, arm_mec))

	ua_r_piv.position = ua_r_base
	ua_l_piv.position = ua_l_base
	fa_r_piv.position = fa_r_base
	fa_l_piv.position = fa_l_base

	var arm_sc := lerpf(0.05, 1.0, arm_dep)
	var arm_y_comp := 1.0 / maxf(torso_piv.scale.y, 0.50)
	sh_r_piv.scale = Vector3(arm_sc, arm_sc * lerpf(arm_y_comp, 1.0, arm_mec), arm_sc)
	sh_l_piv.scale = Vector3(arm_sc, arm_sc * lerpf(arm_y_comp, 1.0, arm_mec), arm_sc)
	sh_r_piv.visible = show_upper and arm_dep > 0.04
	sh_l_piv.visible = show_upper and arm_dep > 0.04

	var vib_x := sin(anim_time * 95.0) * charge_level * 1.4
	var vib_z := cos(anim_time * 110.0) * charge_level * 1.1

	# Right arm: Aimed forward in Gerwalk (-45 deg) -> Heroic idle (-12 deg) or Raised Laser Aim (-78 deg)!
	var ua_r_rx := lerpf(-38.0, lerpf(-14.0, -78.0 + rad_to_deg(aim_pitch), aim_blend), arm_mec) + recoil * 18.0 + vib_x
	var ua_r_rz := lerpf(-8.0, lerpf(-4.0, -8.0, aim_blend), arm_mec) + vib_z
	var ua_r_ry := lerpf(0.0, lerpf(0.0, -10.0, aim_blend), arm_mec)
	ua_r_piv.rotation_degrees = Vector3(ua_r_rx, ua_r_ry, ua_r_rz)
	fa_r_piv.rotation_degrees = Vector3(lerpf(-42.0, lerpf(-24.0, -14.0, aim_blend), arm_mec) + recoil * 12.0, 0.0, 0.0)

	# Left arm: Counter-balanced in Gerwalk (-26 deg) -> Athletic Mecha combat guard!
	var ua_l_rx := lerpf(-24.0, lerpf(-10.0, -28.0, aim_blend), arm_mec) - stride * 18.0
	var ua_l_rz := lerpf(10.0, lerpf(6.0, 14.0, aim_blend), arm_mec)
	ua_l_piv.rotation_degrees = Vector3(ua_l_rx, 0.0, ua_l_rz)
	fa_l_piv.rotation_degrees = Vector3(lerpf(-46.0, lerpf(-26.0, -48.0, aim_blend), arm_mec), 0.0, 0.0)

	# =========================================================================
	# 5. REAL-METAL TWIN-BARREL RAIL RIFLE (Hidden in Jet bay -> Right Hand in Gerwalk & Mecha!)
	# =========================================================================
	rifle_piv.visible = s_rifle_grab > 0.06
	if rifle_piv.visible:
		var hand_rel := _v3(rel["hand_r_from_forearm_r"])
		var hand_in_chassis: Transform3D = (
			torso_piv.transform
			* sh_r_piv.transform
			* ua_r_piv.transform
			* fa_r_piv.transform
			* Transform3D(Basis.from_euler(Vector3(deg_to_rad(82.0), 0.0, 0.0)), hand_rel + Vector3(0.0, 0.02, 0.05))
		)
		var hand_basis := hand_in_chassis.basis.orthonormalized()
		# Keep barrel 100% level horizontal along +Z during firing (kick straight back along -Z, ZERO upward pitch bend!)
		var aim_basis := Basis.from_euler(Vector3(aim_pitch, aim_yaw * 0.72, 0.0)).orthonormalized()
		var ger_aim := Basis.IDENTITY
		var target_b := ger_aim.slerp(hand_basis, arm_mec).orthonormalized()
		target_b = target_b.slerp(aim_basis, clampf(aim_blend * mecha_w, 0.0, 1.0)).orthonormalized()

		var belly_origin := Vector3(-0.34, -0.22, 0.20)
		var r_origin := belly_origin.lerp(hand_in_chassis.origin - target_b.z * (recoil * 0.14), s_rifle_grab)
		var r_sc := lerpf(0.35, 1.0, s_rifle_grab)
		rifle_piv.transform = Transform3D(target_b.scaled(Vector3.ONE * r_sc), r_origin)
