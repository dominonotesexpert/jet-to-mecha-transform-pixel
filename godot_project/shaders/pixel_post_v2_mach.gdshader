shader_type canvas_item;
render_mode unshaded;

// V2 Master Composite: 640x360 Crisp Metal Pixel Art + PROVEN 2026-12-07 F-14/F-15 Supersonic Mach Shock Diamond Afterburner!
// Ported directly from verified 2026-12-07/pixel_post_composite.gdshader:
//   - Electric Blue -> Periwinkle Violet -> Ionized Magenta outer supersonic shear sheath
//   - 6 Standing X-Wave / Hourglass Mach Shock Diamonds in Rose-Coral -> Peach-Orange -> Cream-Gold -> White-Hot!
//   - Soft Dual-Buffer Electric Blue-Violet Atmospheric Halo + Cool Reflection on Heat-Blued Titanium Bells!
//   - Plus crisp 1px dark-indigo outer contour + outline-free 3D Plasma Laser VFX composite!

uniform sampler2D mecha_tex : filter_nearest, repeat_disable;
uniform sampler2D vfx_tex : filter_nearest, repeat_disable;
uniform vec2 grid_size = vec2(640.0, 360.0);
uniform float time_sec = 0.0;
uniform float outline_strength = 1.0;
uniform float pixel_enabled = 1.0;
uniform float beam_flash = 0.0;

// Up to 2 active twin afterburner nozzles projected into grid_size pixel coords:
// xy = pixel pos on 640x360 grid, z = thrust length/intensity scale (0 = off), w = width scale
uniform vec4 nozzle0 = vec4(0.0, 0.0, 0.0, 1.0);
uniform vec4 nozzle1 = vec4(0.0, 0.0, 0.0, 1.0);
uniform vec2 thrust_dir0 = vec2(-0.85, 0.45);
uniform vec2 thrust_dir1 = vec2(-0.85, 0.45);
uniform vec2 nozzle_occlude = vec2(1.0, 1.0);

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float hash11(float p) {
	p = fract(p * 0.1031);
	p *= p + 33.33;
	p *= p + p;
	return fract(p);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x),
		u.y
	);
}

float fbm2(vec2 p) {
	return (vnoise(p) * 0.65 + vnoise(p * 2.13 + vec2(17.3, 9.1)) * 0.35) * 2.0 - 1.0;
}

vec3 sheath_ramp(int idx) {
	if (idx <= 0) return vec3(0.118, 0.184, 0.541); // #1e2f8a deep cobalt outer fade
	if (idx == 1) return vec3(0.200, 0.345, 0.910); // #3358e8 vivid electric blue outer boundary
	if (idx == 2) return vec3(0.361, 0.388, 1.000); // #5c63ff luminous blue-violet sheath
	if (idx == 3) return vec3(0.541, 0.329, 0.949); // #8a54f2 electric violet transition
	return vec3(0.745, 0.337, 0.831);               // #be56d4 ionized magenta-lavender chamber
}

vec3 diamond_ramp(int idx) {
	if (idx <= 0) return vec3(0.765, 0.345, 0.840); // #c358d6 magenta expansion gap
	if (idx == 1) return vec3(0.945, 0.435, 0.560); // #f16f8f hot rose-magenta shock shoulder
	if (idx == 2) return vec3(1.000, 0.612, 0.388); // #ff9c63 warm afterburner peach-orange X-wave
	if (idx == 3) return vec3(1.000, 0.820, 0.541); // #ffd18a luminous amber-gold diamond ridge
	if (idx == 4) return vec3(1.000, 0.935, 0.820); // #ffefd1 searing warm cream-white core
	return vec3(1.000, 0.990, 0.965);               // #fffcf6 pure white-hot Mach diamond pinch
}

