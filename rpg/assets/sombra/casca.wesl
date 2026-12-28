// Chão e parede desenhados por conta, já no tamanho certo do ponto da tela: um ponto do desenho cai em um ponto do jogo.
import bevy_pbr::{
    render::{pbr_types, pbr_fragment::pbr_input_from_standard_material, mesh_view_bindings::globals},
};
@if(PREPASS_PIPELINE)
import bevy_pbr::{prepass::io::{VertexOutput, FragmentOutput}, deferred::functions::deferred_output};
@else
import bevy_pbr::render::{forward_io::{VertexOutput, FragmentOutput}, pbr_functions::{apply_pbr_lighting, main_pass_post_lighting_processing}};
import package::sombra::luz::{acaso2, degraus};

struct Casca {
    // cor do corpo, da junta e da lasca clara. No w da primeira, o desenho: 0 laje, 1 tijolo, 2 topo de parede, 3 tábua, 4 terra, 5 tábua em pé, 6 água, 7 sal, 8 pedra em camadas, 9 vidro negro, 10 colunas, 11 lajes com pó, 12 blocos com falhas, 13 carta do céu, 14 mármore
    corpo: vec4<f32>,
    junta: vec4<f32>,
    lasca: vec4<f32>,
}

@group(constants::MATERIAL_BIND_GROUP) @binding(100)
var<uniform> casca: Casca;

const PPM: f32 = 32.0;
const FUNDO: f32 = 0.75;
const ALTO: f32 = 0.661438;

// terra batida: manchas de dois tons, raiz fina atravessando e um tufo de musgo aqui e ali
fn terra(p: vec2<i32>) -> vec3<f32> {
    let q = p + vec2(32000, 24000);
    let mancha = acaso2(vec2<f32>(q / vec2(13, 9)) + floor(3.0 * sin(vec2<f32>(q.yx) * 0.11)));
    var c = casca.corpo.rgb * (0.82 + 0.36 * floor(mancha * 3.0) / 2.0);
    let grao = acaso2(vec2<f32>(q / vec2(2, 1)));
    if grao > 0.965 { c = mix(c, casca.lasca.rgb, 0.7); }
    if grao < 0.05 { c = mix(c, casca.junta.rgb, 0.6); }
    // raízes: linhas tortas e compridas, com a quina de cima clara
    let onda = f32(q.y) + 9.0 * sin(f32(q.x) * 0.047) + 4.0 * sin(f32(q.x) * 0.13 + 1.7);
    let faixa = floor(onda / 46.0);
    let d = onda - faixa * 46.0;
    if acaso2(vec2(faixa, f32(q.x / 70))) > 0.42 {
        if d < 1.0 { return casca.lasca.rgb * 1.15; }
        if d < 2.6 { return mix(casca.corpo.rgb, casca.lasca.rgb, 0.45); }
        if d < 3.6 { return casca.junta.rgb; }
    }
    let onde = vec2<f32>(q / vec2(34, 26));
    let meio = vec2(acaso2(onde), acaso2(onde + 7.7)) * vec2(20.0, 14.0) + vec2(7.0, 6.0);
    let perto = length((vec2<f32>(q % vec2(34, 26)) - meio) * vec2(1.0, 1.35)) + 2.5 * grao;
    if acaso2(onde + 3.1) > 0.55 && perto < 6.5 {
        return select(vec3(0.052, 0.105, 0.034), vec3(0.106, 0.200, 0.058), grao > 0.55);
    }
    return c;
}

// parede de tábuas em pé, com a hera descendo de cima. Na `lasca` vem a cor da hera
fn tabua(p: vec2<i32>) -> vec3<f32> {
    let x = p.x + 32000;
    let k = x / 9;
    let s = acaso2(vec2(f32(k), 3.0));
    var c = casca.corpo.rgb * (0.78 + 0.44 * floor(s * 4.0) / 3.0);
    if x % 9 == 8 || (p.y + 400 + i32(s * 40.0)) % 41 == 0 { c = casca.junta.rgb; }
    // p.y cresce para baixo, e o alto da parede fica no negativo
    let desce = 10.0 + 34.0 * acaso2(vec2(f32(x / 5), 9.0));
    let topo = f32(p.y) + 47.0;
    let falha = acaso2(vec2<f32>(vec2(x, p.y + 400) / 2));
    if topo < desce && falha > 0.22 + 0.5 * topo / desce {
        return casca.lasca.rgb * select(0.75, 1.7, falha > 0.80);
    }
    return c;
}

