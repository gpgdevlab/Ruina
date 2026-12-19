// Pedra arenito gasta dos adereços 3D: cor triplanar com ruído, escorridos, musgo no que olha pra cima,
// entalhes rúnicos em faixa (opcional) e relevo de erosão.
shader_type spatial;
uniform vec3 base : source_color = vec3(0.55, 0.48, 0.42);
uniform vec3 musgo : source_color = vec3(0.17, 0.27, 0.06);
uniform float qtd_musgo = 0.5;
uniform float entalhe = 0.0;
varying vec3 wp; varying vec3 lp; varying vec3 wn;
float h3(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
float ruido(vec3 p) {
	vec3 i = floor(p); vec3 f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(h3(i), h3(i + vec3(1,0,0)), f.x), mix(h3(i + vec3(0,1,0)), h3(i + vec3(1,1,0)), f.x), f.y),
			   mix(mix(h3(i + vec3(0,0,1)), h3(i + vec3(1,0,1)), f.x), mix(h3(i + vec3(0,1,1)), h3(i + vec3(1,1,1)), f.x), f.y), f.z);
}
float fbm(vec3 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 4; i++) { s += a * ruido(p); p *= 2.07; a *= 0.5; } return s; }
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; lp = VERTEX; wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz); }
void fragment() {
	float n1 = fbm(lp * 1.6); float n2 = ruido(lp * 18.0);
	vec3 cor = mix(base * vec3(0.72, 0.7, 0.7), base, n1);
	cor *= 0.88 + 0.18 * n2;
	float esc = smoothstep(0.55, 0.75, ruido(vec3(lp.x * 5.0, lp.y * 0.4, lp.z * 5.0)));
	cor *= 1.0 - 0.35 * esc;
	// entalhes em faixa
	// sulcos horizontais e meandro gasto numa faixa no meio do bloco
	float sy = lp.y * 9.0;
	float sulco = (1.0 - smoothstep(0.02, 0.08, abs(fract(sy) - 0.5))) * step(0.15, lp.y) * step(lp.y, 0.4);
	float mea = step(0.5, fract((lp.x + lp.z) * 4.0 + step(0.5, fract(sy * 2.0)) * 0.5)) * step(0.22, lp.y) * step(lp.y, 0.3);
	float g = max(sulco, mea * 0.7) * entalhe * smoothstep(0.25, 0.55, fbm(lp * 2.5 + 9.0));
	cor = mix(cor, cor * 0.45, g);
	float up = wn.y * 0.8 + fbm(lp * 3.0 + 5.0) * 0.9;
	float mm = smoothstep(1.25 - qtd_musgo * 0.5, 1.4 - qtd_musgo * 0.5, up);
	cor = mix(cor, musgo * (0.6 + 0.7 * ruido(lp * 9.0)), mm);
	ALBEDO = cor;
	ROUGHNESS = 0.85;
	SPECULAR = 0.25;
	vec3 pert = vec3(ruido(lp * 14.0), ruido(lp * 14.0 + 3.0), ruido(lp * 14.0 + 6.0)) - 0.5;
	NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(pert * 0.1, 0.0)).xyz);
	AO = 0.75 + 0.25 * n1; AO_LIGHT_AFFECT = 0.4;
}
