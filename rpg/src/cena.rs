//! O que não se mexe: chão, parede, pilar, fogareiro e luz, montados da grade do `mapa.rs` a cada andar. O desenho das pedras sai de
//! uma conta em `casca.wesl`; aqui só se decide onde há pedra e de que cor.
use bevy::asset::RenderAssetUsages;
use bevy::light::NotShadowCaster;
use bevy::mesh::{Indices, PrimitiveTopology};
use bevy::pbr::{ExtendedMaterial, MaterialExtension};
use bevy::prelude::*;
use bevy::render::render_resource::{AsBindGroup, ShaderType};
use bevy::shader::ShaderRef;

use crate::andar::{CAIS, LAMPARINA, SALINAS, VAO, VIGILIA, VIVEIRO};
use crate::camera::CameraJogo;
use crate::mapa::{Mapa, Piso};
use crate::pixel::Traco;

/// Some quando se troca de andar.
#[derive(Component)]
pub struct DoAndar;

/// A luz fria que vem de cima, a única com sombra.
#[derive(Component)]
pub struct Lua;

#[derive(Component)]
struct Fogo {
    base: f32,
    fase: f32,
}

pub const FOGO: Color = Color::srgb(1.0, 0.64, 0.36);
/// a luz dos bulbos: brilha e não queima
const LUME: Color = Color::srgb(0.86, 1.0, 0.52);
/// altura das paredes, em metros
const PAREDE: f32 = 2.2;
/// a parede da frente é cortada: inteira, ela taparia a sala que está atrás dela
const MURETA: f32 = 0.45;