// água de vala: faixas que escorregam devagar e um brilho curto de vez em quando. Anda aos pulos, como tudo que é desenhado
fn agua(p: vec2<i32>) -> vec3<f32> {
    let t = floor(globals.time * 5.0);
    let q = p + vec2(32000 + i32(t), 24000);
    let onda = f32(q.y) + 2.5 * sin(f32(q.x) * 0.21) + 1.5 * sin(f32(q.x) * 0.083 + t * 0.2);
    let fila = floor(onda / 9.0);
    let d = onda - fila * 9.0;
    let s = acaso2(vec2(fila, f32(q.x / 19)));
    if d < 1.0 && s > 0.80 { return casca.lasca.rgb; }
    if d < 1.0 && s > 0.45 { return mix(casca.corpo.rgb, casca.lasca.rgb, 0.22); }
    return casca.corpo.rgb;
}

// placas de contorno torto. Devolve a distância até a beira, de que lado do meio se está, e um número só da placa
fn placas(q: vec2<f32>, tam: vec2<f32>) -> vec3<f32> {
    let cel = floor(q / tam);
    var perto = 1e6;
    var outro = 1e6;
    var dono = vec2(0.0);
    var lado = 0.0;
    for (var j = -1; j <= 1; j++) {
        for (var i = -1; i <= 1; i++) {
            let k = cel + vec2(f32(i), f32(j));
            let m = (k + 0.18 + 0.64 * vec2(acaso2(k), acaso2(k + 5.3))) * tam;
            let v = (q - m) * vec2(1.0, 1.3);
            let d = length(v);
            if d < perto { outro = perto; perto = d; dono = k; lado = v.y; } else if d < outro { outro = d; }
        }
    }
    return vec3(outro - perto, lado, acaso2(dono + 2.7));
}

// chão de vidro negro: lâminas grandes, cada uma com um brilho atravessado, e cinza por cima
fn obsidiana(p: vec2<i32>) -> vec3<f32> {
    let q = vec2<f32>(p + vec2(32000, 24000));
    let k = placas(q, vec2(57.0, 41.0));
    var c = casca.corpo.rgb * (0.74 + 0.40 * floor(k.z * 3.0) / 2.0);
    if k.x < 1.2 { return casca.junta.rgb; }
    if k.x < 2.4 && k.y > 0.0 { return mix(c, casca.lasca.rgb, 0.30); }
    let risco = (q.x + q.y * 1.33 + k.z * 90.0) % 61.0;
    if k.z > 0.34 && k.x > 5.0 && (risco < 2.0 || (risco > 5.0 && risco < 9.0)) { c = mix(c, casca.lasca.rgb, 0.22); }
    let monte = acaso2(floor(q / vec2(17.0, 9.0)));
    let grao = acaso2(floor(q / vec2(2.0, 1.0)));
    if grao > 0.985 - 0.10 * step(0.72, monte) { return mix(c, casca.lasca.rgb, 0.8); }
    return c;
}

// parede de colunas de vidro: facetas em pé de larguras diferentes, com geada no alto
fn colunas(p: vec2<i32>) -> vec3<f32> {
    let x = f32(p.x + 32000);
    let bloco = floor(x / 26.0);
    let corte = 7.0 + floor(10.0 * acaso2(vec2(bloco, 2.0)));
    let d = x - bloco * 26.0;
    let na = select(1.0, 0.0, d < corte);
    let dentro = select(d - corte, d, d < corte);
    let s = acaso2(vec2(bloco * 2.0 + na, 6.0));
    if dentro < 1.0 { return casca.junta.rgb; }
    let largura = select(26.0 - corte, corte, d < corte);
    var c = casca.corpo.rgb * (0.70 + 0.55 * floor(s * 4.0) / 3.0);
    if dentro < 2.0 { c = mix(c, casca.lasca.rgb, 0.40); } else if dentro > largura * 0.6 { c *= 0.72; }
    let y = f32(p.y) + 47.0;
    let desce = 4.0 + 15.0 * acaso2(vec2(floor(x / 4.0), 9.0));
    if y < desce && acaso2(floor(vec2(x, f32(p.y + 400)) / 2.0)) > 0.30 + 0.55 * y / desce { return casca.lasca.rgb; }
    // de vez em quando, uma fratura atravessada
    if s > 0.6 && abs(y - 20.0 - 24.0 * s + dentro * 0.5) < 0.6 { return mix(c, casca.lasca.rgb, 0.5); }
    return c;
}

