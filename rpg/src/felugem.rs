//! O corpo do felugem: um gato de fuligem com seis patas finas, olhos grandes, língua comprida e escova de chaminé no rabo.
//!
//! Nada aqui decide nada. Lê o que `bicho.rs` resolveu e desenha. O corpo é uma pele só, esculpida em código a partir dos traços
//! da raça (`raca.rs`), e não existe animação gravada: cada pata planta no chão e solta quando chega a vez dela.
//!
//! O jeito de andar é só dele, e vem de ter seis patas. Devagar, uma onda sobe de trás para a frente de cada lado. No trote,
//! três patas de cada vez, como inseto. Correndo, os pares batem em sequência e o corpo ondula por cima, feito fumaça rolando.
use std::f32::consts::{PI, TAU};

use bevy::asset::RenderAssetUsages;
use bevy::light::NotShadowCaster;
use bevy::mesh::skinning::SkinnedMeshInverseBindposes;
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureDimension, TextureFormat};

use crate::bicho::{Acao, Bicho, ESPREITA};
use crate::camera::suave;
use crate::cena::acaso;
use crate::comando::Fase;
use crate::couro::{arma, curte, descanso, pele, Concha, Couro, Espinho, Osso, Tom, Volume};
use crate::fisica::Andador;
use crate::materia::{Materia, Regras};
use crate::molde::{casca, comprido, degrau, joelho, Mola, Molde, Passada, Ritmo};
use crate::raca::{Felino, Racas};
use crate::ser::{pelo, Ser};
use crate::som::Voz;

/// Ossos do corpo. As pernas têm os seus, à parte.
const PEITO: usize = 0;
const LOMBO: usize = 1;
const QUADRIL: usize = 2;
const PESCOCO: usize = 3;
const CABECA: usize = 4;
const QUEIXO: usize = 5;
const ORELHA: usize = 6;
const RABO: usize = 8;
const GOMOS: usize = 6;
/// a pata `i` sai deste osso
const ANCA: [usize; 3] = [PEITO, LOMBO, QUADRIL];

const COXA: f32 = 0.105;
const CANELA: f32 = 0.120;
/// do tornozelo ao chão
const SOLA: f32 = 0.0165;
/// altura do meio do corpo, em pé
const EM_PE: f32 = 0.215;
const GOMO: f32 = 0.048;
/// raio do olho
const OLHO: f32 = 0.0290;
const IRIS: [(&str, [f32; 3], [f32; 3]); 5] = [
    ("ambar", [0.98, 0.84, 0.30], [0.74, 0.50, 0.10]),
    ("verde", [0.90, 0.92, 0.42], [0.36, 0.62, 0.20]),
    ("cobre", [0.98, 0.62, 0.20], [0.62, 0.24, 0.06]),
    ("azul", [0.80, 0.94, 0.98], [0.26, 0.52, 0.78]),
    ("carvao", [0.30, 0.20, 0.16], [0.08, 0.05, 0.05]),
];

fn em_pe(r: &Felino) -> f32 {
    EM_PE * (0.25 + 0.75 * r.perna)
}

fn ossos(r: &Felino) -> Vec<Osso> {
    let y = em_pe(r);
    let l = r.comprido;
    let peito = Vec3::new(0.0, y, 0.070 * l);
    let nuca = peito + Vec3::new(0.0, 0.022, 0.046);
    let cabeca = nuca + Vec3::new(0.0, 0.030, 0.040) * r.pescoco + Vec3::new(0.0, 0.012, 0.020) * r.cabeca;
    let quadril = Vec3::new(0.0, y, -0.078 * l);
    let em = |p: Vec3| Osso { pai: None, onde: Transform::from_translation(p) };
    let mut v = vec![em(peito), em(Vec3::new(0.0, y + 0.004, -0.002)), em(quadril), em(nuca), em(cabeca), em(cabeca + Vec3::new(0.0, -0.034, 0.014) * r.cabeca)];
    v.extend([-1.0, 1.0].map(|x| em(cabeca + Vec3::new(x * 0.048, 0.044, -0.004) * r.cabeca)));
    let gira = Quat::from_rotation_x(-1.45);
    v.extend((0..GOMOS).map(|i| Osso { pai: None, onde: Transform::from_translation(quadril + Vec3::new(0.0, 0.020, -0.050) + gira * Vec3::Y * GOMO * r.rabo * i as f32).with_rotation(gira) }));
    v
}

fn tom(cor: f32, pelo: f32) -> Tom {
    Tom { cor: Vec3::splat(cor), brasa: 0.0, pelo }
}

/// Tronco, pescoço e rabo. A cabeça é outra malha, mais fina, e a emenda fica debaixo do pelo da nuca.
fn corpo(r: &Felino, base: &[Osso]) -> Couro {
    let o = |i: usize| base[i].onde.translation;
    let (g, l, p) = (r.corpo, r.comprido, r.pelo);
    let v = |osso: usize, a: Vec3, b: Vec3, ra: f32, rb: f32, t: Tom| Volume::novo(osso, a, b, ra, rb, t);
    let e = |i: usize, x: f32, y: f32, z: f32| o(i) + Vec3::new(x, y, z);
    let mut x = vec![
        v(PEITO, e(PEITO, 0.0, -0.007, 0.012 * l), e(PEITO, 0.0, -0.005, -0.054 * l), 0.057 * g, 0.057 * g, tom(1.0, 0.032 * p)).emenda(0.03),
        v(LOMBO, e(LOMBO, 0.0, -0.002, 0.020 * l), e(LOMBO, 0.0, -0.002, -0.044 * l), 0.054 * g, 0.056 * g, tom(1.0, 0.032 * p)).emenda(0.03),
        // a barriga pende um pouco, e mais em quem é gordo
        v(LOMBO, e(LOMBO, 0.0, -0.020 * g, 0.034 * l), e(LOMBO, 0.0, -0.022 * g, -0.046 * l), 0.044 * g, 0.045 * g, tom(r.peito, 0.034 * p)).emenda(0.03),
        v(QUADRIL, e(QUADRIL, 0.0, -0.002, 0.030 * l), e(QUADRIL, 0.0, -0.010, -0.018), 0.059 * g, 0.051 * g, tom(1.0, 0.036 * p)).emenda(0.03),
        v(PESCOCO, e(PESCOCO, 0.0, -0.006, -0.016), o(CABECA) + Vec3::new(0.0, -0.010, -0.022) * r.cabeca, 0.042 * (0.55 + 0.45 * g), 0.039 * (0.5 + 0.5 * r.cabeca), tom(1.0, 0.030 * r.juba.max(p.min(1.0)))).emenda(0.03),
        // o peito cheio de pelo, que desce como babador
        v(PEITO, e(PEITO, 0.0, 0.020, 0.030), e(PEITO, 0.0, -0.028, 0.030), 0.040 * g, 0.032 * g, tom(r.peito, 0.036 * r.juba)).emenda(0.03),
        v(CABECA, o(CABECA) + Vec3::new(0.0, 0.006, -0.028) * r.cabeca, o(CABECA) + Vec3::new(0.0, 0.006, -0.014) * r.cabeca, 0.048 * r.cabeca, 0.046 * r.cabeca, tom(1.0, 0.014 * p)).emenda(0.02),
    ];
    if r.juba > 1.6 {
        // juba: uma gola que abre em volta da cara
        for k in 0..9 {
            let a = k as f32 / 9.0 * TAU;
            let d = Vec3::new(a.sin(), a.cos(), 0.0);
            let c = o(CABECA) + Vec3::new(0.0, -0.004, -0.020) * r.cabeca;
            x.push(v(CABECA, c + d * 0.044, c + d * 0.060 + Vec3::Z * -0.012, 0.024, 0.014, tom(0.62, 0.042)).emenda(0.02));
        }
    }
    for i in 0..GOMOS {
        let a = base[RABO + i].onde;
        // chaminé se limpa com ele: os últimos gomos são escova
        let k = degrau(3.2, 4.2, i as f32);
        x.push(v(RABO + i, a.translation, a.transform_point(Vec3::Y * GOMO * r.rabo), 0.0125 + 0.003 * k, 0.0125 + 0.001 * k, tom(1.0 + (r.mascara - 1.0) * k, 0.017 * p.sqrt() + 0.034 * r.escova * k)).emenda(0.012));
    }
    Couro { volumes: x, espinhos: vec![], grao: 0.0080 }
}

