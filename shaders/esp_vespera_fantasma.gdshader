shader_type canvas_item;
// (18/12) Vespera, Voo para a Chama: silhueta fantasma que fica no rastro do mergulho.
// Recheio roxo em xadrez de pixels (a "transparência" da pixel art) e contorno prata tracejado por dentro da borda.
// Um quadro do atlas por vez: o que fica fora de 'regiao' conta como vazio (os quadros do atlas são colados).
uniform vec4 regiao = vec4(0.0, 0.0, 1.0, 1.0);
uniform vec4 recheio : source_color = vec4(0.42, 0.33, 0.80, 1.0);
uniform vec4 borda : source_color = vec4(0.88, 0.86, 0.98, 1.0);
uniform float alfa = 1.0;

#define A_EM(uv) ((((uv).x < regiao.x || (uv).y < regiao.y || (uv).x > regiao.z || (uv).y > regiao.w)) ? 0.0 : texture(TEXTURE, (uv)).a)

void fragment() {
	vec2 px = TEXTURE_PIXEL_SIZE;
	float a = A_EM(UV);
	vec4 c = vec4(0.0);
	if (a > 0.5) {
		ivec2 ip = ivec2(floor(UV / px));
		float l = A_EM(UV + vec2(-px.x, 0.0));
		float r = A_EM(UV + vec2(px.x, 0.0));
		float u = A_EM(UV + vec2(0.0, -px.y));
		float d = A_EM(UV + vec2(0.0, px.y));
		bool na_borda = min(min(l, r), min(u, d)) < 0.5;
		// some em pontilhado: o limiar de cada pixel vem de uma matriz 2x2 (Bayer)
		int b = (ip.x % 2) + 2 * (ip.y % 2);
		float limiar = (b == 0 ? 0.125 : (b == 3 ? 0.375 : (b == 1 ? 0.625 : 0.875)));
		if (na_borda) {
			if ((ip.x + ip.y) % 3 != 0 && alfa > limiar * 0.8) c = borda;
		} else if ((ip.x + ip.y) % 2 == 0 && alfa > limiar * 0.5) {
			c = vec4(recheio.rgb, 0.85);
		}
	}
	COLOR = c;
}
