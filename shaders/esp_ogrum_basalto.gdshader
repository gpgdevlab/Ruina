shader_type canvas_item;
// (18/12) Pele de Basalto do Ogrum: cobre o desenho dele com placas de pedra escura separadas por veios de
// magma (rede de células, como basalto rachado) e um contorno em brasa que segue a silhueta.
// Desenhado por cima do quadro atual do lutador (mesma textura e posição), então segue braços e pernas.
// Tudo em pixels inteiros (sem degradê liso). Barato: uma janela 3x3 de células por pixel, só no quadro dele.
uniform vec4 regiao = vec4(0.0, 0.0, 1.0, 1.0);   // região do quadro no atlas (UV x0, y0, x1, y1)
uniform float subida = 1.0;    // 0..1: até onde a pedra já subiu (dos pés para a cabeça)
uniform float altura = 118.0;  // altura do corpo em px
uniform float quebra = 0.0;    // 0..1: as placas da frente explodem (somem da frente para trás)
uniform float flash = 0.0;     // clarão quando o golpe bate na pedra
uniform float some = 0.0;      // 0..1: a armadura apaga no fim sem ser atingida
uniform vec4 tinta : source_color = vec4(0.07, 0.03, 0.08, 1.0);
uniform vec4 pedra0 : source_color = vec4(0.10, 0.08, 0.09, 1.0);
uniform vec4 pedra1 : source_color = vec4(0.20, 0.16, 0.16, 1.0);
uniform vec4 pedra2 : source_color = vec4(0.31, 0.26, 0.25, 1.0);
uniform vec4 pedra3 : source_color = vec4(0.43, 0.37, 0.34, 1.0);
uniform vec4 magma0 : source_color = vec4(0.63, 0.16, 0.05, 1.0);
uniform vec4 magma1 : source_color = vec4(0.93, 0.38, 0.09, 1.0);
uniform vec4 magma2 : source_color = vec4(1.0, 0.67, 0.20, 1.0);
uniform vec4 magma3 : source_color = vec4(1.0, 0.94, 0.63, 1.0);

varying vec2 lp;   // posição local em px (0,0 = pés do lutador; y para baixo)

#define A_EM(uv) ((((uv).x < regiao.x || (uv).y < regiao.y || (uv).x > regiao.z || (uv).y > regiao.w)) ? 0.0 : texture(TEXTURE, (uv)).a)

void vertex() {
	lp = VERTEX;
}

vec2 hash2(vec2 p) {
	p = vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)));
	return fract(sin(p) * 43758.5453);
}

void fragment() {
	vec4 base = texture(TEXTURE, UV);
	if (base.a < 0.5) discard;
	vec2 q = floor(lp) + 0.5;
	float yy = -q.y;                           // altura acima do chão
	float frente_lim = 34.0 - quebra * 90.0;   // as placas da frente somem primeiro
	float topo = subida * (altura + 6.0);
	if (yy > topo) discard;
	// células de basalto (um pouco mais altas que largas), com faceta: centro mais claro
	vec2 g = q / vec2(11.0, 13.0);
	vec2 gi = floor(g); vec2 gf = fract(g);
	float f1 = 9.0; float f2 = 9.0; vec2 cel = vec2(0.0);
	for (int j = -1; j <= 1; j++) {
		for (int i = -1; i <= 1; i++) {
			vec2 o = vec2(float(i), float(j));
			vec2 c = o + 0.15 + 0.7 * hash2(gi + o) - gf;
			float d = length(c * vec2(11.0, 13.0));
			if (d < f1) { f2 = f1; f1 = d; cel = gi + o; }
			else if (d < f2) { f2 = d; }
		}
	}
	float borda_cel = f2 - f1;   // px até o veio
	vec2 hc = hash2(cel + 7.0);
	// some (quebra): célula inteira some quando o centro dela passa do limite da frente
	vec2 centro = (cel + 0.15 + 0.7 * hash2(cel)) * vec2(11.0, 13.0);
	if (quebra > 0.0 && centro.x > frente_lim) discard;
	if (some > 0.0 && hc.x < some) discard;
	// contorno da silhueta (pixel de borda) vira veio de brasa
	vec2 px = TEXTURE_PIXEL_SIZE;
	float l = A_EM(UV + vec2(-px.x, 0.0));
	float r = A_EM(UV + vec2(px.x, 0.0));
	float u = A_EM(UV + vec2(0.0, -px.y));
	float d = A_EM(UV + vec2(0.0, px.y));
	bool contorno = min(min(l, r), min(u, d)) < 0.5;
	// pulso do magma (em degraus, sem degradê)
	float pulso = step(0.5, fract(TIME * 3.0 + hc.y));
	vec4 c;
	if (contorno) {
		c = (u < 0.5) ? magma2 : magma1;
	} else if (borda_cel < 1.05) {
		c = (pulso > 0.5 || hc.y > 0.6) ? magma2 : magma1;
		if (hc.x > 0.85) c = magma3;
	} else if (borda_cel < 2.0) {
		c = (hc.y > 0.75) ? magma0 : pedra0;   // a pedra escurece rente ao veio (só às vezes o brilho vaza)
	} else {
		// pedra: o tom segue a luz do desenho original (forma do corpo continua legível) + faceta da célula
		float lum = dot(base.rgb, vec3(0.3, 0.55, 0.15));
		float fac = 1.0 - clamp(f1 / 9.0, 0.0, 1.0);
		float v = lum * 1.6 + fac * 0.35 + (hc.x - 0.5) * 0.2;
		// pontilhado entre dois tons (pixel art)
		float xadrez = mod(q.x + q.y, 2.0);
		v += (xadrez - 0.5) * 0.12;
		if (v < 0.30) c = pedra0;
		else if (v < 0.52) c = pedra1;
		else if (v < 0.74) c = pedra2;
		else c = pedra3;
	}
	// a frente da subida: faixa de brasa clara
	if (subida < 1.0 && yy > topo - 2.0) c = magma3;
	c.rgb = mix(c.rgb, magma2.rgb, clamp(flash, 0.0, 1.0) * 0.6);
	COLOR = vec4(c.rgb, 1.0);
}
