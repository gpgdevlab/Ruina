//! O corpo do brasenho. Peito largo, quadril baixo, pescoço comprido e uma crina que é brasa de verdade: a cor dela sai da
//! temperatura que `materia.rs` calcula, então dá para ver de longe quem está aceso e quem a água apagou.
//!
//! Como no felugem, não há animação gravada. O passo sai do tanto que o corpo andou, e o resto são molas.
use std::f32::consts::{PI, TAU};

use bevy::asset::RenderAssetUsages;
use bevy::light::NotShadowCaster;
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureDimension, TextureFormat};

use crate::cena::acaso;
use crate::comando::Fase;
use crate::fisica::Andador;
use crate::inimigo::Inimigo;
use crate::materia::{Materia, Regras};
use crate::matilha::{Acao, Brasenho};
use crate::molde::{bola, deita, joelho, osso, Mola, Molde};

const COXA: f32 = 0.30;
const CANELA: f32 = 0.33;
/// altura do meio do tronco, em pé
const EM_PE: f32 = 0.60;
const PESCOCO: Vec3 = Vec3::new(0.0, 0.13, 0.30);
const GOMOS: usize = 5;
const GOMO: f32 = 0.105;
/// lâminas de brasa da nuca ao quadril
const CHAMAS: usize = 24;

#[derive(Resource)]
struct Pecas {
    peito: Handle<Mesh>,
    quadril: Handle<Mesh>,
    pescoco: Handle<Mesh>,
    cabeca: Handle<Mesh>,
    queixo: Handle<Mesh>,
    dentes: Handle<Mesh>,
    chifre: Handle<Mesh>,
    olho: Handle<Mesh>,
    chama: Handle<Mesh>,
    coxa: Handle<Mesh>,
    canela: Handle<Mesh>,
    gomo: Handle<Mesh>,
    osso: Handle<StandardMaterial>,
    degrade: Handle<Image>,
}

#[derive(Component)]
struct Esqueleto {
    tronco: Entity,
    quadril: Entity,
    pescoco: Entity,
    cabeca: Entity,
    queixo: Entity,
    /// (peça, pai dela no lombo, tamanho)
    chamas: [Entity; CHAMAS],
    rabo: [Entity; GOMOS],
    coxas: [Entity; 4],
    canelas: [Entity; 4],
    pelo: Handle<StandardMaterial>,
    brasa: Handle<StandardMaterial>,
    luz: Entity,
    /// voltas de passo já dadas
    passo: f32,
    altura: Mola,
    empina: Mola,
    tomba: Mola,
    baixa: Mola,
    abre: Mola,
    abana: Mola,
    antes: Vec3,
    calor: f32,
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, prepara).add_systems(Update, (monta, move_corpo, acende).chain().in_set(Fase::Mostrar));
}