/// Centro do olho em relação à cabeça, para onde ele olha em descanso, e o raio.
fn olho(r: &Felino, l: f32) -> (Vec3, Quat, f32) {
    // focinho comprido empurra os olhos para os lados, como em rato
    let lado = 0.26 + 0.12 * (r.focinho - 1.0).max(0.0);
    (Vec3::new(l * 0.0325 * r.afasta, 0.005, 0.0240) * r.cabeca, Quat::from_rotation_y(l * lado) * Quat::from_rotation_x(-0.05), OLHO * r.olho * r.cabeca)
}
/// até onde o focinho vai, no espaço da cabeça
fn ponta(r: &Felino) -> f32 {
    0.046 + 0.0125 * r.focinho
}

fn cabeca(r: &Felino, base: &[Osso]) -> Couro {
    let (c, k, z) = (base[CABECA].onde.translation, r.cabeca, ponta(r));
    let p = |x: f32, y: f32, z: f32| c + Vec3::new(x, y, z) * k;
    let v = |osso: usize, a: Vec3, b: Vec3, ra: f32, rb: f32, t: Tom| Volume::novo(osso, a, b, ra * k, rb * k, t);
    let (curto, fc) = (0.013 * r.pelo.clamp(0.6, 1.3), r.focinho_cor * r.mascara);
    let mut x = vec![
        v(CABECA, p(0.0, 0.014, -0.012), p(0.0, 0.006, 0.006), 0.060, 0.0545, tom(1.0, curto)).largo(1.20).emenda(0.02),
        // cana do nariz: desce da testa até a ponta sem degrau
        v(CABECA, p(0.0, 0.006, 0.040), p(0.0, -0.0115, z - 0.001), 0.0135, 0.0088, tom(r.mascara, 0.0065)).emenda(0.020),
    ];
    let mut espinhos = vec![];
    for l in [-1.0f32, 1.0] {
        // bochecha: o pelo sai para fora e para trás, e é ela que dá o contorno do rosto
        x.push(v(CABECA, p(l * 0.028, -0.012, 0.020), p(l * 0.054, -0.014, -0.008), 0.026 * r.bochecha.sqrt(), 0.017 * r.bochecha, tom(1.0, 0.022 * r.bochecha * r.pelo.clamp(0.6, 1.3))).emenda(0.022));
        // almofada do bigode; o vão entre as duas é o risco do nariz
        x.push(v(CABECA, p(l * 0.0120, -0.0190, 0.036), p(l * 0.0108, -0.0225, z - 0.002), 0.0165, 0.0128, tom(fc, 0.0055)).emenda(0.006));
        // órbita, e em volta dela uma pálpebra escura que fecha a amêndoa: sem isso o olho é uma bola colada na cara
        let (e, g, raio) = olho(r, l);
        let e = c + e;
        x.push(Volume::novo(CABECA, e - g * Vec3::Z * raio * 0.45, e - g * Vec3::Z * raio * 0.30, raio * 1.10, raio * 1.08, tom(1.0, curto)).emenda(0.012));
        x.push(Volume::novo(CABECA, e + g * Vec3::Z * raio * 0.42, e + g * Vec3::Z * raio * 0.95, raio * 0.88, raio * 0.95, tom(0.10, 0.0)).emenda(0.004).cava());
        let em = |giro: f32, fora: f32| {
            let (s, c) = giro.sin_cos();
            // o canto de fora é mais alto que o de dentro
            let (az, el) = ((56.0 * c).to_radians() * l, (if s > 0.0 { 47.0 } else { 40.0 } * s + 7.0 * c).to_radians());
            e + g * Vec3::new(az.sin() * el.cos(), el.sin(), az.cos() * el.cos()) * raio * fora
        };
        const N: usize = 14;
        for i in 0..N {
            let (a, b) = (i as f32 / N as f32 * TAU, (i + 1) as f32 / N as f32 * TAU);
            let cima = (a.sin() + b.sin()).max(0.0) * 0.5;
            let grosso = 0.0026 + 0.0012 * cima;
            x.push(Volume::novo(CABECA, em(a, 1.04), em(b, 1.04), grosso * k, grosso * k, tom(0.12, 0.0)).emenda(0.0030));
        }
        let o = ORELHA + (l > 0.0) as usize;
        let [alto, larg, redonda] = r.orelha;
        let (dentro, fora) = (p(l * 0.028, 0.050, -0.002), p(l * (0.036 + 0.034 * larg), 0.050 - 0.020 * larg, -0.008));
        let ponta = p(l * (0.048 + 0.022 * larg), 0.048 + 0.066 * alto, -0.014);
        let meio = dentro.lerp(fora, 0.5);
        let miolo = Tom { cor: Vec3::new(3.4, 1.5, 1.4), brasa: 0.0, pelo: 0.0 };
        x.extend(Concha { osso: o, dentro, fora, ponta, redonda, grosso: 0.0062 * k, frente: Vec3::Z, tom: tom(r.mascara, 0.010 * r.pelo.clamp(0.5, 1.4)), miolo }.volumes());
        if r.pincel > 0.0 {
            let d = (ponta - meio).normalize();
            x.push(v(o, ponta, ponta + d * 0.014 * r.pincel, 0.0040, 0.0020, tom(0.30, 0.034 * r.pincel)).emenda(0.004));
        }
        // presinha e bigodes
        let marfim = Vec3::splat(13.0);
        espinhos.push(Espinho { osso: CABECA, base: p(l * 0.0085, -0.0345, z - 0.008), ponta: p(l * 0.0090, -0.0435, z - 0.008), raio: 0.0017 * k, cor: marfim, brasa: 0.0 });
        for i in 0..4 {
            let q = i as f32 - 1.5;
            let base = p(l * 0.0230, -0.0210 + q * 0.0032, z - 0.010 - q * 0.0015);
            let d = Vec3::new(l, 0.10 - q * 0.17, -0.20 - 0.08 * q.abs()).normalize();
            espinhos.push(Espinho { osso: CABECA, base, ponta: base + d * (0.085 - 0.008 * q.abs()) * k, raio: 0.00055, cor: marfim * 0.7, brasa: 0.0 });
        }
    }
    x.push(v(CABECA, p(0.0, -0.0365, 0.020), p(0.0, -0.0372, z - 0.010), 0.0095, 0.0055, Tom { cor: Vec3::new(0.55, 0.12, 0.14), brasa: 0.0, pelo: 0.0 }).emenda(0.003).cava());
    Couro { volumes: x, espinhos, grao: 0.0042 }
}

/// O queixo abre, e por isso é outra peça.
fn queixo(r: &Felino, base: &[Osso]) -> Couro {
    let (c, k, z) = (base[CABECA].onde.translation, r.cabeca, ponta(r));
    let p = |y: f32, z: f32| c + Vec3::new(0.0, y, z) * k;
    let volumes = vec![
        Volume::novo(QUEIXO, p(-0.0370, 0.010), p(-0.0400, z - 0.011), 0.0165 * k, 0.0088 * k, tom(r.focinho_cor * r.mascara, 0.008)).emenda(0.01),
        Volume::novo(QUEIXO, p(-0.0300, 0.018), p(-0.0310, z - 0.013), 0.0085 * k, 0.0050 * k, Tom { cor: Vec3::new(0.70, 0.16, 0.18), brasa: 0.0, pelo: 0.0 }).emenda(0.003).cava(),
    ];
    Couro { volumes, espinhos: vec![], grao: 0.0036 }
}

/// Focinho pelado: um triângulo mole, mais largo em cima.
fn nariz() -> Mesh {
    let mut m = Molde::default().torno(&[(-1.0, 0.01), (-0.75, 0.45), (-0.2, 0.75), (0.35, 1.0), (0.80, 0.78), (1.0, 0.01)], 12, 1.0);
    m.pos.iter_mut().for_each(|p| *p = [p[0], p[1] * 0.72, p[2] * 0.70]);
    m.malha()
}

/// A perna deitada em Y, da raiz para baixo; a pata sai dela em ângulo reto, apontando para Z.
fn ossos_da_perna() -> [Osso; 3] {
    [0.0, COXA, COXA + CANELA].map(|y| Osso { pai: None, onde: Transform::from_xyz(0.0, y, 0.0) })
}

