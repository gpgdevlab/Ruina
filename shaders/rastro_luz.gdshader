shader_type canvas_item;
render_mode unshaded;
// Rastro de golpe de arma com energia viva (a espada de fogo do Vaelor, o martelo do Thor): a faixa que ela varreu queima
// nas mesmas cores dela e se desfaz em labaredas, em vez da faixa lisa das outras armas (scripts/rastro_golpe.gd).
// UV.x = 0 no cabo, 1 na ponta; UV.y = 0 agora, 1 quando some.
#include "res://shaders/luz.gdshaderinc"
varying vec2 loc;
void vertex() { loc = VERTEX; }
void fragment() {
	vec2 p = floor(loc); float idade = UV.y; float solta = nuvem(p / vec2(6.0, 4.0) + vec2(0.0, TIME * 11.0)) - 0.5;
	// meia-lua: cheia junto da lâmina, afina para a ponta conforme envelhece; as duas beiradas são roídas pelas labaredas
	float dentro = smoothstep(0.0, 0.34, UV.x + solta * 0.35 - mix(0.18, 0.72, idade)); float fora = smoothstep(0.0, 0.16, 1.02 - UV.x + solta * 0.30);
	float quente = (1.0 - idade * 0.9) * dentro * fora * 0.92 + solta * 0.55;
	if (dentro * fora < 0.25 || quente < 0.18 || idade < 0.10 + solta * 0.24) { discard; }      // a frente também é roída
	COLOR = vec4(quente > 0.86 ? arma_cor[4] : (quente > 0.68 ? arma_cor[3] : (quente > 0.50 ? arma_cor[2] : (quente > 0.32 ? arma_cor[1] : arma_cor[0]))), 1.0);
}
