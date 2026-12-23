shader_type canvas_item;
render_mode unshaded, blend_disabled;
// Primeiro passo da luz dos efeitos: resume cada bloco de 4x4 pixels em quanta luz sai dele e de que cor.
#include "res://shaders/luz_cor.gdshaderinc"
void fragment() {
	ivec2 fim = textureSize(TEXTURE, 0) - 1; ivec2 b = ivec2(floor(UV / TEXTURE_PIXEL_SIZE - 1.5)); vec4 s = vec4(0.0);
	for (int i = 0; i < 16; i++) { vec4 v = acende(texelFetch(TEXTURE, clamp(b + ivec2(i % 4, i / 4), ivec2(0), fim), 0)); s += vec4(v.rgb * v.a, v.a); }
	COLOR = s / 16.0;
}