void eval_mach_afterburner(
	vec2 px, vec4 noz, vec2 dir, float seed_off, float t, float is_hull, float occ_flag,
	inout vec3 color_buf, inout float alpha_buf, inout vec3 light_buf
) {
	if (noz.z <= 0.05) return;
	vec2 d_n = normalize(dir);
	vec2 perp = vec2(-d_n.y, d_n.x);
	vec2 rel = px - noz.xy;
	float u = dot(rel, d_n);
	float vp = dot(rel, perp);

	float fr = floor(t * 30.0);
	float flick = 0.96 + 0.03 * sin(t * 34.0 + seed_off) + 0.025 * (hash11(fr * 1.37 + seed_off) - 0.5);
	float L = 108.0 * noz.z * flick;
	float w_sc = noz.w;

	if (u < -14.0 || u > L + 34.0 || abs(vp) > 40.0 * w_sc) return;

	// 1. Soft Dual-Buffer Electric Blue-Violet Atmospheric Halo + Nozzle Rim Reflection
	if (u >= -10.0 && u <= L + 20.0) {
		float qg = clamp(u / max(1.0, L), 0.0, 1.0);
		float w_glow = mix(22.0, 12.0, qg) * w_sc;
		float d_axis = abs(vp) / max(1.0, w_glow);
		if (d_axis < 1.0) {
			float axial_env = smoothstep(-10.0, 3.0, u) * pow(1.0 - smoothstep(0.45, 1.15, u / max(1.0, L)), 1.35);
			float rad_env = pow(1.0 - d_axis, 2.1);
			light_buf += vec3(0.24, 0.44, 1.00) * rad_env * axial_env * 0.42;
		}
	}
	float d_noz = length(rel - d_n * 2.5);
	if (d_noz < 26.0 * w_sc) {
		float g = pow(1.0 - d_noz / (26.0 * w_sc), 2.0);
		light_buf += vec3(0.34, 0.52, 1.00) * g * 0.44;
	}

	// Occlude plume behind forward wings/tail fins when exhaust points away from camera (allow bright throat u < 6px)
	if (occ_flag > 0.5 && is_hull > 0.5 && u > 6.0) return;

	// 2. Main Supersonic Column + 6 X-Wave Standing Mach Shock Diamonds!
	if (u >= -2.5 && u <= L * 1.04) {
		float q = clamp(u / max(1.0, L), 0.0, 1.04);
		float qm = min(q, 1.0);
		float w = (9.2 * (1.0 - 0.38 * qm - 0.36 * qm * qm * qm)) * w_sc;
		w *= (1.0 + 0.05 * sin(q * 34.0 - t * 18.0 + seed_off) * (1.0 - q * 0.5));
		w = max(1.5, w);

		float n = fbm2(vec2(vp * 0.28 + seed_off * 3.1, u * 0.15 - t * 48.0));
		float r = abs(vp) / w;
		float rq = r + n * mix(0.045, 0.22, q);

		float tail_fade = 1.0 - smoothstep(0.48, 1.04, q);
		float tip_alpha = pow(max(0.0, tail_fade), 1.55);

		if (rq <= 1.12 && tip_alpha > 0.04) {
			float streak = 0.5 + 0.5 * sin(vp * 1.35 + seed_off + n * 2.0);
			float near_noz = 1.0 - smoothstep(0.0, 0.26, q);
			float inner_zone = clamp(1.0 - rq * 1.22 + near_noz * 0.14 * streak, 0.0, 1.0);
			int s_idx = (inner_zone > 0.66) ? 4 :
						(inner_zone > 0.44) ? 3 :
						(inner_zone > 0.24) ? 2 :
						(inner_zone > 0.09) ? 1 : 0;
			if (q < 0.48 && rq > 0.54 && rq < 1.04) {
				s_idx = (rq > 0.80) ? 1 : 2;
			}
			vec3 plume_col = sheath_ramp(s_idx);
			float edge_soft = clamp((1.12 - rq) / 0.34, 0.0, 1.0);
			float raw_alpha = clamp(tip_alpha * mix(0.34, 0.94, edge_soft) * mix(0.88, 1.0, near_noz), 0.0, 0.96);
			float sheath_alpha = floor(raw_alpha * 5.0 + 0.35) / 5.0;

			// 6 Standing X-Wave Mach Shock Diamonds (Rose-Coral -> Peach-Orange -> Gold -> White-Hot!)
			float shock_val = 0.0;
			for (int d_i = 0; d_i < 6; d_i++) {
				float fd = float(d_i);
				float du = (7.6 + fd * 15.6 - fd * fd * 0.28 + sin(t * 30.0 + fd * 1.7 + seed_off) * 0.45) * noz.z;
				if (du > L * 0.90) break;
				float rx = (8.8 - fd * 0.40) * noz.z;
				float ry = (6.6 - fd * 0.44) * w_sc;
				float dx = (u - du) / max(1.0, rx);
				float dy = abs(vp) / max(1.0, ry);
				float adx = abs(dx);
				if (adx < 1.08 && dy < 1.08) {
					float cell_amp = max(0.32, 1.04 - fd * 0.105);
					float md = adx * 1.08 + dy * 1.26;
					float core = max(0.0, 1.0 - md) * 1.24;
					float x_dist = abs(dy - adx * 0.80);
					float x_arm = max(0.0, 1.0 - x_dist / 0.32) * (1.0 - adx * 0.38) * step(dy, 0.95) * 0.84;
					shock_val = max(shock_val, max(core, x_arm) * cell_amp * (0.94 + 0.12 * n));
				}
			}
			if (u >= -2.0 && u < 7.5 && rq < 0.70) {
				shock_val = max(shock_val, (1.0 - rq / 0.70) * (0.82 + 0.22 * streak));
			}

			if (shock_val > 0.18) {
				int d_idx = (shock_val > 0.94) ? 5 :
							(shock_val > 0.74) ? 4 :
							(shock_val > 0.54) ? 3 :
							(shock_val > 0.36) ? 2 :
							(shock_val > 0.24) ? 1 : 0;
				plume_col = diamond_ramp(d_idx);
				sheath_alpha = max(sheath_alpha, clamp(shock_val * 1.28 * tip_alpha, 0.25, 1.0));
				sheath_alpha = floor(sheath_alpha * 5.0 + 0.45) / 5.0;
				light_buf += mix(vec3(0.45, 0.48, 1.0), vec3(1.0, 0.74, 0.48), clamp(shock_val, 0.0, 1.0)) * shock_val * 0.22;
			}

			color_buf = mix(color_buf, plume_col, sheath_alpha);
			alpha_buf = max(alpha_buf, sheath_alpha);
		}
	}
}

