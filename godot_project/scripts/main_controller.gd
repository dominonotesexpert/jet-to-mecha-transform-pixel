extends Node

const ValkyrieRigScript := preload("res://scripts/valkyrie_rig.gd")

# V2.6 MASTER CONTROLLER — 640x360 Real-Metal PBR Pixel Art (exact 3x integer scale to 1080p!)
# + PROVEN 2026-12-07 F-14/F-15 Supersonic Mach Shock Diamond Afterburners
# + REAL KanaWorks Sakuga VFX + patch-gg-pixelfx 3-Layer Mega-Plasma Beam + Charge Vortex!
# + REAL 4-Layer Anime Fireball + Plasma Rupture + Shattering 14-Shard Target Drone Explosion!

const NATIVE_W := 640
const NATIVE_H := 360
const FPS := 60.0
const SHOWCASE_DUR := 22.0

var run_mode := "interactive"  # "interactive" | "qa" | "render"
var sim_time := 0.0
var slow_mo := false
var paint_mode := 0
var pixel_mode := 1.0
var split_x := 0.0

# Interactive player controls
var target_tf := 0.0
var cur_tf := 0.0
var cam_yaw := 0.62
var cam_pitch := 0.28
var cam_dist := 4.4
var cam_target := Vector3(0.0, 1.40, 0.0)
var dragging := false
var last_mouse := Vector2.ZERO
var laser_timer := -1.0
var mech_pos := Vector3.ZERO

# Core scene nodes
var world_root: Node3D
var vfx_root: Node3D
var hd_world: Node3D
var rig: Node3D
var hd_rig: Node3D
var bg_rect: ColorRect
var bg_mat: ShaderMaterial
var pixel_rect: ColorRect
var pixel_mat: ShaderMaterial
var hd_clip: Control
var hd_rect: ColorRect
var hd_mat: ShaderMaterial
var split_line: ColorRect

var mecha_vp: SubViewport
var vfx_vp: SubViewport
var hd_vp: SubViewport
var cam_mecha: Camera3D
var cam_vfx: Camera3D
var cam_hd: Camera3D

# REAL SAKUGA + PIXELFX 3-LAYER CAMERA-ALIGNED PLASMA BEAM RIBBONS (ZERO plastic cylinders!)
var beam_sakuga_quad: MeshInstance3D
var beam_sakuga_mat: ShaderMaterial
var beam_pfx_quad: MeshInstance3D
var beam_pfx_mat: ShaderMaterial
var beam_lightning_quad: MeshInstance3D
var beam_lightning_mat: ShaderMaterial

# REAL SAKUGA + PIXELFX BILLBOARDS (Charge Vortex, Crit Starburst, Plasma Rupture, Giant Fireball, Big Pixel Explosion, Landing!)
var fx_charge_vortex: Sprite3D
var fx_charge_arcs: Sprite3D
var fx_crit_hit: Sprite3D
var fx_blue_blast: Sprite3D
var fx_plasma_ring: Sprite3D
var fx_fire_expl: Sprite3D
var fx_big_expl: Sprite3D
var fx_landing: Sprite3D

# Armored Sci-Fi Target Drone + 14 Shattering 3D Debris Chunks & Embers!
var target_drone: Node3D
var target_drone_mats: Array[StandardMaterial3D] = []
var target_core_mat: StandardMaterial3D
var drone_shards: Array[Dictionary] = []  # {node, vel, rot_vel, base_col}
var shadow_disc: MeshInstance3D

# HUD labels
var lbl_title: Label
var lbl_sub: Label
var lbl_status: Label
var hud_layer: CanvasLayer

# QA / Render capture state
var qa_idx := 0
var qa_wait := 0
var qa_total := 8
var render_frame := 0
var render_total := int(SHOWCASE_DUR * FPS)
var rgb_file: FileAccess
var rgb_path := ""
var qa_dir := ""


func _load_tex(res_path: String) -> ImageTexture:
	var abs_path := ProjectSettings.globalize_path(res_path)
	var img := Image.new()
	var err := img.load(abs_path)
	if err != OK:
		push_error("Failed loading image: " + abs_path)
		return ImageTexture.new()
	return ImageTexture.create_from_image(img)


func _vp_size() -> Vector2:
	var s := get_viewport().get_visible_rect().size
	if s.x < 64.0 or s.y < 64.0:
		return Vector2(1280.0, 720.0)
	return s


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	for a in args:
		if a == "--qa":
			run_mode = "qa"
		elif a == "--render":
			run_mode = "render"
		elif a == "--hook-18s":
			run_mode = "hook18"
		elif a == "--hook-qa":
			run_mode = "hook_qa"
		elif a.begins_with("--out="):
			rgb_path = a.substr(6)
		elif a.begins_with("--qadir="):
			qa_dir = a.substr(8)

	_build_scene()
	_build_hud()

	if run_mode == "qa":
		if qa_dir == "":
			qa_dir = ProjectSettings.globalize_path("res://../frames/qa_v2")
		DirAccess.make_dir_recursive_absolute(qa_dir)
		qa_idx = 0
		qa_wait = 0
		_apply_qa_preset(0)
	elif run_mode == "render":
		if rgb_path == "":
			rgb_path = ProjectSettings.globalize_path("res://../frames/showcase_v2_raw.rgb24")
		DirAccess.make_dir_recursive_absolute(rgb_path.get_base_dir())
		rgb_file = FileAccess.open(rgb_path, FileAccess.WRITE)
		render_frame = 0
		_apply_showcase_time(0.0)
	elif run_mode == "hook18":
		hud_layer.visible = false
		render_total = 1080  # 18.00s @ 60fps
		if rgb_path == "":
			rgb_path = ProjectSettings.globalize_path("res://../frames/hook18_raw.rgb")
		DirAccess.make_dir_recursive_absolute(rgb_path.get_base_dir())
		rgb_file = FileAccess.open(rgb_path, FileAccess.WRITE)
		render_frame = 0
		_apply_hook18_time(0.0)
	elif run_mode == "hook_qa":
		hud_layer.visible = false
		if qa_dir == "":
			qa_dir = ProjectSettings.globalize_path("res://../frames/qa_hook18")
		DirAccess.make_dir_recursive_absolute(qa_dir)
		qa_idx = 0
		qa_wait = 0
		qa_total = 6
		_apply_hook18_qa(0)


func _build_scene() -> void:
	var vs := _vp_size()

	bg_rect = ColorRect.new()
	bg_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg_mat = ShaderMaterial.new()
	bg_mat.shader = load("res://shaders/hangar_sky_bg.gdshader")
	bg_mat.set_shader_parameter("grid_size", Vector2(NATIVE_W, NATIVE_H))
	bg_rect.material = bg_mat
	add_child(bg_rect)

	mecha_vp = SubViewport.new()
	mecha_vp.size = Vector2i(NATIVE_W, NATIVE_H)
	mecha_vp.transparent_bg = true
	mecha_vp.msaa_3d = Viewport.MSAA_DISABLED
	mecha_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	mecha_vp.own_world_3d = true
	add_child(mecha_vp)

	world_root = Node3D.new()
	mecha_vp.add_child(world_root)

	cam_mecha = Camera3D.new()
	cam_mecha.fov = 35.0
	cam_mecha.near = 0.08
	cam_mecha.far = 120.0
	cam_mecha.cull_mask = 1
	cam_mecha.current = true
	world_root.add_child(cam_mecha)

	vfx_vp = SubViewport.new()
	vfx_vp.size = Vector2i(NATIVE_W, NATIVE_H)
	vfx_vp.transparent_bg = true
	vfx_vp.msaa_3d = Viewport.MSAA_DISABLED
	vfx_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vfx_vp.own_world_3d = true
	add_child(vfx_vp)

	vfx_root = Node3D.new()
	vfx_vp.add_child(vfx_root)

	cam_vfx = Camera3D.new()
	cam_vfx.fov = 35.0
	cam_vfx.near = 0.08
	cam_vfx.far = 120.0
	cam_vfx.current = true
	vfx_root.add_child(cam_vfx)

	hd_vp = SubViewport.new()
	hd_vp.size = Vector2i(int(vs.x), int(vs.y))
	hd_vp.transparent_bg = true
	hd_vp.msaa_3d = Viewport.MSAA_DISABLED
	hd_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	hd_vp.own_world_3d = true
	add_child(hd_vp)

	hd_world = Node3D.new()
	hd_vp.add_child(hd_world)

	cam_hd = Camera3D.new()
	cam_hd.fov = 35.0
	cam_hd.near = 0.08
	cam_hd.far = 120.0
	cam_hd.current = true
	hd_world.add_child(cam_hd)

	var metal_shader: Shader = load("res://shaders/mecha_metal_pbr.gdshader")
	rig = ValkyrieRigScript.new()
	world_root.add_child(rig)
	rig.setup(metal_shader, 1)

	hd_rig = ValkyrieRigScript.new()
	hd_world.add_child(hd_rig)
	hd_rig.setup(metal_shader, 1)
	hd_rig.set_render_style(0.0, 0)

	# Ground contact shadow disc (alpha = 0.42 < 0.5 -> real Z-buffer UNDER feet & ZERO 1px outline!)
	shadow_disc = MeshInstance3D.new()
	var disc_mesh := CylinderMesh.new()
	disc_mesh.top_radius = 0.80
	disc_mesh.bottom_radius = 0.80
	disc_mesh.height = 0.008
	shadow_disc.mesh = disc_mesh
	var sh_mat := StandardMaterial3D.new()
	sh_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	sh_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	sh_mat.albedo_color = Color(0.01, 0.02, 0.06, 0.42)
	shadow_disc.material_override = sh_mat
	shadow_disc.position = Vector3(0.0, -0.005, 0.0)
	world_root.add_child(shadow_disc)

	_build_vfx()

	var post_shader: Shader = load("res://shaders/pixel_post_v2_mach.gdshader")
	pixel_rect = ColorRect.new()
	pixel_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	pixel_mat = ShaderMaterial.new()
	pixel_mat.shader = post_shader
	pixel_mat.set_shader_parameter("mecha_tex", mecha_vp.get_texture())
	pixel_mat.set_shader_parameter("vfx_tex", vfx_vp.get_texture())
	pixel_mat.set_shader_parameter("grid_size", Vector2(NATIVE_W, NATIVE_H))
	pixel_rect.material = pixel_mat
	add_child(pixel_rect)

	hd_clip = Control.new()
	hd_clip.position = Vector2.ZERO
	hd_clip.size = vs
	hd_clip.clip_contents = true
	hd_clip.visible = false
	add_child(hd_clip)

	hd_rect = ColorRect.new()
	hd_rect.position = Vector2.ZERO
	hd_rect.size = vs
	hd_mat = ShaderMaterial.new()
	hd_mat.shader = post_shader
	hd_mat.set_shader_parameter("mecha_tex", hd_vp.get_texture())
	hd_mat.set_shader_parameter("vfx_tex", vfx_vp.get_texture())
	hd_mat.set_shader_parameter("grid_size", Vector2(NATIVE_W, NATIVE_H))
	hd_mat.set_shader_parameter("pixel_enabled", 0.0)
	hd_mat.set_shader_parameter("outline_strength", 0.0)
	hd_rect.material = hd_mat
	hd_clip.add_child(hd_rect)

	split_line = ColorRect.new()
	split_line.color = Color(0.24, 0.92, 1.0, 0.95)
	split_line.size = Vector2(3, vs.y)
	split_line.visible = false
	add_child(split_line)


