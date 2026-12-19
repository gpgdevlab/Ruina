shader_type canvas_item;
// (18/12) Eco dos ancestrais da Iskra: a silhueta do quadro atual em pó dourado. Borda cheia (lê sobre cenário
// escuro), miolo em xadrez de pixels (transparência de pixel art). A transparência vem do modulate (tween).
uniform vec4 cor_borda : source_color = vec4(1.0, 0.89, 0.59, 1.0);
uniform vec4 cor_miolo : source_color = vec4(0.94, 0.75, 0.35, 1.0);
uniform vec4 cor_tinta : source_color = vec4(0.55, 0.34, 0.09, 1.0);

void fragment() {
	vec4 t = texture(TEXTURE, UV);
	float m = COLOR.a / max(t.a, 0.001);   // alfa do modulate
	vec2 px = TEXTURE_PIXEL_SIZE;
	vec2 q = floor(UV / px);
	if (t.a < 0.5) {
		COLOR = vec4(0.0);
	} else {
		float viz = texture(TEXTURE, UV + vec2(px.x, 0.0)).a * texture(TEXTURE, UV - vec2(px.x, 0.0)).a
			* texture(TEXTURE, UV + vec2(0.0, px.y)).a * texture(TEXTURE, UV - vec2(0.0, px.y)).a;
		if (viz < 0.25) {
			COLOR = vec4(cor_borda.rgb, m);
		} else if (mod(q.x + q.y, 2.0) < 0.5) {
			COLOR = vec4(cor_miolo.rgb, m * 0.9);
		} else {
			COLOR = vec4(cor_tinta.rgb, m * 0.42);
		}
	}
}