/// As cores de um lugar. É a paleta, mais que o desenho, que diz onde se está.
struct Estilo {
    paleta: &'static str,
    /// corpo, junta e lasca
    laje: [&'static str; 3],
    tijolo: [&'static str; 3],
    topo: [&'static str; 3],
    lua: ([f32; 3], f32),
    ambiente: ([f32; 3], f32),
    /// 0 laje, 3 tábua, 4 terra, 7 sal, 9 vidro negro, 11 lajes com pó, e umas que faltam, 13 carta do céu
    piso: f32,
    /// 1 tijolo, 5 tábua em pé com hera, 8 pedra em camadas, 10 colunas de vidro com geada, 12 blocos, e uns que faltam, 14 mármore com faixa de ouro
    parede: f32,
}

/// Gente, bicho e fogo usam sempre as mesmas cores; só o resto muda.
macro_rules! paleta {
    ($lugar:literal) => {
        concat!($lugar, " 8f4448 b86048 e08a50 f7bd6a fff0b8 ff7a2a ff4a1c c42818 7a1420 5a7a9e 8fb4c4 d6e6da 58b48c 5a3a2a 7e5638 a8794a d0a878 c0b0ac f4d8c0")
    };
}

const ESTILOS: [Estilo; 9] = [
    // dormitórios: tábua velha, roxo apagado. O chão nunca é da cor de fogo: quem se mexe é que tem que chamar o olho
    Estilo {
        paleta: paleta!("0d0814 1a1226 2a1e3a 3e2c4e 5a4462 2a2a4a 3c4a72 1f4a4a 2f7a6c 6e5e74 93808a 33283e 4e6a3a"),
        laje: ["4a3f58", "241a32", "6a5a72"],
        tijolo: ["584462", "241a32", "86708e"],
        topo: ["2a1f30", "0d0814", "3a2c3e"],
        lua: ([0.88, 0.84, 1.0], 2500.0),
        ambiente: ([0.76, 0.70, 0.95], 130.0),
        piso: 3.0,
        parede: 1.0,
    },
    // cisternas: pedra molhada, verde e azul
    Estilo {
        paleta: paleta!("060f16 0c1c26 14303c 1e4a54 2f6c70 18263e 2c4468 1a3c3c 3f8c80 4a6468 74908e 22363c 4e7a4a"),
        laje: ["3c5a5c", "14303c", "68908a"],
        tijolo: ["2f5a62", "0c1c26", "5c948c"],
        topo: ["12222c", "060f16", "22363c"],
        lua: ([0.72, 0.94, 1.0], 2700.0),
        ambiente: ([0.60, 0.86, 0.95], 140.0),
        piso: 0.0,
        parede: 1.0,
    },
    // fornalhas: ferro e vermelho
    Estilo {
        paleta: paleta!("100608 1e0e12 381216 58181a 84261e 2a1e2c 48384e 3a3036 5a4c50 6a5a5c 8a7674 2c2228 6a5a2a"),
        laje: ["403840", "1c1014", "66585c"],
        tijolo: ["6a2c28", "220a0c", "a8543c"],
        topo: ["220f12", "100606", "341c1e"],
        lua: ([1.0, 0.80, 0.74], 2100.0),
        ambiente: ([0.95, 0.66, 0.62], 120.0),
        piso: 0.0,
        parede: 1.0,
    },
    // a nave: noite azul e ouro
    Estilo {
        paleta: paleta!("0a0a18 141430 24244c 3a386a 5a4a7c 1c2a50 344a80 20405a 3c7a8c 5e5a78 8c88a0 2a2848 5a7a5a"),
        laje: ["4c4a68", "1c1a38", "7a7896"],
        tijolo: ["544a78", "141430", "8c7ea8"],
        topo: ["1a1a38", "0a0a18", "2a2848"],
        lua: ([0.78, 0.84, 1.0], 3000.0),
        ambiente: ([0.66, 0.70, 1.0], 140.0),
        piso: 0.0,
        parede: 1.0,
    },
    // viveiro: terra, casca e folha, com a tarde entrando por cima. É o único lugar que cresce
    Estilo {
        paleta: paleta!("0a100c 141e16 22301e 2f452a 4a6838 1e2c30 2f5a58 3f8c80 6a9a4c a8b85c 6a5a3c 2e2418 8a6a44"),
        laje: ["4a4230", "2e2418", "6a5a3c"],
        tijolo: ["6a5238", "2e2418", "3f5c30"],
        topo: ["22301e", "0a100c", "3a5230"],
        lua: ([1.0, 0.94, 0.74], 3000.0),
        ambiente: ([0.78, 0.92, 0.80], 150.0),
        piso: 4.0,
        parede: 5.0,
    },
    // salinas: osso e areia, com o verde do cobre velho. O mar foi embora, e o chão ainda guarda o desenho dele
    Estilo {
        paleta: paleta!("120e10 241c1e 40322c 5e4c40 80705e 2a2e3c 4c5a68 2c4a48 5a8c80 a2947c ccbc9c 4a3a30 b8a888"),
        laje: ["a89a80", "6a5a4a", "e0d4b4"],
        tijolo: ["84705a", "3e302a", "b09a76"],
        topo: ["40322c", "120e10", "5e4c40"],
        lua: ([1.0, 0.95, 0.86], 2300.0),
        ambiente: ([0.86, 0.84, 0.92], 130.0),
        piso: 7.0,
        parede: 8.0,
    },
    // vigília: vidro negro, cinza e uma lua que nunca esquentou ninguém. A cor quente é só das lamparinas
    Estilo {
        paleta: paleta!("07080c 10131a 1c222c 2c3540 44525e 1a2030 2c3c54 463a38 4a7c8c 66707c a4b4bc 74604e 34687c"),
        laje: ["343e4c", "10131a", "6a8494"],
        tijolo: ["26303e", "0a0d14", "8ea4b0"],
        topo: ["151a22", "07080c", "2c3540"],
        lua: ([0.72, 0.86, 1.0], 2300.0),
        ambiente: ([0.56, 0.72, 0.95], 110.0),
        piso: 9.0,
        parede: 10.0,
    },
    // vão: pedra negra e pó. A cor foi uma das coisas que levaram: só tem quem veio de fora, e o fogo
    Estilo {
        paleta: paleta!("08080a 121214 1e1e22 2e2e32 424248 5a5a60 74747a 90908f acaca8 c6c6c0 dededa 26242a 4a464e"),
        laje: ["7c7c7a", "26242a", "b4b4ae"],
        tijolo: ["34343a", "08080a", "64646a"],
        topo: ["1a1a1e", "08080a", "34343a"],
        lua: ([1.0, 0.99, 0.96], 2500.0),
        ambiente: ([0.92, 0.92, 0.96], 105.0),
        piso: 11.0,
        parede: 12.0,
    },
    // cais: o chão é uma carta do céu, com a tinta de ouro já gasta, e a parede é mármore
    Estilo {
        paleta: paleta!("090c1a 141a30 222a48 323d62 4a5680 6c7698 a89c8a ccc4b0 f0ecd8 5c4c34 8c6e3c 4a4450 7c7470"),
        laje: ["2a3454", "7c6236", "42507a"],
        tijolo: ["868ca6", "3a3e58", "d4d8ea"],
        topo: ["1c2038", "090c1a", "2a3454"],
        lua: ([1.0, 0.95, 0.84], 2700.0),
        ambiente: ([0.80, 0.84, 1.0], 125.0),
        piso: 13.0,
        parede: 14.0,
    },
];

pub fn paleta(lugar: usize) -> Traco {
    Traco::novo(ESTILOS[lugar].paleta)
}

pub fn plugin(app: &mut App) {
    app.insert_resource(ClearColor(Color::BLACK)).add_systems(Startup, monta).add_systems(Update, tremula).add_plugins(MaterialPlugin::<Casca>::default());
}

/// Um monte de retângulos numa malha só: a placa desenha o andar inteiro com meia dúzia de pedidos.
#[derive(Default)]
struct Forma {
    pos: Vec<[f32; 3]>,
    nor: Vec<[f32; 3]>,
    ind: Vec<u32>,
}

impl Forma {
    /// Canto e os dois lados; a frente é para onde aponta `a × b`.
    fn face(&mut self, o: Vec3, a: Vec3, b: Vec3) {
        let i = self.pos.len() as u32;
        let n = a.cross(b).normalize_or(Vec3::Y).to_array();
        self.pos.extend([o, o + a, o + a + b, o + b].map(|p| p.to_array()));
        self.nor.extend([n; 4]);
        self.ind.extend([0, 1, 2, 0, 2, 3].map(|k| i + k));
    }
    fn chao(&mut self, m: &Mapa, c: IVec2, y: f32) {
        self.face(m.centro(c) + Vec3::new(-0.5, y, -0.5), Vec3::Z, Vec3::X);
    }
    /// As quatro faces de fora de uma caixa, e a de cima.
    fn caixa(&mut self, c: Vec3, t: Vec3) {
        let (h, y) = (t * 0.5, Vec3::Y * t.y);
        self.face(c + Vec3::new(-h.x, -h.y, h.z), Vec3::X * t.x, y);
        self.face(c + Vec3::new(h.x, -h.y, -h.z), Vec3::NEG_X * t.x, y);
        self.face(c + Vec3::new(h.x, -h.y, h.z), Vec3::NEG_Z * t.z, y);
        self.face(c + Vec3::new(-h.x, -h.y, -h.z), Vec3::Z * t.z, y);
        self.face(c + Vec3::new(-h.x, h.y, -h.z), Vec3::Z * t.z, Vec3::X * t.x);
    }
    fn malha(self) -> Mesh {
        Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::RENDER_WORLD)
            .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, vec![[0.0f32; 2]; self.pos.len()])
            .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, self.pos)
            .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, self.nor)
            .with_inserted_indices(Indices::U32(self.ind))
    }
}