// chão da Ruína: lajes grandes debaixo de pó, e de vez em quando uma que não está mais lá
fn lajes_com_po(p: vec2<i32>) -> vec3<f32> {
    let q = vec2<f32>(p + vec2(32000, 24000));
    let fila = floor(q.y / 27.0);
    let x = q.x + 19.0 * (fila % 2.0);
    let cel = vec2(floor(x / 38.0), fila);
    let d = vec2(x - cel.x * 38.0, q.y - fila * 27.0);
    let s = acaso2(cel + 0.7);
    // o que falta é raso, com o entulho de baixo à mostra: preto, só o buraco que machuca (`deslembrado.rs`)
    if s > 0.94 {
        let morde = 3.0 + floor(4.0 * acaso2(floor(q / 4.0)));
        if d.x > morde && d.y > morde && d.x < 38.0 - morde && d.y < 27.0 - morde { return mix(casca.junta.rgb, casca.corpo.rgb, select(0.22 + 0.22 * floor(acaso2(floor(q / 3.0)) * 2.0), 0.0, d.y < morde + 3.0)); }
        if d.x > morde - 2.0 && d.y > morde - 2.0 && d.x < 40.0 - morde && d.y < 29.0 - morde { return casca.lasca.rgb; }
    }
    // pó em ondas baixas: onde é fundo, a junta some
    let onda = sin(q.x * 0.043 + sin(q.y * 0.031) * 2.0) + sin(q.y * 0.071 + q.x * 0.012);
    let grao = acaso2(q);
    var c = casca.corpo.rgb * (0.80 + 0.24 * floor(s * 3.0) / 2.0);
    if onda > 0.35 {
        c = mix(casca.corpo.rgb, casca.lasca.rgb, 0.35);
        if grao > 0.93 { c = casca.lasca.rgb; }
        return c;
    }
    if d.x < 1.0 || d.y < 1.0 { return casca.junta.rgb; }
    if d.y < 2.0 { return mix(c, casca.lasca.rgb, 0.35); }
    if onda > 0.15 && grao > 0.55 { return mix(casca.corpo.rgb, casca.lasca.rgb, 0.35); }
    if grao > 0.975 { return mix(c, casca.junta.rgb, 0.4); }
    return c;
}

// parede da Ruína: blocos grandes, bem cortados, e buracos onde havia um
fn blocos_com_falha(p: vec2<i32>) -> vec3<f32> {
    let q = vec2<f32>(p + vec2(32000, 24000));
    let fila = floor(q.y / 13.0);
    let x = q.x + 11.0 * (fila % 2.0);
    let cel = vec2(floor(x / 23.0), fila);
    let d = vec2(x - cel.x * 23.0, q.y - fila * 13.0);
    let s = acaso2(cel + 3.1);
    if s > 0.88 { return select(casca.junta.rgb * 0.4, casca.corpo.rgb * 0.45, d.y > 10.0); }
    if d.x < 1.0 || d.y < 1.0 { return casca.junta.rgb; }
    var c = casca.corpo.rgb * (0.75 + 0.5 * floor(s * 4.5) / 4.0);
    if d.y < 2.0 { return mix(c, casca.lasca.rgb, 0.5); }
    // pó pousado em cima de cada um
    if d.y < 4.0 && acaso2(q) > 0.6 { return mix(c, casca.lasca.rgb, 0.6); }
    return c;
}

// chão de sal: com a beira levantada, como o de um lago que secou
fn sal(p: vec2<i32>) -> vec3<f32> {
    let q = vec2<f32>(p + vec2(32000, 24000));
    let k = placas(q, vec2(38.0, 29.0));
    let beira = k.x;
    let lado = k.y;
    let s = k.z;
    var c = casca.corpo.rgb * (0.93 + 0.14 * floor(s * 3.0) / 2.0);
    // a beira de baixo faz sombra e a de cima pega luz: a placa parece levantada
    if beira < 1.6 { return select(casca.lasca.rgb, casca.junta.rgb, lado > 0.0); }
    if beira < 3.0 && lado < 0.0 { return mix(c, casca.lasca.rgb, 0.45); }
    let grao = acaso2(floor(q / vec2(2.0, 1.0)));
    if grao > 0.975 { return casca.lasca.rgb; }
    if grao < 0.03 { c = mix(c, casca.junta.rgb, 0.4); }
    return c;
}

