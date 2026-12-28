// Chão e parede desenhados por conta, já no tamanho certo do ponto da tela: um ponto do desenho cai em um ponto do jogo.
import bevy_pbr::{
    render::{pbr_types, pbr_fragment::pbr_input_from_standard_material},
};
@if(PREPASS_PIPELINE)
import bevy_pbr::{prepass::io::{VertexOutput, FragmentOutput}, deferred::functions::deferred_output};
@else
import bevy_pbr::render::{forward_io::{VertexOutput, FragmentOutput}, pbr_functions::{apply_pbr_lighting, main_pass_post_lighting_processing}};
import package::sombra::luz::{acaso2, vnoise};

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


fn desenho(pp: vec2<f32>, tipo: i32) -> vec3<f32> {
    var tam = vec2(32.0, 24.0); var pulo = 0.0;
    if tipo == 1 { tam = vec2(16.0, 8.0); pulo = 8.0; }
    if tipo == 2 { tam = vec2(32.0, 24.0); pulo = 16.0; }
    if tipo == 3 { tam = vec2(64.0, 7.0); pulo = 23.0; }
    let torto = (vec2(vnoise(pp * 0.11), vnoise(pp * 0.11 + 40.0)) - 0.5) * 0.0;
    let q = pp + torto + vec2(32000.0, 24000.0);
    let fila = floor(q.y / tam.y);
    let x = q.x + pulo * (fila % 7.0);
    let pedra = vec2(floor(x / tam.x), fila);
    let d = vec2(x - pedra.x * tam.x, q.y - fila * tam.y);
    let s = acaso2(pedra); let s2 = acaso2(pedra * 3.7 + 1.3);
    // distancia ate a junta
    let j = min(min(d.x, tam.x - d.x), min(d.y, tam.y - d.y));
    var c = casca.corpo.rgb * (0.86 + 0.28 * floor(s * 3.0) / 2.0);
    if tipo == 2 { return casca.corpo.rgb; }
    // cada pedra e uma tira colada: beira de baixo e da direita na sombra, a de cima clara
    let r = 0.9;
    if d.y > tam.y - r || d.x > tam.x - r { return c * 0.55; }
    if d.y < 0.45 || d.x < 0.45 { return c * 1.35 + 0.01; }
    return c;
}
@fragment
fn fragment(in: VertexOutput, @builtin(front_facing) is_front: bool) -> FragmentOutput {
    var pbr = pbr_input_from_standard_material(in, is_front);
    let m = in.world_position.xyz;
    let n = normalize(in.world_normal);
    var p = vec2(m.x * PPM, m.z * PPM * FUNDO);
    if abs(n.y) < 0.5 { p = vec2(select(m.x, m.z, abs(n.x) > 0.5) * PPM, -m.y * PPM * ALTO); }
    let tinta = desenho(p, i32(casca.corpo.w));
    pbr.material.base_color = vec4(0.5, 0.5, 0.5, 1.0);
@if(PREPASS_PIPELINE)
    return deferred_output(in, pbr);
@if(!PREPASS_PIPELINE) {
    var out: FragmentOutput;
    out.color = apply_pbr_lighting(pbr);
    let l = dot(out.color.rgb, vec3(0.2126, 0.7152, 0.0722));
    let tom = clamp(out.color.rgb / max(l, 0.0001), vec3(0.4), vec3(2.2));
    out.color = vec4(tinta * mix(vec3(1.0), tom, 0.8), 100.0 * (1.0 + casca.corpo.w) + clamp(l * 2.0, 0.0, 6.0));
    return out;
}
}
