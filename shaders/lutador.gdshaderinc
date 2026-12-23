// Acabamento dos lutadores em pixel art (1 material por lutador, sempre ligado):
// - contorno de tinta: o pixel da borda da silhueta escurece (os quadros do atlas são colados, então a borda é
//   desenhada por dentro; o que fica fora do quadro conta como vazio via 'regiao');
// - luz de recorte: borda de cima (cabeça, ombros, braços) acende com a cor da luz do palco;
// - sombra de volume: a parte de baixo das formas escurece um pouco (dá peso e separa do fundo);
// - clarão de acerto (antes era outro material trocado na hora);
// - luz própria: o que acende no lutador (luz.gdshaderinc).
// Quem inclui: lutador.gdshader (todos), corpo_limiar.gdshader (com PORTA: o corpo entra no portal e vira luz)
// e reflexo.gdshader (com REFLEXO: a cópia espelhada no chão polido).
render_mode blend_premul_alpha;      // corpo e halo saem no mesmo desenho: alfa 1 cobre, alfa 0 com cor soma
#include "res://shaders/luz.gdshaderinc"

uniform vec4 regiao = vec4(0.0, 0.0, 1.0, 1.0);   // região do quadro no atlas, em UV (x0, y0, x1, y1)
uniform vec4 tinta : source_color = vec4(0.07, 0.03, 0.11, 1.0);
uniform vec4 luz_recorte : source_color = vec4(1.0, 0.86, 0.62, 1.0);
uniform float forca_recorte = 0.55;
uniform float forca_contorno = 0.78;
uniform float forca = 0.0;                         // clarão de acerto
uniform vec4 cor : source_color = vec4(1.0, 1.0, 1.0, 1.0);
#ifdef PORTA
uniform float corte_x = 9999.0;      // plano da porta, px à frente do nó
uniform float corte_y = 0.0;         // centro da porta, px (para cima é negativo)
uniform float corte_ry = 30.0;       // meia altura da porta
uniform float luz = 0.0;             // 0..1 = o corpo vira ouro e se desfaz em pixels de luz, dos lados para o eixo
#endif
#ifdef REFLEXO
uniform float reflexo_forca = 0.22;
uniform vec4 reflexo_tom : source_color = vec4(0.55, 0.5, 0.75, 1.0);
uniform float reflexo_alcance = 46.0;
varying float fundo;                 // distância até a linha do chão
#endif
varying vec2 loc;                    // o pixel em relação ao pé do lutador: não muda de um quadro para o outro
varying vec4 tom;                    // tinta do palco e transparência (modulate)

// alfa no ponto, com o que fica fora do quadro contando como vazio (macro: função não pode receber TEXTURE no GLES3)
#define DENTRO(uv) ((uv).x >= regiao.x && (uv).y >= regiao.y && (uv).x <= regiao.z && (uv).y <= regiao.w)
#define A_EM(uv) (DENTRO(uv) ? texture(TEXTURE, (uv)).a : 0.0)
#define LUZ_EM(uv) (DENTRO(uv) ? int(texture(mapa_luz, (uv)).r * 255.0 + 0.5) : 0)

void vertex() {
	vec2 canto = sign(UV - (regiao.xy + regiao.zw) * 0.5);      // cresce o desenho para o halo caber
	VERTEX += canto * MARGEM; UV += canto * MARGEM * TEXTURE_PIXEL_SIZE;
	loc = VERTEX; tom = COLOR;
#ifdef REFLEXO
	fundo = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).y;
#endif
}