func _make_beam_ribbon(res_path: String, cols: float, rows: float, tint: Vector3, inten: float, rprio: int = 11) -> Array:
	var quad := MeshInstance3D.new()
	var qm := QuadMesh.new()
	qm.size = Vector2(1.0, 1.0)
	quad.mesh = qm
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/sakuga_flipbook_3d.gdshader")
	mat.render_priority = rprio
	mat.set_shader_parameter("sheet_tex", _load_tex(res_path))
	mat.set_shader_parameter("grid_cols", cols)
	mat.set_shader_parameter("grid_rows", rows)
	mat.set_shader_parameter("frame_idx", 0.0)
	mat.set_shader_parameter("tint_col", tint)
	mat.set_shader_parameter("intensity", inten)
	mat.set_shader_parameter("alpha_boost", 1.15)
	quad.material_override = mat
	quad.visible = false
	vfx_root.add_child(quad)
	return [quad, mat]


func _build_vfx() -> void:
	# 1. THREE-LAYER REAL ANIME SAKUGA + PIXELFX PLASMA BEAM RIBBONS (100% COAXIAL via render_priority, ZERO parallax bend!)
	var b1 := _make_beam_ribbon("res://assets/vfx/sakuga_beam_cyan.png", 4.0, 8.0, Vector3(0.32, 0.92, 1.15), 0.96, 11)
	beam_sakuga_quad = b1[0]
	beam_sakuga_mat = b1[1]

	var b2 := _make_beam_ribbon("res://assets/vfx/pfx_cyan_beam.png", 4.0, 9.0, Vector3(0.65, 1.02, 1.18), 1.08, 12)
	beam_pfx_quad = b2[0]
	beam_pfx_mat = b2[1]
	# Flip horizontally so origin ring sits at rifle muzzle AND shift V by exact measured +0.0931 so ALL 3 beams fuse 100% coaxially!
	beam_pfx_mat.set_shader_parameter("flip_x", 1.0)
	beam_pfx_mat.set_shader_parameter("offset_v", 0.0931)

	var b3 := _make_beam_ribbon("res://assets/vfx/sakuga_lightning_cyan.png", 4.0, 8.0, Vector3(0.42, 0.96, 1.32), 1.22, 13)
	beam_lightning_quad = b3[0]
	beam_lightning_mat = b3[1]

	# 2. REAL SAKUGA + PIXELFX CHARGE-UP VORTEX & MULTI-LAYER EXPLOSION BILLBOARDS (framed cleanly inside 16:9!)
	fx_charge_vortex = _make_fx_sprite("res://assets/vfx/sakuga_charge_cyan.png", 8, 8, 0.014, true, 12)
	fx_charge_arcs   = _make_fx_sprite("res://assets/vfx/cyan_charge_sheet.png", 8, 11, 0.010, true, 13)
	fx_crit_hit      = _make_fx_sprite("res://assets/vfx/pfx_crit_hit_clean.png", 7, 4, 0.017, true, 18)
	fx_plasma_ring   = _make_fx_sprite("res://assets/vfx/cyan_plasma_blast_sheet.png", 7, 8, 0.014, true, 14)
	fx_blue_blast    = _make_fx_sprite("res://assets/vfx/sakuga_blue_blast.png", 8, 6, 0.016, true, 15)
	fx_fire_expl     = _make_fx_sprite("res://assets/vfx/sakuga_fire_explosion.png", 8, 7, 0.019, false, 16)
	fx_big_expl      = _make_fx_sprite("res://assets/vfx/pfx_big_explosion_trim.png", 8, 8, 0.016, false, 17)
	fx_landing       = _make_fx_sprite("res://assets/vfx/heavy_landing_sheet.png", 5, 10, 0.020, false, 10)
	for sp in [fx_charge_vortex, fx_charge_arcs, fx_crit_hit, fx_plasma_ring, fx_blue_blast, fx_fire_expl, fx_big_expl, fx_landing]:
		vfx_root.add_child(sp)

	# 3. REAL METALLIC ARMORED SCI-FI ASSAULT TARGET DRONE (shaded dark gunmetal + glowing crimson sensor core!)
	target_drone = Node3D.new()
	target_drone.position = Vector3(-0.35, 1.48, 3.85)
	target_drone.visible = false
	world_root.add_child(target_drone)

	var drone_light := DirectionalLight3D.new()
	drone_light.rotation_degrees = Vector3(-42.0, 32.0, 0.0)
	drone_light.light_energy = 1.6
	world_root.add_child(drone_light)

	var armor_dark := StandardMaterial3D.new()
	armor_dark.albedo_color = Color(0.32, 0.38, 0.48)
	armor_dark.metallic = 0.14
	armor_dark.roughness = 0.36
	armor_dark.emission_enabled = true
	armor_dark.emission = Color(0.08, 0.11, 0.16)
	target_drone_mats.append(armor_dark)

	var armor_trim := StandardMaterial3D.new()
	armor_trim.albedo_color = Color(0.68, 0.76, 0.86)
	armor_trim.metallic = 0.18
	armor_trim.roughness = 0.28
	armor_trim.emission_enabled = true
	armor_trim.emission = Color(0.14, 0.18, 0.24)
	target_drone_mats.append(armor_trim)

	# Sleek armored octagonal/sphere core + 4 swept X-wings + twin thruster pods!
	var hull := MeshInstance3D.new()
	var hm := SphereMesh.new()
	hm.radius = 0.34
	hm.height = 0.56
	hm.radial_segments = 8
	hm.rings = 4
	hull.mesh = hm
	hull.material_override = armor_dark
	target_drone.add_child(hull)

	var band := MeshInstance3D.new()
	var bdm := CylinderMesh.new()
	bdm.top_radius = 0.38
	bdm.bottom_radius = 0.38
	bdm.height = 0.16
	bdm.radial_segments = 8
	band.mesh = bdm
	band.material_override = armor_trim
	target_drone.add_child(band)

	for sx in [-1.0, 1.0]:
		for sy in [-1.0, 1.0]:
			var fin := MeshInstance3D.new()
			var fm := BoxMesh.new()
			fm.size = Vector3(0.46, 0.06, 0.28)
			fin.mesh = fm
			fin.position = Vector3(sx * 0.44, sy * 0.24, 0.04)
			fin.rotation_degrees = Vector3(0.0, sx * -14.0, sx * sy * 34.0)
			fin.material_override = armor_trim
			target_drone.add_child(fin)

	target_core_mat = StandardMaterial3D.new()
	target_core_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	target_core_mat.albedo_color = Color(1.0, 0.22, 0.18)

	var eye := MeshInstance3D.new()
	var em := SphereMesh.new()
	em.radius = 0.16
	em.height = 0.32
	eye.mesh = em
	eye.position = Vector3(0.0, 0.0, -0.26)
	eye.material_override = target_core_mat
	target_drone.add_child(eye)

	var ring := MeshInstance3D.new()
	var rm := TorusMesh.new()
	rm.inner_radius = 0.54
	rm.outer_radius = 0.58
	rm.rings = 20
	rm.ring_segments = 6
	ring.mesh = rm
	ring.rotation_degrees = Vector3(72.0, 0.0, 18.0)
	ring.material_override = target_core_mat
	target_drone.add_child(ring)

	# 4. 14 SHATTERING 3D ARMOR DEBRIS CHUNKS + BLAZING EXPLOSION EMBERS!
	var shard_dirs := [
		Vector3( 1.2,  1.8, -0.6), Vector3(-1.4,  1.6,  0.5), Vector3( 0.8,  2.2,  0.9),
		Vector3(-0.9,  2.0, -1.0), Vector3( 1.8,  0.7,  0.3), Vector3(-1.7,  0.9, -0.4),
		Vector3( 0.4,  1.4, -1.6), Vector3(-0.5,  1.5,  1.5), Vector3( 1.3, -0.3,  1.1),
		Vector3(-1.2, -0.2, -1.2), Vector3( 0.2,  2.6, -0.2), Vector3(-1.6,  1.9,  0.8),
		Vector3( 1.5,  1.5, -1.2), Vector3(-0.6,  2.4,  0.9),
	]
	for i in range(shard_dirs.size()):
		var sh := MeshInstance3D.new()
		var bm := BoxMesh.new()
		var is_ember := (i >= 8)
		bm.size = Vector3(0.06, 0.03, 0.07) if is_ember else Vector3(0.11, 0.04, 0.14)
		sh.mesh = bm
		var sm := StandardMaterial3D.new()
		sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		var base_c := Color(1.0, 0.68, 0.20) if is_ember else Color(0.32, 0.38, 0.48)
		sm.albedo_color = base_c
		sh.material_override = sm
		sh.visible = false
		vfx_root.add_child(sh)
		drone_shards.append({
			"node": sh,
			"mat": sm,
			"vel": shard_dirs[i] * (2.6 if is_ember else 1.85),
			"rot": Vector3(260.0 + i * 35.0, 190.0 - i * 28.0, 310.0 + i * 22.0),
			"is_ember": is_ember,
			"base_col": base_c,
		})


