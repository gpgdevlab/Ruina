shader_type canvas_item;
render_mode unshaded, blend_disabled;
// Segundo passo da luz dos efeitos, ainda em blocos de 4x4 (16 vezes menos pixels que a tela, por isso é leve):
// espalha a claridade uns 30 px em volta do efeito e joga a mancha no chão embaixo dele, mais larga e mais fraca
// quanto mais alto ele estiver. Sai a cor já multiplicada pela força, e a força na transparência.
uniform float chao = 230.0;      // altura do chão na tela, em px da luta
const float BLOCO = 4.0;
void fragment() {
	vec2 px = TEXTURE_PIXEL_SIZE / BLOCO; vec2 p = UV / px; vec4 longe = vec4(0.0); vec4 piso = vec4(0.0); float total = 0.0;
	for (int i = 0; i < 30; i++) {
		float r = sqrt((float(i) + 0.5) / 30.0) * 34.0; float a = float(i) * 2.39996; float peso = exp(-r * r / 420.0);
		longe += texture(TEXTURE, UV + vec2(cos(a), sin(a)) * r * px) * peso; total += peso;
	}
	longe *= 7.0 / total;
	float fundo = (p.y - chao) * 4.5;                           // distância na profundidade: o chão é visto quase de lado
	if (abs(fundo) < 90.0) {
		for (int i = 0; i < 24; i++) {
			vec2 d = vec2(float(i % 4) * 15.0 - 22.5, float(i / 4) * 17.0 + 8.0);
			piso += texture(TEXTURE, vec2(p.x + d.x, chao - d.y) * px) / (1.0 + (dot(d, d) + fundo * fundo) / 1500.0);
		}
		piso *= 0.55;
	}
	vec4 soma = longe + piso; float k = 1.0 - exp(-soma.a * 1.25);
	COLOR = vec4(soma.rgb / max(soma.a, 0.001) * k, k);
}