/// Perna de gato: coxa peluda, canela fina, e uma pata redonda de quatro dedos com almofadinha.
fn perna(r: &Felino) -> Couro {
    let c = COXA + CANELA;
    let em = |x: f32, baixo: f32, z: f32| Vec3::new(x, c + baixo, z);
    let (g, p, luva) = (0.45 + 0.55 * r.corpo, r.pelo.clamp(0.4, 1.4), r.luva);
    let mut volumes = vec![
        Volume::novo(0, Vec3::new(0.0, -0.004, 0.0), Vec3::Y * COXA, 0.0290 * g, 0.0160 * g, tom(1.0, 0.034 * p)).emenda(0.02),
        Volume::novo(1, Vec3::Y * COXA, em(0.0, -0.040, 0.0), 0.0150 * g, 0.0120 * g, tom(0.95, 0.015 * p)).emenda(0.014),
        Volume::novo(1, em(0.0, -0.046, 0.0), em(0.0, -0.014, 0.0), 0.0118 * g, 0.0110 * g, tom(0.9 * luva, 0.013 * p)).emenda(0.010),
        Volume::novo(2, em(0.0, -0.012, 0.001), em(0.0, -0.003, 0.015), 0.0145, 0.0165, tom(0.85 * luva, 0.010)).emenda(0.010),
        // almofada, por baixo
        Volume::novo(2, em(0.0, 0.0085, 0.004), em(0.0, 0.0085, 0.012), 0.0085, 0.0085, Tom { cor: Vec3::new(9.0, 3.2, 3.0), brasa: 0.0, pelo: 0.0 }).largo(1.3).emenda(0.002),
    ];
    let mut espinhos = vec![];
    for d in 0..4 {
        let x = d as f32 - 1.5;
        let longe = if d == 1 || d == 2 { 1.0 } else { 0.70 };
        let b = em(x * 0.0082, 0.0045, 0.018 + 0.0125 * longe);
        volumes.push(Volume::novo(2, em(x * 0.0062, 0.000, 0.012), b, 0.0088, 0.0082, tom(0.82 * luva, 0.005)).emenda(0.003));
        espinhos.push(Espinho { osso: 2, base: b + Vec3::new(0.0, 0.000, 0.005), ponta: b + Vec3::new(x * 0.0008, 0.0050, 0.0135), raio: 0.0022, cor: Vec3::splat(9.0), brasa: 0.0 });
    }
    Couro { volumes, espinhos, grao: 0.0040 }
}

/// Uma raça já esculpida.
struct Feito {
    corpo: [Handle<Mesh>; 3],
    cabeca: [Handle<Mesh>; 3],
    queixo: [Handle<Mesh>; 3],
    perna: [Handle<Mesh>; 3],
    bind: Handle<SkinnedMeshInverseBindposes>,
}

#[derive(Resource)]
struct Pecas {
    racas: Vec<Feito>,
    /// três ossos (coxa, canela, pata), uma pele só
    bind: Handle<SkinnedMeshInverseBindposes>,
    olho: Handle<Mesh>,
    pupila: Handle<Mesh>,
    brilho: Handle<Mesh>,
    capuz: Handle<Mesh>,
    risco: Handle<Mesh>,
    nariz: Handle<Mesh>,
    lingua: Handle<Mesh>,
    iris: Vec<Handle<StandardMaterial>>,
    preto: Handle<StandardMaterial>,
    couro: Handle<StandardMaterial>,
    rosa: Handle<StandardMaterial>,
    luz: Handle<StandardMaterial>,
}

#[derive(Component)]
struct Esqueleto {
    raca: Felino,
    ossos: Vec<Entity>,
    base: Vec<Transform>,
    olhos: [Entity; 2],
    pupilas: [Entity; 2],
    /// pálpebra que desce por cima do olho
    capuzes: [Entity; 2],
    /// olho fechado: um risco curvo
    riscos: [Entity; 2],
    brilhos: [[Entity; 2]; 2],
    lingua: Entity,
    pernas: [[Entity; 3]; 6],
    pelo: Handle<Ser>,
    patas: [Passada; 6],
    /// voltas que as patas já deram
    passo: f32,
    vel: Vec3,
    altura: Mola,
    tomba: Mola,
    empina: Mola,
    inclina: Mola,
    curva: Mola,
    desce: Mola,
    orelha: Mola,
    abana: Mola,
    aperta: Mola,
    arrepia: Mola,
    ergue: Mola,
    /// a cabeça em relação ao peito, e cada gomo do rabo em relação ao anterior
    nuca: Quat,
    rabo: [Quat; GOMOS],
    /// há quantos segundos não anda: gato parado senta
    parado: f32,
    pisca: f32,
    pesa: [f32; 2],
    boca: f32,
    soluco: f32,
    /// a língua estava para fora no quadro passado?
    lambia: bool,
    olhar: Vec2,
    cor: Vec3,
    antes: (Vec3, Vec3),
    perna: f32,
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, prepara).add_systems(Update, (monta, move_corpo, pinta).chain().in_set(Fase::Mostrar));
}

/// A íris vista de frente: clara perto da pupila, escura na borda, com um aro que a separa do resto.
fn iris(dentro: Vec3, fora: Vec3) -> Image {
    const N: usize = 96;
    let cores: Vec<u8> = (0..N * N)
        .flat_map(|i| {
            let p = Vec2::new((i % N) as f32, (i / N) as f32) / (N - 1) as f32 * 2.0 - 1.0;
            let (r, g) = (p.length(), p.y.atan2(p.x));
            let risca = 0.88 + 0.12 * (g * 31.0 + (g * 9.0).sin() * 2.0).sin() * r;
            let c = dentro.lerp(fora, (r * 1.15).powi(2).min(1.0)) * risca;
            let aro = ((0.97 - r) / 0.20).clamp(0.0, 1.0);
            // a pálpebra faz sombra em cima
            let c = c * (0.10 + 0.90 * aro) * (1.0 - 0.60 * ((-p.y - 0.05) / 0.7).clamp(0.0, 1.0));
            [c.x, c.y, c.z, 1.0].map(|c| (c * 255.0) as u8)
        })
        .collect();
    Image::new(Extent3d { width: N as u32, height: N as u32, depth_or_array_layers: 1 }, TextureDimension::D2, cores, TextureFormat::Rgba8UnormSrgb, RenderAssetUsages::RENDER_WORLD)
}

