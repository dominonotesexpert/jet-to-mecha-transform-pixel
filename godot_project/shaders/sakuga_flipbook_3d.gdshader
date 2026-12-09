shader_type spatial;
render_mode unshaded, cull_disabled, depth_test_disabled, depth_draw_never, blend_mix;

// Crisp 3D Flipbook Billboard / Camera-Aligned Beam Ribbon Shader for KanaWorks Sakuga + patch-gg-pixelfx!
uniform sampler2D sheet_tex : filter_nearest, repeat_disable;
uniform float grid_cols = 4.0;
uniform float grid_rows = 8.0;
uniform float frame_idx = 0.0;
uniform float tint_col_dummy = 0.0;
uniform vec3 tint_col = vec3(1.0, 1.0, 1.0);
uniform float intensity = 1.25;
uniform float alpha_boost = 1.0;
uniform float flip_x = 0.0;
uniform float offset_v = 0.0;

void fragment() {
	vec2 u = UV;
	if (flip_x > 0.5) {
		u.x = 1.0 - u.x;
	}
	u.y += offset_v;
	if (u.y < 0.0 || u.y > 1.0) discard;
	float fi = floor(frame_idx + 0.001);
	float col = mod(fi, grid_cols);
	float row = floor(fi / grid_cols);
	vec2 cell_uv = (vec2(col, row) + u) / vec2(grid_cols, grid_rows);
	vec4 tex = texture(sheet_tex, cell_uv);
	if (tex.a < 0.03) discard;
	ALBEDO = clamp(tex.rgb * tint_col * intensity, vec3(0.0), vec3(1.8));
	ALPHA = clamp(tex.a * alpha_boost, 0.0, 1.0);
}