void fragment() {
	vec2 px_step = 1.0 / grid_size;
	vec2 uv = (pixel_enabled > 0.5) ? (floor(UV * grid_size) + 0.5) / grid_size : UV;
	vec2 px_coord = (pixel_enabled > 0.5) ? floor(UV * grid_size) : (UV * grid_size);

	vec4 c = texture(mecha_tex, uv);
	vec4 vfx = texture(vfx_tex, uv);

	// 1px outer dark-indigo silhouette on mecha/jet (skips soft translucent ground shadow alpha < 0.5!)
	float a_c = c.a;
	float a_l = texture(mecha_tex, uv + vec2(-px_step.x, 0.0)).a;
	float a_r = texture(mecha_tex, uv + vec2(px_step.x, 0.0)).a;
	float a_u = texture(mecha_tex, uv + vec2(0.0, -px_step.y)).a;
	float a_d = texture(mecha_tex, uv + vec2(0.0, px_step.y)).a;
	float neighbor_a = max(max(a_l, a_r), max(a_u, a_d));
	float is_outer_edge = (a_c < 0.5 && neighbor_a > 0.5) ? 1.0 : 0.0;

	vec3 comp_rgb = c.rgb;
	float comp_a = c.a;
	if (is_outer_edge > 0.5 && outline_strength > 0.01) {
		comp_rgb = vec3(0.04, 0.055, 0.125);
		comp_a = outline_strength;
	}

	// Evaluate PROVEN Dual-Buffer Supersonic F-14/F-15 Mach Shock Diamond Afterburners!
	vec3 ab_rgb = comp_rgb;
	float ab_a = comp_a;
	vec3 light_buf = vec3(0.0);
	float is_hull = step(0.5, a_c);
	eval_mach_afterburner(px_coord, nozzle0, thrust_dir0, 1.3, time_sec, is_hull, nozzle_occlude.x, ab_rgb, ab_a, light_buf);
	eval_mach_afterburner(px_coord, nozzle1, thrust_dir1, 4.7, time_sec, is_hull, nozzle_occlude.y, ab_rgb, ab_a, light_buf);
	comp_rgb = ab_rgb;
	comp_a = ab_a;

	// Composite outline-free glowing 3D Plasma Laser VFX + crisp pixel halo!
	vec4 vb = (
		texture(vfx_tex, uv + vec2(px_step.x, 0.0)) +
		texture(vfx_tex, uv - vec2(px_step.x, 0.0)) +
		texture(vfx_tex, uv + vec2(0.0, px_step.y)) +
		texture(vfx_tex, uv - vec2(0.0, px_step.y))
	) * 0.25;
	vec3 glow_rgb = vb.rgb * vb.a * 0.65 + light_buf;
	float v_a = clamp(vfx.a, 0.0, 1.0);
	float g_a = clamp(max(vb.a * 0.50, length(light_buf) * 0.65), 0.0, 1.0);

	if (comp_a > 0.01) {
		comp_rgb = mix(comp_rgb, vfx.rgb * 1.15, v_a) + glow_rgb;
		comp_a = clamp(max(comp_a, max(v_a, g_a)), 0.0, 1.0);
	} else {
		comp_a = clamp(max(v_a, g_a), 0.0, 1.0);
		if (comp_a > 0.001) {
			comp_rgb = (vfx.rgb * v_a * 1.15 + glow_rgb) / comp_a;
		}
	}

	comp_rgb += vec3(0.05, 0.20, 0.32) * beam_flash * comp_a;
	COLOR = vec4(clamp(comp_rgb, vec3(0.0), vec3(1.35)), comp_a);
}
