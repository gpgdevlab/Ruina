// LUZ PRÓPRIA dos lutadores: um lugar só para tudo o que acende (olho, runa, lava, cristal, lâmina de fogo).
// Quem diz o que acende é o mapa de luz da folha (assets/<id>/pixel/luz/, feito por fonte-blender/pipeline/luz.py);
// quem entrega o mapa e a lâmina do quadro para cá é scripts/luz_propria.gd. Nenhum lutador precisa de código próprio.
//   1. pixel aceso usa a cor da folha: a tinta do palco, o contorno e a sombra não apagam a luz;
//   2. cada tipo tem o seu jeito de viver (respira, corre, esquenta, pisca, reflete);
//   3. a luz vaza: um halo em volta do corpo e um clarão nos pixels vizinhos;
//   4. a lâmina de fogo é redesenhada viva a cada instante, no lugar da que vem parada na folha.
uniform sampler2D mapa_luz : filter_nearest, repeat_disable, hint_default_black;
uniform int arma_tipo = 0;            // arma com energia viva: 0 não tem, CHAMA (Vaelor) ou RAIO (Thor)
uniform vec4 arma = vec4(0.0);        // cabo (xy) e ponta (zw) dela, em pixels da folha
uniform bool arma_frente = true;      // falso = ela está atrás do corpo neste desenho
uniform float arma_giro = 0.0;        // velocidade do giro no golpe: a chama fica para trás, o raio estala mais
uniform vec3 arma_cor[5];             // cores da energia, da borda para o miolo
uniform float contorno_luz = 0.0;     // 1 = o contorno do corpo também é aceso (Tisne)
uniform float halo = 1.0;             // força do que vaza
const float MARGEM = 18.0;            // quanto o desenho cresce em volta do quadro para caber halo e chama
const int FIXA = 1; const int CORRENTE = 2; const int BRASA = 3; const int RAIO = 4; const int CRISTAL = 5; const int CHAMA = 6;

