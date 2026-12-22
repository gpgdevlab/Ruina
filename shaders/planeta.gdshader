shader_type canvas_item;
// Globo em pixel art: para cada pixel da tela descobre qual ponto da esfera está ali e lê o mapa plano do planeta
// (fonte-blender/cenarios/gerar_planetas.py). A cor sai da paleta: linha = terreno, coluna = quanta luz bate (8 tons,
// com pontilhado entre eles), então a sombra muda de matiz como nos palcos, em vez de só escurecer.
uniform sampler2D mapa : filter_nearest, repeat_enable;
uniform sampler2D paleta : filter_nearest, repeat_disable;
uniform float lado = 100.0;          // tamanho do quadrado em pixels
uniform float raio = 30.0;
uniform float lon = 0.0;             // longitude virada para a tela (radianos)
uniform float lon_nuvem = 0.0;
uniform float inclina = 0.2;         // quanto a câmera olha de cima
uniform float tomba = 0.0;           // eixo torto na tela
uniform vec4 ar : source_color = vec4(0.5, 0.7, 1.0, 1.0);
uniform vec2 anel = vec2(0.0);       // raio de dentro e de fora (0 = sem anel)
uniform bool oco = false;            // casca quebrada com o cristal dentro
uniform float brilho = 1.0;          // pulso das luzes
uniform float papel = 0.0;           // > 0: em vez do planeta, a silhueta dele (na cor `ar`) com esta sobra em pixels
const vec3 LUZ = vec3(-0.52, 0.52, 0.68);

float bayer(vec2 p) {
	ivec2 i = ivec2(mod(p, 4.0));
	int m[16] = int[16](0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5);
	return (float(m[i.y * 4 + i.x]) + 0.5) / 16.0;
}
vec3 cor(float terreno, float luz, float b) {
	return texture(paleta, vec2((clamp(floor(luz * 7.0 + b), 0.0, 7.0) + 0.5) / 8.0, (terreno + 0.5) / 16.0)).rgb;
}
// vira a câmera (inclina) e devolve onde aquele ponto cai no mapa plano
vec2 no_mapa(vec3 v, float giro) {
	float c = cos(inclina); float s = sin(inclina);
	vec3 p = vec3(v.x, v.y * c + v.z * s, v.z * c - v.y * s);
	return vec2((atan(p.x, p.z) + giro) / TAU + 0.5, 0.5 - asin(clamp(p.y, -1.0, 1.0)) / PI);
}
vec4 ler(vec3 v, float giro) { return textureLod(mapa, no_mapa(v, giro), 0.0); }