func _make_fx_sprite(res_path: String, hframes: int, vframes: int, pix_sz: float, boost: bool, rprio: int = 10) -> Sprite3D:
	var sp := Sprite3D.new()
	sp.texture = _load_tex(res_path)
	sp.hframes = hframes
	sp.vframes = vframes
	sp.pixel_size = pix_sz
	sp.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	sp.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	sp.shaded = false
	sp.no_depth_test = true
	sp.render_priority = rprio
	if boost:
		sp.modulate = Color(1.18, 1.25, 1.32, 1.0)
	sp.visible = false
	return sp


func _build_hud() -> void:
	hud_layer = CanvasLayer.new()
	add_child(hud_layer)

	var root_ctl := Control.new()
	root_ctl.set_anchors_preset(Control.PRESET_FULL_RECT)
	root_ctl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_layer.add_child(root_ctl)

	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.03, 0.06, 0.13, 0.78)
	sb.border_color = Color(0.22, 0.84, 1.0, 0.75)
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(8)
	sb.content_margin_left = 14
	sb.content_margin_right = 14
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8

	var pnl_l := PanelContainer.new()
	pnl_l.anchor_left = 0.0
	pnl_l.anchor_top = 0.0
	pnl_l.offset_left = 20
	pnl_l.offset_top = 16
	pnl_l.add_theme_stylebox_override("panel", sb)
	root_ctl.add_child(pnl_l)

	var vb := VBoxContainer.new()
	pnl_l.add_child(vb)

	lbl_title = Label.new()
	lbl_title.text = "VALKYRIE VF-X · REAL-METAL 640×360 PIXEL"
	lbl_title.add_theme_font_size_override("font_size", 18)
	lbl_title.add_theme_color_override("font_color", Color(0.94, 0.98, 1.0))
	vb.add_child(lbl_title)

	lbl_sub = Label.new()
	lbl_sub.text = "NB3 Metal Concept → Tripo 4K PBR → Sakuga VFX & Mach Pixel"
	lbl_sub.add_theme_font_size_override("font_size", 12)
	lbl_sub.add_theme_color_override("font_color", Color(0.45, 0.88, 1.0))
	vb.add_child(lbl_sub)

	var pnl_r := PanelContainer.new()
	pnl_r.anchor_left = 1.0
	pnl_r.anchor_right = 1.0
	pnl_r.anchor_top = 0.0
	pnl_r.offset_left = -350
	pnl_r.offset_right = -20
	pnl_r.offset_top = 16
	pnl_r.add_theme_stylebox_override("panel", sb.duplicate())
	root_ctl.add_child(pnl_r)

	lbl_status = Label.new()
	lbl_status.text = "FORM: FIGHTER JET  |  640×360 PIXEL"
	lbl_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	lbl_status.add_theme_font_size_override("font_size", 14)
	lbl_status.add_theme_color_override("font_color", Color(0.86, 0.96, 1.0))
	pnl_r.add_child(lbl_status)


func _update_camera(shake_amp: float = 0.0) -> void:
	var shake := Vector3.ZERO
	if shake_amp > 0.001:
		shake = Vector3(
			sin(sim_time * 93.0) * shake_amp,
			cos(sim_time * 117.0) * shake_amp * 0.85,
			sin(sim_time * 71.0) * shake_amp * 0.5
		)
	var cp := cos(cam_pitch)
	var eye := cam_target + Vector3(
		sin(cam_yaw) * cp * cam_dist,
		sin(cam_pitch) * cam_dist,
		cos(cam_yaw) * cp * cam_dist
	) + shake

	cam_mecha.position = eye
	cam_mecha.look_at(cam_target + shake * 0.4, Vector3.UP)
	cam_vfx.global_transform = cam_mecha.global_transform
	cam_hd.global_transform = cam_mecha.global_transform

	bg_mat.set_shader_parameter("u_cam_yaw", cam_yaw)
	bg_mat.set_shader_parameter("u_cam_pitch", cam_pitch)


func _project_nozzle(world_pos: Vector3, exhaust_dir: Vector3, power: float, width_sc: float) -> Dictionary:
	if power <= 0.04 or cam_mecha.is_position_behind(world_pos):
		return {"noz": Vector4(0.0, 0.0, 0.0, 1.0), "dir": Vector2(-1.0, 0.0), "occ": 1.0}

	var p0 := cam_mecha.unproject_position(world_pos)
	var tip_world := world_pos + exhaust_dir.normalized() * 1.15
	if cam_mecha.is_position_behind(tip_world):
		tip_world = world_pos + exhaust_dir.normalized() * 0.25
	var p1 := cam_mecha.unproject_position(tip_world)
	var d2 := p1 - p0
	var d_len := d2.length()
	var dir2 := (d2 / d_len) if d_len > 0.5 else Vector2(-0.85, 0.40)

	var px_per_m := d_len / 1.15
	var foreshort := clampf(px_per_m / 95.0, 0.42, 1.38)
	var cam_to_noz := (cam_mecha.global_position - world_pos).normalized()
	var occ := 1.0 if exhaust_dir.normalized().dot(cam_to_noz) < 0.15 else 0.0

	return {
		"noz": Vector4(p0.x, p0.y, power * foreshort, width_sc),
		"dir": dir2,
		"occ": occ
	}


func _update_mach_afterburners(power: float) -> void:
	pixel_mat.set_shader_parameter("time_sec", sim_time)
	hd_mat.set_shader_parameter("time_sec", sim_time)

	var n0_data := {"noz": Vector4(0, 0, 0, 1), "dir": Vector2(-1, 0), "occ": 1.0}
	var n1_data := {"noz": Vector4(0, 0, 0, 1), "dir": Vector2(-1, 0), "occ": 1.0}
	var ab_mid := Vector3.ZERO
	var ab_glow := 0.0

	if power > 0.05:
		if cur_tf < 0.36:
			var p_l: Vector3 = rig.jet_noz_l.global_position
			var p_r: Vector3 = rig.jet_noz_r.global_position
			var dir_w: Vector3 = (-rig.jet_core_piv.global_transform.basis.z).normalized()
			n0_data = _project_nozzle(p_l, dir_w, power * 1.18, 1.05)
			n1_data = _project_nozzle(p_r, dir_w, power * 1.18, 1.05)
			ab_mid = (p_l + p_r) * 0.5
			ab_glow = power * 1.15
		elif cur_tf < 0.85:
			var p_l: Vector3 = rig.ankle_noz_l.global_position
			var p_r: Vector3 = rig.ankle_noz_r.global_position
			var dir_vtol: Vector3 = (Vector3.DOWN * 0.90 + (-rig.chassis.global_transform.basis.z) * 0.44).normalized()
			n0_data = _project_nozzle(p_l, dir_vtol, power * 0.92, 0.82)
			n1_data = _project_nozzle(p_r, dir_vtol, power * 0.92, 0.82)
			n0_data["occ"] = 1.0
			n1_data["occ"] = 1.0
			ab_mid = (p_l + p_r) * 0.5
			ab_glow = power * 0.85
		else:
			var p_l: Vector3 = rig.ankle_noz_l.global_position
			var p_r: Vector3 = rig.ankle_noz_r.global_position
			var dir_b: Vector3 = (-rig.chassis.global_transform.basis.z * 0.72 + Vector3.DOWN * 0.68).normalized()
			n0_data = _project_nozzle(p_l, dir_b, power * 0.72, 0.75)
			n1_data = _project_nozzle(p_r, dir_b, power * 0.72, 0.75)
			ab_mid = (p_l + p_r) * 0.5
			ab_glow = power * 0.75

	for pm in [pixel_mat, hd_mat]:
		pm.set_shader_parameter("nozzle0", n0_data["noz"])
		pm.set_shader_parameter("nozzle1", n1_data["noz"])
		pm.set_shader_parameter("thrust_dir0", n0_data["dir"])
		pm.set_shader_parameter("thrust_dir1", n1_data["dir"])
		pm.set_shader_parameter("nozzle_occlude", Vector2(n0_data["occ"], n1_data["occ"]))

	rig.set_afterburner_glow(ab_mid, ab_glow)
	if split_x > 0.005:
		hd_rig.set_afterburner_glow(ab_mid, ab_glow)


