shader_type canvas_item;
// Silhueta de uma cor só (o papel em volta do lutador recortado, em scripts/cartaz.gd).
uniform vec4 cor : source_color = vec4(1.0);

void fragment() { COLOR = vec4(cor.rgb, step(0.5, texture(TEXTURE, UV).a)); }