/// Altura da parede neste quadrado: baixa quando há chão logo atrás dela.
fn alto(m: &Mapa, c: IVec2) -> f32 {
    match m.piso(c) {
        Piso::Parede if m.anda(c - IVec2::Y) || m.anda(c - IVec2::Y * 2) => MURETA,
        Piso::Parede => PAREDE,
        _ => 0.0,
    }
}

#[allow(clippy::too_many_arguments)]
pub fn monta(
    mut cmd: Commands,
    mapa: Res<Mapa>,
    mut malhas: ResMut<Assets<Mesh>>,
    mut cascas: ResMut<Assets<Casca>>,
    mut mats: ResMut<Assets<StandardMaterial>>,
    mut ambiente: ResMut<GlobalAmbientLight>,
    cam: Option<Single<&mut Traco, With<CameraJogo>>>,
) {
    let e = &ESTILOS[mapa.lugar];
    if let Some(mut t) = cam {
        **t = Traco::novo(e.paleta);
    }
    let de = |c: [f32; 3]| Color::srgb(c[0], c[1], c[2]);
    (ambiente.color, ambiente.brightness) = (de(e.ambiente.0), e.ambiente.1);
    cmd.spawn((DirectionalLight { color: de(e.lua.0), illuminance: e.lua.1, shadow_maps_enabled: true, ..default() }, Lua, DoAndar, Transform::from_xyz(-5.0, 12.0, 4.0).looking_at(Vec3::ZERO, Vec3::Y)));

    let cor = |h: &str| Color::from(Srgba::hex(h).unwrap()).to_linear().to_vec4();
    let mut casca = |tipo: f32, [corpo, junta, lasca]: [&str; 3]| {
        let base = StandardMaterial { perceptual_roughness: 1.0, reflectance: 0.0, ..default() };
        cascas.add(Casca { base, extension: Entalhe { d: Desenho { corpo: cor(corpo).with_w(tipo), junta: cor(junta), lasca: cor(lasca) } } })
    };
    let (laje, tijolo, topo) = (casca(e.piso, e.laje), casca(e.parede, e.tijolo), casca(2.0, e.topo));
    let (mut chao, mut lado, mut cima, mut metal, mut grade) = (Forma::default(), Forma::default(), Forma::default(), Forma::default(), Forma::default());
    for c in mapa.todos(Piso::Chao) {
        chao.chao(&mapa, c, 0.0);
    }
    for c in mapa.todos(Piso::Canal) {
        metal.chao(&mapa, c, -0.35);
        let m = mapa.centro(c);
        // chapa de ferro com rasgos: o fogo aparece, mas quem está em cima dele ainda se lê
        for x in [-0.25, 0.25] {
            grade.caixa(m + Vec3::new(x, -0.03, 0.0), Vec3::new(0.27, 0.06, 1.0));
        }
        grade.caixa(m + Vec3::new(0.0, -0.031, -0.42), Vec3::new(1.0, 0.06, 0.16));
        // o beiço da vala
        for (d, o, a) in [(IVec2::NEG_Y, Vec3::new(-0.5, -0.35, -0.5), Vec3::X), (IVec2::X, Vec3::new(0.5, -0.35, -0.5), Vec3::Z), (IVec2::NEG_X, Vec3::new(-0.5, -0.35, 0.5), Vec3::NEG_Z)] {
            if mapa.piso(c + d) != Piso::Canal {
                lado.face(m + o, a, Vec3::Y * 0.35);
            }
        }
    }
    for c in mapa.todos(Piso::Parede) {
        let (h, m) = (alto(&mapa, c), mapa.centro(c));
        cima.chao(&mapa, c, h);
        // só a face de baixo e as dos lados aparecem para esta câmera
        for (d, o, a) in [(IVec2::Y, Vec3::new(-0.5, 0.0, 0.5), Vec3::X), (IVec2::X, Vec3::new(0.5, 0.0, 0.5), Vec3::NEG_Z), (IVec2::NEG_X, Vec3::new(-0.5, 0.0, -0.5), Vec3::Z), (IVec2::NEG_Y, Vec3::new(0.5, 0.0, -0.5), Vec3::NEG_X)] {
            let v = alto(&mapa, c + d);
            if v < h && mapa.piso(c + d) != Piso::Vazio {
                lado.face(m + o + Vec3::Y * v, a, Vec3::Y * (h - v));
            }
        }
    }
    for (f, m) in [(chao, &laje), (lado, &tijolo), (cima, &topo)] {
        cmd.spawn((Mesh3d(malhas.add(f.malha())), MeshMaterial3d(m.clone()), Transform::default(), DoAndar, crate::foto::Cenario));
    }
    // a vala: leito fundo e água por cima, que é a mesma do chão molhado (`manchas.rs`)
    let (mut leito, mut agua) = (Forma::default(), Forma::default());
    for c in mapa.todos(Piso::Rego) {
        leito.chao(&mapa, c, -0.30);
        agua.chao(&mapa, c, -0.07);
        let m = mapa.centro(c);
        for (d, o, a) in [(IVec2::NEG_Y, Vec3::new(-0.5, -0.30, -0.5), Vec3::X), (IVec2::X, Vec3::new(0.5, -0.30, -0.5), Vec3::Z), (IVec2::NEG_X, Vec3::new(-0.5, -0.30, 0.5), Vec3::NEG_Z)] {
            if mapa.piso(c + d) != Piso::Rego {
                leito.face(m + o, a, Vec3::Y * 0.30);
            }
        }
    }
    if !agua.pos.is_empty() {
        let cor = casca(6.0, ["2f5a58", "1e3c40", "8fc4b4"]);
        cmd.spawn((Mesh3d(malhas.add(leito.malha())), MeshMaterial3d(laje.clone()), Transform::default(), DoAndar, crate::foto::Cenario));
        cmd.spawn((Mesh3d(malhas.add(agua.malha())), MeshMaterial3d(cor), Transform::default(), NotShadowCaster, DoAndar, crate::foto::Cenario));
    }
    let ferro = mats.add(StandardMaterial { base_color: Color::srgb(0.24, 0.21, 0.28), perceptual_roughness: 0.8, ..default() });
    if !metal.pos.is_empty() {
        let quente = mats.add(StandardMaterial { base_color: Color::BLACK, emissive: LinearRgba::rgb(0.52, 0.045, 0.015), ..default() });
        cmd.spawn((Mesh3d(malhas.add(metal.malha())), MeshMaterial3d(quente), Transform::default(), NotShadowCaster, DoAndar, crate::foto::Cenario));
        cmd.spawn((Mesh3d(malhas.add(grade.malha())), MeshMaterial3d(ferro.clone()), Transform::default(), DoAndar, crate::foto::Cenario));
    }

    // nas salinas, o sal nasce nas beiras
    if mapa.lugar == SALINAS {
        let sal = mats.add(StandardMaterial { perceptual_roughness: 0.8, reflectance: 0.1, ..default() });
        let mut v = crate::verde::Verde::default();
        for (i, c) in mapa.todos(Piso::Chao).enumerate() {
            let n = i as f32 * 1.7 + mapa.origem.x;
            let beira = [IVec2::NEG_Y, IVec2::X, IVec2::NEG_X].into_iter().find(|d| mapa.piso(c + *d) == Piso::Parede);
            if let Some(d) = beira.filter(|_| acaso(n) < 0.30) {
                v = crate::verde::cristais(v, mapa.centro(c) + Vec3::new(d.x as f32, 0.0, d.y as f32) * 0.36, n);
            }
        }
        cmd.spawn((Mesh3d(malhas.add(v.malha())), MeshMaterial3d(sal), Transform::default(), DoAndar, crate::foto::Cenario));
    }

    // na vigília, cinza
    if mapa.lugar == VIGILIA {
        let mat = mats.add(StandardMaterial { perceptual_roughness: 1.0, reflectance: 0.0, ..default() });
        let mut v = crate::verde::Verde::default();
        for (i, c) in mapa.todos(Piso::Chao).enumerate() {
            let n = i as f32 * 1.9 + mapa.origem.x;
            let beira = [IVec2::NEG_Y, IVec2::X, IVec2::NEG_X].into_iter().find(|d| mapa.piso(c + *d) == Piso::Parede);
            if let Some(d) = beira.filter(|_| acaso(n) < 0.32) {
                v = crate::verde::cinza(v, mapa.centro(c) + Vec3::new(d.x as f32, 0.0, d.y as f32) * 0.38, n);
            }
        }
        cmd.spawn((Mesh3d(malhas.add(v.malha())), MeshMaterial3d(mat), Transform::default(), DoAndar, crate::foto::Cenario));
    }

    // no cais, instrumentos plantados no pé da parede. Alguém rega
    if mapa.lugar == CAIS {
        let mat = mats.add(StandardMaterial { perceptual_roughness: 0.9, reflectance: 0.1, ..default() });
        let mut v = crate::verde::Verde::default();
        for (i, c) in mapa.todos(Piso::Chao).enumerate() {
            let n = i as f32 * 2.3 + mapa.origem.x;
            let beira = [IVec2::NEG_Y, IVec2::X, IVec2::NEG_X].into_iter().find(|d| mapa.piso(c + *d) == Piso::Parede);
            if let Some(d) = beira.filter(|_| acaso(n) < 0.16) {
                v = crate::verde::astrolabio(v, mapa.centro(c) + Vec3::new(d.x as f32, 0.0, d.y as f32) * 0.32, n);
            }
        }
        cmd.spawn((Mesh3d(malhas.add(v.malha())), MeshMaterial3d(mat), Transform::default(), DoAndar, crate::foto::Cenario));
    }

    // pilar com fogo é um fogareiro; com luz fraca, um bulbo; sem nada, é uma coluna quebrada
    let luz_em = |x: f32, z: f32| mapa.luzes.iter().find(|l| Vec2::new(l[0], l[2]).distance(Vec2::new(x, z)) < 0.1).map(|l| l[3]);
    let verde = mapa.lugar == VIVEIRO;
    let sal = mapa.lugar == SALINAS;
    let planta = mats.add(StandardMaterial { perceptual_roughness: 1.0, reflectance: 0.0, ..default() });
    let lume = mats.add(StandardMaterial { base_color: Color::BLACK, emissive: LinearRgba::rgb(2.6, 2.9, 0.9), ..default() });
    let (coluna, prato) = (malhas.add(Cylinder::new(1.0, 1.0).mesh().resolution(10).build()), malhas.add(Torus { minor_radius: 0.10, major_radius: 0.36 }.mesh().major_resolution(12).minor_resolution(5).build()));
    let brasa = mats.add(StandardMaterial { base_color: Color::BLACK, emissive: LinearRgba::rgb(7.0, 2.2, 0.25), ..default() });
    let latao = mats.add(StandardMaterial { base_color: Color::srgb(0.66, 0.42, 0.22), perceptual_roughness: 0.8, ..default() });
    // lamparina não é cenário: quem cuida dela é `lume.rs`
    for (i, &[x, z, r]) in mapa.obstaculos.iter().enumerate().filter(|o| o.1[2] > LAMPARINA && o.1[2] != crate::andar::POCO) {
        let muda = i as f32 * 3.1 + x;
        if luz_em(x, z).is_some_and(|k| k < 0.9) {
            let (haste, bulbo, _) = crate::verde::bulbo(muda);
            cmd.spawn((Mesh3d(malhas.add(haste)), MeshMaterial3d(planta.clone()), Transform::from_xyz(x, 0.0, z), DoAndar, crate::foto::Cenario));
            cmd.spawn((Mesh3d(malhas.add(bulbo)), MeshMaterial3d(lume.clone()), Transform::from_xyz(x, 0.0, z), NotShadowCaster, DoAndar, crate::foto::Cenario));
        } else if verde && luz_em(x, z).is_none() {
            cmd.spawn((Mesh3d(malhas.add(crate::verde::tronco(muda, r, 1.0 + 0.7 * acaso(muda)))), MeshMaterial3d(planta.clone()), Transform::from_xyz(x, 0.0, z), DoAndar, crate::foto::Cenario));
        } else if sal && luz_em(x, z).is_none() {
            cmd.spawn((Mesh3d(malhas.add(crate::verde::onda(muda, r))), MeshMaterial3d(planta.clone()), Transform::from_xyz(x, 0.0, z), DoAndar, crate::foto::Cenario));
        } else if mapa.lugar == VIGILIA && luz_em(x, z).is_none() {
            cmd.spawn((Mesh3d(malhas.add(crate::verde::lasca(muda, r))), MeshMaterial3d(planta.clone()), Transform::from_xyz(x, 0.0, z), DoAndar, crate::foto::Cenario));
        } else if mapa.lugar == VAO && luz_em(x, z).is_none() {
            cmd.spawn((Mesh3d(malhas.add(crate::verde::falha(muda, r))), MeshMaterial3d(planta.clone()), Transform::from_xyz(x, 0.0, z), DoAndar, crate::foto::Cenario));
        } else if mapa.lugar == CAIS && luz_em(x, z).is_none() {
            cmd.spawn((Mesh3d(malhas.add(crate::verde::fuste(muda, r))), MeshMaterial3d(planta.clone()), Transform::from_xyz(x, 0.0, z), DoAndar, crate::foto::Cenario));
        } else if luz_em(x, z).is_some() {
            cmd.spawn((Mesh3d(coluna.clone()), MeshMaterial3d(ferro.clone()), Transform::from_xyz(x, 0.32, z).with_scale(Vec3::new(0.24, 0.64, 0.24)), DoAndar, crate::foto::Cenario));
            cmd.spawn((Mesh3d(prato.clone()), MeshMaterial3d(latao.clone()), Transform::from_xyz(x, 0.72, z), DoAndar, crate::foto::Cenario));
            cmd.spawn((Mesh3d(coluna.clone()), MeshMaterial3d(brasa.clone()), Transform::from_xyz(x, 0.66, z).with_scale(Vec3::new(0.34, 0.12, 0.34)), NotShadowCaster, DoAndar, crate::foto::Cenario));
        } else {
            let h = 1.0 + 0.7 * acaso(i as f32 * 3.1);
            cmd.spawn((Mesh3d(coluna.clone()), MeshMaterial3d(tijolo.clone()), Transform::from_xyz(x, h * 0.5, z).with_scale(Vec3::new(r, h, r)), DoAndar, crate::foto::Cenario));
            cmd.spawn((Mesh3d(malhas.add(Circle::new(r))), MeshMaterial3d(topo.clone()), Transform::from_xyz(x, h + 0.004, z).with_rotation(Quat::from_rotation_x(-std::f32::consts::FRAC_PI_2)), DoAndar, crate::foto::Cenario));
        }
    }
    for (i, &[x, y, z, k]) in mapa.luzes.iter().enumerate() {
        let base = 230_000.0 * k;
        let cor = if k < 0.9 { LUME } else { FOGO };
        cmd.spawn((PointLight { color: cor, intensity: base, range: 7.0, radius: 0.12, ..default() }, Transform::from_xyz(x, y + 0.9, z), Fogo { base, fase: i as f32 * 1.7 }, DoAndar));
    }
}

