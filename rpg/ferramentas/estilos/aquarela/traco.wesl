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

struct Lavado { c: vec3<f32>, luz: f32, }
// tira o detalhe e guarda a borda: a media do quadrante mais parecido
fn lava(p: vec2<i32>, r: i32) -> Lavado {
    var melhor = 1e9; var sai = Lavado(vec3(0.0), 0.0);
    for (var q = 0; q < 4; q++) {
        let s = array(vec2(1, 1), vec2(-1, 1), vec2(1, -1), vec2(-1, -1))[q];
        var m = vec3(0.0); var m2 = vec3(0.0); var l = 0.0;
        for (var y = 0; y < 5; y++) { for (var x = 0; x < 5; x++) {
            let k = le(p + s * vec2(x, y) * r / 4);
            let c = pow(max(k.c, vec3(0.0)), vec3(0.4545));
            m += c; m2 += c * c; l += k.luz;
        } }
        m /= 25.0; m2 = m2 / 25.0 - m * m;
        let v = m2.x + m2.y + m2.z;
        if v < melhor { melhor = v; sai = Lavado(m, l / 25.0); }
    }
    return sai;
}
@fragment
fn fragment(@builtin(position) onde: vec4<f32>) -> @location(0) vec4<f32> {
    let ff = onde.xy;
    let treme = (vec2(fbm(ff * 0.018), fbm(ff * 0.018 + 70.0)) - 0.5);
    let p = vec2<i32>(ff + treme * 5.0);
    let grao = fbm(ff * 0.45);
    let papel = vec3(0.965, 0.945, 0.90) - 0.05 * (grao - 0.5) - 0.02 * vnoise(ff * 1.1);
    let a = le(p);
    let ser = a.tipo == 10;
    let w = lava(p, select(14, 9, ser));
    var c = w.c;
    let l = dot(c, vec3(0.30, 0.55, 0.15));
    let mancha = fbm(ff * 0.008 + 30.0);
    // pigmento: a cor da coisa, mais viva e aguada
    var pig = clamp(c / max(l, 0.05), vec3(0.0), vec3(3.0));
    pig = clamp(mix(vec3(1.0), pig, select(0.62, 1.30, ser)), vec3(0.05), vec3(2.4));
    if !ser { pig *= vec3(0.96, 1.0, 1.02); }
    // luz em tres aguadas, com a beira que a agua empurrou mais escura
    let x = clamp(log2(max(w.luz, 0.03) / 0.12) / 3.6, 0.0, 1.0) * 3.0 + (fbm(ff * 0.012) - 0.5) * 0.9;
    let nivel = clamp(floor(x + 0.5), 0.0, 3.0);
    let beira = 1.0 - smoothstep(0.0, 0.085, abs(x + 0.5 - floor(x + 0.5) - 0.0) );
    var tom = l * 0.70 + 0.10 + nivel * 0.165 + 0.10 * (mancha - 0.5);
    if ser { tom = l * 1.0 + 0.16 + nivel * 0.13; }
    if a.tipo == 3 { tom = 0.20 + 0.10 * fbm(ff * 0.006) + 0.12 * (grao - 0.5); pig = mix(pig, vec3(0.75, 0.85, 1.7), 0.5); }
    // onde nao ha nada, a aguada escura se desfaz no papel
    let vazio = a.tipo == 0 && dot(a.c, vec3(1.0)) < 0.004;
    if vazio { tom = 0.17 + 0.16 * fbm(ff * 0.005); pig = vec3(0.78, 0.86, 1.55); }
    tom = clamp(tom, 0.05, 1.0);
    var agua = clamp(pig * tom, vec3(0.0), vec3(1.0));
    // pigmento que assenta no grao do papel, e mancha de agua
    let carga = clamp(1.10 - tom, 0.0, 1.0) * (0.80 + 0.30 * (grao - 0.5) + 0.35 * (mancha - 0.5)) + 0.34;
    var saida = mix(papel, agua, clamp(carga + 0.30 * f32(ser), 0.0, 0.97));
    saida *= 1.0 - 0.13 * beira;
    // branco do papel que ficou onde a luz bate forte
    if w.luz > 2.4 && !ser && a.tipo != 0 { saida = mix(saida, vec3(1.0, 0.86, 0.62), 0.55); }
    let chama = smoothstep(1.0, 2.6, w.luz) * f32(!ser && a.tipo > 0 && a.tipo != 3);
    saida = mix(saida, saida * vec3(1.16, 0.96, 0.70), chama);
    if a.tipo == 0 && a.c.r > 0.8 { saida = mix(vec3(0.99, 0.62, 0.22), papel, smoothstep(0.4, 0.9, a.c.g)); }
    // nanquim: linha que engrossa e some
    let forca = vnoise(ff * 0.013 + 11.0);
    let nan = vec3(0.10, 0.09, 0.15);
    let larg = 1 + i32(3.2 * forca);
    var tinta = 0.0;
    if atras(p, larg + 1) > 0.18 { tinta = 0.92; }
    if quina(p, 1) > select(0.55, 0.28, ser) && forca > 0.28 { tinta = max(tinta, 0.75); }
    // sombra bem escura vira hachura fina de pena
    if ser || a.tipo == 0 {
        let h = abs(fract(dot(ff, vec2(0.6, 0.8)) / 6.0) - 0.5) * 2.0;
        if tom < 0.36 && h < 0.30 { tinta = max(tinta, 0.55); }
    } else if a.tipo != 3 && a.luz < 0.30 {
        let h = abs(fract(dot(ff, vec2(0.6, -0.8)) / 8.0 + 0.2 * vnoise(ff * 0.02)) - 0.5) * 2.0;
        if h < 0.18 { tinta = max(tinta, 0.42); }
    }
    saida = mix(saida, nan, tinta * (0.85 + 0.15 * grao));
    // a folha aparece nas beiradas
    let t2 = vec2<f32>(tam()); let b = min(min(ff.x, t2.x - ff.x), min(ff.y, t2.y - ff.y));
    saida = mix(papel, saida, smoothstep(6.0, 60.0, b + 90.0 * (fbm(ff * 0.010 + 5.0) - 0.5)));
    return vec4(pow(saida, vec3(2.2)), 1.0);
}
