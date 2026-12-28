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

fn chapa(p: vec2<i32>, r: i32) -> vec3<f32> {
    var melhor = 1e9; var sai = vec3(0.0);
    for (var q = 0; q < 4; q++) {
        let s = array(vec2(1, 1), vec2(-1, 1), vec2(1, -1), vec2(-1, -1))[q];
        var m = vec3(0.0); var m2 = vec3(0.0);
        for (var y = 0; y < 5; y++) { for (var x = 0; x < 5; x++) {
            let c = pow(max(le(p + s * vec2(x, y) * r / 4).c, vec3(0.0)), vec3(0.4545));
            m += c; m2 += c * c;
        } }
        m /= 25.0; m2 = m2 / 25.0 - m * m;
        let v = m2.x + m2.y + m2.z;
        if v < melhor { melhor = v; sai = m; }
    }
    return sai;
}
@fragment
fn fragment(@builtin(position) onde: vec4<f32>) -> @location(0) vec4<f32> {
    let ff = onde.xy;
    let p = vec2<i32>(ff);
    let a = le(p);
    let ser = a.tipo == 10;
    var c: vec3<f32>;
    if ser || a.tipo == 0 {
        // cada pedaco e um recorte de uma cor so
        c = chapa(p, 16);
        let l = max(max(c.r, c.g), c.b);
        let deg = (floor(l * 4.5) + 0.75) / 4.5;
        c = c / max(l, 0.02) * deg;
        c = mix(vec3(dot(c, vec3(0.33))), c, 1.25);
    } else {
        c = pow(max(a.c, vec3(0.0)), vec3(0.4545));
    }
    // a luz e um abajur por tras: aneis de papel de seda, um em cima do outro
    let x = clamp(log2(max(a.luz, 0.03) / 0.10) / 4.6, 0.0, 1.0) * 5.0;
    let anel = floor(x); let f = x - anel;
    var luz = 0.62 + 0.23 * anel;
    if !ser && a.tipo != 0 { luz *= 1.0 - 0.16 * (1.0 - smoothstep(0.0, 0.16, f)) ; }
    if ser { luz = 1.05 + 0.12 * min(anel, 4.0); }
    if a.tipo == 3 { luz = 1.25; }
    if a.tipo == 0 && a.c.r > 0.8 { luz = 1.15; }
    let quente = mix(vec3(0.86, 0.90, 1.10), vec3(1.16, 1.0, 0.80), clamp(anel / 4.0, 0.0, 1.0));
    var s = c * luz * quente;
    // sombra projetada: a camada de cima fica a um dedo da de baixo
    let aqui = longe(p); var som = 0.0;
    for (var i = 1; i <= 14; i++) {
        let k = f32(i);
        let q = p + vec2<i32>(vec2(-1.3, -1.9) * k + (vec2(acaso2(ff + k), acaso2(ff.yx + k)) - 0.5) * k * 0.9);
        if aqui - longe(q) > 0.10 { som += 1.0; }
    }
    s *= 1.0 - 0.72 * smoothstep(0.0, 0.75, som / 14.0);
    // a grossura do papel cortado: fio claro na beira de quem esta na frente
    var beira = 0.0;
    for (var i = 0; i < 4; i++) {
        let v = array(vec2(-2, 0), vec2(0, -2), vec2(-1, -1), vec2(1, -1))[i];
        if longe(p + v) - aqui > 0.16 { beira = 1.0; }
    }
    s = mix(s, vec3(0.97, 0.93, 0.86), beira * select(0.35, 0.80, ser));
    // fibra do papel
    let fibra = vnoise(vec2(ff.x * 0.9, ff.y * 0.16)) * 0.5 + vnoise(ff * 0.8) * 0.5;
    s *= 0.93 + 0.13 * fibra;
    s += (acaso2(ff) - 0.5) * 0.018;
    return vec4(pow(clamp(s, vec3(0.0), vec3(1.0)), vec3(2.2)), 1.0);
}