fn prepara(mut cmd: Commands, racas: Res<Racas>, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>, mut binds: ResMut<Assets<SkinnedMeshInverseBindposes>>, mut imagens: ResMut<Assets<Image>>) {
    let couros = racas.felugem.iter().enumerate().flat_map(|(i, r)| {
        let (o, s) = (ossos(r), i as f32 * 3.3);
        // pelo curto precisa de mais fios para cobrir a mesma pele
        let cheio = (1.0 / r.pelo).clamp(0.7, 1.7);
        [(corpo(r, &o), [34000.0 * cheio, 0.165, 0.2 + s]), (cabeca(r, &o), [62000.0 * cheio, 0.27, 0.4 + s]), (queixo(r, &o), [62000.0, 0.27, 0.6 + s]), (perna(r), [36000.0 * cheio, 0.22, 0.8 + s])]
    });
    let mut m = curte(&mut malhas, couros.collect());
    let mut proxima = || m.next().expect("quatro couros por raça");
    let feitos = racas.felugem.iter().map(|r| Feito { corpo: proxima(), cabeca: proxima(), queixo: proxima(), perna: proxima(), bind: binds.add(descanso(&ossos(r))) }).collect();
    let esfera = |r: f32| Sphere::new(r).mesh().ico(4).unwrap();
    let olhos = IRIS
        .iter()
        .map(|(_, a, b)| {
            let t = imagens.add(iris(Vec3::from_array(*a), Vec3::from_array(*b)));
            // o olho guarda um pouco de luz: no escuro do templo, é a primeira coisa que se vê do bando
            mats.add(StandardMaterial { base_color_texture: Some(t.clone()), emissive: LinearRgba::rgb(0.36, 0.36, 0.36), emissive_texture: Some(t), perceptual_roughness: 0.10, ..default() })
        })
        .collect();
    let mut liso = |r: f32, g: f32, b: f32, aspero: f32| mats.add(StandardMaterial { base_color: Color::srgb(r, g, b), perceptual_roughness: aspero, cull_mode: None, double_sided: true, ..default() });
    cmd.insert_resource(Pecas {
        racas: feitos,
        bind: binds.add(descanso(&ossos_da_perna())),
        // tudo do olho tem raio 1: cada raça escala o seu
        olho: malhas.add({
            let m = esfera(1.0);
            let uv: Vec<[f32; 2]> = m.attribute(Mesh::ATTRIBUTE_POSITION).unwrap().as_float3().unwrap().iter().map(|p| [0.5 + p[0] / 1.86, 0.5 - p[1] / 1.86]).collect();
            m.with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, uv)
        }),
        pupila: malhas.add(esfera(0.70)),
        brilho: malhas.add(esfera(0.13)),
        capuz: malhas.add(casca(1.045)),
        risco: malhas.add({
            // um arco deitado na superfície do olho
            let mut m = Molde::default();
            let n = 15;
            for i in 0..n {
                let k = i as f32 / (n - 1) as f32 * 2.0 - 1.0;
                let (az, el) = (k * 0.98, -0.42 * (k * PI * 0.5).cos() - 0.04);
                let d = |el: f32| Vec3::new(az.sin() * el.cos(), el.sin(), az.cos() * el.cos());
                let grosso = 0.080 * (1.15 - k.abs());
                m.v(d(el - grosso) * 1.085, d(el), 1.0);
                m.v(d(el + grosso) * 1.085, d(el), 1.0);
                if i > 0 {
                    let j = i as u32 * 2;
                    m.idx.extend([j - 2, j, j - 1, j, j + 1, j - 1]);
                }
            }
            m.malha()
        }),
        nariz: malhas.add(nariz()),
        // deitada em Z, com a base na origem, curva para baixo
        lingua: malhas.add({
            let mut m = Molde::default().torno(&[(0.0, 0.0090), (0.09, 0.0135), (0.150, 0.0140), (0.168, 0.009), (0.175, 0.002)], 9, 1.0);
            for v in [&mut m.pos, &mut m.nor] {
                v.iter_mut().for_each(|p| *p = [p[0], p[2] * 0.30, p[1]]);
            }
            // língua é mole: sai reta e cai na ponta
            m.pos.iter_mut().for_each(|p| p[1] -= 2.1 * p[2] * p[2]);
            // trocar dois eixos vira a malha do avesso
            m.idx.chunks_exact_mut(3).for_each(|t| t.swap(1, 2));
            m.malha()
        }),
        iris: olhos,
        preto: liso(0.015, 0.015, 0.02, 0.06),
        couro: liso(0.20, 0.10, 0.10, 0.38),
        rosa: liso(0.80, 0.30, 0.33, 0.30),
        luz: mats.add(StandardMaterial { base_color: Color::WHITE, unlit: true, ..default() }),
    });
}

fn poe<M: Material>(cmd: &mut Commands, malha: &Handle<Mesh>, mat: &Handle<M>, onde: Transform, pai: Entity) -> Entity {
    cmd.spawn((Mesh3d(malha.clone()), MeshMaterial3d(mat.clone()), onde, ChildOf(pai), NotShadowCaster)).id()
}

/// Dá corpo a quem acabou de nascer.
fn monta(mut cmd: Commands, pecas: Res<Pecas>, racas: Res<Racas>, mut seres: ResMut<Assets<Ser>>, q: Query<(Entity, &Bicho, &Transform), Without<Esqueleto>>) {
    for (e, b, t) in &q {
        let s = |k: f32| acaso(b.nasceu * 1.17 + k);
        let (r, f) = (&racas.felugem[b.raca], &pecas.racas[b.raca]);
        let pelo = seres.add(pelo(StandardMaterial { base_color: Color::srgb(0.2, 0.19, 0.2), perceptual_roughness: 0.95, reflectance: 0.25, ..default() }));
        let base = ossos(r);
        let osso = arma(&mut cmd, e, &base);
        for m in [&f.corpo, &f.cabeca, &f.queixo] {
            cmd.spawn((pele(m, f.bind.clone(), osso.clone(), 1.0), MeshMaterial3d(pelo.clone()), ChildOf(e)));
        }
        let cabeca = osso[CABECA];
        let cor = |k: f32| IRIS.iter().position(|x| x.0 == r.iris[(s(k) * r.iris.len() as f32) as usize % r.iris.len()]).unwrap_or(0);
        // de vez em quando nasce um com um olho de cada cor
        let cores = [cor(0.6), if s(0.8) > 0.88 { (cor(0.6) + 1) % 4 } else { cor(0.6) }];
        let no_olho = |i: usize| {
            let (p, g, raio) = olho(r, i as f32 * 2.0 - 1.0);
            Transform::from_translation(p).with_rotation(g).with_scale(Vec3::splat(raio))
        };
        let olhos = [0, 1].map(|i| poe(&mut cmd, &pecas.olho, &pecas.iris[cores[i]], no_olho(i), cabeca));
        let pupilas = [0, 1].map(|i| poe(&mut cmd, &pecas.pupila, &pecas.preto, Transform::default(), olhos[i]));
        let capuzes = [0, 1].map(|i| poe(&mut cmd, &pecas.capuz, &pelo, no_olho(i), cabeca));
        let riscos = [0, 1].map(|i| poe(&mut cmd, &pecas.risco, &pecas.preto, no_olho(i), cabeca));
        let brilhos = [0, 1].map(|i| {
            // o reflexo não acompanha a pupila: fica sempre do mesmo lado, como luz de janela
            [(Vec3::new(0.30, 0.40, 0.88), 1.0), (Vec3::new(-0.34, -0.30, 0.90), 0.45)].map(|(d, tam)| {
                let x = no_olho(i);
                poe(&mut cmd, &pecas.brilho, &pecas.luz, Transform::from_translation(x.transform_point(d.normalize() * 0.985)).with_scale(x.scale * tam), cabeca)
            })
        });
        let k = r.cabeca;
        // focinho comprido termina num nariz menor
        poe(&mut cmd, &pecas.nariz, &pecas.couro, Transform::from_translation(Vec3::new(0.0, -0.0120, ponta(r) + 0.0088) * k).with_rotation(Quat::from_rotation_x(-0.30)).with_scale(Vec3::new(0.0098, 0.0092, 0.0085) * k), cabeca);
        let lingua = poe(&mut cmd, &pecas.lingua, &pecas.rosa, Transform::from_translation(boca(r)).with_scale(Vec3::splat(0.01)), cabeca);
        let pernas = std::array::from_fn(|_| {
            let o: [Entity; 3] = std::array::from_fn(|_| cmd.spawn((Transform::default(), Visibility::default(), ChildOf(e))).id());
            cmd.spawn((pele(&f.perna, pecas.bind.clone(), o.to_vec(), 1.0), MeshMaterial3d(pelo.clone()), ChildOf(e)));
            o
        });
        // quem morreu no mesmo quadro em que nasceu não precisa de corpo
        cmd.entity(e).try_insert((
            crate::aparencia::Propria,
            Esqueleto {
                ossos: osso,
                base: base.iter().map(|o| o.onde).collect(),
                olhos,
                pupilas,
                capuzes,
                riscos,
                brilhos,
                lingua,
                pernas,
                pelo,
                patas: std::array::from_fn(|i| Passada::em(t.transform_point(casa(r, i, 1.0)))),
                passo: s(0.9),
                vel: Vec3::ZERO,
                altura: Mola { x: em_pe(r), v: 0.0 },
                tomba: Mola::default(),
                empina: Mola::default(),
                inclina: Mola::default(),
                curva: Mola::default(),
                desce: Mola::default(),
                orelha: Mola::default(),
                abana: Mola::default(),
                aperta: Mola { x: 1.0, v: 0.0 },
                arrepia: Mola { x: 1.0, v: 0.0 },
                ergue: Mola::default(),
                nuca: Quat::IDENTITY,
                rabo: [Quat::IDENTITY; GOMOS],
                parado: 0.0,
                pisca: 2.0 * s(0.6),
                pesa: [0.0; 2],
                boca: 0.0,
                soluco: 1.0,
                lambia: false,
                olhar: Vec2::ZERO,
                cor: Vec3::splat(0.05),
                antes: (t.translation, b.frente),
                perna: r.perna * (0.96 + 0.08 * s(0.3)),
                raca: r.clone(),
            },
        ));
    }
}