fn prepara(mut cmd: Commands, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>, mut imagens: ResMut<Assets<Image>>) {
    // língua de brasa: chapa fina, torta para trás, com o miolo mais claro que a ponta
    let chama = {
        let mut m = Molde::default();
        for lado in [1.0f32, -1.0] {
            let n = 6;
            for i in 0..=n {
                let k = i as f32 / n as f32;
                let larg = 0.034 * (1.0 - k).powf(0.7) * (1.0 + 0.7 * (k * PI).sin());
                let meio = Vec3::new(0.0, k * 0.21, -0.17 * k * k);
                let claro = 1.0 - 0.72 * k;
                for (z, f) in [(-larg, 0.75), (0.0, 1.0), (larg, 0.75)] {
                    let grosso = if z == 0.0 { 0.014 * (1.0 - k) } else { 0.0 };
                    m.v(meio + Vec3::new(lado * grosso, 0.0, z), Vec3::new(lado, 0.2, z * 6.0), claro * f);
                }
                if i > 0 {
                    let b = m.pos.len() as u32 - 6;
                    for j in 0..2 {
                        let (p, q, r, s) = (b + j, b + j + 1, b + j + 3, b + j + 4);
                        m.idx.extend(if lado < 0.0 { [p, q, r, q, s, r] } else { [p, r, q, q, r, s] });
                    }
                }
            }
        }
        // o degradê vai pela altura da língua
        let uv: Vec<[f32; 2]> = m.pos.iter().map(|p| [0.5, p[1] / 0.21]).collect();
        m.malha().with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, uv)
    };
    // cabeça: focinho comprido e baixo, com a testa pesada em cima dos olhos
    let cabeca = {
        let mut m = Molde::default().torno(&[(-0.10, 0.002), (-0.09, 0.070), (-0.02, 0.092), (0.06, 0.080), (0.12, 0.056), (0.21, 0.040), (0.255, 0.036), (0.280, 0.022), (0.286, 0.002)], 12, 0.62);
        for v in [&mut m.pos, &mut m.nor] {
            v.iter_mut().for_each(|p| *p = [p[0], p[2] * 0.86, p[1]]);
        }
        // a mandíbula sai de baixo: corta a barriga do focinho reta
        m.pos.iter_mut().filter(|p| p[2] > 0.05 && p[1] < -0.012).for_each(|p| p[1] = -0.012);
        m.idx.chunks_exact_mut(3).for_each(|t| t.swap(1, 2));
        for i in 0..150 {
            let s = |k: f32| acaso(i as f32 * 1.71 + k);
            let g = s(0.1) * TAU;
            let n = Vec3::new(g.cos(), g.sin().abs() * 0.9 - 0.15, 0.0).normalize();
            let z = -0.09 + 0.17 * s(0.2);
            m.tufo(Vec3::new(n.x * 0.080, n.y * 0.068, z), n, Vec3::new(0.0, -0.1, -1.0), 0.045 + 0.05 * s(0.3), 0.013, 0.85 + 0.3 * s(0.4));
        }
        for l in [-1.0f32, 1.0] {
            // sobrancelha de chapa e orelha rasgada
            let v = [Vec3::new(l * 0.018, 0.070, 0.075), Vec3::new(l * 0.088, 0.075, 0.020), Vec3::new(l * 0.070, 0.040, 0.092)].map(|p| m.v(p, Vec3::new(l * 0.4, 1.0, 0.5), 0.9));
            m.idx.extend(if l > 0.0 { [v[0], v[2], v[1]] } else { [v[0], v[1], v[2]] });
            m.tufo(Vec3::new(l * 0.062, 0.062, -0.055), Vec3::new(l * 0.7, 0.9, -0.4).normalize(), Vec3::new(l * 0.3, 0.3, -0.8), 0.17, 0.034, 0.95);
        }
        m.malha()
    };
    let queixo = {
        let mut m = Molde::default().torno(&[(-0.02, 0.030), (0.10, 0.036), (0.20, 0.026), (0.215, 0.002)], 8, 0.5);
        for v in [&mut m.pos, &mut m.nor] {
            v.iter_mut().for_each(|p| *p = [p[0], p[2].min(0.0) * 0.8, p[1]]);
        }
        m.idx.chunks_exact_mut(3).for_each(|t| t.swap(1, 2));
        m.malha()
    };
    let dentes = {
        let mut m = Molde::default();
        for i in 0..14 {
            let (l, k) = (if i % 2 == 0 { -1.0 } else { 1.0 }, (i / 2) as f32 / 6.0);
            let p = Vec3::new(l * (0.036 - 0.010 * k), -0.008, 0.075 + 0.185 * k);
            let comp = if i / 2 == 5 { 0.050 } else { 0.022 + 0.008 * acaso(i as f32) };
            m.tufo(p, Vec3::NEG_Y, Vec3::NEG_Y, comp, 0.0075, 1.0);
        }
        m.malha()
    };
    // chifre de carvão, curvo para trás
    let chifre = {
        let mut m = Molde::default().torno(&(0..=8).map(|i| (i as f32 / 8.0 * 0.24, 0.026 * (1.0 - i as f32 / 8.0).powf(0.8) + 0.001)).collect::<Vec<_>>(), 8, 1.0);
        m.pos.iter_mut().for_each(|p| p[2] -= 3.2 * p[1] * p[1]);
        m.malha()
    };
    // brasa: miolo amarelo, meio laranja, ponta de carvão quase apagado
    let cores: Vec<u8> = (0..32).flat_map(|i| {
        let k = i as f32 / 31.0;
        [1.0 - 0.55 * k * k, (1.0 - k).powf(1.2) * 0.72 + 0.12, (1.0 - k).powf(4.0) * 0.16, 1.0].map(|c| (c * 255.0) as u8)
    }).collect();
    let degrade = imagens.add(Image::new(Extent3d { width: 1, height: 32, depth_or_array_layers: 1 }, TextureDimension::D2, cores, TextureFormat::Rgba8UnormSrgb, RenderAssetUsages::RENDER_WORLD));
    cmd.insert_resource(Pecas {
        degrade,
        peito: malhas.add(bola(Vec3::new(0.185, 0.215, 0.27), 900, (0.05, 0.14), 0.023, 1.0, false, 4.1)),
        quadril: malhas.add(bola(Vec3::new(0.135, 0.150, 0.21), 620, (0.04, 0.10), 0.019, 0.92, false, 9.7)),
        pescoco: malhas.add(bola(Vec3::new(0.115, 0.200, 0.125), 420, (0.05, 0.12), 0.020, 0.95, false, 6.3)),
        cabeca: malhas.add(cabeca),
        queixo: malhas.add(queixo),
        dentes: malhas.add(dentes),
        chifre: malhas.add(chifre),
        olho: malhas.add(Sphere::new(0.0165).mesh().ico(2).unwrap()),
        chama: malhas.add(chama),
        coxa: malhas.add(osso(COXA, 0.098, 0.046, 0.046, (0.95, 0.65))),
        // a pata termina em carvão rachado
        canela: malhas.add(osso(CANELA, 0.046, 0.027, 0.052, (0.65, 0.3))),
        gomo: malhas.add(bola(Vec3::new(0.026, 0.066, 0.026), 60, (0.03, 0.07), 0.014, 0.8, false, 3.3)),
        osso: mats.add(StandardMaterial { base_color: Color::srgb(0.72, 0.64, 0.50), perceptual_roughness: 0.5, cull_mode: None, ..default() }),
    });
}