# Orient a camera-facing 3D Sakuga Beam Ribbon quad cleanly from muzzle (UV.x=0) to target (UV.x=1)!
func _orient_beam_quad(quad: MeshInstance3D, start_pt: Vector3, end_pt: Vector3, ribbon_h: float, cam_offset: float) -> void:
	var vec := end_pt - start_pt
	var beam_len := maxf(vec.length(), 0.25)
	var x_ax := vec / beam_len
	var mid := (start_pt + end_pt) * 0.5
	var to_cam := (cam_vfx.global_position - mid).normalized()
	var y_ax := x_ax.cross(to_cam)
	if y_ax.length_squared() < 0.0001:
		y_ax = Vector3.UP
	else:
		y_ax = y_ax.normalized()
	var z_ax := x_ax.cross(y_ax).normalized()
	var b := Basis(x_ax * (beam_len * 1.08), y_ax * ribbon_h, z_ax)
	quad.global_transform = Transform3D(b, mid + to_cam * cam_offset)


func _update_laser_and_explosion(charge_u: float, fire_u: float, blast_u: float, target_dist: float, show_drone_base: bool) -> float:
	var m_pos: Vector3 = (rig.muzzle_marker as Node3D).global_position
	# Lock beam & target drone 100% RAZOR-STRAIGHT along the exact horizontal extension of the rifle barrel!
	var r_piv: Node3D = rig.rifle_piv as Node3D
	var barrel_dir: Vector3 = r_piv.global_transform.basis.z.normalized()
	if barrel_dir.length_squared() < 0.01:
		barrel_dir = Vector3(0.0, 0.0, 1.0)
	var target_pt: Vector3 = m_pos + barrel_dir * target_dist
	var beam_dir: Vector3 = barrel_dir
	var shake := 0.0

	# -------------------------------------------------------------------------
	# PHASE 1: ANIME SAKUGA WHIRLING CHARGE VORTEX + CRACKLING LIGHTNING ARCS!
	# -------------------------------------------------------------------------
	if charge_u > 0.01 and fire_u <= 0.01:
		fx_charge_vortex.visible = true
		fx_charge_vortex.global_position = m_pos
		fx_charge_vortex.frame = clampi(int(charge_u * 59.0), 0, 59)

		fx_charge_arcs.visible = true
		fx_charge_arcs.global_position = m_pos
		fx_charge_arcs.frame = clampi(int(charge_u * 70.0), 0, 81)

		rig.set_beam_lighting(m_pos, charge_u * 2.4, 0.45 + charge_u * 1.6)
		shake = charge_u * 0.020
	else:
		fx_charge_vortex.visible = false
		fx_charge_arcs.visible = false

	# -------------------------------------------------------------------------
	# PHASE 2: 3-LAYER SAKUGA + PIXELFX MEGA-PLASMA LASER CANNON!
	#   (KanaWorks light_column_03 + patch-gg-pixelfx arcane-beam + KanaWorks thunder_strike_03!)
	# -------------------------------------------------------------------------
	if fire_u > 0.01 and fire_u < 0.99:
		# All 3 beam layers share the EXACT same straight 3D centerline starting at rifle muzzle (cam_offset=0 -> ZERO bend/parallax!)
		var b_start: Vector3 = m_pos - beam_dir * 0.12
		var b_end: Vector3 = target_pt + beam_dir * 0.08
		var pulse_h := 0.94 + 0.10 * sin(sim_time * 68.0)

		beam_sakuga_quad.visible = true
		_orient_beam_quad(beam_sakuga_quad, b_start, b_end, 1.50 * pulse_h, 0.0)
		beam_sakuga_mat.set_shader_parameter("frame_idx", float(clampi(int(fire_u * 31.0), 0, 31)))

		beam_pfx_quad.visible = true
		_orient_beam_quad(beam_pfx_quad, b_start, b_end, 1.15 * pulse_h, 0.0)
		beam_pfx_mat.set_shader_parameter("frame_idx", float(int(sim_time * 36.0) % 36))

		beam_lightning_quad.visible = true
		_orient_beam_quad(beam_lightning_quad, b_start, b_end, 1.42 * pulse_h, 0.0)
		beam_lightning_mat.set_shader_parameter("frame_idx", float(int(sim_time * 42.0) % 32))

		var env := sin(clampf(fire_u, 0.0, 1.0) * PI)
		var pwr := clampf(pow(env, 0.35), 0.1, 1.2)
		rig.set_beam_lighting(m_pos + beam_dir * 0.40, 1.85 * pwr, 1.35 * pwr)
		var flash := 0.45 * pwr + (0.40 if fire_u < 0.08 else 0.0)
		pixel_mat.set_shader_parameter("beam_flash", flash)
		hd_mat.set_shader_parameter("beam_flash", flash)
		bg_mat.set_shader_parameter("u_beam_flash", flash)
		shake = maxf(shake, 0.072 * pwr)
	else:
		beam_sakuga_quad.visible = false
		beam_pfx_quad.visible = false
		beam_lightning_quad.visible = false
		if charge_u <= 0.01:
			rig.set_beam_lighting(m_pos, 0.0, 0.0)
		pixel_mat.set_shader_parameter("beam_flash", 0.0)
		hd_mat.set_shader_parameter("beam_flash", 0.0)
		bg_mat.set_shader_parameter("u_beam_flash", 0.0)

	# -------------------------------------------------------------------------
	# PHASE 3: TARGET DRONE HIT-FLASH -> SHATTER INTO 14 DEBRIS CHUNKS ->
	#          4-LAYER MASSIVE ANIME FIREBALL + PLASMA RUPTURE + PIXELFX EXPLOSION!
	# -------------------------------------------------------------------------
	var drone_shattered := blast_u >= 0.14
	target_drone.visible = show_drone_base and (not drone_shattered)
	if target_drone.visible:
		var hit_jit := Vector3.ZERO
		if blast_u > 0.01:
			hit_jit = Vector3(sin(sim_time * 160.0), cos(sim_time * 190.0), sin(sim_time * 130.0)) * 0.11
			# Blinding white hit-flash right before detonation!
			for dm in target_drone_mats:
				dm.albedo_color = Color(2.0, 2.2, 2.4)
			target_core_mat.albedo_color = Color(2.5, 2.5, 2.5)
		else:
			target_drone_mats[0].albedo_color = Color(0.32, 0.38, 0.48)
			target_drone_mats[1].albedo_color = Color(0.68, 0.76, 0.86)
			target_core_mat.albedo_color = Color(1.0, 0.26, 0.20)
		target_drone.position = target_pt + hit_jit

	# Shattered 3D Armor Shards & Burning Embers blasting outward with parabolic gravity!
	if blast_u >= 0.12 and blast_u < 0.98:
		var dt_sh := (blast_u - 0.12) * 1.15
		for sd in drone_shards:
			var nd: MeshInstance3D = sd["node"]
			var vel: Vector3 = sd["vel"]
			var rv: Vector3 = sd["rot"]
			nd.visible = true
			nd.global_position = target_pt + vel * dt_sh + Vector3(0.0, -2.9 * dt_sh * dt_sh, 0.0)
			nd.rotation_degrees = rv * dt_sh
			var sc := clampf(1.0 - maxf(0.0, (blast_u - 0.55) / 0.43), 0.05, 1.0)
			nd.scale = Vector3.ONE * sc
			if sd["is_ember"]:
				var sm: StandardMaterial3D = sd["mat"]
				sm.albedo_color = Color(1.4, 0.92, 0.35).lerp(Color(0.95, 0.22, 0.05), clampf(dt_sh * 1.4, 0.0, 1.0))
	else:
		for sd in drone_shards:
			(sd["node"] as MeshInstance3D).visible = false

	# 4-Layer Synchronized Anime Sakuga + PixelFX Explosion Stack!
	if blast_u > 0.01 and blast_u < 0.99:
		# Layer 1: Instant Crit Starburst Cross-Flare + Impact Sparks (blast_u 0.00..0.46)
		if blast_u < 0.46:
			fx_crit_hit.visible = true
			fx_crit_hit.global_position = target_pt
			fx_crit_hit.frame = clampi(int((blast_u / 0.46) * 27.0), 0, 27)
		else:
			fx_crit_hit.visible = false

		# Layer 2: Electric Plasma Shock Dome (peak frames 0..17 ONLY — zero dead dust!)
		if blast_u < 0.50:
			fx_plasma_ring.visible = true
			fx_plasma_ring.global_position = target_pt
			fx_plasma_ring.frame = clampi(int((blast_u / 0.50) * 17.0), 0, 17)
		else:
			fx_plasma_ring.visible = false

		# Layer 3: KanaWorks Electric Blue Plasma Shatter Burst (blast_u 0.02..0.70)
		if blast_u > 0.02 and blast_u < 0.72:
			fx_blue_blast.visible = true
			fx_blue_blast.global_position = target_pt
			fx_blue_blast.frame = clampi(int(((blast_u - 0.02) / 0.70) * 47.0), 0, 47)
		else:
			fx_blue_blast.visible = false

		# Layer 4: MASSIVE KanaWorks ANIME SAKUGA ORANGE-GOLD-WHITE FIREBALL + FLYING DEBRIS!
		if blast_u > 0.05:
			fx_fire_expl.visible = true
			fx_fire_expl.global_position = target_pt + Vector3(0.0, 0.08, 0.0)
			fx_fire_expl.frame = clampi(int(((blast_u - 0.05) / 0.95) * 55.0), 0, 55)
		else:
			fx_fire_expl.visible = false

		# Layer 5: patch-gg-pixelfx GIANT ROLLING PIXEL FIREBALL + BILLOWING MUSHROOM SMOKE!
		if blast_u > 0.10:
			fx_big_expl.visible = true
			fx_big_expl.global_position = target_pt + Vector3(0.0, 0.15, 0.0)
			fx_big_expl.frame = clampi(int(((blast_u - 0.10) / 0.90) * 63.0), 0, 63)
		else:
			fx_big_expl.visible = false

		shake = maxf(shake, 0.095 * exp(-blast_u * 3.8))
	else:
		fx_crit_hit.visible = false
		fx_plasma_ring.visible = false
		fx_blue_blast.visible = false
		fx_fire_expl.visible = false
		fx_big_expl.visible = false

	return shake


