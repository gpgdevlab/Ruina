shader_type canvas_item;
// Acabamento dos lutadores em pixel art (1 material por lutador, sempre ligado):
// - contorno de tinta: o pixel da borda da silhueta escurece (os quadros do atlas são colados, então a borda é
//   desenhada por dentro; o que fica fora do quadro conta como vazio via 'regiao');
// - luz de recorte: borda de cima (cabeça, ombros, braços) acende com a cor da luz do palco;
// - sombra de volume: a parte de baixo das formas escurece um pouco (dá peso e separa do fundo);
// - clarão de acerto (antes era outro material trocado na hora).
uniform vec4 regiao = vec4(0.0, 0.0, 1.0, 1.0);   // região do quadro no atlas, em UV (x0, y0, x1, y1)
uniform vec4 tinta : source_color = vec4(0.07, 0.03, 0.11, 1.0);
uniform vec4 luz_recorte : source_color = vec4(1.0, 0.86, 0.62, 1.0);
uniform float forca_recorte = 0.55;
uniform float forca_contorno = 0.78;
uniform float forca = 0.0;                         // clarão de acerto
uniform vec4 cor : source_color = vec4(1.0, 1.0, 1.0, 1.0);

// alfa no ponto, com o que fica fora do quadro contando como vazio (macro: função não pode receber TEXTURE no GLES3)
#define A_EM(uv) ((((uv).x < regiao.x || (uv).y < regiao.y || (uv).x > regiao.z || (uv).y > regiao.w)) ? 0.0 : texture(TEXTURE, (uv)).a)

void fragment() {
	vec4 c = COLOR;
	if (c.a > 0.5) {
		vec2 px = TEXTURE_PIXEL_SIZE;
		float l = A_EM(UV + vec2(-px.x, 0.0));
		float r = A_EM(UV + vec2(px.x, 0.0));
		float u = A_EM(UV + vec2(0.0, -px.y));
		float d = A_EM(UV + vec2(0.0, px.y));
		float borda = 1.0 - min(min(l, r), min(u, d));
		float u2 = A_EM(UV + vec2(0.0, -2.0 * px.y));
		float d3 = A_EM(UV + vec2(0.0, 3.0 * px.y));
		if (borda > 0.5) {
			c.rgb = mix(c.rgb, tinta.rgb, forca_contorno);
		} else if (u2 < 0.5) {
			// recorte: soma a luz, mais forte no tom claro (não lava o escuro)
			float lum = dot(c.rgb, vec3(0.3, 0.55, 0.15));
			c.rgb = mix(c.rgb, c.rgb + luz_recorte.rgb * (0.35 + lum * 0.6), forca_recorte);
		} else if (A_EM(UV + vec2(-2.0 * px.x, 0.0)) < 0.5 || A_EM(UV + vec2(2.0 * px.x, 0.0)) < 0.5) {
			// recorte lateral fraco (luz rebatida)
			c.rgb = mix(c.rgb, c.rgb + luz_recorte.rgb * 0.3, forca_recorte * 0.45);
		} else if (d3 < 0.5) {
			c.rgb *= 0.78;
		}
		// leve contraste para destacar do cenário
		c.rgb = clamp((c.rgb - 0.5) * 1.06 + 0.5, 0.0, 1.0);
	}
	c.rgb = mix(c.rgb, cor.rgb, clamp(forca, 0.0, 1.0));
	COLOR = c;
}