fn monta(mut cmd: Commands, pecas: Res<Pecas>, mut mats: ResMut<Assets<StandardMaterial>>, q: Query<(Entity, &Brasenho, &Transform), Without<Esqueleto>>) {
    for (e, b, t) in &q {
        let pelo = mats.add(StandardMaterial { base_color: Color::linear_rgb(0.055, 0.030, 0.026), perceptual_roughness: 0.9, reflectance: 0.3, ..default() });
        let brasa = mats.add(StandardMaterial { base_color: Color::linear_rgb(0.05, 0.02, 0.015), emissive: LinearRgba::BLACK, emissive_texture: Some(pecas.degrade.clone()), perceptual_roughness: 0.9, cull_mode: None, ..default() });
        let mut poe = |malha: &Handle<Mesh>, mat: &Handle<StandardMaterial>, onde: Transform, pai: Entity, sombra: bool| {
            let mut x = cmd.spawn((Mesh3d(malha.clone()), MeshMaterial3d(mat.clone()), onde, ChildOf(pai)));
            if !sombra {
                x.insert(NotShadowCaster);
            }
            x.id()
        };
        let raiz = Transform::default();
        let tronco = poe(&pecas.peito, &pelo, raiz, e, true);
        let quadril = poe(&pecas.quadril, &pelo, Transform::from_xyz(0.0, -0.035, -0.34), tronco, true);
        let pescoco = poe(&pecas.pescoco, &pelo, raiz, tronco, true);
        let cabeca = poe(&pecas.cabeca, &pelo, raiz, pescoco, true);
        let queixo = poe(&pecas.queixo, &pelo, Transform::from_xyz(0.0, -0.022, 0.045), cabeca, false);
        poe(&pecas.dentes, &pecas.osso, raiz, cabeca, false);
        poe(&pecas.dentes, &pecas.osso, Transform::from_xyz(0.0, 0.0, -0.045).with_scale(Vec3::new(0.85, -0.9, 0.9)), queixo, false);
        for l in [-1.0, 1.0] {
            poe(&pecas.olho, &brasa, Transform::from_xyz(l * 0.064, 0.030, 0.062).with_scale(Vec3::new(0.7, 0.8, 1.35)), cabeca, false);
            poe(&pecas.chifre, &pecas.osso, Transform::from_xyz(l * 0.040, 0.066, -0.010).with_rotation(Quat::from_rotation_z(-l * 0.35) * Quat::from_rotation_x(-0.45)), cabeca, true);
        }
        let chamas = std::array::from_fn(|i| {
            // da nuca ao quadril, alternando os lados: tufo, e não serra
            let lado = (i % 3) as f32 - 1.0;
            let (pai, onde) = match i {
                0..8 => (pescoco, Vec3::new(lado * 0.034, 0.205 - 0.043 * i as f32, -0.080 - 0.005 * i as f32)),
                8..18 => (tronco, Vec3::new(lado * 0.040, 0.200 - 0.0014 * (i as f32 - 11.0).powi(2), 0.22 - 0.052 * (i - 8) as f32)),
                _ => (quadril, Vec3::new(lado * 0.030, 0.130 - 0.007 * (i - 18) as f32, 0.10 - 0.050 * (i - 18) as f32)),
            };
            poe(&pecas.chama, &brasa, Transform::from_translation(onde), pai, false)
        });
        let mut pai = quadril;
        let rabo = std::array::from_fn(|i| {
            let onde = if i == 0 { Transform::from_xyz(0.0, 0.05, -0.19) } else { Transform::from_xyz(0.0, GOMO, 0.0) };
            pai = poe(&pecas.gomo, &pelo, onde, pai, true);
            if i == GOMOS - 1 {
                poe(&pecas.chama, &brasa, Transform::from_xyz(0.0, 0.05, 0.0).with_scale(Vec3::splat(0.9)), pai, false);
            }
            pai
        });
        let coxas = std::array::from_fn(|_| poe(&pecas.coxa, &pelo, raiz, e, true));
        let canelas = std::array::from_fn(|_| poe(&pecas.canela, &pelo, raiz, e, true));
        let luz = cmd.spawn((PointLight { color: Color::srgb(1.0, 0.45, 0.14), intensity: 0.0, range: 4.5, ..default() }, Transform::from_xyz(0.0, 1.05, -0.05), ChildOf(e))).id();
        cmd.entity(e).insert(Esqueleto {
            tronco,
            quadril,
            pescoco,
            cabeca,
            queixo,
            chamas,
            rabo,
            coxas,
            canelas,
            pelo,
            brasa,
            luz,
            passo: acaso(b.semente),
            altura: Mola { x: EM_PE, v: 0.0 },
            empina: Mola::default(),
            tomba: Mola::default(),
            baixa: Mola::default(),
            abre: Mola::default(),
            abana: Mola::default(),
            antes: t.translation,
            calor: -1.0,
        });
    }
}