/// De onde a língua sai, no espaço da cabeça.
fn boca(r: &Felino) -> Vec3 {
    Vec3::new(0.0, -0.0355, ponta(r) - 0.016) * r.cabeca
}

/// Lugar da pata em repouso, no espaço do bicho. 0-2 esquerda, 3-5 direita, da frente para trás.
fn casa(r: &Felino, i: usize, abre: f32) -> Vec3 {
    let l = if i < 3 { -1.0 } else { 1.0 };
    let f = 1.0 - (i % 3) as f32;
    Vec3::new(l * (0.036 + 0.036 * r.corpo) * abre, 0.0, f * 0.104 * r.comprido * abre + 0.005)
}

/// Onde a pata sai do corpo, em relação ao osso em que ela se prende.
fn quadril(r: &Felino, i: usize) -> Vec3 {
    let l = if i < 3 { -1.0 } else { 1.0 };
    Vec3::new(l * 0.045 * r.corpo, -0.020, [0.014, 0.0, -0.010][i % 3])
}

/// Em que parte da volta a pata `i` pisa. Devagar: uma onda de trás para a frente. Trote: três de cada vez. Correndo: um par
/// atrás do outro. As contas são contínuas de uma para a outra, então trocar de andadura não embaralha as pernas.
fn pisa(i: usize, trota: f32, corre: f32) -> f32 {
    let (par, direita) = (2 - i % 3, i >= 3);
    let lento = par as f32 * 0.32 + if direita { 0.5 } else { 0.0 };
    let trote = par as f32 * 0.5 + if direita { 0.5 } else { 0.0 };
    let galope = if direita { [0.06, 1.39, 1.72] } else { [0.0, 0.33, 0.66] }[par];
    lento + (trote - lento) * trota + (galope - trote) * corre
}

