shader_type canvas_item;
// Reflexo do lutador no chão polido: some com a distância do chão (y = 0 do mundo) em pontilhado Bayer.
uniform float forca = 0.22;
uniform vec4 tom : source_color = vec4(0.55, 0.5, 0.75, 1.0);
uniform float alcance = 46.0;
varying float dist;
void vertex() {
	dist = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).y;
}
void fragment() {
	vec4 c = COLOR;
	float k = clamp(1.0 - dist / alcance, 0.0, 1.0) * forca;
	int bx = int(mod(FRAGCOORD.x, 4.0)); int by = int(mod(FRAGCOORD.y, 4.0));
	float b = float((bx ^ by) * 4 + (by & 1) * 2 + (bx & 1)) / 16.0;   // limiar ordenado simples
	c.rgb *= tom.rgb;
	c.a = (c.a > 0.5 && k * 2.6 > b) ? min(k * 1.4, 0.6) : 0.0;
	COLOR = c;
}