void fragment() {
	vec2 px = floor(UV * lado);
	float b = bayer(px);
	vec2 q = (px + 0.5 - lado * 0.5) / raio; q.y = -q.y;
	vec3 luz = normalize(LUZ);
	float r2 = dot(q, q);
	vec2 e = mat2(vec2(cos(tomba), sin(tomba)), vec2(-sin(tomba), cos(tomba))) * q;   // no eixo do planeta
	vec3 le = vec3(mat2(vec2(cos(tomba), sin(tomba)), vec2(-sin(tomba), cos(tomba))) * luz.xy, luz.z);
	if (papel > 0.0) {
		float n = papel / raio; float si = sin(inclina);
		bool dentro = r2 < (1.0 + n) * (1.0 + n);
		if (anel.y > 0.0) {
			vec2 f = e / vec2(anel.y + n, anel.y * si + n); vec2 g = e / vec2(anel.x - n, max(anel.x * si - n, 0.001));
			dentro = dentro || (dot(f, f) < 1.0 && dot(g, g) > 1.0);
		}
		for (int i = 0; oco && !dentro && i < 9; i++) {   // destroços: procura um pedaço por perto
			vec2 w = e + (i == 8 ? vec2(0.0) : vec2(cos(float(i) * 0.7854), sin(float(i) * 0.7854)) * n);
			float z2 = 1.5376 - dot(w, w);
			if (z2 > 0.0) dentro = ler(vec3(w, sqrt(z2)) / 1.24, lon_nuvem).b > 0.5 || ler(vec3(w, -sqrt(z2)) / 1.24, lon_nuvem).b > 0.5;
		}
		COLOR = vec4(ar.rgb, dentro ? COLOR.a : 0.0);
	} else {
	vec4 sai = vec4(0.0);

	// halo de ar em volta, mais forte do lado do sol
	float d = sqrt(r2);
	if (d >= 1.0) {
		float forca = (1.0 - (d - 1.0) / 0.20) * clamp(0.55 + dot(q / d, luz.xy) * 0.9, 0.0, 1.0);
		if (forca > b * 0.95 + 0.05) sai = vec4(ar.rgb, 0.55 * ar.a);
	}
	// destroços soltos atrás da casca
	if (oco && r2 < 1.5376) {
		vec3 v = vec3(e, -sqrt(1.5376 - r2)) / 1.24;
		if (ler(v, lon_nuvem).b > 0.5) sai = vec4(cor(15.0, 0.12 + 0.2 * dot(v, le), b), 1.0);
	}
	if (r2 < 1.0) {
		vec3 v = vec3(e, sqrt(1.0 - r2));
		vec4 m = ler(v, lon);
		float ter = floor(m.r * 255.0 / 16.0);
		float l = dot(v, le) * 0.86 + 0.13;
		l = l + (m.g - 0.5) * 1.1 * clamp(l * 1.6 + 0.15, 0.0, 1.0);
		if (ter > 11.5) {
			sai = vec4(cor(ter, clamp(0.35 + 0.4 * brilho + l * 0.25, 0.0, 1.0), b), 1.0);
		} else if (ter > 0.5) {
			sai = vec4(cor(ter, l, b), 1.0);
			if (oco && ter < 5.5 && ter > 4.5) sai.rgb = mix(sai.rgb, cor(14.0, 0.45, b), 0.35 + 0.2 * brilho);
		} else {
			// buraco: aparece o cristal ou o lado de dentro da casca do outro lado
			vec4 fundo = ler(vec3(v.xy, -v.z), lon);
			float dentro = clamp(0.95 - d * 0.75, 0.0, 1.0) * (0.75 + 0.25 * brilho);
			sai = floor(fundo.r * 255.0 / 16.0) > 0.5 ? vec4(cor(13.0, dentro + (fundo.g - 0.5) * 0.5, b), 1.0) : vec4(cor(13.0, dentro * 0.45, b), 1.0);
			float dx = abs(e.x) / 0.24; float dy = abs(e.y - 0.04) / 0.60;
			if (dx + dy < 1.0) {
				float faceta = e.x < -0.05 ? 0.80 : (e.x < 0.07 ? 0.98 : 0.42);
				sai = vec4(cor(14.0, faceta - 0.25 * (1.0 - brilho) - (e.y < 0.04 ? 0.16 : 0.0), b), 1.0);
			} else if (dx * 0.62 + dy * 0.72 < 0.72 + b * 0.35) {
				sai.rgb = mix(sai.rgb, cor(14.0, 0.25, b), 0.65);
			}
		}
		if (!oco && ler(v, lon_nuvem).b > 0.5) sai = vec4(cor(15.0, dot(v, le) * 0.8 + 0.28, b), 1.0);
		if (d > 1.0 - 1.6 / raio && l > 0.25) sai.rgb = mix(sai.rgb, ar.rgb, 0.45);
	}
	// destroços na frente
	if (oco && r2 < 1.5376) {
		vec3 v = vec3(e, sqrt(1.5376 - r2)) / 1.24;
		vec4 m = ler(v, lon_nuvem);
		if (m.b > 0.5) sai = vec4(cor(15.0, dot(v, le) * 0.8 + 0.2 + (m.g - 0.5) * 1.2, b), 1.0);
	}
	// anel: onde o olhar cruza o plano do equador
	if (anel.y > 0.0) {
		float z = -e.y * cos(inclina) / sin(inclina);
		float a = length(vec2(e.x, e.y / sin(inclina)));
		if (a > anel.x && a < anel.y && (z > 0.0 || r2 >= 1.0)) {
			float k = (a - anel.x) / (anel.y - anel.x);
			float faixa = 0.5 + 0.28 * sin(k * 23.0) + 0.18 * sin(k * 61.0 + 1.0);
			bool vao = abs(k - 0.62) < 0.045;
			// sombra do planeta caindo no anel
			vec3 pr = vec3(e.x, e.y, z); float ao = dot(pr, le);
			bool sombra = ao < 0.0 && length(pr - le * ao) < 1.0;
			if (!vao && faixa > b * 0.30) sai = vec4(cor(14.0, sombra ? 0.08 : faixa * 0.75 + 0.2, b), 1.0);
		}
	}
	COLOR = vec4(sai.rgb, sai.a * COLOR.a);
	}
}