pub type Casca = ExtendedMaterial<StandardMaterial, Entalhe>;

/// A pedra do chão de um lugar, um pouco mais clara: degrau, moldura e pedestal são do mesmo templo, e ainda assim se acham.
pub fn pedra(lugar: usize) -> Casca {
    let cor = |h: &str, k: f32| (Color::from(Srgba::hex(h).unwrap()).to_linear().to_vec4() * k).with_w(0.0);
    let [corpo, junta, lasca] = ESTILOS[lugar].laje;
    Casca { base: StandardMaterial { perceptual_roughness: 1.0, reflectance: 0.0, ..default() }, extension: Entalhe { d: Desenho { corpo: cor(corpo, 1.7), junta: cor(junta, 1.0), lasca: cor(lasca, 1.6) } } }
}

/// Chão e parede: o desenho sai de uma conta em `casca.wesl`.
#[derive(Asset, AsBindGroup, TypePath, Clone, Debug)]
pub struct Entalhe {
    #[uniform(100)]
    d: Desenho,
}

#[derive(ShaderType, Clone, Copy, Debug)]
pub struct Desenho {
    corpo: Vec4,
    junta: Vec4,
    lasca: Vec4,
}

impl MaterialExtension for Entalhe {
    fn fragment_shader() -> ShaderRef {
        "sombra/casca.wesl".into()
    }
}

