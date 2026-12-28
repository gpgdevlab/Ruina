// As brasas que sobem no ar. O caminho de cada uma sai de uma conta com a hora do jogo, feita aqui na placa: o processador não mexe em nada.
import bevy_pbr::render::{
    mesh_view_bindings::{globals, view},
    view_transformations::position_world_to_clip,
};

struct Salao {
    // começo e fim do salão, no eixo do comprimento
    z: vec4<f32>,
}

@group(constants::MATERIAL_BIND_GROUP) @binding(0)
var<uniform> salao: Salao;

fn acaso(n: f32) -> f32 {
    return fract(sin(n * 12.71) * 4375.8547);
}

// position: xy é a ponta do hexágono, z é a semente
@vertex
fn vertex(@location(0) position: vec3<f32>) -> @builtin(position) vec4<f32> {
    let t = globals.time;
    let s = position.z;
    let vida = 5.0 + acaso(s) * 5.0;
    let onde = t / vida + acaso(s + 0.5);
    let k = fract(onde);
    // a cada volta ela nasce em outro lugar
    let volta = floor(onde) % 97.0;
    let x = (acaso(s + volta * 3.1) - 0.5) * 4.4;
    let z = salao.z.x + acaso(s * 1.7 + volta) * (salao.z.y - salao.z.x);
    let centro = vec3<f32>(x + sin(t * 0.9 + s) * 0.35 + k * 0.5, k * 6.5 - 0.3, z + cos(t * 0.7 + s * 2.0) * 0.35);
    let raio = 0.013 * ((1.0 - k) * (0.5 + acaso(s + 9.0)) + 0.001);
    let lado = view.world_from_view[0].xyz * position.x + view.world_from_view[1].xyz * position.y;
    return position_world_to_clip(centro + lado * raio);
}

@fragment
fn fragment() -> @location(0) vec4<f32> {
    return vec4<f32>(26.0, 7.5, 1.4, 1.0);
}
