shader_type canvas_item;
// LIMIAR: o mesmo acabamento de lutador.gdshader (contorno, luz de recorte, clarão) mais duas coisas dele:
// - corte: o que passa do plano da porta some de verdade (o braço entra no portal), com a borda do corte acesa;
// - luz: 0..1 = o corpo vira ouro e se desfaz em pixels de luz, dos lados para o eixo (teleporte).
// Os uniforms de lutador.gdshader têm os mesmos nomes: dá para trocar só o shader do material do lutador.
uniform vec4 regiao = vec4(0.0, 0.0, 1.0, 1.0);
uniform vec4 tinta : source_color = vec4(0.07, 0.03, 0.11, 1.0);
uniform vec4 luz_recorte : source_color = vec4(1.0, 0.86, 0.62, 1.0);
uniform float forca_recorte = 0.55;
uniform float forca_contorno = 0.78;
uniform float forca = 0.0;
uniform vec4 cor : source_color = vec4(1.0, 1.0, 1.0, 1.0);
uniform float corte_x = 9999.0;      // plano da porta, px à frente do nó
uniform float corte_y = 0.0;         // centro da porta, px (para cima é negativo)
uniform float corte_ry = 30.0;       // meia altura da porta
uniform float luz = 0.0;
varying vec2 loc;

#define A_EM(uv) ((((uv).x < regiao.x || (uv).y < regiao.y || (uv).x > regiao.z || (uv).y > regiao.w)) ? 0.0 : texture(TEXTURE, (uv)).a)

void vertex() { loc = VERTEX; }

void fragment() {
	vec4 c = COLOR;
	if (c.a > 0.5) {
		vec2 px = TEXTURE_PIXEL_SIZE;
		float l = A_EM(UV + vec2(-px.x, 0.0));
		float r = A_EM(UV + vec2(px.x, 0.0));
		float u = A_EM(UV + vec2(0.0, -px.y));
		float d = A_EM(UV + vec2(0.0, px.y));
		float borda = 1.0 - min(min(l, r), min(u, d));
		float u2 = A_EM(UV + vec2(0.0, -2.0 * px.y));
		float d3 = A_EM(UV + vec2(0.0, 3.0 * px.y));
		if (borda > 0.5) {
			c.rgb = mix(c.rgb, tinta.rgb, forca_contorno);
		} else if (u2 < 0.5) {
			float lum = dot(c.rgb, vec3(0.3, 0.55, 0.15));
			c.rgb = mix(c.rgb, c.rgb + luz_recorte.rgb * (0.35 + lum * 0.6), forca_recorte);
		} else if (A_EM(UV + vec2(-2.0 * px.x, 0.0)) < 0.5 || A_EM(UV + vec2(2.0 * px.x, 0.0)) < 0.5) {
			c.rgb = mix(c.rgb, c.rgb + luz_recorte.rgb * 0.3, forca_recorte * 0.45);
		} else if (d3 < 0.5) {
			c.rgb *= 0.78;
		}
		c.rgb = clamp((c.rgb - 0.5) * 1.06 + 0.5, 0.0, 1.0);
		c.rgb = mix(c.rgb, cor.rgb, clamp(forca, 0.0, 1.0));
		vec2 p = floor(loc);
		// a porta: corta e acende os 3 pixels antes do plano
		if (abs(p.y - corte_y) < corte_ry) {
			float f = corte_x - p.x;
			if (f <= 0.0) { c.a = 0.0; }
			else if (f <= 1.0) { c.rgb = vec3(1.0, 0.98, 0.84); }
			else if (f <= 3.0) { c.rgb = mix(c.rgb, vec3(1.0, 0.82, 0.36), 0.7); }
		}
		if (luz > 0.0) {
			float lum = dot(c.rgb, vec3(0.3, 0.55, 0.15));
			vec3 o = lum < 0.18 ? vec3(0.74, 0.40, 0.10) : (lum < 0.42 ? vec3(0.96, 0.66, 0.20) : (lum < 0.68 ? vec3(1.0, 0.86, 0.46) : vec3(1.0, 0.99, 0.88)));
			c.rgb = mix(c.rgb, o, clamp(floor(luz * 10.0) / 4.0, 0.0, 1.0));
			vec2 q = floor(p / 2.0);
			float n = fract(sin(dot(q, vec2(12.9898, 78.233))) * 43758.5453);
			float k = clamp((luz - 0.25) / 0.75, 0.0, 1.0) * 1.7;
			float s = n * 0.7 + 1.0 - clamp(abs(p.x - 2.0) / 26.0, 0.0, 1.0);
			if (s < k) { c.a = 0.0; }
			else if (s < k + 0.16 && k > 0.0) { c.rgb = vec3(1.0, 0.99, 0.88); }
		}
	}
	COLOR = c;
}
