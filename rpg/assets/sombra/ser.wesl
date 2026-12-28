// Material dos seres vivos (e do que finge que é vivo). É o material comum do Bevy com três toques por cima:
//  - contorno: a borda do corpo pega a luz do lugar, azul da lua por cima e laranja da fornalha por baixo. Separa do fundo;
//  - sombra com cor: em vez de escurecer para o cinza, a parte escura puxa para um tom (na pele, o sangue por baixo);
//  - brasa: o alfa da cor do vértice diz onde o corpo tem fogo por dentro.
import bevy_pbr::{
    render::{
        pbr_types,
        pbr_functions::alpha_discard,
        pbr_fragment::pbr_input_from_standard_material,
        mesh_view_bindings::view,
    },
};

@if(PREPASS_PIPELINE)
import bevy_pbr::{
    prepass::io::{VertexOutput, FragmentOutput},
    deferred::functions::deferred_output,
};
@else
import bevy_pbr::render::{
    forward_io::{VertexOutput, FragmentOutput},
    pbr_functions::{apply_pbr_lighting, main_pass_post_lighting_processing},
};

import package::sombra::luz::degraus;

struct Toque {
    // rgb: luz da borda vinda de cima; a: força
    contorno: vec4<f32>,
    // rgb: quanto cada canal cresce na sombra; a: largura do contorno (expoente)
    sombra: vec4<f32>,
    // rgb: luz própria onde o alfa do vértice é menor que 1; a: 1 em quem o jogador controla
    brasa: vec4<f32>,
}

@group(constants::MATERIAL_BIND_GROUP) @binding(100)
var<uniform> toque: Toque;

const BAIXO: vec3<f32> = vec3<f32>(1.0, 0.46, 0.18);

@fragment
fn fragment(in: VertexOutput, @builtin(front_facing) is_front: bool) -> FragmentOutput {
    var pbr = pbr_input_from_standard_material(in, is_front);
    pbr.material.base_color = alpha_discard(pbr.material.flags, pbr.material.alpha_cutoff, pbr.material.base_color);

@if(PREPASS_PIPELINE)
    return deferred_output(in, pbr);

@if(!PREPASS_PIPELINE) {
    var out: FragmentOutput;
    out.color = apply_pbr_lighting(pbr);
    let claro = vec3<f32>(0.2126, 0.7152, 0.0722);
    let base = pbr.material.base_color.rgb;
    let luz = dot(out.color.rgb, claro) / (dot(base, claro) + 0.02);
    out.color = vec4(out.color.rgb * mix(vec3(1.0) + toque.sombra.rgb, vec3(1.0), smoothstep(0.02, 0.55, luz)), out.color.a);

    let olho = normalize(view.world_position.xyz - in.world_position.xyz);
    let n = normalize(pbr.N);
    let borda = pow(1.0 - saturate(dot(n, olho)), toque.sombra.a);
    let cor = mix(BAIXO * 0.55, toque.contorno.rgb, smoothstep(-0.35, 0.55, n.y));
    var forca = toque.contorno.a;
@if(VERTEX_COLORS)
    // pálpebra, beiço e nariz são pretos de propósito: com borda clara o olho parece arregalado
    forca *= smoothstep(0.08, 0.60, in.color.r);

    out.color = vec4(out.color.rgb + cor * (0.25 + base) * borda * forca, out.color.a);

@if(VERTEX_COLORS)
    out.color = vec4(out.color.rgb + toque.brasa.rgb * pow(1.0 - in.color.a, 2.0), out.color.a);

    let viva = toque.brasa.rgb;
    // o alfa avisa `traco.wesl` que aqui é gente ou bicho
    out.color = vec4(degraus(out.color.rgb * 1.7 + base * 0.35, base, in.position.xy, 0.95), 1000.0 + 1000.0 * toque.brasa.a);
    return out;
}
}
