shader_type canvas_item;
render_mode unshaded, blend_disabled;
// Último passo: a luz dos efeitos cai na tela (scripts/luz_efeitos.gd). Ela não cobre o desenho: multiplica o que está
// embaixo, então pedra, roupa e chão clareiam na cor do golpe e o preto continua preto.
// Junta a claridade larga (luz_espalha.gdshader) com o halo colado no efeito, em degraus pontilhados como o resto do pixel art.
#include "res://shaders/luz_cor.gdshaderinc"
uniform sampler2D tela : hint_screen_texture, filter_nearest;
uniform sampler2D espalhada : filter_linear, repeat_disable;
uniform vec2 encaixe = vec2(1.0);        // a tela pode não dar um número inteiro de blocos
uniform float forca = 1.0;

void fragment() {
	vec4 larga = texture(espalhada, UV * encaixe);
	if (larga.a < 0.012) { discard; }                           // longe de qualquer luz: quase toda a tela para aqui
	vec2 px = TEXTURE_PIXEL_SIZE; vec4 perto = vec4(0.0);
	for (int i = 0; i < 16; i++) {
		float r = i < 6 ? 1.6 : 4.0; float a = i < 6 ? float(i) * 1.0472 : float(i) * 0.6283 + 0.3;
		vec4 v = acende(texture(TEXTURE, UV + round(vec2(cos(a), sin(a)) * r) * px)); v.a *= i < 6 ? 0.30 : 0.14; perto += vec4(v.rgb * v.a, v.a);
	}
	float kp = 1.0 - exp(-perto.a * 1.25); float k = 1.0 - (1.0 - larga.a) * (1.0 - kp);
	vec3 cor = (larga.rgb + perto.rgb / max(perto.a, 0.001) * kp) / (larga.a + kp); cor *= mix(vec3(1.0), cor, 1.3);
	ivec2 q = ivec2(UV / px) % 4; float ponto = float((q.x ^ q.y) * 4 + (q.y & 1) * 2 + (q.x & 1)) / 16.0;
	k = floor(k * 9.0 + 0.25 + ponto * 0.6) / 9.0 * forca;
	vec4 eu = texture(TEXTURE, UV);
	float cobre = eu.a < 0.5 ? 1.0 : (acende(eu).a > 0.05 ? 0.0 : 0.3);     // o que já é luz guarda a cor dele; a matéria do efeito pega pouca
	vec3 fim = texture(tela, SCREEN_UV).rgb;
	// o que está embaixo responde mais pela claridade do que pela cor: ouro em pedra azul fica dourado, e não verde
	vec3 pega = mix(vec3(dot(fim, vec3(0.3, 0.59, 0.11))), fim, 0.3);
	COLOR = vec4(fim + cor * k * cobre * (0.20 + pega * 1.15), 1.0);
}
