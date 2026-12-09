shader_type canvas_item;

// Crisp pixel-art space-dock / high-altitude starfield + holographic launch deck horizon!
// Renders directly on the exact 480x270 pixel grid (or smooth 1080p when pixel_enabled=0).

uniform vec2 grid_size = vec2(480.0, 270.0);
uniform float pixel_enabled = 1.0;
uniform float u_time = 0.0;
uniform float u_speed = 1.0;
uniform float u_cam_yaw = 0.0;
uniform float u_cam_pitch = 0.0;
uniform float u_beam_flash = 0.0;
uniform float u_horizon_y = 0.64;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

void fragment() {
	vec2 uv = (pixel_enabled > 0.5) ? (floor(UV * grid_size) + 0.5) / grid_size : UV;
	float h_y = clamp(u_horizon_y + u_cam_pitch * 0.35, 0.35, 0.85);

	vec3 col;
	if (uv.y < h_y) {
		// Upper high-altitude twilight space-sky gradient (stepped in pixel mode!)
		float t = clamp(uv.y / h_y, 0.0, 1.0);
		float st = (pixel_enabled > 0.5) ? floor(t * 10.0) / 10.0 : t;
		vec3 zenith = vec3(0.025, 0.042, 0.095);
		vec3 midsky = vec3(0.055, 0.095, 0.195);
		vec3 horiz  = vec3(0.115, 0.210, 0.365);
		col = mix(zenith, midsky, smoothstep(0.0, 0.65, st));
		col = mix(col, horiz, smoothstep(0.55, 1.0, st));

		// Subtle orbital nebula band
		float neb = sin((uv.x + u_cam_yaw * 0.18) * 5.0 + uv.y * 4.0) * 0.5 + 0.5;
		col += vec3(0.02, 0.06, 0.11) * neb * (1.0 - t) * 0.6;

		// Crisp 1-pixel pinpoint starfield + speed parallax!
		vec2 star_cell = floor(vec2(uv.x * grid_size.x + u_cam_yaw * 130.0 + u_time * 36.0 * u_speed, uv.y * grid_size.y));
		float r = hash21(star_cell);
		if (r > 0.9945) {
			float twinkle = 0.65 + 0.35 * sin(u_time * 5.0 + r * 90.0);
			vec3 sc = (r > 0.9982) ? vec3(0.75, 0.94, 1.0) : vec3(0.50, 0.64, 0.88);
			col += sc * twinkle * (1.0 - t * 0.55);
		}
		// Subtle distant high-altitude atmospheric crescent arc (keeps full focus on the metallic jet/mecha!)
		vec2 ring_p = uv - vec2(0.82 - u_cam_yaw * 0.08, 0.20);
		ring_p.x *= 1.777;
		float d = length(ring_p);
		if (d < 0.075) {
			float rim_c = smoothstep(0.055, 0.075, d) * smoothstep(-0.02, 0.06, ring_p.x - ring_p.y * 0.45);
			col += vec3(0.12, 0.22, 0.36) * rim_c * 0.55;
		}
	} else {
		// Lower atmospheric cloud/carrier perspective grid deck
		float dy = max(uv.y - h_y, 0.004);
		float depth = 0.14 / dy;
		float gx = (uv.x - 0.5) * depth * 2.2 + u_cam_yaw * 1.4;
		float gz = depth + u_time * 3.2 * u_speed;

		float fade = exp(-depth * 0.14);
		vec3 deck_far = vec3(0.065, 0.125, 0.235);
		vec3 deck_near = vec3(0.032, 0.052, 0.105);
		col = mix(deck_far, deck_near, clamp(dy * 2.6, 0.0, 1.0));

		// Crisp retro-arcade synthwave/aerospace perspective grid lines
		float lx = abs(fract(gx) - 0.5);
		float lz = abs(fract(gz) - 0.5);
		float line = max(smoothstep(0.46, 0.495, lx), smoothstep(0.46, 0.495, lz));
		col += vec3(0.10, 0.38, 0.64) * line * fade * 0.75;

		// Subtle center runway guide lights
		float runway = smoothstep(0.09, 0.04, abs(gx));
		float dash = step(0.5, fract(gz * 0.5));
		col += vec3(0.18, 0.72, 0.95) * runway * dash * fade * 0.35;
	}

	// Horizon cyan atmospheric glow line
	float hglow = exp(-abs(uv.y - h_y) * 42.0);
	col += vec3(0.16, 0.46, 0.75) * hglow * 0.65;
	col += vec3(0.05, 0.22, 0.36) * u_beam_flash;

	COLOR = vec4(clamp(col, vec3(0.0), vec3(1.0)), 1.0);
}
