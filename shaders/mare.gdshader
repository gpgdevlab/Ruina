shader_type canvas_item;
// Água rasa que sobe pela areia do palco, na mesma perspectiva das linhas do chão (cenario_pixel.gd): cada linha y tem f = (y + E) / E.
// Só desenha por cima do chão e por baixo dos lutadores; é enfeite, não muda a luta.
uniform float origem_x = 0.0;     // x do mundo na esquerda do retângulo
uniform float off_x = 0.0;        // deslocamento da câmera
uniform float frente = -100.0;    // até onde a água chega (y do mundo)
uniform float molhado = -100.0;   // até onde a areia ficou molhada
uniform float seca = 1.0;         // 0 = acabou de molhar, 1 = já secou
uniform float volta = 0.0;        // 0 = subindo, 1 = recuando (a espuma vira renda)
uniform float t = 0.0;
varying vec2 p;

void vertex() { p = VERTEX; }

float h(vec2 v) { return fract(sin(dot(v, vec2(12.9898, 78.233))) * 43758.5453); }
float ruido(vec2 v) {
	vec2 i = floor(v); vec2 f = v - i; f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h(i), h(i + vec2(1.0, 0.0)), f.x), mix(h(i + vec2(0.0, 1.0)), h(i + vec2(1.0, 1.0)), f.x), f.y);
}
float bayer(vec2 v) {   // pontilhado 4x4, o mesmo dos cenários
	vec2 a = mod(v, 2.0); vec2 b = mod(floor(v / 2.0), 2.0);
	float m1 = mod(2.0 * a.x + 3.0 * a.y, 4.0); float m2 = mod(2.0 * b.x + 3.0 * b.y, 4.0);
	return (4.0 * m1 + m2 + 0.5) / 16.0;
}

void fragment() {
	vec2 w = vec2(origem_x + floor(p.x) + 0.5, -92.0 + floor(p.y) + 0.5);
	float f = (w.y + 152.0) / 152.0;
	float X = (w.x - floor(off_x * (1.0 - f) + 0.5)) / f;
	float Z = (1.0 / f - 1.0) * 700.0;
	float borda = ((ruido(vec2(X / 120.0, t * 0.10)) - 0.5) * 20.0 + (ruido(vec2(X / 34.0, 7.0 + t * 0.16)) - 0.5) * 8.0) * f;
	float d = frente + borda - w.y;                 // > 0: dentro d'água
	float b = bayer(vec2(floor(p.x) + mod(origem_x, 4.0), floor(p.y)));
	vec4 cor = vec4(0.0);
	float dm = molhado + borda - w.y;
	if (dm > 0.0 && b > seca) {                     // areia molhada, com um fio de céu refletido
		cor = vec4(0.36, 0.31, 0.30, 0.34);
		if (ruido(vec2(X / 60.0, Z / 7.0)) > 0.74 && seca < 0.5) cor = vec4(0.74, 0.86, 0.87, 0.42);
	}
	if (d > 0.0) {
		float k = clamp(d / (46.0 * f), 0.0, 1.0);
		float n = floor(k * 3.0 + b) / 3.0;
		cor = vec4(mix(vec3(0.62, 0.84, 0.78), vec3(0.23, 0.58, 0.61), n), 0.30 + 0.30 * n);
		vec2 q = vec2(X / 22.0, Z / 34.0);          // rede de luz no fundo
		float c = abs(ruido(q + vec2(t * 0.35, t * 0.2)) + ruido(q * 1.9 - vec2(t * 0.3, -t * 0.25)) * 0.6 - 0.8);
		if (c < 0.035 && k > 0.12) cor = vec4(0.86, 0.97, 0.92, 0.55);
		float nn = ruido(vec2(X / 7.0, Z / 11.0 + t * 0.5));
		float larg = (2.0 + 3.4 * nn) * f * mix(1.0, 0.55, volta);
		if (d < larg) cor = vec4(1.0, 1.0, 0.98, 0.95);                       // a lâmina de espuma
		else if (d < larg + 1.0) cor = vec4(0.70, 0.84, 0.83, 0.8);
		else {                                       // renda de espuma que fica para trás e se desfaz
			float r = abs(ruido(vec2(X / 15.0, Z / 22.0 - t * 0.15)) - 0.5);
			if (r < 0.05 * (1.0 - clamp(d / mix(26.0, 44.0, volta) / f, 0.0, 1.0))) cor = vec4(0.96, 1.0, 0.98, 0.85);
		}
	}
	// a faixa entre o mar e o chão: a água passa por cima da duna, em línguas, só enquanto a onda está de pé
	if (w.y < -76.0) {
		float alto = -78.0 - 13.0 * smoothstep(0.25, 0.6, ruido(vec2(X / 90.0, 3.0))) * clamp((frente + 80.0) / 30.0, 0.0, 1.0);
		if (w.y < alto || frente < -78.0) cor = vec4(0.0);
		else if (w.y < alto + 1.5) cor = vec4(0.88, 0.97, 0.94, 0.7);
		else if (d <= 0.0) cor.a *= 0.5;
	}
	COLOR = cor;
}
