// Chão do santuário: lajes antigas grandes em fileiras desencontradas, cada uma com cor e inclinação
// próprias, quinas gastas, rachaduras, musgo nas juntas e um círculo de runas apagadas no centro da arena
// que ainda pulsa de leve em violeta.
shader_type spatial;
uniform vec3 cor_a : source_color = vec3(0.46, 0.45, 0.38);
uniform vec3 cor_b : source_color = vec3(0.33, 0.33, 0.29);
uniform vec3 cor_c : source_color = vec3(0.5, 0.46, 0.34);
uniform vec3 junta : source_color = vec3(0.07, 0.09, 0.04);
uniform vec3 musgo : source_color = vec3(0.16, 0.25, 0.06);
uniform vec3 runa_cor : source_color = vec3(0.55, 0.25, 1.0);
uniform vec2 tamanho = vec2(1.25, 0.85);
uniform float raio_circulo = 3.4;
uniform float brilho_runas = 1.0;
varying vec3 wp;

float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float ruido(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 5; i++) { s += a * ruido(p); p *= 2.03; a *= 0.5; } return s; }
// distância à borda de células (rachaduras)
float celulas(vec2 p) {
	vec2 i = floor(p), f = fract(p); float d1 = 8.0, d2 = 8.0;
	for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
		vec2 g = vec2(float(x), float(y)); vec2 o = vec2(h(i + g), h(i + g + 7.3));
		float d = length(g + o - f);
		if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d;
	}
	return d2 - d1;
}
// glifo procedural numa célula (traços retos que lembram runas)
float glifo(vec2 f, float s) {
	float g = 0.0;
	for (int k = 0; k < 3; k++) {
		float a = h(vec2(s, float(k))); float b = h(vec2(s + 3.1, float(k)));
		vec2 p0 = vec2(0.2 + 0.6 * a, 0.15); vec2 p1 = vec2(0.2 + 0.6 * b, 0.85);
		if (k == 2) { p0 = vec2(0.15, 0.3 + 0.4 * a); p1 = vec2(0.85, 0.3 + 0.4 * b); }
		vec2 pa = f - p0, ba = p1 - p0; float t = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
		g = max(g, 1.0 - smoothstep(0.03, 0.07, length(pa - ba * t)));
	}
	return g;
}