func _apply_split_and_style(px_mode: float, s_x: float, p_mode: int) -> void:
	var vs := _vp_size()
	pixel_mode = px_mode
	split_x = clampf(s_x, 0.0, 1.0)
	paint_mode = p_mode
	rig.set_render_style(px_mode, paint_mode)
	bg_mat.set_shader_parameter("pixel_enabled", 1.0 if (px_mode > 0.5 and split_x < 0.99) else 0.0)
	pixel_mat.set_shader_parameter("pixel_enabled", 1.0 if px_mode > 0.5 else 0.0)
	pixel_mat.set_shader_parameter("outline_strength", 1.0 if px_mode > 0.5 else 0.0)

	if split_x > 0.005:
		if hd_vp.size != Vector2i(int(vs.x), int(vs.y)):
			hd_vp.size = Vector2i(int(vs.x), int(vs.y))
		hd_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		hd_rig.set_render_style(0.0, paint_mode)
		hd_clip.visible = true
		hd_clip.size = Vector2(vs.x * split_x, vs.y)
		hd_rect.size = vs
		split_line.visible = split_x < 0.995
		split_line.size = Vector2(3.0, vs.y)
		split_line.position = Vector2(vs.x * split_x - 1.5, 0.0)
	else:
		hd_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
		hd_clip.visible = false
		split_line.visible = false


func _sync_hd_rig() -> void:
	hd_rig.position = rig.position
	hd_rig.tf = rig.tf
	hd_rig.anim_time = rig.anim_time
	hd_rig.move_vel = rig.move_vel
	hd_rig.aim_yaw = rig.aim_yaw
	hd_rig.aim_pitch = rig.aim_pitch
	hd_rig.aim_blend = rig.aim_blend
	hd_rig.charge_level = rig.charge_level
	hd_rig.recoil = rig.recoil
	hd_rig.landing_squash = rig.landing_squash
	hd_rig.flip_pitch = rig.flip_pitch
	hd_rig.bank_roll = rig.bank_roll
	hd_rig.wing_sweep_style = rig.wing_sweep_style
	hd_rig.update_pose(0.0)


# =============================================================================
# 8-POSE VISUAL QA PRESETS (-- --qa) — INCLUDING CHARGE VORTEX, SAKUGA BEAM & EXPLOSION!
# =============================================================================
func _apply_qa_preset(idx: int) -> void:
	sim_time = 2.0 + float(idx) * 1.1
	rig.move_vel = Vector2.ZERO
	rig.aim_yaw = 0.0
	rig.aim_pitch = 0.0
	rig.aim_blend = 0.0
	rig.charge_level = 0.0
	rig.recoil = 0.0
	rig.landing_squash = 0.0
	rig.flip_pitch = 0.0
	rig.bank_roll = 0.0
	rig.position = Vector3.ZERO
	fx_landing.visible = false
	_apply_split_and_style(1.0, 0.0, 0)

	var drone_dist := 2.95
	var show_drone := false
	var c_u := 0.0
	var f_u := 0.0
	var b_u := 0.0

	match idx:
		0:
			cur_tf = 0.0; rig.tf = 0.0; rig.bank_roll = -14.0
			cam_target = Vector3(-0.10, 1.40, -0.25); cam_yaw = 0.72; cam_pitch = 0.32; cam_dist = 4.65
			lbl_title.text = "QA 01 · REAL-METAL F-14 JET + MACH DIAMONDS"
			lbl_status.text = "FORM: FIGHTER JET  |  640×360 PIXEL"
		1:
			cur_tf = 0.0; rig.tf = 0.0
			cam_target = Vector3(0.0, 1.42, -0.35); cam_yaw = 1.54; cam_pitch = 0.08; cam_dist = 4.75
			lbl_title.text = "QA 02 · F-14 SIDE PROFILE + AFTERBURNERS"
			lbl_status.text = "FORM: FIGHTER JET  |  ZERO BELLY CLUTTER"
		2:
			cur_tf = 0.50; rig.tf = 0.50
			cam_target = Vector3(0.0, 1.42, 0.0); cam_yaw = 0.72; cam_pitch = 0.22; cam_dist = 5.15
			lbl_title.text = "QA 03 · STEP 03 GERWALK HOVER MODE"
			lbl_status.text = "FORM: GERWALK  |  ANKLE MACH VTOL"
		3:
			cur_tf = 0.78; rig.tf = 0.78
			cam_target = Vector3(0.0, 1.30, 0.0); cam_yaw = 0.54; cam_pitch = 0.16; cam_dist = 4.95
			lbl_title.text = "QA 04 · STEP 04 MID-TRANSFORM LOCK-IN"
			lbl_status.text = "FORM: TRANSFORMING  |  ZERO WAIST GAP"
		4:
			cur_tf = 1.0; rig.tf = 1.0
			cam_target = Vector3(0.0, 1.18, 0.0); cam_yaw = 0.44; cam_pitch = 0.14; cam_dist = 4.85
			lbl_title.text = "QA 05 · STEP 05 BATTROID MECHA HERO STANCE"
			lbl_status.text = "FORM: BATTROID MECHA  |  4K PBR METAL"
		5:  # QA 06: CHARGE-UP ANIME VORTEX + ARMORED DRONE LOCKED!
			cur_tf = 1.0; rig.tf = 1.0; rig.aim_blend = 1.0; rig.charge_level = 0.85
			show_drone = true; c_u = 0.72
			cam_target = Vector3(-0.22, 1.44, 1.98); cam_yaw = 1.28; cam_pitch = 0.13; cam_dist = 7.35
			lbl_title.text = "QA 06 · SAKUGA CHARGE VORTEX + TARGET DRONE"
			lbl_status.text = "WEAPON: CHARGING  |  VORTEX + ARCS"
		6:  # QA 07: PEAK SAKUGA MEGA-PLASMA BEAM + INITIAL CRIT EXPLOSION!
			cur_tf = 1.0; rig.tf = 1.0; rig.aim_blend = 1.0; rig.recoil = 0.55
			show_drone = true; f_u = 0.28; b_u = 0.22
			cam_target = Vector3(-0.22, 1.44, 1.98); cam_yaw = 1.28; cam_pitch = 0.13; cam_dist = 7.35
			lbl_title.text = "QA 07 · SAKUGA MEGA-PLASMA BEAM + IMPACT BLAST"
			lbl_status.text = "VFX: 3-LAYER BEAM + FIREBALL DETONATION"
		7:  # QA 08: PEAK GIANT FIREBALL + SHATTERED DEBRIS + BILLOWING EXPLOSION!
			cur_tf = 1.0; rig.tf = 1.0; rig.aim_blend = 1.0; rig.recoil = 0.25
			show_drone = true; f_u = 0.62; b_u = 0.44
			cam_target = Vector3(-0.22, 1.44, 1.98); cam_yaw = 1.28; cam_pitch = 0.13; cam_dist = 7.35
			lbl_title.text = "QA 08 · TARGET OBLITERATED · 4-LAYER EXPLOSION"
			lbl_status.text = "IMPACT: FIREBALL + 14 SHATTERED SHARDS"

	rig.update_pose(0.0)
	_update_camera(0.0)
	shadow_disc.visible = cur_tf > 0.68
	_update_mach_afterburners(1.18 if idx in [0, 1] else (0.95 if idx == 2 else 0.0))
	_update_laser_and_explosion(c_u, f_u, b_u, drone_dist, show_drone)