#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn move_corpo(tempo: Res<Time>, mut q: Query<(&Bicho, &Materia, &Transform, &Andador, &mut Esqueleto)>, mut pecas: Query<&mut Transform, Without<Bicho>>, mut mostra: Query<&mut Visibility, Without<Bicho>>, mut voz: MessageWriter<Voz>) {
    let dt = tempo.delta_secs();
    if dt == 0.0 {
        return;
    }
    let agora = tempo.elapsed_secs();
    for (b, m, t, a, mut e) in &mut q {
        let e = &mut *e;
        let r = &e.raca;
        let s = agora + b.semente;
        let andou = t.translation - e.antes.0;
        // foi posto em outro lugar de uma vez: as patas vão junto
        let teleporte = andou.length() > 0.8;
        if teleporte {
            e.patas = std::array::from_fn(|i| Passada::em(t.transform_point(casa(r, i, 1.0))));
        }
        let virou = e.antes.1.cross(b.frente).y.clamp(-0.5, 0.5) / dt;
        e.antes = (t.translation, b.frente);
        e.vel = e.vel.lerp(if teleporte { Vec3::ZERO } else { andou.with_y(0.0) / dt }, 1.0 - (-18.0 * dt).exp());
        let sobe = if teleporte { 0.0 } else { andou.y / dt };
        let rapidez = e.vel.length();
        let deitado = matches!(b.acao, Acao::Dorme(_)) && b.desde > 12.0;
        let tombado = b.acao == Acao::Tomba && b.desde > 0.15;
        let no_ar = b.acao == Acao::Voa;
        let lambe = b.olhar.is_some() && rapidez < 0.35 && matches!(b.acao, Acao::Come(_) | Acao::Lambe(_));
        let se_lambe = b.acao == Acao::SeLambe;
        // no banho a pata sobe, fica um tempo na boca e desce
        let banho = degrau(0.0, 0.35, (s * 0.8).sin().abs());
        let carinho = b.acao == Acao::Carinho;
        // a natureza aparece no corpo antes de aparecer no que ele faz
        let j = b.jeito;
        let bufa = matches!(b.acao, Acao::Bufa(_));
        let espreita = matches!(b.acao, Acao::Brinca(_)) && b.fase > 0.0 && b.fase < ESPREITA;
        let cheira = matches!(b.acao, Acao::Xereta(_)) && b.fase > 0.0;
        // passando perto do que já o queimou, até o valente se encolhe
        let medroso = ((0.5 - j.coragem).max(0.0) * 2.0 * (1.0 - b.apego.max(0.0))).max((b.aflito * 1.6).min(1.0));
        let bebado = b.bebado.min(1.8);
        let tam = b.tamanho * (0.75 + 0.25 * m.resta);
        let pe = em_pe(r);

        // ---- andadura
        let (trota, corre) = (degrau(1.0, 1.7, rapidez), degrau(2.6, 4.2, rapidez));
        let ciclo = (0.105 + 0.15 * rapidez) * (0.45 + 0.55 * tam * e.perna);
        let apoio = 0.68 - 0.18 * trota - 0.18 * corre;
        let parado = rapidez <= 0.08;
        if !parado {
            e.passo = (e.passo + rapidez * dt / ciclo).rem_euclid(1000.0);
        }
        // cada par de patas afunda o corpo quando está no meio do apoio: correndo, isso vira uma onda que atravessa as costas
        let fundo = |par: usize| -(TAU * (e.passo - pisa(par, trota, corre) - 0.03 - apoio * 0.5)).cos();
        let onda = [0, 1, 2].map(|p| fundo(p) * 0.021 * corre + (TAU * 2.0 * e.passo + p as f32).sin() * (0.0025 + 0.003 * trota) * (1.0 - corre) * (rapidez / 0.6).min(1.0));
        // e devagar o corpo serpenteia de lado, atrás das patas
        let cobra = [0, 1, 2].map(|p| (TAU * (e.passo - pisa(p, trota, corre))).sin() * 0.0065 * (1.0 - corre) * (rapidez / 0.6).min(1.0));

        // bufando, as costas viram um arco; antes do pulo, a garupa rebola
        let onda = [onda[0], onda[1] + if bufa { 0.034 * degrau(0.0, 0.25, b.desde) } else { 0.0 }, onda[2]];
        let cobra = [cobra[0], cobra[1], cobra[2] + if espreita { 0.013 * (s * 21.0).sin() } else { 0.0 }];

        // corpo: altura, inclinação e o aperto de quem pousa ou se encolhe
        e.soluco -= dt * if bebado > 0.6 { 1.0 } else { 0.0 };
        if e.soluco < 0.0 {
            e.soluco = 1.6 + 2.6 * acaso(s * 0.37);
            e.altura.v += 1.5;
            voz.write(Voz { qual: "soluco", onde: t.translation, volume: 0.55 });
        }
        let respira = (s * if deitado { 1.5 } else { 3.2 }).sin();
        e.parado = if rapidez < 0.10 { e.parado + dt } else { 0.0 };
        // o preguiçoso nem senta: esparrama
        let folga = e.parado > 3.5 && j.preguica > 0.7 && matches!(b.acao, Acao::Passeia(_)) && b.susto < 0.2;
        let deitado = deitado || folga;
        let sentado = !folga && e.parado > 1.1 && matches!(b.acao, Acao::Passeia(_) | Acao::Segue | Acao::Carinho | Acao::SeLambe);
        let no_chao = b.olhar.is_some_and(|o| o.y < 0.1);
        let alvo = if deitado { 0.074 * r.corpo + 0.010 } else if tombado { 0.090 } else if sentado { pe - 0.044 } else if lambe && no_chao { pe - 0.030 } else if carinho { pe + 0.02 * (s * 5.0).sin() } else if espreita { pe - 0.048 } else if bufa { pe + 0.022 } else { pe - 0.030 * corre - 0.026 * medroso + 0.010 * (j.coragem - 0.5).max(0.0) };
        let y = e.altura.vai(alvo + respira * 0.003, 190.0, 16.0, dt);
        let bate = if no_ar { 1.18 } else { 1.0 - (sobe * 0.02).clamp(-0.2, 0.2) };
        let aperta = e.aperta.vai(if deitado { 0.82 } else { bate } + respira * 0.012, 260.0, 14.0, dt);
        let tomba = e.tomba.vai(if tombado { PI * 0.94 } else { 0.0 }, 70.0, 9.0, dt);
        let olha_baixo = b.olhar.map_or(0.0, |o| ((t.translation.y + y - o.y) / o.xz().distance(t.translation.xz()).max(0.25)).atan().clamp(-0.9, 0.7));
        let mergulha = if lambe { olha_baixo * 0.35 + 0.05 * (s * 13.0).sin() } else { olha_baixo * 0.25 };
        // espreitando, o peito vai ao chão e a garupa fica em cima
        let empina = e.empina.vai(mergulha + if espreita { 0.24 } else { 0.0 } - if sentado { 0.50 } else { 0.0 }, 120.0, 14.0, dt);
        let balanca = (s * 2.1).sin() * 0.26 * bebado + if carinho { 0.14 * (s * 3.0).sin() } else { 0.0 } - (virou * rapidez * 0.014).clamp(-0.28, 0.28);
        let inclina = e.inclina.vai(balanca, 60.0, 9.0, dt);
        let curva = e.curva.vai(if deitado { 0.95 } else if se_lambe { 0.30 * (s * 0.8).sin().signum() } else { (virou * 0.10).clamp(-0.5, 0.5) }, 90.0, 13.0, dt);
        let arrepio = e.arrepia.vai(1.0 + 0.24 * b.susto.max((m.arde || bufa) as i32 as f32), 300.0, 15.0, dt);
        let volta = t.rotation.inverse();

        // ---- espinha, no espaço do bicho. Cada osso é posto direto, sem herdar o aperto do vizinho
        let largo = arrepio / aperta.max(0.3).sqrt();
        let incha = Vec3::new(largo, aperta * arrepio, largo) * tam;
        let gira = Quat::from_rotation_z(tomba + inclina) * Quat::from_rotation_x(empina);
        let mut g = e.base.clone();
        let centro = Vec3::Y * pe;
        let passo_z = (e.base[PEITO].translation.z - e.base[LOMBO].translation.z).max(0.03);
        for (k, o) in [(1usize, LOMBO), (0, PEITO), (2, QUADRIL)] {
            let lado = [1.0, 0.0, -1.0][k];
            let vira = Quat::from_rotation_y(curva * 0.55 * lado);
            let p = vira * (e.base[o].translation - centro) + Vec3::new(cobra[k], onda[k], 0.0);
            // a inclinação de cada parte sai da própria onda
            let (sobe, ginga) = match k {
                0 => ((onda[0] - onda[1]) / passo_z, (cobra[0] - cobra[1]) / passo_z),
                1 => ((onda[0] - onda[2]) / (2.0 * passo_z), (cobra[0] - cobra[2]) / (2.0 * passo_z)),
                _ => ((onda[1] - onda[2]) / passo_z, (cobra[1] - cobra[2]) / passo_z),
            };
            let dobra = if sentado { [-0.28, 0.0, 0.22][k] } else { 0.0 };
            g[o] = Transform { translation: Vec3::Y * y * tam + gira * (p * incha), rotation: gira * vira * Quat::from_rotation_y(ginga) * Quat::from_rotation_x(dobra - sobe), scale: incha };
        }
        let segue = |pai: &Transform, i: usize, j: usize, r: Quat| Transform { translation: pai.translation + pai.rotation * ((e.base[j].translation - e.base[i].translation) * tam), rotation: pai.rotation * r, scale: Vec3::splat(tam) };

        // ---- cabeça: gira sozinha, fica no nível quando o corpo inclina, e vai atrás do que ele olha
        let mira = b.olhar.map_or(Vec2::new((s * 0.7).sin() * 0.5, 0.1), |o| {
            let l = volta * (o - t.translation - Vec3::Y * y * tam);
            Vec2::new(l.x / l.length().max(0.1), l.y / l.length().max(0.1))
        });
        e.olhar = e.olhar.lerp(mira.clamp_length_max(0.8), suave(9.0, dt));
        let lado = (s * 0.8).sin().signum();
        // no trote a cabeça compensa o balanço do corpo, como gato de verdade: os olhos ficam parados no ar
        let firme = -(onda[0] - onda[1]) / passo_z;
        let (vira, baixa, rola) = if se_lambe {
            (0.45 * lado, 0.42 + 0.16 * (s * 9.0).sin(), 0.35 * lado)
        } else if deitado {
            (0.35, 0.45, 0.25)
        } else if tombado {
            (0.3 * (s * 0.9).sin(), -0.3, 0.3)
        } else if lambe {
            (e.olhar.x * 0.5, 0.16 + 0.08 * (s * 13.0).sin(), 0.0)
        } else {
            // cafuné: empurra a cabeça para cima, contra a mão
            (e.olhar.x * 1.0, -empina * 0.85 - e.olhar.y * 0.6 - firme - if carinho { 0.25 } else { 0.0 } + if sentado { 0.24 } else { 0.0 } + 0.30 * medroso - 0.16 * (j.coragem - 0.5).max(0.0) * 2.0, if carinho { 0.35 * (s * 2.6).sin() } else if cheira { 0.38 * (s * 1.9).sin().signum() } else { 0.16 * bebado * (s * 1.7).sin() })
        };
        let quer = Quat::from_rotation_y(vira) * Quat::from_rotation_x(baixa) * Quat::from_rotation_z(rola);
        e.nuca = e.nuca.slerp(quer, suave(12.0, dt));
        // o pescoço desce para lamber o chão, e estica para a frente na corrida
        let desce = e.desce.vai(if lambe && no_chao { 0.85 } else if cheira && no_chao { 0.62 + 0.06 * (s * 11.0).sin() } else if espreita { 0.55 } else if deitado { 1.15 } else { 0.30 * trota + 0.35 * corre }, 80.0, 13.0, dt);
        let meio = Quat::IDENTITY.slerp(e.nuca, 0.45) * Quat::from_rotation_x(desce);
        g[PESCOCO] = segue(&g[PEITO], PEITO, PESCOCO, meio);
        g[CABECA] = segue(&g[PESCOCO], PESCOCO, CABECA, Quat::IDENTITY);
        g[CABECA].rotation = g[PEITO].rotation * e.nuca;

        // ---- olhos
        e.pisca -= dt;
        if e.pisca < -0.13 {
            e.pisca = 1.5 + 4.0 * acaso(s * 0.71);
        }
        let dorme = matches!(b.acao, Acao::Dorme(_)) && b.desde > 12.0;
        let fechado = dorme || carinho && b.desde > 0.5 || se_lambe && (s * 1.3).sin() > 0.0;
        for i in 0..2 {
            let l = i as f32 * 2.0 - 1.0;
            let (_, g0, raio) = olho(r, l);
            // bêbado, cada olho vai para um lado
            let vesgo = Vec2::new(-l * 0.35, 0.25 * l * (s * 1.1).sin()) * (bebado * 0.7).min(1.0);
            let o = (e.olhar * 0.8 + vesgo).clamp_length_max(0.75);
            if let Ok(mut x) = pecas.get_mut(e.olhos[i]) {
                x.rotation = g0 * Quat::from_rotation_y(o.x * 0.55) * Quat::from_rotation_x(-o.y * 0.42);
            }
            if let Ok(mut x) = pecas.get_mut(e.pupilas[i]) {
                // fenda de gato: abre com medo ou interesse
                let larga = 0.30 + if espreita { 0.45 } else { 0.0 } + 0.60 * b.susto + 0.30 * (b.olhar.is_some() as i32 as f32) + 0.2 * (bebado * 0.7).min(1.0);
                x.scale = Vec3::new(larga.min(1.0), 1.0, 1.0);
                x.translation = Vec3::Z * 0.345;
            }
            // assustado arregala; bêbado, pesa; na corrida, aperta contra o vento
            let quer = if fechado || e.pisca < 0.0 { 1.0 } else { (0.10 + 0.36 * (bebado * 0.7).min(1.0) + 0.10 * corre - 0.30 * b.susto + 0.50 * (j.preguica - 0.5).max(0.0) + 0.45 * (0.5 - j.grude).max(0.0) + if folga { 0.25 } else { 0.0 } + if bufa { 0.10 } else { 0.0 } - if espreita || cheira { 0.15 } else { 0.0 }).clamp(-0.1, 0.7) };
            e.pesa[i] += (quer - e.pesa[i]) * suave(30.0, dt);
            if let Ok(mut x) = pecas.get_mut(e.capuzes[i]) {
                x.rotation = g0 * Quat::from_rotation_z(l * 0.15) * Quat::from_rotation_x(-1.02 + 1.75 * e.pesa[i]);
                x.scale = Vec3::splat(raio);
            }
            if let Ok(mut x) = mostra.get_mut(e.riscos[i]) {
                x.set_if_neq(if fechado && e.pesa[i] > 0.8 { Visibility::Inherited } else { Visibility::Hidden });
            }
            // pálpebra no meio do olho já apaga o reflexo
            for (k, limite) in [0.42, 0.75].into_iter().enumerate() {
                if let Ok(mut x) = mostra.get_mut(e.brilhos[i][k]) {
                    x.set_if_neq(if e.pesa[i] < limite { Visibility::Inherited } else { Visibility::Hidden });
                }
            }
            // dormindo o arco é para baixo; no cafuné, para cima
            if let Ok(mut x) = pecas.get_mut(e.riscos[i]) {
                x.rotation = g0 * if carinho { Quat::from_rotation_x(0.32) * Quat::from_rotation_z(PI) } else { Quat::IDENTITY };
            }
        }

        // ---- orelhas: murcham de sono, bebida ou medo, e deitam na corrida
        let murcha = if dorme || bebado > 0.7 { 0.9 } else { 0.0 } + b.susto * 1.0 + 0.55 * corre + 0.45 * medroso + if bufa { 1.1 } else { 0.0 };
        let o = e.orelha.vai(murcha + (s * 9.0).sin().powi(20) * 0.4, 150.0, 11.0, dt);
        for i in 0..2 {
            let l = i as f32 * 2.0 - 1.0;
            g[ORELHA + i] = segue(&g[CABECA], CABECA, ORELHA + i, Quat::from_rotation_z(-l * o * 0.62) * Quat::from_rotation_y(l * o * 0.25) * Quat::from_rotation_x(-o * 0.55));
        }

        // ---- rabo: em pé quando gosta de quem está perto, atrás quando anda, em volta do corpo quando dorme
        let feliz = b.apego.max(0.0) * matches!(b.acao, Acao::Segue | Acao::Carinho | Acao::Lambe(_)) as i32 as f32;
        // o arteiro não para o rabo; o rabugento chicoteia devagar e largo
        let (vivo, bravo) = ((j.arte - 0.5).max(0.0) * 2.0, (0.5 - j.grude).max(0.0) * 2.0);
        let abana = e.abana.vai((s * (2.2 + 9.0 * feliz + 2.5 * vivo)).sin() * (0.16 + 0.4 * feliz + 0.10 * vivo + 0.26 * bravo * (s * 0.6).sin().max(0.0)) - inclina * 0.8 - curva * 0.3, 90.0, 9.0, dt);
        let ergue = e.ergue.vai(if deitado { 0.0 } else if feliz > 0.2 || b.susto > 0.4 || bufa { 1.0 } else if espreita { 0.05 } else { (0.35 + 0.10 * corre + 0.45 * (j.coragem - 0.5) + 0.20 * vivo).max(0.0) }, 60.0, 11.0, dt);
        let grosso = 1.0 + 1.1 * b.susto.max(bufa as i32 as f32);
        let comp = GOMO * r.rabo * tam;
        let (mut raiz, mut rot) = (g[QUADRIL].translation + g[QUADRIL].rotation * ((e.base[RABO].translation - e.base[QUADRIL].translation) * tam), g[QUADRIL].rotation);
        for i in 0..GOMOS {
            // na corrida a onda das costas continua pelo rabo
            let sai = (TAU * (e.passo - 0.12 * i as f32)).sin() * 0.22 * corre;
            let onda = abana * 0.55 + 0.10 * (s * 2.6 - i as f32 * 0.7).sin();
            let (cima, lado) = if deitado { (if i == 0 { -1.62 } else { 0.0 }, 0.55) } else if i == 0 { (-1.55 + 1.25 * ergue - empina + sai, onda) } else { (0.24 - 0.20 * ergue + if i > 3 { 0.18 } else { 0.0 } + sai, onda) };
            e.rabo[i] = e.rabo[i].slerp(Quat::from_rotation_z(lado) * Quat::from_rotation_x(cima), suave(12.0, dt));
            rot *= e.rabo[i];
            // deitado, o rabo encosta no chão em vez de atravessar
            raiz.y = raiz.y.max(0.022 * tam);
            g[RABO + i] = Transform { translation: raiz, rotation: rot, scale: Vec3::new(grosso, 1.0, grosso) * tam };
            raiz += rot * Vec3::Y * comp;
        }

        // ---- boca e língua: estica, passa e recolhe
        {
            let vai = (s * if se_lambe { 9.0 } else { 13.0 }).sin();
            // uma lambida, um som: na hora em que a língua chega
            let toca = (lambe || se_lambe && banho > 0.8) && vai > 0.8;
            if toca && !e.lambia {
                voz.write(Voz { qual: "lambida", onde: t.translation, volume: 0.22 });
            }
            e.lambia = toca;
            // boca: fechada é um risco; abre para lamber, no susto e no soluço
            // o guloso lambe os beiços à toa
            let beico = if j.gula > 0.7 && !dorme && !bufa { degrau(0.93, 0.97, (s * 0.9).sin()) } else { 0.0 };
            let abre = if lambe || se_lambe { 0.55 } else if bufa { 0.95 } else if beico > 0.1 { 0.25 } else { 0.9 * b.susto.min(1.0) + if e.altura.v > 0.6 && bebado > 0.6 { 0.6 } else { 0.0 } };
            e.boca += (abre - e.boca) * suave(18.0, dt);
            g[QUEIXO] = segue(&g[CABECA], CABECA, QUEIXO, Quat::from_rotation_x(e.boca * 0.75));
            let fora = if lambe { 0.62 + 0.38 * vai } else if se_lambe { (0.62 + 0.38 * vai) * banho } else if tombado { 0.55 } else if bebado > 0.8 { 0.35 } else { 0.24 * beico };
            // aponta para o que está lambendo e estica até lá
            let mut mira = if tombado { Vec3::new(0.7, -0.2, 0.6) } else if se_lambe { Vec3::new(0.0, -0.1, 1.0) } else { Vec3::new(0.0, -0.4, 0.9) };
            let mut alcance = if se_lambe { 0.42 } else if tombado { 0.7 } else { 0.8 };
            if let Some(o) = b.olhar.filter(|_| lambe) {
                let l = g[CABECA].compute_affine().inverse().transform_point3(volta * (o - t.translation)) - boca(r);
                // a curva come um pedaço da altura: mira um pouco acima
                (mira, alcance) = (l + Vec3::new(0.0, 0.035 * vai + 0.30 * l.length(), 0.0), (l.length() / 0.175).clamp(0.40, 1.5));
            }
            if let Ok(mut x) = pecas.get_mut(e.lingua) {
                let k = x.scale.z + (fora * alcance - x.scale.z) * suave(26.0, dt);
                let g = k.min(1.0).sqrt().max(0.01);
                x.scale = Vec3::new(g, g, k.max(0.01));
                x.rotation = x.rotation.slerp(Quat::from_rotation_arc(Vec3::Z, mira.normalize_or(Vec3::Z)), suave(20.0, dt));
            }
            // língua recolhida não aparece pela fresta da boca
            if let Ok(mut x) = mostra.get_mut(e.lingua) {
                x.set_if_neq(if fora > 0.0 || e.boca > 0.1 { Visibility::Inherited } else { Visibility::Hidden });
            }
        }

        // ---- patas
        let abre = if deitado { 0.62 } else if lambe { 1.10 } else { 1.0 } * (0.55 + 0.45 * tam);
        let solta = no_ar || tombado || tomba.abs() > 0.8 || !a.no_chao && t.translation.y > 0.06;
        let ritmo = Ritmo { vel: e.vel, ciclo, apoio, chao: t.translation.y, folga: 0.050 * (0.5 + 0.5 * tam), ajeita: 0.15, dt };
        // parado, só uma pata por vez se ajeita
        let mut livre = !e.patas.iter().any(|p| p.solto > 0.0);
        let grossa = e.perna * tam;
        let (l1, l2) = (COXA * grossa, CANELA * grossa);
        for i in 0..6 {
            let anca = &g[ANCA[i % 3]];
            let sai = quadril(r, i);
            let h = anca.translation + anca.rotation * (sai * tam);
            let p = &mut e.patas[i];
            let mut dedo = 0.0;
            let f = if solta {
                // no ar ou de barriga para cima: as patas pedalam
                let q = s * 9.0 + i as f32 * 1.7;
                let f = h + anca.rotation * Vec3::new(sai.x * 0.4, -0.13 + 0.03 * q.sin(), 0.05 * q.cos()) * grossa;
                *p = Passada { no_ar: true, ..Passada::em(t.transform_point(f)) };
                f
            } else if se_lambe && sentado && i == if lado < 0.0 { 0 } else { 3 } {
                // banho: a pata da frente sobe até a boca e vai de encontro à língua. Levanta devagar e volta ao chão pelo ajuste normal
                let k = banho;
                let boca = g[CABECA].transform_point(boca(r) + Vec3::new(0.0, -0.030, 0.050 + 0.014 * (s * 9.0).cos()));
                let f = (volta * (p.chao - t.translation) + Vec3::Y * SOLA * grossa).lerp(boca, k);
                p.no_ar = true;
                dedo = 1.1 * k;
                f
            } else {
                let fase = (e.passo - pisa(i, trota, corre)).rem_euclid(1.0);
                // bêbado não acerta o lugar: cada passo cai num canto
                let conta = (e.passo - pisa(i, trota, corre)).floor();
                let torto = Vec3::new(acaso(conta * 1.7 + i as f32) - 0.5, 0.0, acaso(conta * 2.3 + i as f32) - 0.5) * 0.10 * bebado;
                let lar = t.translation + t.rotation * casa(r, i, abre) + torto;
                let (onde, voo) = p.anda(lar, fase, parado, livre, &ritmo);
                livre &= p.solto <= 0.0;
                // a do meio sobe menos: alta demais, o joelho passa das costas e vira aranha
                let alto = if voo < 0.0 { 0.030 } else { (0.026 + 0.018 * rapidez.min(5.0)) * [1.0, 0.65, 1.0][i % 3] };
                let arco = (voo.abs() * PI).sin();
                // a sola fica abaixo do tornozelo
                let f = volta * (onde - t.translation) + Vec3::Y * (SOLA * grossa + arco * alto * grossa);
                // no chão a pata é chata, e o calcanhar sobe quando o corpo passa dela
                dedo = if voo != 0.0 { arco * (0.6 + 0.5 * corre) } else { ((h.z - f.z) * 3.0).clamp(0.0, 0.6) };
                f
            };
            // cotovelo para trás na frente, joelho para a frente atrás: é isso que lê como gato
            let frente = [-1.0, 0.7, 1.0][i % 3];
            let fora = if solta { anca.rotation * Vec3::new(sai.x * 5.0, 0.5, frente) } else { Vec3::new(sai.x * 4.5, 0.2, frente) };
            let (j, f) = joelho(h, f, l1, l2, fora);
            let de_lado = if solta { anca.rotation * Vec3::NEG_X } else { Vec3::NEG_X };
            let pata = if solta { anca.rotation * Quat::from_rotation_x(0.9) } else { Quat::from_rotation_x(dedo) } * Quat::from_rotation_x(PI) * Quat::from_rotation_y(PI);
            let ossos = [comprido(h, j, de_lado), comprido(j, f, de_lado), Transform::from_translation(f).with_rotation(pata)];
            for (o, x) in e.pernas[i].iter().zip(ossos) {
                if let Ok(mut y) = pecas.get_mut(*o) {
                    *y = x.with_scale(Vec3::splat(grossa));
                }
            }
        }
        for (o, x) in e.ossos.iter().zip(&g) {
            if let Ok(mut y) = pecas.get_mut(*o) {
                *y = *x;
            }
        }
    }
}

