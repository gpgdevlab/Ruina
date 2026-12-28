// Chão e parede desenhados por conta, já no tamanho certo do ponto da tela: um ponto do desenho cai em um ponto do jogo.
import bevy_pbr::{
    render::{pbr_types, pbr_fragment::pbr_input_from_standard_material},
};
@if(PREPASS_PIPELINE)
import bevy_pbr::{prepass::io::{VertexOutput, FragmentOutput}, deferred::functions::deferred_output};
@else
import bevy_pbr::render::{forward_io::{VertexOutput, FragmentOutput}, pbr_functions::{apply_pbr_lighting, main_pass_post_lighting_processing}};
import package::sombra::luz::{acaso2, degraus};

struct Casca {
    // cor do corpo, da junta e da lasca clara. No w da primeira, o desenho: 0 laje, 1 tijolo, 2 topo de parede, 3 tábua
    corpo: vec4<f32>,
    junta: vec4<f32>,
    lasca: vec4<f32>,
}

@group(constants::MATERIAL_BIND_GROUP) @binding(100)
var<uniform> casca: Casca;

const PPM: f32 = 32.0;
const FUNDO: f32 = 0.75;
const ALTO: f32 = 0.661438;

fn desenho(p: vec2<i32>, tipo: i32) -> vec3<f32> {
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
