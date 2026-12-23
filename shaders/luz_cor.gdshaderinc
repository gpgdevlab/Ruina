// O que é luz e o que é matéria num efeito, só pela cor do pixel: assim nenhum especial precisa dizer que acende.
// Raio, runa, magma, cristal e neon são vivos e claros; areia, madeira, couro, bronze, fumaça e pena não passam.
// c = pixel da janela dos efeitos (cor já multiplicada pela transparência). Devolve a cor e quanto ele acende.
vec4 acende(vec4 c) {
	if (c.a < 0.3) { return vec4(0.0); }      // véu e claridade rala não são fonte de luz
	c.rgb /= c.a;
	float alto = max(c.r, max(c.g, c.b)); float baixo = min(c.r, min(c.g, c.b)); float vivo = (alto - baixo) / max(alto, 0.001);
	// do laranja ao amarelo moram também a areia, a madeira e o latão: aí só o tom estourado é luz
	float terra = c.r >= c.g && c.g > c.b ? clamp((c.g - c.b) / max(alto - baixo, 0.001) * 2.2, 0.0, 1.0) : 0.0;
	terra *= 1.0 - smoothstep(0.72, 0.88, vivo);                                                   // brasa e âmbar: cor pura, não é matéria
	terra *= 1.0 - smoothstep(0.86, 0.94, c.g / max(alto, 0.001)) * smoothstep(0.35, 0.60, vivo);   // amarelo elétrico
	float corte = mix(0.80, 0.975, terra);
	float k = smoothstep(corte, corte + 0.024, alto) * smoothstep(0.08, 0.30, vivo) * smoothstep(0.3, 0.85, c.a);
	return vec4(c.rgb, k);
}