# =============================================================================
# 22.00s 4-ACT SHOWCASE TIMELINE (-- --render)
# =============================================================================
func _apply_showcase_time(t: float) -> void:
	sim_time = t
	bg_mat.set_shader_parameter("u_time", t)
	rig.move_vel = Vector2.ZERO
	rig.aim_yaw = 0.0
	rig.aim_pitch = 0.0
	rig.aim_blend = 0.0
	rig.charge_level = 0.0
	rig.recoil = 0.0
	rig.landing_squash = 0.0
	rig.flip_pitch = 0.0
	rig.bank_roll = 0.0
	rig.position = Vector3.ZERO
	fx_landing.visible = false
	var show_drone := false
	var thruster_pwr := 0.0
	var charge_u := 0.0
	var fire_u := 0.0
	var blast_u := 0.0
	var extra_shake := 0.0
	var target_dist := 2.95

	# ACT 1 (0.00 - 4.80s): Real-Metal F-14 Cruise + Live 3D -> 640x360 Pixel Wipe!
	if t < 4.80:
		cur_tf = 0.0
		thruster_pwr = 1.22
		bg_mat.set_shader_parameter("u_speed", 2.4)
		rig.bank_roll = sin(t * 1.4) * 14.0 - 10.0
		cam_target = Vector3(-0.10, 1.40, -0.25)
		cam_yaw = lerpf(1.05, 0.56, t / 4.80)
		cam_pitch = lerpf(0.32, 0.24, t / 4.80)
		cam_dist = lerpf(4.85, 4.45, t / 4.80)
		if t < 1.35:
			_apply_split_and_style(0.0, 1.0, 0)
			lbl_title.text = "ACT 1 · REAL-METAL 4K PBR F-14 FIGHTER"
			lbl_status.text = "RAW 3D METAL  |  MACH SHOCK DIAMONDS"
		elif t < 2.95:
			var w: float = 1.0 - ValkyrieRigScript.stage(t, 1.35, 2.95)
			_apply_split_and_style(1.0, w, 0)
			lbl_title.text = "ACT 1 · 3D PBR → 640×360 REAL-TIME PIXEL"
			lbl_status.text = "WIPE: RAW 3D  ◀▶  640×360 PIXEL"
		else:
			_apply_split_and_style(1.0, 0.0, 0)
			lbl_title.text = "ACT 1 · 640×360 REAL-METAL PIXEL JET"
			lbl_status.text = "FORM: FIGHTER JET  |  MACH CRUISE"

	# ACT 2A (4.80 - 7.80s): 5-Step Jet -> Gerwalk -> Battroid Mecha + Heavy Landing!
	elif t < 7.80:
		_apply_split_and_style(1.0, 0.0, 0)
		bg_mat.set_shader_parameter("u_speed", lerpf(2.2, 0.25, ValkyrieRigScript.stage(t, 5.1, 7.0)))
		if t < 5.20:
			var ant: float = ValkyrieRigScript.stage(t, 4.80, 5.20)
			cur_tf = 0.0
			rig.flip_pitch = -ant * 14.0
			thruster_pwr = 1.25 + ant * 0.45
			lbl_title.text = "ACT 2 · INITIATING 5-STEP TRANSFORM"
			lbl_status.text = "AFTERBURNER DECELERATION FLARE"
		elif t < 7.05:
			var u := (t - 5.20) / 1.85
			cur_tf = clampf(u, 0.0, 1.0)
			rig.flip_pitch = -sin(u * PI) * 18.0
			rig.bank_roll = sin(u * PI * 2.0) * 8.0 * (1.0 - u)
			thruster_pwr = lerpf(1.35, 0.0, ValkyrieRigScript.stage(u, 0.62, 0.90))
			lbl_title.text = "ACT 2 · JET → GERWALK → BATTROID MECHA"
			lbl_status.text = "STEP %s  |  %3d%%" % [("02-03 GERWALK" if u < 0.62 else "04-05 LOCK-IN"), int(u * 100)]
		else:
			cur_tf = 1.0
			var lu := (t - 7.05) / 0.75
			rig.landing_squash = sin(clampf(lu * 2.2, 0.0, 1.0) * PI) * exp(-lu * 2.8)
			extra_shake = 0.065 * exp(-lu * 7.5)
			fx_landing.visible = lu < 0.92
			fx_landing.global_position = Vector3(0.0, 0.22, 0.0)
			fx_landing.frame = clampi(int(lu * 48.0), 0, 48)
			lbl_title.text = "ACT 2 · BATTROID LOCKED · HEAVY LANDING"
			lbl_status.text = "FORM: BATTROID MECHA  |  20 JOINTS"
		cam_target = Vector3(0.0, lerpf(1.40, 1.18, cur_tf) + sin(cur_tf * PI) * 0.34, 0.0)
		cam_yaw = lerpf(0.56, 0.70, (t - 4.80) / 3.0)
		cam_pitch = lerpf(0.24, 0.15, (t - 4.80) / 3.0)
		cam_dist = lerpf(4.95, 5.20, sin(cur_tf * PI))

	# ACT 2B (7.80 - 11.20s): 0.35x SLOW-MO 5-STEP MECHANICAL TRANSFORMATION REPLAY!
	elif t < 11.20:
		_apply_split_and_style(1.0, 0.0, 0)
		var u: float = ValkyrieRigScript.stage(t, 7.95, 10.75)
		cur_tf = u
		bg_mat.set_shader_parameter("u_speed", lerpf(1.2, 0.2, u))
		thruster_pwr = lerpf(1.10, 0.0, ValkyrieRigScript.stage(u, 0.65, 0.90))
		rig.flip_pitch = -sin(u * PI) * 12.0
		cam_target = Vector3(0.0, lerpf(1.40, 1.18, u) + sin(u * PI) * 0.34, 0.04)
		cam_yaw = lerpf(-0.58, 0.54, (t - 7.80) / 3.40)
		cam_pitch = 0.16
		cam_dist = 5.15
		lbl_title.text = "SLOW-MO 0.35× · 5-STEP RIGID KINEMATICS"
		lbl_status.text = "LEG DROP · GERWALK · NOSE FOLD · WING LOCK"

	# ACT 3 (11.20 - 16.40s): Hover-Dash Strafe + Sakuga Mega-Plasma Cannon + 4-Layer Fireball Detonation!
	elif t < 16.40:
		_apply_split_and_style(1.0, 0.0, 0)
		cur_tf = 1.0
		bg_mat.set_shader_parameter("u_speed", 0.35)
		show_drone = true
		target_drone.rotation_degrees = Vector3(0.0, t * 75.0, sin(t * 3.0) * 12.0)

		if t < 12.25:
			var du := (t - 11.20) / 1.05
			var dash_x := sin(du * PI) * -0.55
			rig.position = Vector3(dash_x, sin(du * PI) * 0.14, 0.0)
			rig.move_vel = Vector2(cos(du * PI) * -1.1, 0.35)
			rig.aim_blend = ValkyrieRigScript.stage(t, 11.75, 12.25)
			thruster_pwr = sin(du * PI) * 1.10
			lbl_title.text = "ACT 3 · THRUSTER HOVER-DASH & TARGET LOCK"
			lbl_status.text = "ACTION: ANKLE BOOST  |  AIM LOCKING"
		else:
			rig.aim_blend = 1.0
			# Volley 1: 12.35..12.88 Sakuga Vortex Charge -> 12.88..13.90 Mega-Plasma Beam + Drone #1 Shatter Explosion!
			# Volley 2: 14.35..14.82 Overcharge Vortex -> 14.82..16.25 Salvo #2 + Giant Fireball Detonation!
			if t >= 12.35 and t < 12.88:
				charge_u = (t - 12.35) / 0.53
				rig.charge_level = charge_u
				lbl_title.text = "ACT 3 · SAKUGA VORTEX CHARGE-UP"
				lbl_status.text = "WEAPON: CHARGING  %3d%%" % int(charge_u * 100)
			elif t >= 12.88 and t < 14.15:
				fire_u = clampf((t - 12.88) / 0.92, 0.0, 1.0)
				blast_u = clampf((t - 12.92) / 1.22, 0.0, 1.0)
				rig.recoil = exp(-(t - 12.88) * 6.0) * 0.95 + 0.16 * sin(t * 48.0) * (1.0 - fire_u)
				lbl_title.text = "ACT 3 · SAKUGA MEGA-PLASMA CANNON + BLAST"
				lbl_status.text = "IMPACT: TARGET SHATTERED · FIREBALL"
			elif t >= 14.35 and t < 14.82:
				target_dist = 3.05
				charge_u = (t - 14.35) / 0.47
				rig.charge_level = charge_u
				lbl_title.text = "ACT 3 · OVERCHARGE SALVO #2"
				lbl_status.text = "WEAPON: OVERCHARGING  %3d%%" % int(charge_u * 100)
			elif t >= 14.82 and t < 16.30:
				target_dist = 3.05
				fire_u = clampf((t - 14.82) / 0.90, 0.0, 1.0)
				blast_u = clampf((t - 14.86) / 1.40, 0.0, 1.0)
				rig.recoil = exp(-(t - 14.82) * 5.8) * 1.0
				lbl_title.text = "ACT 3 · TARGET OBLITERATED · 4-LAYER BLAST"
				lbl_status.text = "VFX: SAKUGA FIREBALL + PIXELFX SMOKE"
			else:
				show_drone = false
				lbl_title.text = "ACT 3 · COMBAT RECOVERY"
				lbl_status.text = "TARGET DESTROYED  |  STANCE READY"

		cam_target = Vector3(-0.22, 1.44, 1.98)
		cam_yaw = lerpf(0.76, 1.28, ValkyrieRigScript.stage(t, 11.20, 12.85))
		cam_pitch = 0.13
		cam_dist = lerpf(4.95, 7.35, ValkyrieRigScript.stage(t, 11.20, 12.85))

	# ACT 4 (16.40 - 22.00s): Metallic Livery Showcase + Split Lab + Reverse Jet Flyout!
	else:
		if t < 18.60:
			cur_tf = 1.0
			var p_idx := 0 if t < 17.15 else (1 if t < 17.85 else 2)
			var w := 0.50 if (t >= 16.40 and t < 17.15) else 0.0
			_apply_split_and_style(1.0, w, p_idx)
			bg_mat.set_shader_parameter("u_speed", 0.20)
			cam_target = Vector3(0.0, 1.18, 0.0)
			cam_yaw = 1.24 + (t - 16.40) * 1.35
			cam_pitch = 0.16
			cam_dist = 4.90
			var pnames := ["TITANIUM VF-1", "STEALTH GOLD", "CRIMSON ACE"]
			var pname: String = pnames[p_idx]
			lbl_title.text = "ACT 4 · LIVE PBR LIVERY & 3D/PIXEL LAB"
			lbl_status.text = "LIVERY: %s  |  BROWSER DEMO" % pname
		else:
			_apply_split_and_style(1.0, 0.0, 0)
			var ru: float = ValkyrieRigScript.stage(t, 18.75, 20.45)
			cur_tf = 1.0 - ru
			bg_mat.set_shader_parameter("u_speed", lerpf(0.3, 3.2, ru))
			thruster_pwr = lerpf(0.0, 1.45, ValkyrieRigScript.stage(ru, 0.15, 0.85))
			rig.flip_pitch = sin(ru * PI) * 16.0
			rig.bank_roll = -ru * 20.0
			var fly_z := pow(maxf(0.0, (t - 20.45) / 1.55), 2.2) * 7.5
			rig.position = Vector3(0.0, fly_z * 0.25, fly_z)
			cam_target = Vector3(0.0, 1.34, fly_z * 0.4)
			cam_yaw = lerpf(0.65, 1.02, (t - 18.60) / 3.40)
			cam_pitch = 0.26
			cam_dist = 4.70
			lbl_title.text = "ACT 4 · REVERSE TRANSFORM & AFTERBURNER"
			lbl_status.text = "PLAY LIVE IN BROWSER · LINK IN REPLY"

	rig.tf = cur_tf
	rig.update_pose(1.0 / FPS)
	if split_x > 0.005:
		_sync_hd_rig()
	shadow_disc.visible = cur_tf > 0.72 and rig.position.y < 0.25
	shadow_disc.position = Vector3(rig.position.x, 0.01, rig.position.z)
	# Update camera BEFORE orienting camera-facing Sakuga Beam Ribbons!
	_update_camera(extra_shake)
	var laser_shake := _update_laser_and_explosion(charge_u, fire_u, blast_u, target_dist, show_drone)
	if laser_shake > extra_shake:
		_update_camera(laser_shake)
	_update_mach_afterburners(thruster_pwr)