// pedra sedimentada: camadas tortas, uma concha presa aqui e ali
fn camada(p: vec2<i32>) -> vec3<f32> {
    let x = f32(p.x + 32000);
    let y = f32(p.y + 400) + 2.6 * sin(x * 0.052) + 1.4 * sin(x * 0.137 + 2.0);
    let fila = floor(y / 6.0);
    let d = y - fila * 6.0;
    let s = acaso2(vec2(fila, 4.0));
    var c = mix(casca.corpo.rgb, casca.lasca.rgb, 0.55 * floor(s * 3.0) / 2.0) * (0.78 + 0.3 * acaso2(vec2(fila, 9.0)));
    if d < 1.0 && acaso2(vec2(fila, floor(x / 23.0))) > 0.25 { return casca.junta.rgb; }
    if d < 2.0 { c = mix(c, casca.lasca.rgb, 0.25); }
    let k = vec2(floor(x / 27.0), floor(f32(p.y + 400) / 15.0));
    if acaso2(k + 8.8) > 0.90 {
        let v = vec2(x - k.x * 27.0 - 13.0, f32(p.y + 400) - k.y * 15.0 - 7.0);
        let r = length(v);
        if v.y < 2.0 && r < 4.6 { return select(casca.lasca.rgb, casca.junta.rgb, (i32(v.x) + 12) % 3 == 0 || r > 3.9); }
    }
    return c;
}

// chão de Aureon: uma carta do céu. Círculos de compasso, retas que ligam um ao outro, e estrelas. A tinta falha
fn carta(p: vec2<i32>) -> vec3<f32> {
    let q = vec2<f32>(p + vec2(32000, 24000));
    let laje = floor(q / vec2(64.0, 48.0));
    let d = q - laje * vec2(64.0, 48.0);
    let s = acaso2(laje + 0.3);
    var c = casca.corpo.rgb * (0.84 + 0.30 * floor(s * 3.0) / 2.0);
    if d.x < 1.0 || d.y < 1.0 { return casca.corpo.rgb * 0.45; }
    let gasta = acaso2(floor(q / 3.0)) > 0.30 + 0.35 * acaso2(floor(q / 40.0));
    // o círculo cabe em duas lajes por duas, visto deitado
    let grande = floor(q / vec2(128.0, 96.0));
    let g = acaso2(grande + 5.1);
    let meio = q - (grande + 0.5) * vec2(128.0, 96.0);
    let r = length(meio * vec2(1.0, 1.3333));
    if g > 0.35 {
        let raio = 24.0 + 30.0 * g;
        if abs(r - raio) < 0.8 && gasta { return casca.junta.rgb; }
        if abs(r - raio * 0.62) < 0.6 && gasta && g > 0.6 { return casca.junta.rgb * 0.8; }
        // os riscos de grau, em volta
        let volta = atan2(meio.y * 1.3333, meio.x) * 7.639437;
        if r > raio && r < raio + 4.0 && abs(volta - round(volta)) < 0.10 { return casca.junta.rgb * 0.85; }
    }
    // reta de um centro ao outro, na diagonal
    let reta = meio.y * 1.3333 - meio.x * select(1.0, -1.0, acaso2(grande + 2.2) > 0.5);
    if abs(reta) < 0.9 && gasta && acaso2(grande + 9.4) > 0.45 { return casca.junta.rgb * 0.7; }
    let e = acaso2(floor(q / 2.0) + 0.9);
    if e > 0.9965 { return casca.lasca.rgb * 2.2; }
    if e > 0.988 { return casca.lasca.rgb; }
    return c;
}

// parede de Aureon: placas altas de mármore com veio torto, e uma faixa de ouro gasto perto do alto
fn marmore(p: vec2<i32>) -> vec3<f32> {
    let x = f32(p.x + 32000);
    let y = f32(p.y) + 47.0;
    let placa = floor(x / 22.0);
    let d = x - placa * 22.0;
    if y > 7.0 && y < 10.0 {
        return select(casca.junta.rgb, vec3(0.262, 0.156, 0.045), acaso2(vec2(floor(x / 3.0), 4.0)) > 0.25);
    }
    if d < 1.0 { return casca.junta.rgb; }
    let s = acaso2(vec2(placa, 8.0));
    var c = casca.corpo.rgb * (0.82 + 0.30 * floor(s * 3.0) / 2.0);
    if d < 2.0 { c = mix(c, casca.lasca.rgb, 0.6); }
    let veio = y + 6.0 * sin(d * 0.35 + s * 20.0) + d * (1.6 - 3.2 * s) - 24.0 - 16.0 * s;
    if abs(veio) < 0.9 { return mix(c, casca.lasca.rgb, 0.75); }
    if abs(veio - 5.0) < 0.6 && s > 0.4 { return mix(c, casca.junta.rgb, 0.45); }
    return c;
}