/// Fase de cada pata no galope e no trote: 0-1 dianteiras, 2-3 traseiras.
const TROTE: [f32; 4] = [0.0, 0.5, 0.5, 0.0];
const GALOPE: [f32; 4] = [0.0, 0.14, 0.52, 0.64];

fn move_corpo(tempo: Res<Time>, mut q: Query<(&Brasenho, &Inimigo, &Transform, &Andador, &mut Esqueleto)>, mut pecas: Query<&mut Transform, Without<Brasenho>>) {
    let dt = tempo.delta_secs();
    if dt == 0.0 {
        return;
    }
    for (b, ini, t, a, mut e) in &mut q {
        let e = &mut *e;
        let s = tempo.elapsed_secs() + b.semente;
        let andou = (t.translation - e.antes).with_y(0.0);
        e.antes = t.translation;
        let volta = t.rotation.inverse();
        let local = volta * andou / dt;
        let vel = if andou.length() > 0.8 { 0.0 } else { local.length() };
        let galopa = ((vel - 3.0) / 2.0).clamp(0.0, 1.0);
        // uma passada completa cobre mais chão quanto mais rápido ele vai
        e.passo += vel * dt / (0.62 + 0.13 * vel);

        // o que o corpo inteiro faz em cada ação: altura, empinar, tombar, cabeça baixa, boca
        let caido = matches!(b.acao, Acao::Cai { .. });
        let (alto, empina, tomba, baixa, abre) = match b.acao {
            Acao::Ronda { .. } => (0.0, 0.0, 0.0, 0.35, 0.0),
            Acao::Cerca => (-0.05, 0.0, 0.0, 0.42 + 0.06 * (s * 2.0).sin(), 0.18),
            // agacha a frente e ergue o quadril: é o aviso
            Acao::Arma { t } => (-0.17 * (t * 6.0).min(1.0), 0.26, 0.0, 0.50, 0.55),
            Acao::Bote { t, .. } => (0.05, -0.55 + 1.7 * t, 0.0, -0.25, 1.0),
            Acao::Recua { .. } => (-0.10, -0.18, 0.0, 0.30, 0.6),
            Acao::Volta { .. } => (-0.03, 0.0, 0.0, 0.20, 0.3),
            Acao::Treme { .. } => (-0.08, -0.12, 0.10, -0.3, 0.6),
            Acao::Voa { t } => (-0.05, -0.5, 1.2 * (1.0 - (t * 1.6 - 0.4).abs()).max(0.0), -0.4, 0.8),
            Acao::Aberto => (-0.36, 0.0, 1.25, 0.0, 0.5 + 0.2 * (s * 9.0).sin()),
            Acao::Foge => (-0.06, 0.0, 0.0, 0.1, 0.4),
            Acao::Acende { .. } => (-0.02, -0.1, 0.0, 0.25, 0.7),
            Acao::Cai { .. } => (-0.42, 0.0, 1.45, 0.1, 0.3),
        };
        let bate = (e.passo * TAU * 2.0).sin() * 0.018 * (vel / 3.0).min(1.0) * (1.0 - galopa) + (e.passo * TAU).sin() * 0.06 * galopa;
        let y = e.altura.vai(EM_PE + alto + bate + if caido { 0.0 } else { 0.006 * (s * 3.4).sin() }, 210.0, 19.0, dt);
        let empina = e.empina.vai(empina + (e.passo * TAU + 0.9).cos() * 0.13 * galopa, 170.0, 17.0, dt);
        let lado = if (b.semente * 3.0) as i32 % 2 == 0 { 1.0 } else { -1.0 };
        let tomba = e.tomba.vai(tomba * lado + local.x * 0.03, 110.0, 13.0, dt);
        let baixa = e.baixa.vai(baixa, 130.0, 15.0, dt);
        let abre = e.abre.vai(abre, 260.0, 20.0, dt).max(0.0);
        let treme = volta * ini.sacode * (s * 95.0).sin();
        let gira = Quat::from_rotation_z(tomba) * Quat::from_rotation_x(empina);
        let onde = Vec3::Y * y + treme;
        let mut poe = |peca: Entity, novo: Transform| {
            if let Ok(mut x) = pecas.get_mut(peca) {
                *x = novo;
            }
        };
        poe(e.tronco, Transform::from_translation(onde).with_rotation(gira));
        // o lombo dobra no galope: o quadril entra embaixo do corpo e estica para trás
        let dobra = (e.passo * TAU + 2.2).sin() * 0.30 * galopa;
        poe(e.quadril, Transform::from_xyz(0.0, -0.035, -0.34 + 0.05 * dobra).with_rotation(Quat::from_rotation_x(-dobra)));
        let nuca = Quat::from_rotation_x(0.75 + baixa * 0.9 - empina * 0.5);
        poe(e.pescoco, Transform::from_translation(PESCOCO + nuca * Vec3::Y * 0.10).with_rotation(nuca));
        // a cabeça fica no nível, olhando para quem ele caça
        let testa = Quat::from_rotation_x(-0.75 - baixa * 0.62 - empina * 0.4 + 0.10) * Quat::from_rotation_z(-tomba * 0.5 * (1.0 - caido as i32 as f32));
        poe(e.cabeca, Transform::from_xyz(0.0, 0.21, 0.02).with_rotation(testa));
        poe(e.queixo, Transform::from_xyz(0.0, -0.022, 0.045).with_rotation(Quat::from_rotation_x(abre * 0.62)));

        // a crina deita para trás na corrida e arrepia antes do bote
        let arrepia = matches!(b.acao, Acao::Arma { .. } | Acao::Bote { .. }) as i32 as f32;
        for (i, c) in e.chamas.iter().enumerate() {
            let k = i as f32;
            let vivo = e.calor.clamp(0.0, 1.0);
            let onda = (s * 6.0 - k * 0.45).sin() * (0.05 + 0.10 * vivo);
            let tam = (0.60 + 0.55 * acaso(k * 7.7) + 0.35 * (1.0 - k / CHAMAS as f32)) * (0.72 + 0.28 * vivo + 0.30 * arrepia + 0.06 * (s * 11.0 + k * 2.3).sin() * vivo);
            if let Ok(mut x) = pecas.get_mut(*c) {
                x.rotation = Quat::from_rotation_x(-0.42 - 0.35 * galopa + 0.40 * arrepia + onda) * Quat::from_rotation_z(-0.42 * ((i % 3) as f32 - 1.0) + 0.10 * (k * 2.6).sin());
                x.scale = Vec3::splat(tam);
            }
        }
        let abana = e.abana.vai((s * 2.3).sin() * 0.25 - local.x * 0.06, 70.0, 9.0, dt);
        for (i, r) in e.rabo.iter().enumerate() {
            let Ok(mut x) = pecas.get_mut(*r) else { continue };
            let cima = if i == 0 { -1.95 + 0.6 * galopa + 0.5 * arrepia } else { 0.10 + 0.05 * (s * 3.0 - i as f32).sin() };
            x.rotation = Quat::from_rotation_z(abana * (0.4 + 0.2 * i as f32)) * Quat::from_rotation_x(cima);
        }

        // patas
        let solto = !a.no_chao && t.translation.y > 0.04 || tomba.abs() > 0.7;
        let rumo = if vel > 0.05 { local.normalize() } else { Vec3::ZERO };
        let passada = 0.17 + 0.055 * vel;
        for i in 0..4 {
            let l = if i % 2 == 0 { -1.0 } else { 1.0 };
            let tras = i >= 2;
            let quadril = Vec3::new(l * if tras { 0.105 } else { 0.135 }, -0.06, if tras { -0.40 } else { 0.10 });
            let h = onde + gira * quadril;
            let f = if solto {
                // no ar ou caído: a frente estica, a traseira empurra
                let puxa = match b.acao {
                    Acao::Bote { t, .. } => Vec3::new(0.0, -0.32 - 0.1 * t, if tras { -0.34 + 0.9 * t } else { 0.42 - 0.6 * t }),
                    _ => Vec3::new(l * 0.05, -0.46, if tras { -0.14 } else { 0.16 } + 0.05 * (s * 7.0 * (!caido) as i32 as f32 + i as f32 * 2.0).sin()),
                };
                onde + gira * (quadril + puxa)
            } else {
                let fase = (e.passo + TROTE[i] * (1.0 - galopa) + GALOPE[i] * galopa).rem_euclid(1.0);
                // metade do ciclo no chão indo para trás, metade no ar voltando
                let (vai, sobe) = if fase < 0.5 { (1.0 - 4.0 * fase, 0.0) } else { (4.0 * fase - 3.0, ((fase - 0.5) * TAU).sin()) };
                let anda = (vel / 0.6).min(1.0);
                let abre = 1.0 + 0.35 * arrepia;
                Vec3::new(quadril.x * 1.05 * abre, 0.0, quadril.z + if tras { -0.03 } else { 0.05 }) + rumo * passada * vai * anda + Vec3::Y * (0.035 + (0.09 + 0.02 * vel) * sobe * anda)
            };
            // cotovelo para trás na frente, jarrete para trás também: pata de lobo
            let (j, f) = joelho(h, f, COXA, CANELA, gira * Vec3::new(l * 0.15, 0.0, if tras { 1.0 } else { -1.0 }));
            poe_pata(&mut pecas, e.coxas[i], h, j);
            poe_pata(&mut pecas, e.canelas[i], j, f);
        }
    }
}

