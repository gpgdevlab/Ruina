import package::sombra::luz::{acaso2, vnoise, fbm};
// AMOSTRA de estilo: so para comparar.
struct Traco { paleta: array<vec4<f32>, 32>, ajuste: vec4<f32>, }
@group(0) @binding(0) var cor: texture_2d<f32>;
@group(0) @binding(1) var fundo: texture_depth_2d;
@group(0) @binding(2) var normais: texture_2d<f32>;
@group(0) @binding(3) var<uniform> traco: Traco;
const CLARO: vec3<f32> = vec3<f32>(0.2126, 0.7152, 0.0722);
fn tam() -> vec2<i32> { return vec2<i32>(textureDimensions(cor)); }
fn longe(p: vec2<i32>) -> f32 { return (1.0 - textureLoad(fundo, clamp(p, vec2(0), tam() - 1), 0)) * 60.0; }
fn nor(p: vec2<i32>) -> vec3<f32> { return textureLoad(normais, clamp(p, vec2(0), tam() - 1), 0).xyz * 2.0 - 1.0; }
// base, luz e o que e: 0 coisa, 1..4 cenario (laje, tijolo, topo, tabua), 10 ser
struct Ponto { c: vec3<f32>, luz: f32, tipo: i32, }
fn le(p: vec2<i32>) -> Ponto {
    let v = textureLoad(cor, clamp(p, vec2(0), tam() - 1), 0);
    if v.a > 900.0 { return Ponto(v.rgb, v.a - 1000.0, 10); }
    if v.a > 90.0 { let k = floor(v.a / 100.0 + 0.001); return Ponto(v.rgb, v.a - 100.0 * k, i32(k)); }
    return Ponto(v.rgb, 1.0, 0);
}
fn t(r: f32, g: f32, b: f32) -> vec3<f32> { return pow(vec3(r, g, b) / 255.0, vec3(2.2)); }
// degrau de profundidade em volta, com raio r: >0 quando este ponto esta atras de alguem
fn atras(p: vec2<i32>, r: i32) -> f32 {
    let a = longe(p); var m = 0.0;
    for (var i = 0; i < 8; i++) {
        let v = array(vec2(2, 0), vec2(-2, 0), vec2(0, 2), vec2(0, -2), vec2(1, 1), vec2(-1, 1), vec2(1, -1), vec2(-1, -1))[i];
        m = max(m, a - longe(p + v * r / 2));
    }
    return m;
}
fn quina(p: vec2<i32>, r: i32) -> f32 {
    let a = nor(p); var m = 0.0;
    for (var i = 0; i < 4; i++) {
        let v = array(vec2(1, 0), vec2(-1, 0), vec2(0, 1), vec2(0, -1))[i];
        m = max(m, 1.0 - dot(normalize(a), normalize(nor(p + v * r))));
    }
    return m;
}

@fragment
fn fragment(@builtin(position) onde: vec4<f32>) -> @location(0) vec4<f32> {
    let ff = onde.xy;
    // a mao treme: todo o desenho e lido um pouquinho fora do lugar
    let p = vec2<i32>(ff + (vec2(vnoise(ff * 0.09), vnoise(ff * 0.09 + 50.0)) - 0.5) * 3.0);
    let papel = t(238.0, 224.0, 192.0) * (0.93 + 0.10 * fbm(ff * 0.05));
    let preto = t(24.0, 18.0, 20.0);
    let verm = t(188.0, 44.0, 30.0);
    let ocre = t(226.0, 150.0, 44.0);
    let a = le(p); let n = nor(p);
    let quente = a.c.r / max(max(a.c.g, a.c.b), 0.002);
    var claro = 0.0;
    var mancha = papel;
    let l = pow(dot(a.c, CLARO), 0.4545);
    // risco de goiva: a grossura e a sombra. Nos seres ele dobra com a forma
    var dir = vec2(0.42, 0.91); var passo = 11.0; var fase = 0.0;
    if a.tipo == 10 || a.tipo == 0 { dir = vec2(0.70, 0.71); passo = 6.5; fase = n.x * 1.6 + n.y * 1.2; }
    let onda = abs(fract(dot(ff, dir) / passo + fase + 0.35 * vnoise(ff * 0.03)) - 0.5) * 2.0;
    if a.tipo == 10 {
        let tom = clamp(l * 1.15 * pow(a.luz, 0.45) + 0.10, 0.0, 1.0);
        claro = select(step(1.0 - smoothstep(0.16, 0.50, tom), onda), 1.0, tom > 0.48);
        if tom < 0.18 { claro = 0.0; }
        if quente > 2.1 && a.c.r > 0.05 { mancha = verm; claro = max(claro, step(0.18, onda)); }
        if quente > 1.35 && quente <= 2.1 && l > 0.30 { mancha = mix(papel, ocre, 0.45); }
        if quente > 1.6 && quente <= 4.0 && a.c.r > 0.75 { mancha = ocre; claro = 1.0; }
        if a.c.g > a.c.r * 1.25 && l > 0.2 { mancha = mix(papel, ocre, 0.75); }
        if a.luz > 3.0 && a.c.r > 0.4 { mancha = ocre; claro = 1.0; }
    } else if a.tipo >= 1 {
        let topo = a.tipo == 3;
        let s = pow(smoothstep(0.05, 0.62, a.luz), 0.45);
        claro = a.c.r;
        if topo { claro *= 1.0; } else { claro *= step(1.0 - s, onda * 0.98 + 0.02); }
        // perto do fogo o papel leva uma mao de ocre
        if !topo && a.tipo != 2 && a.luz > 1.7 { mancha = mix(papel, ocre, 0.55); }
        if a.tipo == 2 && a.luz > 1.2 { mancha = mix(papel, ocre, 0.5); }
    } else {
        claro = step(1.0 - smoothstep(0.08, 0.50, l), onda);
        if quente > 1.8 && a.c.r > 0.08 { mancha = verm; claro = max(claro, step(0.25, onda)); }
        if a.c.r > 0.7 && a.c.g > 0.18 { mancha = ocre; claro = 1.0; }
    }
    // tinta que falhou na prensa
    let falha = step(0.80, fbm(ff * 0.35)) * step(0.55, fbm(ff * 0.02 + 20.0));
    var saida = mix(preto, mancha, claro);
    saida = mix(saida, papel, falha * (1.0 - claro) * 0.8);
    // quem se mexe ganha um vao de papel em volta, e um contorno grosso por dentro dele
    let grosso = 3 + i32(3.0 * vnoise(ff * 0.02));
    if a.tipo != 10 {
        var perto = 99.0;
        for (var i = 0; i < 16; i++) {
            let g = f32(i) * 0.3927;
            for (var r = 3; r <= 12; r += 3) {
                let q = p + vec2<i32>(vec2(cos(g), sin(g)) * f32(r));
                let v = textureLoad(cor, clamp(q, vec2(0), tam() - 1), 0).a;
                if v > 900.0 && longe(p) > longe(q) + 0.03 { perto = min(perto, f32(r)); }
            }
        }
        if perto <= f32(grosso) + 1.0 { saida = preto; } else if perto < 13.0 { saida = papel; }
    }
    if atras(p, 3) > 0.22 { saida = preto; }
    if a.tipo == 10 && quina(p, 2) > 0.42 { saida = preto; }
    return vec4(saida, 1.0);
}