# =============================================================================
# NEW 18.00s VIRAL-HOOK TIMELINE (-- --hook-18s) — NON-DESTRUCTIVE (OPTION A)
#   0.00-4.20s: Subject framed dead-center in RIGHT 70% (leaving LEFT 30% for 3 static 2D Blueprint Cards!)
#               Fast 3D->Pixel wipe + FULL 5-Step Jet->Gerwalk->Mecha Transform + First Straight Laser Explosion!
#   4.20-4.80s: Smooth expansion to 100% full-screen showcase!
#   4.80-18.00s: Full-screen 0.35x Slow-Mo -> Hover-Dash & Full-Screen Double Laser Blast -> Livery Lab -> Reverse Flyout!
# =============================================================================
func _apply_hook18_qa(idx: int) -> void:
	var ts := [0.45, 1.85, 2.55, 3.65, 6.80, 11.05]
	_apply_hook18_time(float(ts[clampi(idx, 0, ts.size() - 1)]))


func _apply_hook18_time(t: float) -> void:
	sim_time = t
	bg_mat.set_shader_parameter("u_time", t)
	rig.move_vel = Vector2.ZERO
	rig.aim_yaw = 0.0
	rig.aim_pitch = 0.0
	rig.aim_blend = 0.0
	rig.charge_level = 0.0
	rig.recoil = 0.0
	rig.landing_squash = 0.0
	rig.flip_pitch = 0.0
	rig.bank_roll = 0.0
	rig.position = Vector3.ZERO
	fx_landing.visible = false
	var show_drone := false
	var thruster_pwr := 0.0
	var charge_u := 0.0
	var fire_u := 0.0
	var blast_u := 0.0
	var extra_shake := 0.0
	var target_dist := 2.95

	# Left 30% blueprint panel visibility (1.0 during 0.00..4.15s, eases cleanly to 0.0 over 4.15..4.75s)
	var panel_vis: float = 1.0 - ValkyrieRigScript.stage(t, 4.15, 4.75)

	# HOOK ACT (0.00 - 4.25s): Right-70% Rapid 3D->Pixel Wipe + 5-Step Transform + Instant Straight Laser Blast!
	if t < 4.25:
		if t < 0.95:
			# 0.00-0.95s: Real-Metal F-14 Mach Jet + Crisp 3D -> 640x360 Pixel Wipe right inside the Right 70%!
			cur_tf = 0.0
			thruster_pwr = 1.28
			bg_mat.set_shader_parameter("u_speed", 2.5)
			rig.bank_roll = -13.0 + sin(t * 2.2) * 6.0
			var w: float = 1.0 - ValkyrieRigScript.stage(t, 0.12, 0.86)
			# Offset split wipe line to sweep cleanly across the right 70% (0.31 -> 1.00) or fade smoothly
			var sx: float = lerpf(0.30, 1.0, w) if w > 0.01 else 0.0
			_apply_split_and_style(1.0, sx, 0)
			cam_target = Vector3(-0.08, 1.40, -0.22)
			cam_yaw = lerpf(0.92, 0.62, t / 0.95)
			cam_pitch = 0.28
			cam_dist = 5.45
		elif t < 2.75:
			# 0.95-2.75s: FULL 5-STEP JET -> GERWALK -> BATTROID TRANSFORMATION INSIDE THE FIRST 3 SECONDS!
			_apply_split_and_style(1.0, 0.0, 0)
			var u := clampf((t - 0.95) / 1.55, 0.0, 1.0)
			cur_tf = u
			bg_mat.set_shader_parameter("u_speed", lerpf(2.2, 0.25, u))
			rig.flip_pitch = -sin(u * PI) * 16.0
			rig.bank_roll = sin(u * PI * 2.0) * 7.0 * (1.0 - u)
			thruster_pwr = lerpf(1.30, 0.0, ValkyrieRigScript.stage(u, 0.62, 0.90))
			if t >= 2.48:
				var lu := (t - 2.48) / 0.27
				rig.landing_squash = sin(clampf(lu * 1.4, 0.0, 1.0) * PI) * exp(-lu * 2.4)
				extra_shake = 0.055 * exp(-lu * 7.0)
				fx_landing.visible = true
				fx_landing.global_position = Vector3(0.0, 0.22, 0.0)
				fx_landing.frame = clampi(int(lu * 24.0), 0, 48)
				rig.aim_blend = ValkyrieRigScript.stage(t, 2.52, 2.75)
			cam_target = Vector3(0.0, lerpf(1.40, 1.24, u) + sin(u * PI) * 0.30, 0.0)
			cam_yaw = lerpf(0.62, 0.82, (t - 0.95) / 1.80)
			cam_pitch = lerpf(0.26, 0.14, (t - 0.95) / 1.80)
			cam_dist = 5.75
		else:
			# 2.75-4.25s: INSTANT CHARGE VORTEX + STRAIGHT COAXIAL SAKUGA LASER + 4-LAYER FIREBALL IN RIGHT 70%!
			_apply_split_and_style(1.0, 0.0, 0)
			cur_tf = 1.0
			bg_mat.set_shader_parameter("u_speed", 0.30)
			show_drone = true
			target_dist = 2.75
			target_drone.rotation_degrees = Vector3(0.0, t * 85.0, sin(t * 3.0) * 12.0)
			rig.aim_blend = 1.0
			if t < 3.12:
				charge_u = clampf((t - 2.75) / 0.37, 0.0, 1.0)
				rig.charge_level = charge_u
			else:
				fire_u = clampf((t - 3.12) / 0.92, 0.0, 1.0)
				blast_u = clampf((t - 3.16) / 1.08, 0.0, 1.0)
				rig.recoil = exp(-(t - 3.12) * 6.0) * 0.95 + 0.14 * sin(t * 48.0) * (1.0 - fire_u)
			var c_e: float = ValkyrieRigScript.stage(t, 2.75, 3.15)
			cam_target = Vector3(-0.20, 1.44, lerpf(0.20, 1.62, c_e))
			cam_yaw = lerpf(0.82, 1.30, c_e)
			cam_pitch = 0.13
			cam_dist = lerpf(5.75, 9.55, c_e)

	# ACT 2 (4.25 - 8.80s): Smooth Glide to Full-Screen + 0.35x SLOW-MO 5-STEP MECHANICAL KINEMATICS REPLAY!
	elif t < 8.80:
		_apply_split_and_style(1.0, 0.0, 0)
		var u: float = ValkyrieRigScript.stage(t, 4.95, 8.25)
		cur_tf = u
		bg_mat.set_shader_parameter("u_speed", lerpf(1.4, 0.22, u))
		thruster_pwr = lerpf(1.15, 0.0, ValkyrieRigScript.stage(u, 0.65, 0.90))
		rig.flip_pitch = -sin(u * PI) * 12.0
		cam_target = Vector3(0.0, lerpf(1.40, 1.18, u) + sin(u * PI) * 0.34, 0.04)
		cam_yaw = lerpf(-0.56, 0.56, clampf((t - 4.75) / 4.05, 0.0, 1.0))
		cam_pitch = 0.16
		cam_dist = lerpf(5.35, 5.05, ValkyrieRigScript.stage(t, 4.25, 4.95))

	# ACT 3 (8.80 - 13.40s): FULL-SCREEN HOVER-DASH + OVERCHARGE STRAIGHT SAKUGA CANNON + 4-LAYER EXPLOSION!
	elif t < 13.40:
		_apply_split_and_style(1.0, 0.0, 0)
		cur_tf = 1.0
		bg_mat.set_shader_parameter("u_speed", 0.35)
		show_drone = true
		target_drone.rotation_degrees = Vector3(0.0, t * 75.0, sin(t * 3.0) * 12.0)

		if t < 9.75:
			var du := (t - 8.80) / 0.95
			var dash_x := sin(du * PI) * -0.55
			rig.position = Vector3(dash_x, sin(du * PI) * 0.14, 0.0)
			rig.move_vel = Vector2(cos(du * PI) * -1.1, 0.35)
			rig.aim_blend = ValkyrieRigScript.stage(t, 9.25, 9.75)
			thruster_pwr = sin(du * PI) * 1.10
		else:
			rig.aim_blend = 1.0
			if t < 10.25:
				charge_u = (t - 9.75) / 0.50
				rig.charge_level = charge_u
			elif t < 11.55:
				fire_u = clampf((t - 10.25) / 0.90, 0.0, 1.0)
				blast_u = clampf((t - 10.29) / 1.25, 0.0, 1.0)
				rig.recoil = exp(-(t - 10.25) * 6.0) * 0.95 + 0.16 * sin(t * 48.0) * (1.0 - fire_u)
			elif t >= 11.75 and t < 12.15:
				target_dist = 3.05
				charge_u = (t - 11.75) / 0.40
				rig.charge_level = charge_u
			elif t >= 12.15 and t < 13.38:
				target_dist = 3.05
				fire_u = clampf((t - 12.15) / 0.85, 0.0, 1.0)
				blast_u = clampf((t - 12.19) / 1.18, 0.0, 1.0)
				rig.recoil = exp(-(t - 12.15) * 5.8) * 1.0
			else:
				show_drone = false

		cam_target = Vector3(-0.22, 1.44, 1.98)
		cam_yaw = lerpf(0.76, 1.28, ValkyrieRigScript.stage(t, 8.80, 10.20))
		cam_pitch = 0.13
		cam_dist = lerpf(4.95, 7.35, ValkyrieRigScript.stage(t, 8.80, 10.20))

	# ACT 4 (13.40 - 18.00s): PBR LIVERY SWAP + 50% SPLIT + REVERSE TRANSFORM MACH AFTERBURNER FLYOUT!
	else:
		if t < 15.40:
			cur_tf = 1.0
			var p_idx := 0 if t < 14.10 else (1 if t < 14.75 else 2)
			var w := 0.50 if (t >= 13.40 and t < 14.10) else 0.0
			_apply_split_and_style(1.0, w, p_idx)
			bg_mat.set_shader_parameter("u_speed", 0.20)
			cam_target = Vector3(0.0, 1.18, 0.0)
			cam_yaw = 1.20 + (t - 13.40) * 1.45
			cam_pitch = 0.16
			cam_dist = 4.90
		else:
			_apply_split_and_style(1.0, 0.0, 0)
			var ru: float = ValkyrieRigScript.stage(t, 15.50, 16.85)
			cur_tf = 1.0 - ru
			bg_mat.set_shader_parameter("u_speed", lerpf(0.3, 3.2, ru))
			thruster_pwr = lerpf(0.0, 1.45, ValkyrieRigScript.stage(ru, 0.15, 0.85))
			rig.flip_pitch = sin(ru * PI) * 16.0
			rig.bank_roll = -ru * 20.0
			var fly_z := pow(maxf(0.0, (t - 16.85) / 1.15), 2.1) * 7.2
			rig.position = Vector3(0.0, fly_z * 0.24, fly_z)
			cam_target = Vector3(0.0, 1.34, fly_z * 0.4)
			cam_yaw = lerpf(0.65, 1.02, (t - 15.40) / 2.60)
			cam_pitch = 0.26
			cam_dist = 4.70

	# Shift camera target cleanly to the LEFT in camera-right space while left 30% blueprint panel is visible,
	# centering the 3D subject squarely inside the RIGHT 70% (x = 30%..100%) with ZERO card overlap!
	if panel_vis > 0.001:
		var cam_right := Vector3(cos(cam_yaw), 0.0, -sin(cam_yaw))
		cam_target -= cam_right * (cam_dist * 0.175 * panel_vis)

	rig.tf = cur_tf
	rig.update_pose(1.0 / FPS)
	if split_x > 0.005:
		_sync_hd_rig()
	shadow_disc.visible = cur_tf > 0.72 and rig.position.y < 0.25
	shadow_disc.position = Vector3(rig.position.x, 0.01, rig.position.z)
	_update_camera(extra_shake)
	var laser_shake := _update_laser_and_explosion(charge_u, fire_u, blast_u, target_dist, show_drone)
	if laser_shake > extra_shake:
		_update_camera(laser_shake)
	_update_mach_afterburners(thruster_pwr)