float acaso(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float nuvem(vec2 p) {      // ruído macio, 0..1
	vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(acaso(i), acaso(i + vec2(1.0, 0.0)), f.x), mix(acaso(i + vec2(0.0, 1.0)), acaso(i + vec2(1.0, 1.0)), f.x), f.y);
}
// quanto a luz está mais forte (+) ou mais fraca (-) neste ponto do corpo agora; p em pixels do lutador
float vida(int tipo, vec2 p, float t) {
	if (tipo == FIXA) { return sin(t * 2.4) * 0.45; }
	if (tipo == CORRENTE) { return smoothstep(0.45, 1.0, sin(p.y * 0.20 + p.x * 0.06 + t * 3.2)) * 1.1 - 0.12; }
	if (tipo == BRASA) { return (nuvem(p * 0.17 + vec2(0.0, t * 0.9)) - 0.5) * 1.9; }
	if (tipo == RAIO) { float k = acaso(vec2(floor(t * 13.0), 7.0)); return k > 0.80 ? 1.0 : (k < 0.16 ? -0.7 : 0.1); }
	if (tipo == CRISTAL) { float d = fract((p.x - p.y) * 0.011 - t * 0.33); return d < 0.07 ? 1.0 : 0.0; }
	return 0.0;
}
// cor do pixel aceso agora (em degraus, para continuar pixel art)
vec3 acesa(vec3 c, int tipo, vec2 p, float t) {
	float v = floor(vida(tipo, p, t) * 4.0 + 0.5) / 4.0;
	return v > 0.0 ? mix(c, min(c * 1.35 + 0.16, vec3(1.0)), min(v, 1.0)) : c * (1.0 + 0.22 * v);
}
// a lâmina de fogo: x = quantos pixels para dentro do fogo (negativo = fora), y = a mesma medida para o miolo claro
// a = ao longo da lâmina, s = para o lado (em pixels), l = comprimento, cima = o quanto este lado aponta para o alto (-1..1)
// as manchas são compridas no sentido da lâmina e correm do cabo para a ponta: vira língua de fogo, não bola
vec2 chama(float a, float s, float l, float cima, float t) {
	float u = a / l;
	if (u < -0.10 || u > 1.5) { return vec2(-99.0); }
	float larga = mix(3.0, 8.4, smoothstep(-0.02, 0.62, u)) - 3.4 * smoothstep(0.80, 1.12, u);      // fina no cabo, cheia na frente, fecha na ponta
	float solta = 0.25 + 0.75 * smoothstep(0.05, 0.7, u);                                       // perto da mão ela é firme
	float eixo = sin(a * 0.13 - t * 10.0) * 0.9 * u + arma_giro * u * u;
	float r = s - eixo;
	float lingua = nuvem(vec2(a * 0.055 - t * 3.6, s * 0.34 + 11.0)) - 0.5;
	float dente = nuvem(vec2(a * 0.16 - t * 9.0, s * 0.55 + 47.0)) - 0.5;
	float d = larga - abs(r) + (lingua * 6.0 + dente * 4.6 + max(cima, -0.4) * 1.4) * solta;      // o lado de cima sobe mais
	d -= smoothstep(1.0, 1.42, u) * (13.0 - lingua * 22.0) + smoothstep(0.86, 1.0, u) * (1.5 - dente * 7.0);      // a ponta se parte em línguas e se solta
	d = min(d, (a + 4.0) * 1.1);
	// miolo: um fio claro sempre inteiro do cabo até perto da ponta, com pulsos de calor que correm nele
	float pulso = nuvem(vec2(a * 0.085 - t * 6.5, 80.0));
	float miolo = mix(1.2, 2.7, smoothstep(0.0, 0.5, u)) * (0.45 + 0.95 * pulso) - abs(r * 0.92) + dente * 2.6 * solta;
	miolo -= smoothstep(0.82, 1.16, u) * (4.5 - lingua * 5.0);
	return vec2(d, min(miolo, d - 1.2));
}
vec3 cor_chama(vec2 q) {
	if (q.y > 0.0) { return arma_cor[4]; }
	if (q.y > -1.5) { return arma_cor[3]; }
	if (q.y > -3.6 && q.x > 1.0) { return arma_cor[2]; }
	return q.x > 1.0 ? arma_cor[1] : arma_cor[0];
}
// raios que estalam em volta da ponta da arma: devolve a distância até o mais próximo. d = pixel em relação à ponta
float raios(vec2 d, float t) {
	float perto = 99.0; float forte = clamp(abs(arma_giro) * 0.2, 0.0, 1.0);
	for (int i = 0; i < 3; i++) {
		float n = float(i); float salto = floor(t * 14.0 + n * 0.4); float vez = floor(t * 2.1 + n * 0.33);
		if (acaso(vec2(n + 3.0, salto)) > 0.55 + forte || acaso(vec2(n, vez)) > 0.42 + forte) { continue; }      // pisca, e às vezes descansa
		float ang = 6.283 * acaso(vec2(n + 20.0, vez)); float abre = 0.42 + 0.2 * acaso(vec2(n + 5.0, vez));
		vec2 a = vec2(cos(ang), sin(ang)) * 9.0;
		for (int j = 1; j < 5; j++) {
			float k = ang + float(j) * abre; float raio = 8.0 + 8.0 * acaso(vec2(n * 7.0 + float(j), salto));
			vec2 b = vec2(cos(k), sin(k)) * raio; vec2 ab = b - a;
			perto = min(perto, length(d - a - ab * clamp(dot(d - a, ab) / dot(ab, ab), 0.0, 1.0))); a = b;
		}
	}
	return perto;
}
// fagulhas: pontos de luz que se soltam da lâmina, sobem balançando e apagam. d = pixel em relação ao cabo; e = direção da lâmina
float fagulha(vec2 d, vec2 e, float l, float t) {
	float f = 0.0;
	for (int i = 0; i < 6; i++) {
		float n = float(i); float ciclo = t * 1.7 + n * 0.37; float volta = floor(ciclo); float k = ciclo - volta;      // k: 0 nasce, 1 apaga
		float onde = 0.35 + 0.75 * acaso(vec2(n, volta)); float lado = acaso(vec2(n + 9.0, volta)) - 0.5;
		vec2 p = e * l * onde + vec2(-e.y, e.x) * lado * 9.0 + vec2(sin(k * 7.0 + n) * 2.0 + lado * 6.0, -3.0 - 14.0 * k);
		vec2 r = abs(floor(d - p + 0.5)); float tam = k < 0.35 ? 1.0 : 0.0;
		if (r.x + r.y <= tam) { f = max(f, 1.0 - k); }
	}
	return f;
}