void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	vec2 p = wp.xz / tamanho;
	float linha = floor(p.y);
	p.x += h(vec2(linha, 3.0)) * 0.7 + mod(linha, 2.0) * 0.5;
	// algumas lajes são divididas em duas
	vec2 cel = floor(p); vec2 f = fract(p);
	float r = h(cel); float r2 = h(cel + 17.0);
	if (r2 > 0.6) { float corte = 0.35 + 0.3 * h(cel + 5.0); cel.x += step(corte, f.x) * 0.5; f.x = f.x < corte ? f.x / corte : (f.x - corte) / (1.0 - corte); r = h(cel); }
	vec2 d = (0.5 - abs(f - 0.5)) * tamanho;
	float gasto = 0.02 + 0.05 * ruido(wp.xz * 3.0 + r * 9.0);
	float dist = min(d.x, d.y);
	float borda = smoothstep(gasto * 0.3, gasto, dist);
	vec3 pedra = mix(mix(cor_a, cor_b, r), cor_c, step(0.82, r2) * 0.5);
	pedra *= 0.7 + 0.55 * fbm(wp.xz * 2.5 + r * 10.0);
	pedra *= 0.82 + 0.2 * ruido(wp.xz * 22.0);
	// manchas de umidade/fuligem grandes, que atravessam as juntas
	pedra *= 1.0 - 0.35 * smoothstep(0.45, 0.8, fbm(wp.xz * 0.3 + 3.0));
	// desgaste no meio do pátio (caminho mais polido e claro)
	pedra *= 1.0 + 0.12 * (1.0 - smoothstep(2.0, 7.0, abs(wp.x))) * (1.0 - smoothstep(0.5, 3.0, abs(wp.z)));
	// rachaduras
	float cr = celulas(wp.xz * 0.9 + 4.0);
	float rach = (1.0 - smoothstep(0.0, 0.035, cr)) * step(0.45, ruido(wp.xz * 0.6 + 2.0));
	// musgo: juntas, rachaduras e manchas; mais perto das bordas do pátio
	float mancha = smoothstep(0.55, 0.75, fbm(wp.xz * 0.45 + 11.0) + 0.06 * abs(wp.x) * 0.1 - 0.15 * step(abs(wp.z), 4.0));
	float m_borda = (1.0 - borda) * 0.9;
	float mm = clamp(max(m_borda, max(rach * 0.8, mancha * 0.75)), 0.0, 1.0);
	vec3 mcol = musgo * (0.6 + 0.8 * ruido(wp.xz * 9.0));
	vec3 cor = mix(pedra, junta, (1.0 - borda) * 0.85);
	// lajes faltando: buraco com terra, pedriscos e musgo
	float falta = step(0.94, h(cel + 31.0)) * step(4.5, length(wp.xz));
	if (falta > 0.5) {
		float pedrisco = step(0.62, ruido(wp.xz * 26.0));
		cor = mix(vec3(0.09, 0.075, 0.06), musgo * 0.9, smoothstep(0.4, 0.7, ruido(wp.xz * 7.0)));
		cor = mix(cor, pedra * 0.7, pedrisco);
		borda = 0.0;
	}
	cor = mix(cor, cor * 0.35, rach);
	cor = mix(cor, mcol, mm * smoothstep(0.2, 0.8, ruido(wp.xz * 4.0 + 3.0) + mm * 0.5));
	// círculo de runas apagadas em volta do centro da arena
	vec2 c = wp.xz; float rr = length(c); float ang = atan(c.y, c.x);
	float anel1 = 1.0 - smoothstep(0.015, 0.04, abs(rr - raio_circulo));
	float anel2 = 1.0 - smoothstep(0.012, 0.03, abs(rr - (raio_circulo + 0.62)));
	float runas = 0.0;
	if (rr > raio_circulo + 0.08 && rr < raio_circulo + 0.54) {
		float n = 36.0; float s = floor((ang / 6.2831853 + 0.5) * n);
		vec2 gf = vec2(fract((ang / 6.2831853 + 0.5) * n), (rr - raio_circulo - 0.08) / 0.46);
		runas = glifo(gf, s) * step(0.25, h(vec2(s, 9.0)));
	}
	float gasto_runa = smoothstep(0.3, 0.65, fbm(wp.xz * 1.3 + 40.0));  // partes apagadas pelo tempo
	float entalhe = max(max(anel1, anel2), runas) * gasto_runa * (1.0 - rach);
	cor = mix(cor, cor * 0.45, entalhe * 0.8);
	ALBEDO = cor;
	ROUGHNESS = mix(0.95, 0.72 + r * 0.15, borda * (1.0 - mm));
	SPECULAR = 0.2;
	float pulso = 0.55 + 0.45 * sin(TIME * 1.3 + rr * 0.8);
	EMISSION = runa_cor * entalhe * pulso * 0.9 * brilho_runas;
	// inclinação própria de cada laje + quina arredondada
	vec2 tilt = (vec2(h(cel + 2.0), h(cel + 4.0)) - 0.5) * 0.12;
	vec2 cq = (f - 0.5);
	vec3 n_mundo = normalize(vec3(tilt.x + cq.x * 1.4 * (1.0 - borda), 1.0, tilt.y + cq.y * 1.4 * (1.0 - borda)));
	NORMAL = normalize((VIEW_MATRIX * vec4(n_mundo, 0.0)).xyz);
	AO = mix(0.35, 1.0, borda) * (1.0 - rach * 0.6); AO_LIGHT_AFFECT = 0.5;
}