fn tremula(tempo: Res<Time>, mut pontos: Query<(&Fogo, &mut PointLight)>) {
    let t = tempo.elapsed_secs();
    let k = |f: &Fogo| f.base * (1.0 + 0.10 * (t * 7.3 + f.fase).sin() + 0.07 * (t * 13.1 + f.fase * 2.3).sin() + 0.05 * (t * 2.1 + f.fase).sin());
    pontos.iter_mut().for_each(|(f, mut l)| l.intensity = k(f));
}

/// Número "aleatório" fixo: o mesmo `n` dá sempre o mesmo resultado, e não é preciso guardar estado nenhum.
pub fn acaso(n: f32) -> f32 {
    (n * 127.1).sin().mul_add(43758.547, 0.0).rem_euclid(1.0)
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn as_paletas_cabem_e_nao_tem_cor_torta() {
        for e in &ESTILOS {
            assert_eq!(e.paleta.split_whitespace().count(), crate::pixel::CORES);
            Traco::novo(e.paleta);
        }
    }

    #[test]
    fn a_parede_da_frente_nao_tapa_o_chao() {
        // com esta inclinação, uma parede de altura h esconde h * ALTO / FUNDO metros atrás dela
        let esconde = |h: f32| h * crate::pixel::ALTO / crate::pixel::FUNDO;
        assert!(esconde(PAREDE) <= 2.0 && esconde(MURETA) < 0.5);
    }
}
