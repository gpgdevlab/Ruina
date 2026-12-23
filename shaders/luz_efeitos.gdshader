shader_type canvas_item;
render_mode unshaded, blend_disabled;
// Segundo passo: a luz dos efeitos cai na tela (scripts/luz_efeitos.gd). Ela não cobre o desenho: multiplica o que está
// embaixo, então pedra, roupa e chão clareiam na cor do golpe e o preto continua preto. São três luzes:
//   perto   o halo colado no efeito
//   longe   a claridade que se espalha uns 30 px em volta
//   chão    a mancha embaixo dele, mais larga e mais fraca quanto mais alto ele estiver
// Tudo em degraus pontilhados, como o resto do pixel art.
#include "res://shaders/luz_cor.gdshaderinc"
uniform sampler2D tela : hint_screen_texture, filter_nearest;
uniform sampler2D colhida : filter_linear, repeat_disable;      // a luz resumida em blocos (luz_colhe.gdshader)
uniform float chao = 230.0;                                     // altura do chão na tela
uniform float forca = 1.0;

void fragment() {
	vec2 px = TEXTURE_PIXEL_SIZE; vec2 p = UV / px; vec4 perto = vec4(0.0); vec4 longe = vec4(0.0); vec4 piso = vec4(0.0);
	for (int i = 0; i < 16; i++) {
		float r = i < 6 ? 1.6 : 4.0; float a = i < 6 ? float(i) * 1.0472 : float(i) * 0.6283 + 0.3;
		vec4 v = acende(texture(TEXTURE, UV + round(vec2(cos(a), sin(a)) * r) * px)); v.a *= i < 6 ? 0.30 : 0.14; perto += vec4(v.rgb * v.a, v.a);
	}
	float total = 0.0;
	for (int i = 0; i < 30; i++) {
		float r = sqrt((float(i) + 0.5) / 30.0) * 34.0; float a = float(i) * 2.39996; float peso = exp(-r * r / 420.0);
		longe += texture(colhida, UV + vec2(cos(a), sin(a)) * r * px) * peso; total += peso;
	}
	longe *= 7.0 / total;
	float fundo = (p.y - chao) * 4.5;                           // distância na profundidade: o chão é visto quase de lado
	if (abs(fundo) < 90.0) {
		for (int i = 0; i < 24; i++) {
			vec2 d = vec2(float(i % 4) * 15.0 - 22.5, float(i / 4) * 17.0 + 8.0);
			piso += texture(colhida, vec2(p.x + d.x, chao - d.y) * px) / (1.0 + (dot(d, d) + fundo * fundo) / 1500.0);
		}
		piso *= 0.55;
	}
	vec4 soma = perto + longe + piso; vec3 cor = soma.rgb / max(soma.a, 0.001); cor *= mix(vec3(1.0), cor, 1.3);
	float k = 1.0 - exp(-soma.a * 1.25);
	ivec2 q = ivec2(p) % 4; float ponto = float((q.x ^ q.y) * 4 + (q.y & 1) * 2 + (q.x & 1)) / 16.0;
	k = floor(k * 9.0 + 0.25 + ponto * 0.6) / 9.0 * forca;
	vec4 eu = texture(TEXTURE, UV);
	float cobre = eu.a < 0.5 ? 1.0 : (acende(eu).a > 0.05 ? 0.0 : 0.3);     // o que já é luz guarda a cor dele; a matéria do efeito pega pouca
	vec3 fim = texture(tela, SCREEN_UV).rgb;
	// o que está embaixo responde mais pela claridade do que pela cor: ouro em pedra azul fica dourado, e não verde
	vec3 pega = mix(vec3(dot(fim, vec3(0.3, 0.59, 0.11))), fim, 0.3);
	COLOR = vec4(fim + cor * k * cobre * (0.20 + pega * 1.15), 1.0);
}
