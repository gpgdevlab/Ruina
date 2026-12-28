// Troca cada ponto da tela por uma cor da paleta. Ver src/pixel.rs.
struct Traco {
    paleta: array<vec4<f32>, 32>,
    // x: força do risco; y: quantas cores; z: quanta luz sobra em volta da pessoa; w: 1 com o contorno claro nela
    ajuste: vec4<f32>,
}

@group(0) @binding(0) var cor: texture_2d<f32>;
@group(0) @binding(1) var fundo: texture_depth_2d;
@group(0) @binding(2) var normais: texture_2d<f32>;
@group(0) @binding(3) var<uniform> traco: Traco;

// "fff0b8": a quinta das cores fixas, depois das treze do lugar
const CLARA: i32 = 17;

fn oklab(c: vec3<f32>) -> vec3<f32> {
    let l = pow(max(0.41222147 * c.r + 0.53633254 * c.g + 0.05144599 * c.b, 0.0), 1.0 / 3.0);
    let m = pow(max(0.2119035 * c.r + 0.6806995 * c.g + 0.10739696 * c.b, 0.0), 1.0 / 3.0);
    let s = pow(max(0.08830246 * c.r + 0.28171884 * c.g + 0.6299787 * c.b, 0.0), 1.0 / 3.0);
    return vec3(0.21045426 * l + 0.7936178 * m - 0.004072047 * s, 1.9779985 * l - 2.4285922 * m + 0.4505937 * s, 0.025904037 * l + 0.78277177 * m - 0.80867577 * s);
}

fn linear(c: vec3<f32>) -> vec3<f32> {
    let l = pow(c.x + 0.39633778 * c.y + 0.21580376 * c.z, 3.0);
    let m = pow(c.x - 0.10556135 * c.y - 0.06385417 * c.z, 3.0);
    let s = pow(c.x - 0.08948418 * c.y - 1.2914855 * c.z, 3.0);
    return max(vec3(4.0767417 * l - 3.3077116 * m + 0.23096993 * s, -1.268438 * l + 2.6097574 * m - 0.34131938 * s, -0.0041960863 * l - 0.7034186 * m + 1.7076147 * s), vec3(0.0));
}

// projeção sem perspectiva: a profundidade já é uma distância em linha reta. 1 é perto, 0 é longe
fn longe(p: vec2<i32>, t: vec2<i32>) -> f32 {
    return (1.0 - textureLoad(fundo, clamp(p, vec2(0), t - 1), 0)) * 60.0;
}

fn dist(a: vec3<f32>, b: vec3<f32>) -> f32 {
    let d = a - b;
    // o tom pesa menos que o claro/escuro, para a luz continuar mandando
    return d.x * d.x * 1.6 + (d.y * d.y + d.z * d.z) * 2.6;
}

@fragment
fn fragment(@builtin(position) onde: vec4<f32>) -> @location(0) vec4<f32> {
    let p = vec2<i32>(onde.xy);
    let t = vec2<i32>(textureDimensions(cor));
    // o alfa conta quem é: 1000 gente e bicho, 2000 a pessoa de quem joga
    let quem = textureLoad(cor, p, 0);
    let eu = quem.a > 1500.0;
    var c = quem.rgb * select(traco.ajuste.z, 1.0, eu);
    // joga a luz que estoura para dentro da faixa da paleta, sem apagar a cor dela
    let alto = max(max(c.r, c.g), c.b);
    c = c / (1.0 + max(alto - 0.72, 0.0) * 0.55 / 0.72);
    var lab = oklab(c);

    // fio de luz na beira de cima e da esquerda de quem se mexe: é o que separa um corpo escuro de um chão escuro
    let aqui = longe(p, t);
    if quem.a > 900.0 {
        lab.x = max(lab.x, 0.30 * select(traco.ajuste.z, 1.0, eu));
        let solto = max(longe(p + vec2(0, -1), t), longe(p + vec2(-1, 0), t)) - aqui;
        if solto > 0.25 {
            lab = vec3(min(lab.x + 0.17, 0.93), lab.yz * 0.9);
        }
    }

    let n = i32(traco.ajuste.y);
    var a = 0;
    var da = 9.0;
    for (var i = 0; i < n; i++) {
        let d = dist(lab, traco.paleta[i].xyz);
        if d < da {
            a = i; da = d;
        }
    }
    var saida = traco.paleta[a].xyz;

    // contorno: o ponto de trás de um degrau de profundidade fica com a cor mais escura
    var degrau = 0.0;
    var minha = false;
    for (var i = 0; i < 4; i++) {
        let v = array(vec2(1, 0), vec2(-1, 0), vec2(0, 1), vec2(0, -1))[i];
        let d = aqui - longe(p + v, t);
        degrau = max(degrau, d);
        minha = minha || (d > 0.0 && !eu && textureLoad(cor, clamp(p + v, vec2(0), t - 1), 0).a > 1500.0);
    }
    if degrau > 0.32 {
        saida = traco.paleta[0].xyz;
    }
    // no meio de um bolo de gente, esta é a que se procura
    if minha && traco.ajuste.w > 0.5 {
        saida = traco.paleta[CLARA].xyz;
    }
    return vec4(linear(saida), 1.0);
}
