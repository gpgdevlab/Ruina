shader_type canvas_item;
// Pinta os efeitos (faíscas, defesa, poeira, aura) com a paleta de quem gerou o efeito e a luz do palco:
// o desenho original vira só "valor" (claro/escuro) e cada faixa de valor recebe uma cor da rampa c0..c4.
// O contorno de tinta continua o mesmo dos lutadores; o branco estourado vira o tom mais claro da rampa.
uniform vec4 c0 : source_color = vec4(0.07, 0.03, 0.11, 1.0);
uniform vec4 c1 : source_color;
uniform vec4 c2 : source_color;
uniform vec4 c3 : source_color;
uniform vec4 c4 : source_color;
void fragment() {
	vec4 c = COLOR;   // textura x modulate
	if (c.a < 0.5) discard;
	float v = max(max(c.r, c.g), c.b) * 0.6 + dot(c.rgb, vec3(0.3, 0.55, 0.15)) * 0.4;
	vec3 r;
	if (v < 0.16) r = c0.rgb;
	else if (v < 0.4) r = c1.rgb;
	else if (v < 0.62) r = c2.rgb;
	else if (v < 0.97) r = c3.rgb;
	else r = c4.rgb;
	COLOR = vec4(r, 1.0);
}