fn desenho(p: vec2<i32>, tipo: i32) -> vec3<f32> {
    if tipo == 13 { return carta(p); }
    if tipo == 14 { return marmore(p); }
    if tipo == 7 { return sal(p); }
    if tipo == 9 { return obsidiana(p); }
    if tipo == 10 { return colunas(p); }
    if tipo == 11 { return lajes_com_po(p); }
    if tipo == 12 { return blocos_com_falha(p); }
    if tipo == 8 { return camada(p); }
    if tipo == 6 { return agua(p); }
    if tipo == 4 { return terra(p); }
    if tipo == 5 { return tabua(p); }
    // tamanho da pedra em pontos, e quanto cada fileira escorrega
    var tam = vec2(32, 24);
    var pulo = 0;
    if tipo == 1 { tam = vec2(16, 8); pulo = 8; }
    if tipo == 2 { tam = vec2(32, 24); pulo = 16; }
    if tipo == 3 { tam = vec2(64, 7); pulo = 23; }
    let q = p + vec2(32000, 24000);
    let fila = q.y / tam.y;
    let x = q.x + pulo * (fila % 7);
    let pedra = vec2(x / tam.x, fila);
    let d = vec2(x % tam.x, q.y % tam.y);
    let s = acaso2(vec2<f32>(pedra));
    var c = casca.corpo.rgb * (0.80 + 0.40 * floor(s * 4.0) / 3.0);
    // junta em baixo e à direita, quina clara em cima e à esquerda: a luz do desenho vem sempre do alto
    if d.y == tam.y - 1 || d.x == tam.x - 1 {
        return casca.junta.rgb;
    }
    let miolo = acaso2(vec2<f32>(pedra) * 3.7 + 1.3);
    if (d.y == 0 && f32(d.x) > 2.0 + miolo * 6.0) || (d.x == 0 && d.y > 2) {
        c = mix(c, casca.lasca.rgb, 0.45);
    }
    // canto lascado
    if miolo > 0.62 && d.x + d.y < 4 {
        return casca.junta.rgb;
    }
    // rachadura: uma linha torta em algumas pedras
    if s > 0.78 && tipo != 3 {
        let torta = i32(floor(acaso2(vec2(f32(d.y / 2), s)) * 3.0)) + d.y / 2 + tam.x / 4;
        if d.x == torta { return casca.junta.rgb; }
        if d.x == torta + 1 { c = mix(c, casca.lasca.rgb, 0.3); }
    }
    // marcas curtas de goiva, poucas
    let g = acaso2(vec2(f32((q.x + q.y) / 5), f32(q.y / 2)));
    if g > 0.965 { c = mix(c, casca.junta.rgb, 0.55); }
    return c;
}

@fragment
fn fragment(in: VertexOutput, @builtin(front_facing) is_front: bool) -> FragmentOutput {
    var pbr = pbr_input_from_standard_material(in, is_front);
    let m = in.world_position.xyz;
    let n = normalize(in.world_normal);
    var p = vec2<i32>(floor(vec2(m.x * PPM + 0.01, m.z * PPM * FUNDO + 0.01)));
    if abs(n.y) < 0.5 {
        p = vec2<i32>(floor(vec2(select(m.x, m.z, abs(n.x) > 0.5) * PPM + 0.01, -m.y * PPM * ALTO + 0.01)));
    }
    pbr.material.base_color = vec4(desenho(p, i32(casca.corpo.w)), 1.0);
@if(PREPASS_PIPELINE)
    return deferred_output(in, pbr);
@if(!PREPASS_PIPELINE) {
    var out: FragmentOutput;
    out.color = apply_pbr_lighting(pbr);
    out.color = vec4(degraus(out.color.rgb, pbr.material.base_color.rgb, in.position.xy, 0.0), 1.0);
    return out;
}
}
