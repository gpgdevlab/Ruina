shader_type canvas_item;
render_mode unshaded;
// O espaço que o Kobar dobra: puxa de verdade o que já está desenhado na tela (chão, cenário), em pixel inteiro.
//   modo 0  o chão vira tapete: vincos correm até o pé dele e o piso anda junto
//   modo 1  um vinco em pé: tudo em volta é sugado para uma linha (some e aparece por ali)
uniform sampler2D tela : hint_screen_texture, filter_nearest, repeat_disable;
uniform int modo = 0;
uniform vec2 tamanho = vec2(200.0, 60.0);   // px do retângulo
uniform float t = 0.0;                      // s desde o começo
uniform float forca = 0.0;                  // 0 a 1
uniform float lado = 1.0;                   // para onde ele olha
uniform float borda = 58.0;                 // px do retângulo acima da linha do chão
uniform vec3 luz : source_color = vec3(0.46, 0.94, 0.83);
uniform vec3 claro : source_color = vec3(0.9, 1.0, 0.96);

void fragment() {
	vec2 p = floor(UV * tamanho); vec2 vai = vec2(0.0); float clareia = 0.0; float risco = 0.0;
	if (modo == 0) {
		float d = lado > 0.0 ? p.x : tamanho.x - 1.0 - p.x;                       // distância do pé dele
		float y = p.y - borda; float perto = clamp(p.y / tamanho.y, 0.0, 1.0);   // 0 = linha do chão; perto: 0 no fundo, 1 na frente
		float torto = d - y * 0.5 + sin(p.y * 0.11) * 3.0;                        // o vinco cruza o chão na diagonal, fugindo para o fundo
		float onda = torto * 0.135 + t * 24.0; float s = sin(onda); s = s > 0.0 ? s * s : -0.45 * s * s;   // crista fina, vale largo
		float some = smoothstep(0.0, 14.0, d) * (1.0 - smoothstep(tamanho.x - 46.0, tamanho.x - 6.0, d)) * smoothstep(0.0, borda * 0.45, p.y) * (1.0 - smoothstep(tamanho.y - 16.0, tamanho.y, p.y)) * forca;
		float vulto = some * mix(0.35, 1.0, perto);
		vai = vec2(lado * (vulto * 26.0 + s * 5.0 * vulto), s * 8.0 * vulto);
		clareia = cos(onda) * some * 0.6 * lado; risco = sin(onda) > 0.985 - 0.02 * perto && some > 0.3 ? 0.7 * some : 0.0;
	} else {
		float x = p.x - floor(tamanho.x * 0.5); float r = tamanho.x * 0.5; float a = abs(x) / r;
		float v = (p.y / tamanho.y) * 2.0 - 1.0; float alto = 1.0 - v * v;         // fecha em cima e embaixo, como uma folha dobrada
		float puxa = (1.0 - a) * (1.0 - a) * alto * forca; float face = mod(floor(p.y / 11.0) + (x > 0.0 ? 1.0 : 0.0), 2.0);
		vai = vec2(sign(x) * puxa * r * (0.75 + 0.35 * face), (face * 2.0 - 1.0) * puxa * 7.0);
		clareia = (face - 0.5) * puxa * 0.9; float fio = mod(p.y, 11.0) < 1.0 && abs(x) < r * alto * forca * 0.7 ? 1.0 : 0.0;
		risco = abs(x) < 1.5 * forca * alto + 0.2 ? 1.0 : fio * 0.55 * forca;
	}
	vec2 uv = SCREEN_UV + round(vai) * SCREEN_PIXEL_SIZE;
	vec3 c = texture(tela, clamp(uv, vec2(0.0), vec2(1.0) - SCREEN_PIXEL_SIZE)).rgb;
	float lum = dot(c, vec3(0.3, 0.59, 0.11)); clareia = floor(clareia * 5.0 + 0.5) / 5.0;
	c *= 1.0 + clareia * (clareia > 0.0 ? 1.0 - 0.9 * smoothstep(0.25, 0.75, lum) : 1.0);      // piso claro não estoura no branco
	c = mix(c, risco > 0.7 ? claro : luz, risco > 0.0 ? clamp(risco * 0.9, 0.0, 0.92) : 0.0);
	COLOR = vec4(c, (length(vai) >= 0.5 || risco > 0.0) ? 1.0 : 0.0);
}