fn poe_pata(pecas: &mut Query<&mut Transform, Without<Brasenho>>, peca: Entity, de: Vec3, ate: Vec3) {
    if let Ok(mut x) = pecas.get_mut(peca) {
        *x = deita(de, ate);
    }
}

/// Cor de ferro quente: do carvão ao vermelho, do vermelho ao laranja.
pub fn incandescente(temp: f32) -> LinearRgba {
    let k = ((temp - 180.0) / 380.0).clamp(0.0, 1.6);
    LinearRgba::rgb(9.0 * k.powf(1.5), 5.4 * k.powf(2.3), 0.5 * k.powf(3.5))
}

fn acende(tempo: Res<Time>, regras: Res<Regras>, mut q: Query<(&Brasenho, &Materia, &mut Esqueleto)>, mut mats: ResMut<Assets<StandardMaterial>>, mut luzes: Query<&mut PointLight>) {
    for (b, m, mut e) in &mut q {
        let quer = ((m.temp - 160.0) / 360.0).clamp(0.0, 1.0) * if matches!(b.acao, Acao::Cai { t } if t > 0.4) { 0.25 } else { 1.0 };
        let antes = e.calor;
        e.calor += (quer - e.calor) * (1.0 - (-6.0 * tempo.delta_secs()).exp());
        let brilho = e.calor * (1.0 + 0.10 * ((tempo.elapsed_secs() + b.semente) * 7.0).sin());
        if let Ok(mut l) = luzes.get_mut(e.luz) {
            l.intensity = 26_000.0 * brilho.max(0.0);
        }
        // material só quando muda de verdade: cada troca custa um envio para a placa
        if (antes - e.calor).abs() < 0.002 && antes >= 0.0 && (tempo.elapsed_secs() * 10.0) as u32 % 3 != 0 {
            continue;
        }
        if let Some(mut x) = mats.get_mut(&e.brasa) {
            x.emissive = incandescente(160.0 + 380.0 * brilho);
        }
        if let Some(mut x) = mats.get_mut(&e.pelo) {
            // o que o cobre tinge o pelo
            let (mut soma, mut peso) = (Vec3::ZERO, 0.0);
            for (s, q) in regras.substancias.iter().zip(m.cobre) {
                soma += Vec3::from_array(s.tinge) * q;
                peso += q;
            }
            let c = Vec3::new(0.055, 0.030, 0.026).lerp(soma / peso.max(1e-6), (peso / m.cabe() * 0.8).min(0.6));
            x.base_color = Color::linear_rgb(c.x, c.y, c.z);
            x.perceptual_roughness = 0.9 - 0.5 * (peso / m.cabe()).min(1.0);
        }
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn a_crina_so_brilha_quente() {
        assert_eq!(incandescente(40.0).red, 0.0);
        assert!(incandescente(520.0).red > 5.0 && incandescente(520.0).red > incandescente(300.0).red * 4.0);
    }
}