void fragment() {
	vec2 px = TEXTURE_PIXEL_SIZE;
	float t = floor(TIME * 20.0) / 20.0;                        // a luz anda em 20 desenhos por segundo, como os sprites
	vec4 folha = DENTRO(UV) ? texture(TEXTURE, UV) : vec4(0.0);
	int marca = LUZ_EM(UV); int tipo = marca / 32;
	vec4 c = vec4(folha.rgb * tom.rgb, step(0.5, folha.a));
	// ----- quanto de luz chega aqui dos pixels acesos em volta
	vec3 vaza = vec3(0.0); float soma = 0.0;
	for (int i = 0; i < 28; i++) {
		float anel = i < 4 ? 1.0 : (i < 12 ? 2.6 : 5.2);
		float peso = i < 4 ? 0.62 : (i < 12 ? 0.26 : 0.085);
		float ang = i < 4 ? float(i) * 1.5708 : (i < 12 ? float(i) * 0.7854 + 0.39 : float(i) * 0.3927);
		vec2 v = UV + round(vec2(cos(ang), sin(ang)) * anel) * px;
		int m = LUZ_EM(v);
		if (m > 0 && m / 32 != CHAMA) { peso *= 0.40 + 0.2 * float((m % 32) / 8); soma += peso; vaza += texture(TEXTURE, v).rgb * peso; }
		else if (contorno_luz > 0.0 && folha.a < 0.5 && A_EM(v) > 0.5) { peso *= 0.42 * contorno_luz; soma += peso; vaza += tinta.rgb * peso; }
	}
	if (soma > 0.0) { vaza /= soma; vaza = mix(vaza, vaza * vaza, 0.55); }
	float clarao = 1.0 - exp(-soma * 0.95);
	// ----- a energia da arma
	if (arma_tipo > 0) {
		vec2 e = arma.zw - arma.xy; float l = max(length(e), 1.0); e /= l; vec2 d = UV / px - arma.xy; float longe = 0.0;
		if (arma_tipo == CHAMA) {
			float a = dot(d, e); float s = e.x * d.y - e.y * d.x;
			vec2 q = chama(a, s, l, clamp(-s * e.x * 0.14, -1.0, 1.0), t); float brasa = fagulha(d, e, l, t);
			if (q.x > 0.0 && (c.a < 0.5 || tipo == CHAMA)) { c = vec4(cor_chama(q), 1.0); tipo = CHAMA; }
			else if (brasa > 0.0 && c.a < 0.5) { c = vec4(brasa > 0.6 ? arma_cor[4] : (brasa > 0.3 ? arma_cor[3] : arma_cor[2]), 1.0); tipo = CHAMA; }
			else if (tipo == CHAMA) {
				// o fogo recuou: se atrás dele é o cenário, o pixel some; se é o corpo, fica a cor da borda
				vec2 fora = normalize(vec2(-e.y, e.x) * sign(s) + e * step(0.86, a / l)); bool aberto = false;
				for (int i = 1; i < 9; i++) {
					vec2 v = UV + round(fora * float(i)) * px;
					if (LUZ_EM(v) / 32 != CHAMA) { aberto = A_EM(v) < 0.5; break; }
				}
				c = aberto ? vec4(0.0) : vec4(arma_cor[1], 1.0); if (aberto) { tipo = 0; }
			}
			longe = clamp(1.0 + q.x / 13.0, 0.0, 1.0);      // clarão em volta do fogo
		} else {
			vec2 r = d - e * l;
			if (dot(r, r) < 900.0 && (arma_frente || c.a < 0.5)) {
				float q = raios(r, t);
				if (q < 0.62) { c = vec4(arma_cor[4], 1.0); tipo = CHAMA; } else if (q < 1.35 && c.a > 0.5) { c.rgb = arma_cor[2]; tipo = CHAMA; }
				longe = clamp(1.0 - q / 7.0, 0.0, 1.0);
			}
		}
		if (tipo != CHAMA && longe > 0.0) { float k = longe * longe * 0.75; vaza = mix(vaza, mix(arma_cor[1], arma_cor[2], 0.5), k / max(k + clarao, 0.001)); clarao = max(clarao, k); }
	}
	if (tipo > 0 && tipo != CHAMA && c.a > 0.5) { c.rgb = acesa(folha.rgb, tipo, loc, t); }
	else if (c.a > 0.5 && tipo == 0) {
		// ----- acabamento do corpo
		float l = A_EM(UV + vec2(-px.x, 0.0));
		float r = A_EM(UV + vec2(px.x, 0.0));
		float u = A_EM(UV + vec2(0.0, -px.y));
		float d = A_EM(UV + vec2(0.0, px.y));
		float borda = 1.0 - min(min(l, r), min(u, d));
		if (borda > 0.5) {
			c.rgb = mix(c.rgb, tinta.rgb, forca_contorno);
		} else if (A_EM(UV + vec2(0.0, -2.0 * px.y)) < 0.5) {
			// recorte: soma a luz, mais forte no tom claro (não lava o escuro)
			float lum = dot(c.rgb, vec3(0.3, 0.55, 0.15));
			c.rgb = mix(c.rgb, c.rgb + luz_recorte.rgb * (0.35 + lum * 0.6), forca_recorte);
		} else if (A_EM(UV + vec2(-2.0 * px.x, 0.0)) < 0.5 || A_EM(UV + vec2(2.0 * px.x, 0.0)) < 0.5) {
			// recorte lateral fraco (luz rebatida)
			c.rgb = mix(c.rgb, c.rgb + luz_recorte.rgb * 0.3, forca_recorte * 0.45);
		} else if (A_EM(UV + vec2(0.0, 3.0 * px.y)) < 0.5) {
			c.rgb *= 0.78;
		}
		c.rgb = clamp((c.rgb - 0.5) * 1.06 + 0.5, 0.0, 1.0);    // leve contraste para destacar do cenário
		float k = floor(clarao * 4.0 + 0.5) / 4.0 * halo;       // a luz vizinha clareia o corpo
		c.rgb += vaza * k * (0.14 + c.rgb * 0.8);
	}
	c.rgb = mix(c.rgb, cor.rgb, clamp(forca, 0.0, 1.0));
#ifdef PORTA
	vec2 p = floor(loc);
	if (abs(p.y - corte_y) < corte_ry) {      // a porta: corta e acende os 3 pixels antes do plano
		float f = corte_x - p.x;
		if (f <= 0.0) { c.a = 0.0; clarao = 0.0; }
		else if (f <= 1.0) { c.rgb = vec3(1.0, 0.98, 0.84); }
		else if (f <= 3.0) { c.rgb = mix(c.rgb, vec3(1.0, 0.82, 0.36), 0.7); }
	}
	if (luz > 0.0) {
		float lum = dot(c.rgb, vec3(0.3, 0.55, 0.15)); clarao *= 1.0 - luz;
		vec3 o = lum < 0.18 ? vec3(0.74, 0.40, 0.10) : (lum < 0.42 ? vec3(0.96, 0.66, 0.20) : (lum < 0.68 ? vec3(1.0, 0.86, 0.46) : vec3(1.0, 0.99, 0.88)));
		c.rgb = mix(c.rgb, o, clamp(floor(luz * 10.0) / 4.0, 0.0, 1.0));
		float n = acaso(floor(p / 2.0));
		float k = clamp((luz - 0.25) / 0.75, 0.0, 1.0) * 1.7;
		float s = n * 0.7 + 1.0 - clamp(abs(p.x - 2.0) / 26.0, 0.0, 1.0);
		if (s < k) { c.a = 0.0; }
		else if (s < k + 0.16 && k > 0.0) { c.rgb = vec3(1.0, 0.99, 0.88); }
	}
#endif
	// ----- o halo: soma no cenário o que vaza para fora da silhueta, em degraus
	if (c.a < 0.5) {
		float g = floor(clarao * 6.0 + 0.35) / 6.0 * halo;
		COLOR = vec4(vaza * g * 0.62, g * 0.22) * tom.a;
	} else { COLOR = vec4(c.rgb, 1.0) * tom.a; }
#ifdef REFLEXO
	// some com a distância do chão, em pontilhado
	float some = clamp(1.0 - fundo / reflexo_alcance, 0.0, 1.0) * reflexo_forca; ivec2 b = ivec2(mod(FRAGCOORD.xy, 4.0));
	COLOR = some * 2.6 > float((b.x ^ b.y) * 4 + (b.y & 1) * 2 + (b.x & 1)) / 16.0 ? vec4(COLOR.rgb * reflexo_tom.rgb, COLOR.a) * min(some * 1.4, 0.6) : vec4(0.0);
#endif
}
