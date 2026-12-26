shader_type canvas_item;
// Reflexo atrasado do lutador no gelo (scripts/espelho_palco.gd): o desenho de instantes atrás em tons de gelo, um pouco torto.
// Com "dentro", só aparece na parte lisa das placas; sem ele, é o reflexo do chão, que some com a distância dos pés.
uniform sampler2D dentro : filter_nearest, repeat_disable;
uniform bool na_placa = false;
uniform vec2 placa_pos = vec2(0.0);
uniform float forca = 0.8;
uniform float t = 0.0;
varying vec2 w;

void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy; }

float bayer(vec2 v) {
	vec2 a = mod(v, 2.0); vec2 b = mod(floor(v / 2.0), 2.0);
	return (4.0 * mod(2.0 * a.x + 3.0 * a.y, 4.0) + mod(2.0 * b.x + 3.0 * b.y, 4.0) + 0.5) / 16.0;
}

void fragment() {
	vec2 p = floor(w);
	float onda = floor(sin(p.y * 0.21 + t * 0.9) * 0.9 + sin(p.y * 0.07) * 0.8 + 0.5);     // o gelo não é plano
	vec2 uv = UV + vec2(onda, 0.0) * TEXTURE_PIXEL_SIZE;
	vec4 c = texture(TEXTURE, uv);
	float r = na_placa ? 1.4 : 1.0; vec4 s = vec4(c.rgb * c.a, c.a) * 2.0; float cheio = 1.0;       // média em volta: some o miúdo, fica o volume
	for (int i = 0; i < 8; i++) {
		vec4 v = texture(TEXTURE, uv + vec2(cos(float(i) * 0.7854), sin(float(i) * 0.7854)) * r * TEXTURE_PIXEL_SIZE);
		s += vec4(v.rgb * v.a, v.a); cheio = min(cheio, v.a);
	}
	float k = forca;
	if (na_placa) { k = texelFetch(dentro, ivec2(p - placa_pos), 0).a * 1.01; }
	else { k *= clamp(1.0 - p.y / 58.0, 0.0, 1.0); }
	if (c.a < 0.5 || k <= bayer(p)) { COLOR = vec4(0.0); }
	else {
		vec3 m = s.rgb / max(s.a, 0.01); float l = smoothstep(0.03, 0.62, dot(m, vec3(0.3, 0.55, 0.15)));
		l = floor(l * 4.0 + bayer(p) * 0.6 + 0.2) / 4.0;
		vec3 g = mix(vec3(0.16, 0.31, 0.50), vec3(0.62, 0.88, 0.93), clamp(l, 0.0, 1.0));
		if (cheio < 0.5) { g = vec3(0.56, 0.86, 0.92); }                 // fio de luz na beira: separa do gelo
		COLOR = vec4(mix(g, m * 1.15, 0.26), 1.0);
	}
}
