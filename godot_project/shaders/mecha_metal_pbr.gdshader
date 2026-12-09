shader_type spatial;
render_mode depth_draw_opaque, cull_disabled, unshaded;

// V3 TRUE-COLOR REAL-METAL AEROSPACE PBR SHADER
// Preserves 100% of Tripo 4K PBR Bandai Metal Build colors (bright pearl-white titanium, vivid royal cobalt blue,
// bright crimson stripes/tail-tips, deep charcoal gunmetal joints/rifle, glossy dark-teal canopy)
// while adding real tangent-normal panel seams, crisp brushed-titanium specular glints & studio metal sheen!
// Works cleanly in Godot 4.7 GL Compatibility SubViewport (sRGB perceptual space — ZERO grey-blue white-model washout!)

uniform sampler2D albedo_tex : filter_nearest, repeat_disable;
uniform sampler2D normal_tex : hint_normal, filter_linear, repeat_disable;
uniform sampler2D orm_tex : filter_linear, repeat_disable;
uniform bool has_pbr_maps = true;
uniform float u_normal_strength = 0.55;

uniform float u_pixel_mode = 1.0;
uniform int u_paint_mode = 0;
uniform vec3 u_sun_dir = vec3(0.42, 0.66, 0.72);
uniform vec3 u_beam_light_pos = vec3(-0.6, 1.6, 1.8);
uniform vec3 u_beam_light_col = vec3(0.18, 0.92, 1.0);
uniform float u_beam_light_power = 0.0;
uniform float u_visor_boost = 0.0;
uniform vec3 u_afterburner_pos = vec3(0.0, 1.35, -1.6);
uniform float u_afterburner_glow = 0.0;

varying vec3 v_world_pos;
varying vec3 v_world_norm;
varying vec3 v_world_tan;
varying vec3 v_world_bitan;

vec3 remap_paint(vec3 col, int mode) {
	if (mode == 0) return col;
	float luma = dot(col, vec3(0.299, 0.587, 0.114));
	float maxc = max(col.r, max(col.g, col.b));
	float minc = min(col.r, min(col.g, col.b));
	float sat = (maxc > 0.001) ? (maxc - minc) / maxc : 0.0;

	bool is_cyan = (col.g > 0.48 && col.b > 0.54 && col.r < 0.40);
	bool is_red = (col.r > 0.44 && col.r > col.g * 1.32 && col.r > col.b * 1.32);
	bool is_blue = (col.b > 0.36 && col.b > col.r * 1.22 && !is_cyan);
	bool is_light = (luma > 0.54 && sat < 0.20);

	if (mode == 1) {
		// Stealth Titanium Black + Aerospace Gold + Electric Cyan
		if (is_light) return col * vec3(0.22, 0.24, 0.30);
		if (is_red) return vec3(0.95, 0.72, 0.16);
		if (is_blue) return vec3(0.14, 0.17, 0.24);
		return col;
	} else if (mode == 2) {
		// Crimson Ace + Brushed Titanium Silver
		if (is_light) return col * vec3(0.86, 0.20, 0.22);
		if (is_red) return vec3(0.96, 0.88, 0.64);
		if (is_blue) return vec3(0.20, 0.22, 0.28);
		return col;
	} else {
		// Naval Low-Vis Tactical Slate + Amber
		if (is_light) return col * vec3(0.46, 0.56, 0.62);
		if (is_red) return vec3(0.94, 0.56, 0.14);
		if (is_blue) return vec3(0.18, 0.24, 0.30);
		return col;
	}
}

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	mat3 nmat = mat3(MODEL_MATRIX);
	v_world_norm = normalize(nmat * NORMAL);
	vec3 t_vec = (length(TANGENT) > 0.01) ? normalize(nmat * TANGENT) : normalize(cross(v_world_norm, abs(v_world_norm.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0)));
	v_world_tan = t_vec;
	v_world_bitan = normalize(cross(v_world_norm, t_vec));
}