func _process(delta: float) -> void:
	if run_mode == "qa" or run_mode == "hook_qa":
		qa_wait += 1
		if qa_wait < 3:
			return
		var img := get_viewport().get_texture().get_image()
		var fname := "qa_%02d.png" % (qa_idx + 1)
		img.save_png(qa_dir.path_join(fname))
		print("Saved QA frame -> ", qa_dir.path_join(fname))
		qa_idx += 1
		qa_wait = 0
		if qa_idx >= qa_total:
			print("ALL %d QA FRAMES COMPLETE!" % qa_total)
			get_tree().quit()
		else:
			if run_mode == "hook_qa":
				_apply_hook18_qa(qa_idx)
			else:
				_apply_qa_preset(qa_idx)
		return

	if run_mode == "render" or run_mode == "hook18":
		if render_frame > 0:
			var img := get_viewport().get_texture().get_image()
			img.convert(Image.FORMAT_RGB8)
			if render_frame == 1:
				var mf := FileAccess.open(rgb_path + ".meta", FileAccess.WRITE)
				mf.store_string("%dx%d" % [img.get_width(), img.get_height()])
				mf.close()
				print("CAPTURE_SIZE=%dx%d" % [img.get_width(), img.get_height()])
			rgb_file.store_buffer(img.get_data())
			if render_frame % 120 == 0:
				print("Rendered %d / %d frames (%.1f%%)" % [render_frame, render_total, 100.0 * render_frame / render_total])
		if render_frame >= render_total:
			rgb_file.close()
			print("RENDER COMPLETE: %d frames written -> %s" % [render_total, rgb_path])
			get_tree().quit()
			return
		var t := float(render_frame) / FPS
		if run_mode == "hook18":
			_apply_hook18_time(t)
		else:
			_apply_showcase_time(t)
		render_frame += 1
		return

	# Interactive Desktop / Godot Play Mode!
	var eff_dt := delta * (0.35 if slow_mo else 1.0)
	sim_time += eff_dt
	bg_mat.set_shader_parameter("u_time", sim_time)
	bg_mat.set_shader_parameter("u_speed", lerpf(2.2, 0.3, cur_tf))

	cur_tf = move_toward(cur_tf, target_tf, eff_dt * 0.62)
	rig.tf = cur_tf

	var mv := Vector2.ZERO
	if Input.is_key_pressed(KEY_A): mv.x -= 1.0
	if Input.is_key_pressed(KEY_D): mv.x += 1.0
	if Input.is_key_pressed(KEY_W): mv.y += 1.0
	if Input.is_key_pressed(KEY_S): mv.y -= 1.0
	rig.move_vel = rig.move_vel.lerp(mv, clampf(eff_dt * 8.0, 0.0, 1.0))
	mech_pos.x = clampf(mech_pos.x + rig.move_vel.x * eff_dt * 1.8, -1.6, 1.6)
	rig.position = mech_pos

	var charge_u := 0.0
	var fire_u := 0.0
	var blast_u := 0.0
	if laser_timer >= 0.0:
		laser_timer += eff_dt
		rig.aim_blend = move_toward(rig.aim_blend, 1.0, eff_dt * 6.0)
		if laser_timer < 0.50:
			charge_u = laser_timer / 0.50
			rig.charge_level = charge_u
		elif laser_timer < 1.85:
			fire_u = clampf((laser_timer - 0.50) / 0.90, 0.0, 1.0)
			blast_u = clampf((laser_timer - 0.54) / 1.30, 0.0, 1.0)
			rig.recoil = exp(-(laser_timer - 0.50) * 6.0) * 0.95
			rig.charge_level = 0.0
		elif laser_timer < 2.15:
			rig.recoil = move_toward(rig.recoil, 0.0, eff_dt * 4.0)
		else:
			laser_timer = -1.0
	else:
		rig.aim_blend = move_toward(rig.aim_blend, 0.0, eff_dt * 3.0)
		rig.recoil = move_toward(rig.recoil, 0.0, eff_dt * 4.0)
		rig.charge_level = 0.0

	rig.update_pose(eff_dt)
	if split_x > 0.005:
		_sync_hd_rig()
	shadow_disc.visible = cur_tf > 0.72
	shadow_disc.position = Vector3(rig.position.x, 0.01, rig.position.z)
	cam_target = Vector3(mech_pos.x, lerpf(1.40, 1.18, cur_tf), 0.0)
	_update_camera(0.0)
	var sh := _update_laser_and_explosion(charge_u, fire_u, blast_u, 3.25, laser_timer >= 0.0)
	if sh > 0.001:
		_update_camera(sh)
	var tpwr := 1.18 if cur_tf < 0.36 else (0.95 if cur_tf < 0.82 else (0.90 if rig.move_vel.length() > 0.15 else 0.0))
	_update_mach_afterburners(tpwr)
	var form_str := "FIGHTER JET" if cur_tf < 0.2 else ("GERWALK" if cur_tf < 0.8 else "BATTROID MECHA")
	lbl_status.text = "[T] %s | [G] Gerwalk | [SPACE] Laser | [P] Pixel | [C] Paint" % form_str


func _input(event: InputEvent) -> void:
	if run_mode != "interactive":
		return
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_T:
				target_tf = 1.0 if target_tf < 0.5 else 0.0
			KEY_G:
				target_tf = 0.5
			KEY_SPACE:
				if laser_timer < 0.0:
					laser_timer = 0.0
			KEY_P:
				if split_x > 0.4:
					_apply_split_and_style(1.0, 0.0, paint_mode)
				elif pixel_mode > 0.5:
					_apply_split_and_style(0.0, 1.0, paint_mode)
				else:
					_apply_split_and_style(1.0, 0.5, paint_mode)
			KEY_C:
				paint_mode = (paint_mode + 1) % 4
				_apply_split_and_style(pixel_mode, split_x, paint_mode)
			KEY_V:
				rig.wing_sweep_style = 1.0 - rig.wing_sweep_style
			KEY_X:
				slow_mo = not slow_mo
	elif event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			dragging = event.pressed
			last_mouse = event.position
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP:
			cam_dist = clampf(cam_dist - 0.35, 2.5, 8.5)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			cam_dist = clampf(cam_dist + 0.35, 2.5, 8.5)
	elif event is InputEventMouseMotion and dragging:
		var d: Vector2 = event.position - last_mouse
		last_mouse = event.position
		cam_yaw -= d.x * 0.008
		cam_pitch = clampf(cam_pitch + d.y * 0.006, -0.35, 1.15)