/// A cor diz o que ele tem dentro e fora: cinza-claro é fome, preto é barriga cheia de fuligem, e o que molha o pelo tinge.
fn pinta(tempo: Res<Time>, regras: Res<Regras>, mut q: Query<(&Bicho, &Materia, &mut Esqueleto)>, mut seres: ResMut<Assets<Ser>>, mut espera: Local<f32>) {
    *espera -= tempo.delta_secs();
    if *espera > 0.0 {
        return;
    }
    *espera = 0.1;
    let (faminto, cheio) = (Vec3::new(0.092, 0.080, 0.088), Vec3::new(0.011, 0.009, 0.016));
    for (b, m, mut e) in &mut q {
        let base = faminto.lerp(cheio, b.barriga.powf(0.6)) * Vec3::from_array(e.raca.tom);
        let (mut soma, mut peso, mut liquido) = (Vec3::ZERO, 0.0, 0.0);
        for (s, q) in regras.substancias.iter().zip(m.cobre) {
            soma += Vec3::from_array(s.tinge) * q;
            peso += q;
            liquido += if s.nome == "fuligem" { 0.0 } else { q };
        }
        let quanto = (peso / m.cabe() * 1.6).min(0.88);
        let mut quer = if peso > 1e-5 { base.lerp(soma / peso, quanto) } else { base };
        // chamuscado fica da cor de carvão velho
        quer = quer.lerp(Vec3::new(0.10, 0.055, 0.045), (1.0 - m.resta) * 0.8);
        if e.cor.distance(quer) < 0.004 {
            continue;
        }
        e.cor = e.cor.lerp(quer, 0.35);
        let Some(mut x) = seres.get_mut(&e.pelo) else { continue };
        let x = &mut x.base;
        x.base_color = Color::linear_rgb(e.cor.x, e.cor.y, e.cor.z);
        x.perceptual_roughness = 0.95 - 0.65 * (liquido / m.cabe() * 1.6).min(1.0);
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    /// Correndo, sempre há um par no chão e os três nunca pisam juntos: é uma roda, não um pulo.
    #[test]
    fn correndo_os_pares_batem_em_sequencia() {
        for k in 0..100 {
            let passo = k as f32 / 100.0;
            let chao = |i: usize| (passo - pisa(i, 1.0, 1.0)).rem_euclid(1.0) < 0.36;
            let pares = (0..3).filter(|&p| chao(p) || chao(p + 3)).count();
            assert!((1..=2).contains(&pares), "{passo}: {pares}");
        }
    }

    /// Devagar, a pata do meio só sai depois que a de trás pisou: a onda anda para a frente.
    #[test]
    fn devagar_a_onda_vem_de_tras() {
        let sai = |i: usize| pisa(i, 0.0, 0.0) + 0.68;
        assert!(sai(1) - 1.0 >= pisa(2, 0.0, 0.0) - 1e-3 && sai(0) - 1.0 >= pisa(1, 0.0, 0.0) - 1e-3);
    }

    #[test]
    fn toda_raca_tem_pele_e_olho_dentro_da_cabeca() {
        for r in &Racas::carrega().felugem {
            let o = ossos(r);
            assert_eq!(o.len(), RABO + GOMOS);
            assert!(r.iris.iter().all(|i| IRIS.iter().any(|x| x.0 == i)), "{}: cor de olho que não existe", r.id);
            let (p, _, raio) = olho(r, 1.0);
            assert!(p.x > raio * 0.85, "{}: os olhos se atravessam", r.id);
        }
    }

    #[test]
    fn a_perna_nunca_estica_nem_encolhe() {
        for i in 0..200 {
            let s = |k: f32| acaso(i as f32 + k) * 0.6 - 0.3;
            let (a, b) = (Vec3::new(s(0.1), 0.25, s(0.2)), Vec3::new(s(0.3), 0.0, s(0.4)));
            let (j, f) = joelho(a, b, COXA, CANELA, Vec3::Y);
            assert!((a.distance(j) - COXA).abs() < 1e-3 && (j.distance(f) - CANELA).abs() < 1e-3, "{a} {b} -> {j} {f}");
        }
    }
}
