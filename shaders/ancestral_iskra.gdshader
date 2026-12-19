shader_type canvas_item;
// (19/12) Opção (a) dos ancestrais da Palavra: a ancestral gigante, feita do quadro da própria Iskra.
// Lê a luz do desenho original (véu claro, roupa escura) e troca por véu claro / pó dourado / sombra rala em
// xadrez, com borda clara. Assim as dobras do véu, o cajado e o rosto continuam legíveis na silhueta grande.
uniform vec4 c_borda : source_color = vec4(1.0, 0.97, 0.86, 1.0);
uniform vec4 c_claro : source_color = vec4(0.97, 0.93, 0.84, 1.0);
uniform vec4 c_medio : source_color = vec4(0.94, 0.75, 0.36, 1.0);
uniform vec4 c_escuro : source_color = vec4(0.55, 0.34, 0.10, 1.0);

void fragment() {
	vec4 t = texture(TEXTURE, UV);
	float m = COLOR.a / max(t.a, 0.001);
	vec2 px = TEXTURE_PIXEL_SIZE;
	vec2 q = floor(UV / px);
	float xad = mod(q.x + q.y, 2.0);
	if (t.a < 0.5) {
		COLOR = vec4(0.0);
	} else {
		float viz = texture(TEXTURE, UV + vec2(px.x, 0.0)).a * texture(TEXTURE, UV - vec2(px.x, 0.0)).a
			* texture(TEXTURE, UV + vec2(0.0, px.y)).a * texture(TEXTURE, UV - vec2(0.0, px.y)).a;
		float l = dot(t.rgb, vec3(0.3, 0.59, 0.11));
		if (viz < 0.25) {
			COLOR = vec4(c_borda.rgb, m);
		} else if (l > 0.6) {
			COLOR = vec4(c_claro.rgb, m * (xad < 0.5 ? 0.85 : 0.6));
		} else if (l > 0.33) {
			COLOR = vec4(c_medio.rgb, m * (xad < 0.5 ? 0.8 : 0.45));
		} else {
			COLOR = vec4(c_escuro.rgb, m * (xad < 0.5 ? 0.6 : 0.12));
		}
	}
}