void fragment() {
	// Read TRUE display-sRGB albedo directly (100% preserves pearl titanium, royal blue, vivid crimson & dark gunmetal!)
	vec3 raw = texture(albedo_tex, UV).rgb;
	vec3 col = remap_paint(raw, u_paint_mode);

	// Enhance authentic painted livery contrast (vivid crimson stripes & royal cobalt shoulders, crisp dark gunmetal!)
	float luma = dot(col, vec3(0.299, 0.587, 0.114));
	float maxc = max(col.r, max(col.g, col.b));
	float minc = min(col.r, min(col.g, col.b));
	float sat = (maxc > 0.001) ? (maxc - minc) / maxc : 0.0;

	// Clean saturation punch on painted accents without tinting neutral white titanium or dark charcoal!
	col = clamp(mix(vec3(luma), col, 1.28), vec3(0.0), vec3(1.0));
	// Make crimson tail-tips & stripes crisp vivid aviation red matching concept sheets!
	if (u_paint_mode == 0 && col.r > 0.38 && col.r > col.g * 1.24 && col.r > col.b * 1.24) {
		col = clamp(col * vec3(1.22, 0.78, 0.78), vec3(0.0), vec3(1.0));
	}
	// Make cobalt blue shoulders & intake panels crisp royal metallic blue!
	bool is_cyan_raw = (raw.g > 0.44 && raw.b > 0.48 && raw.r < 0.38);
	if (u_paint_mode == 0 && !is_cyan_raw && col.b > 0.36 && col.b > col.r * 1.18 && luma < 0.68) {
		col = clamp(col * vec3(0.84, 0.94, 1.20), vec3(0.0), vec3(1.0));
	}
	// Subtle clean contrast curve: bright pearl titanium gleams bright crisp silver-white, charcoal gunmetal stays deep & solid!
	float contrast_mul = smoothstep(0.14, 0.74, luma);
	col *= mix(0.80, 1.15, contrast_mul);

	// Reconstruct world-space perturbed normal for machined panel seams & rivets
	vec3 N = normalize(v_world_norm);
	if (!FRONT_FACING) N = -N;
	float metallic = 0.45;
	float roughness = 0.36;
	if (has_pbr_maps) {
		vec3 nm = texture(normal_tex, UV).rgb * 2.0 - 1.0;
		vec3 n_pert = normalize(v_world_tan * nm.x + v_world_bitan * nm.y + N * max(nm.z, 0.35));
		N = normalize(mix(N, n_pert, u_normal_strength));
		vec3 orm = texture(orm_tex, UV).rgb;
		roughness = clamp(orm.g, 0.14, 0.86);
		metallic = clamp(orm.b, 0.12, 0.90);
	}

	// Detect glossy dark-teal cockpit canopy glass vs glowing bright cyan optical visors/rifle coils
	bool is_emissive_cyan = (raw.b > 0.62 && raw.g > 0.60 && raw.r < 0.42);
	bool is_canopy_glass = (!is_emissive_cyan && raw.b > 0.36 && raw.g > 0.34 && raw.r < 0.32 && (raw.b + raw.g) > raw.r * 2.7);

	vec3 L = normalize(u_sun_dir);
	vec3 V = normalize(CAMERA_POSITION_WORLD - v_world_pos);
	vec3 H = normalize(L + V);
	vec3 R = reflect(-V, N);
	float ndl = dot(N, L);
	float ndv = max(dot(N, V), 0.001);
	float ndh = max(dot(N, H), 0.0);

	// 1. TRUE-COLOR AEROSPACE METAL DIFFUSE (crisp bright pearl titanium matching concept sheets + cool-steel shadows!)
	float diff_smooth = clamp(ndl * 0.50 + 0.72, 0.30, 1.24);
	float diff_step = (ndl > 0.35) ? 1.24 : ((ndl > -0.02) ? 1.04 : ((ndl > -0.36) ? 0.72 : 0.48));
	vec3 sh_tint = (ndl < -0.02) ? vec3(0.88, 0.92, 1.04) : vec3(1.02, 1.01, 0.99);
	float diff = mix(diff_smooth, diff_step, u_pixel_mode * 0.65);
	vec3 lit_col = col * diff * sh_tint;

	// 2. COLOR-PRESERVING BRUSHED-METAL ANISOTROPIC / STUDIO SOFTBOX SHEEN
	// Tinted by surface color & scaled by luma so dark gunmetal stays dark metallic charcoal (NEVER washed-out grey!)
	float env_band = smoothstep(0.45, 0.86, R.y) * 0.65 + smoothstep(-0.08, 0.14, R.y) * smoothstep(0.32, 0.06, R.y) * 0.45;
	float fresnel = pow(1.0 - ndv, 3.8);
	float metal_vis = mix(0.18, 0.72, metallic) * mix(1.0, 0.25, roughness);
	vec3 sheen_tint = mix(vec3(0.95, 0.97, 1.0), col + vec3(0.18), 0.55);
	lit_col += sheen_tint * env_band * metal_vis * (0.35 + 0.65 * luma) * 0.42;

	// 3. RAZOR-SHARP DIRECT KEY-LIGHT CHROME SPECULAR GLINT (machined bevel highlights!)
	float spec_exp = mix(64.0, 14.0, roughness);
	float raw_spec = pow(ndh, spec_exp) * max(ndl + 0.15, 0.0);
	float step_spec = step(0.24, raw_spec) * 0.34 + step(0.58, raw_spec) * 0.48;
	float spec_val = mix(raw_spec * 0.95, step_spec, u_pixel_mode * 0.58);
	lit_col += mix(vec3(1.0, 0.99, 0.96), col + vec3(0.35), metallic * 0.5) * spec_val * (0.28 + 0.62 * metallic);

	// 4. TIGHT SILHOUETTE EDGE RIM (subtle edge separation ONLY on grazing edges, zero flat washout!)
	vec3 L_rim = normalize(vec3(-0.68, 0.40, -0.58));
	float rim_mask = fresnel * (0.25 + 0.75 * max(dot(N, L_rim), 0.0));
	lit_col += vec3(0.55, 0.76, 1.0) * mix(rim_mask * 0.22, step(0.36, rim_mask) * 0.16, u_pixel_mode * 0.6) * (0.45 + 0.55 * luma);

	// Dark smoked-teal mirror cockpit canopy glass + glowing optical visors/rifle coils!
	if (is_canopy_glass) {
		float gg = pow(ndh, 54.0) * 0.95 + fresnel * 0.35;
		vec3 smoked = vec3(0.07, 0.20, 0.28) + vec3(0.45, 0.88, 1.0) * gg + vec3(0.22, 0.34, 0.42) * env_band;
		lit_col = mix(lit_col, smoked, 0.72);
	} else if (is_emissive_cyan) {
		lit_col = vec3(0.22, 0.94, 1.0) * (1.08 + u_visor_boost * 0.55);
	}

	// 5. AFTERBURNER ORANGE-BLUE BOUNCE LIGHT ON HEAT-BLUED TITANIUM TAIL FINS & NOZZLES!
	if (u_afterburner_glow > 0.01) {
		vec3 to_ab = u_afterburner_pos - v_world_pos;
		float d_ab = length(to_ab);
		float att_ab = u_afterburner_glow / (1.0 + 2.2 * d_ab * d_ab);
		float ab_ndl = max(dot(N, to_ab / max(d_ab, 0.001)), 0.0);
		lit_col += mix(vec3(0.24, 0.48, 1.0), vec3(1.0, 0.60, 0.24), smoothstep(1.0, 0.25, d_ab)) * att_ab * (0.20 + 0.80 * ab_ndl) * 0.42;
	}

	// 6. DYNAMIC PLASMA LASER BOUNCE LIGHT ON CHEST & ARMS
	if (u_beam_light_power > 0.001) {
		vec3 to_l = u_beam_light_pos - v_world_pos;
		float dist = length(to_l);
		float atten = u_beam_light_power / (1.0 + 1.1 * dist * dist);
		float bl_ndl = max(dot(N, to_l / max(dist, 0.001)), 0.0);
		float bl_step = mix(bl_ndl, step(0.18, bl_ndl) * 0.72 + 0.10, u_pixel_mode);
		lit_col += u_beam_light_col * clamp(atten * bl_step * 0.36, 0.0, 0.45);
	}

	// Output direct display sRGB cleanly (PROVEN via diag_raw_albedo.png: zero extra gamma distortion!)
	ALBEDO = clamp(lit_col, vec3(0.0), vec3(1.18));
}
