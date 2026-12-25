shader_type canvas_item;
// O eco do ILVAR (scripts/esp_ilvar.gd): o próprio desenho dele de instantes atrás, em três tons de aurora com um fio de luz na beira.
// "solido" vai de 0 a 1 em blocos de pixel (aparece e some sem ficar transparente); "bate" clareia nos quadros que machucam.
uniform vec3 escuro : source_color = vec3(0.10, 0.20, 0.30);
uniform vec3 meio : source_color = vec3(0.30, 0.70, 0.62);
uniform vec3 claro : source_color = vec3(0.86, 1.0, 0.94);
uniform float solido = 1.0;
uniform float bate = 0.0;
uniform float t = 0.0;
varying vec2 w;

void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy; }

float bayer(vec2 v) {
	vec2 a = mod(v, 2.0); vec2 b = mod(floor(v / 2.0), 2.0);
	return (4.0 * mod(2.0 * a.x + 3.0 * a.y, 4.0) + mod(2.0 * b.x + 3.0 * b.y, 4.0) + 0.5) / 16.0;
}

void fragment() {
	vec2 p = floor(w); vec4 c = texture(TEXTURE, UV); vec2 e = TEXTURE_PIXEL_SIZE;
	float viz = min(min(texture(TEXTURE, UV + vec2(e.x, 0.0)).a, texture(TEXTURE, UV - vec2(e.x, 0.0)).a), min(texture(TEXTURE, UV + vec2(0.0, e.y)).a, texture(TEXTURE, UV - vec2(0.0, e.y)).a));
	float faixa = step(0.5, fract((p.y + floor(t * 26.0)) / 5.0));        // linhas que sobem: é lembrança, não gente
	float some = solido * mix(0.72, 0.94, faixa);
	if (c.a < 0.5 || (viz >= 0.5 && some <= bayer(p)) || solido <= bayer(p) * 0.6) { COLOR = vec4(0.0); }
	else {
		float l = dot(c.rgb, vec3(0.3, 0.55, 0.15)) + bate * 0.28;
		vec3 g = l > 0.62 ? claro : (l > 0.26 ? meio : escuro);
		if (viz < 0.5) { g = mix(meio, claro, 0.35 + 0.65 * bate); }
		COLOR = vec4(g, 1.0);
	}
}
