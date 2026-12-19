shader_type canvas_item;
// Clarão de acerto em pixel art: puxa a cor do sprite para uma cor sólida (sem borrão), mantendo o alfa binário.
uniform float forca = 0.0;
uniform vec4 cor : source_color = vec4(1.0, 1.0, 1.0, 1.0);
void fragment() {
	vec4 c = COLOR;   // textura x modulate
	c.rgb = mix(c.rgb, cor.rgb, clamp(forca, 0.0, 1.0));
	COLOR = c;
}
