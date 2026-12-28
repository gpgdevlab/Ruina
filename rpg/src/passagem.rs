//! As passagens de Aureon: três arcos, um atrás do outro. Quem entra por um conjunto sai pelo outro, no mesmo passo e para o mesmo
//! lado, como se o chão do meio não existisse.
//!
//! Não há lista de quem pode passar: gente, bicho, inimigo no meio de um bote, garrafa arremessada. O que tem corpo e cruza o arco,
//! passa. A conta é só esta: de um quadro para o outro, o corpo trocou de lado do arco? Então ele continua, a partir do outro.
//!
//! Umas são do lugar e não fecham nunca. As outras são riscadas no ar pelos Desviantes (`desviante.rs`), e somem em segundos; até lá,
//! servem a qualquer um. Mora aqui também a `Troca`: o que está num círculo vai para o outro, e o de lá vem para cá.
//!
//! E o pedestal da última sala, que não tem nada em cima.
use std::collections::HashMap;
use std::f32::consts::PI;

use avian3d::prelude::{AngularVelocity, LinearVelocity};
use bevy::asset::RenderAssetUsages;
use bevy::light::NotShadowCaster;
use bevy::mesh::{Indices, PrimitiveTopology};
use bevy::prelude::*;

use crate::andar::Povo;
use crate::camera::CameraJogo;
use crate::cena::DoAndar;
use crate::coisa::{Catalogo, Coisa};
use crate::comando::Fase;
use crate::fatos::Fato;
use crate::fisica::{Andador, Movimento};
use crate::heroi::Heroi;
use crate::jornada::Jornada;
use crate::rastro::Faiscas;
use crate::som::Voz;
use crate::verde::Verde;

/// metade da largura do vão
const MEIO: f32 = 0.66;
const ALTURA: f32 = 2.0;
/// altura do pedestal vazio
pub const VAZIO: f32 = 0.62;

#[derive(Component)]
pub struct Passagem {
    onde: Vec3,
    /// para que lado se atravessa
    dir: Vec3,
    /// onde se sai
    sai: Vec3,
    /// segundos que faltam; infinito nas do lugar
    resta: f32,
    idade: f32,
}

/// Pede um par de arcos que some sozinho.
#[derive(Message, Clone, Copy)]
pub struct Risca {
    pub de: Vec3,
    pub ate: Vec3,
    pub dir: Vec3,
    pub dura: f32,
}

/// O que está perto de `a` vai para `b`, e o que está perto de `b` vem para `a`.
#[derive(Message, Clone, Copy)]
pub struct Troca {
    pub a: Vec3,
    pub b: Vec3,
    pub raio: f32,
}

#[derive(Resource)]
pub struct Formas {
    arcos: Handle<Mesh>,
    risco: Handle<Mesh>,
    luz: Handle<Mesh>,
    marmore: Handle<StandardMaterial>,
    ouro: Handle<StandardMaterial>,
    manha: Handle<StandardMaterial>,
}

pub fn plugin(app: &mut App) {
    app.add_message::<Risca>()
        .add_message::<Troca>()
        .add_systems(Startup, (formas, poe).chain())
        .add_systems(Update, (troca, atravessa).chain().in_set(Fase::Agir).after(Movimento))
        .add_systems(Update, (abre, passa, pousa).in_set(Fase::Mostrar));
}

/// Um arco de pé, virado para Z, em volta da origem.
fn arco(v: Verde, z: f32, k: f32, grossura: f32, cor: &str) -> Verde {
    let r = (MEIO + 0.12) * k;
    let alto = 1.30 * k;
    let mut linha = vec![(Vec3::new(-r, 0.0, z), grossura * 1.25), (Vec3::new(-r, 0.12, z), grossura), (Vec3::new(-r, alto * 0.5, z), grossura)];
    linha.extend((0..=8).map(|i| {
        let g = PI * i as f32 / 8.0;
        (Vec3::new(-g.cos() * r, alto + g.sin() * r, z), grossura)
    }));
    linha.extend([(Vec3::new(r, alto * 0.5, z), grossura), (Vec3::new(r, 0.0, z), grossura * 1.25)]);
    v.cano(&linha, 5, cor)
}

fn formas(mut cmd: Commands, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>) {
    // três, um atrás do outro, cada um um pouco menor
    let mut arcos = Verde::default();
    for (i, cor) in ["f0ecd8", "ccc4b0", "f0ecd8"].into_iter().enumerate() {
        // o menor na frente: vistos de cima, um não esconde o outro
        let (z, k) = (0.42 * (i as f32 - 1.0), 1.10 - 0.14 * (2 - i) as f32);
        arcos = arco(arcos, z, k, 0.062, cor);
        arcos = arcos.bola(Vec3::new(0.0, (1.30 + MEIO + 0.12) * k + 0.05, z), Vec3::new(0.08, 0.075, 0.08), "d0a878");
    }
    let risco = arco(arco(Verde::default(), 0.10, 1.0, 0.030, "ffffff"), -0.10, 0.90, 0.022, "ffffff");
    let mut brilha = |c: [f32; 3]| mats.add(StandardMaterial { base_color: Color::BLACK, emissive: LinearRgba::rgb(c[0], c[1], c[2]), cull_mode: None, ..default() });
    let ouro = brilha([2.2, 1.15, 0.30]);
    let manha = mats.add(StandardMaterial { unlit: true, cull_mode: None, ..default() });
    let marmore = mats.add(StandardMaterial { perceptual_roughness: 0.9, reflectance: 0.1, ..default() });
    cmd.insert_resource(Formas { arcos: malhas.add(arcos.malha()), risco: malhas.add(risco.malha()), luz: malhas.add(amanhece()), marmore, ouro, manha });
}

/// O que se vê do outro lado: um céu de manhã, claro embaixo.
fn amanhece() -> Mesh {
    const CEU: [&str; 7] = ["f7bd6a", "fff0b8", "fff0b8", "d6e6da", "8fb4c4", "8fb4c4", "5a7a9e"];
    let (r, alto) = (MEIO + 0.02, 1.27);
    let (mut pos, mut cor, mut idx) = (vec![], vec![], vec![]);
    for (i, c) in CEU.iter().enumerate() {
        // cada faixa tem a sua cor, sem misturar com a vizinha
        for y in [i, i + 1].map(|k| (alto + r) * k as f32 / CEU.len() as f32) {
            let meia = if y > alto { (r * r - (y - alto).powi(2)).max(0.0).sqrt() } else { r };
            pos.extend([[-meia, y, 0.0], [meia, y, 0.0]]);
            cor.extend([Color::from(Srgba::hex(c).unwrap()).to_linear().to_f32_array(); 2]);
        }
        let k = i as u32 * 4;
        idx.extend([k, k + 1, k + 2, k + 1, k + 3, k + 2]);
    }
    let n = pos.len();
    Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::default())
        .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, pos)
        .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, vec![[0.0, 0.0, 1.0]; n])
        .with_inserted_attribute(Mesh::ATTRIBUTE_COLOR, cor)
        .with_inserted_indices(Indices::U32(idx))
}

/// As que são do lugar, e o pedestal.
pub fn poe(mut cmd: Commands, povo: Res<Povo>, f: Res<Formas>, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>) {
    for [a, b] in &povo.passagens {
        for (onde, sai) in [(*a, *b), (*b, *a)] {
            levanta(&mut cmd, &f, Passagem { onde, dir: Vec3::Z, sai, resta: f32::INFINITY, idade: 9.0 }, true);
        }
    }
    if let Some(p) = povo.vazio {
        // (de que altura, até que altura, raio, cor). O tampo é liso e claro: vê-se de longe que não há nada nele
        let discos = [(0.0, 0.10, 0.66, "a89c8a"), (0.10, VAZIO - 0.15, 0.40, "ccc4b0"), (VAZIO - 0.15, VAZIO - 0.09, 0.47, "d0a878"), (VAZIO - 0.09, VAZIO, 0.54, "f0ecd8"), (VAZIO, VAZIO + 0.004, 0.40, "ccc4b0")];
        let pedra = (avian3d::prelude::RigidBody::Static, avian3d::prelude::Collider::cylinder(0.50, VAZIO));
        cmd.spawn((Transform::from_translation(p + Vec3::Y * VAZIO * 0.5), Visibility::default(), pedra, DoAndar)).with_children(|p| {
            for (a, b, r, cor) in discos {
                let mat = mats.add(StandardMaterial { base_color: Srgba::hex(cor).unwrap().into(), perceptual_roughness: 0.9, reflectance: 0.1, ..default() });
                p.spawn((Mesh3d(malhas.add(Cylinder::new(r, b - a).mesh().resolution(18).build())), MeshMaterial3d(mat), Transform::from_xyz(0.0, (a + b - VAZIO) * 0.5, 0.0)));
            }
        });
    }
}

fn levanta(cmd: &mut Commands, f: &Formas, p: Passagem, do_lugar: bool) {
    let t = Transform::from_translation(p.onde).with_rotation(Quat::from_rotation_y(p.dir.x.atan2(p.dir.z)));
    let (malha, mat) = if do_lugar { (&f.arcos, &f.marmore) } else { (&f.risco, &f.ouro) };
    let e = cmd.spawn((p, Mesh3d(malha.clone()), MeshMaterial3d(mat.clone()), t, DoAndar)).with_child((Mesh3d(f.luz.clone()), MeshMaterial3d(f.manha.clone()), Transform::default(), NotShadowCaster)).id();
    if !do_lugar {
        cmd.entity(e).insert(NotShadowCaster);
    }
}

fn abre(mut cmd: Commands, f: Res<Formas>, mut pedidos: MessageReader<Risca>, mut voz: MessageWriter<Voz>) {
    for r in pedidos.read() {
        for (onde, sai) in [(r.de, r.ate), (r.ate, r.de)] {
            voz.write(Voz { qual: "fino", onde, volume: 0.5 });
            levanta(&mut cmd, &f, Passagem { onde: onde.with_y(0.0), dir: r.dir, sai: sai.with_y(0.0), resta: r.dura, idade: 0.0 }, false);
        }
    }
}

/// As riscadas crescem do chão, e no fim se fecham.
fn passa(mut cmd: Commands, tempo: Res<Time>, mut q: Query<(Entity, &mut Passagem, &mut Transform)>) {
    for (e, mut p, mut t) in q.iter_mut().filter(|x| x.1.resta.is_finite()) {
        p.idade += tempo.delta_secs();
        p.resta -= tempo.delta_secs();
        let k = (p.idade / 0.25).min(p.resta / 0.30).clamp(0.02, 1.0);
        t.scale = Vec3::new(k.sqrt(), k, 1.0);
        if p.resta <= 0.0 {
            cmd.entity(e).despawn();
        }
    }
}

/// De `a` para `b`, este corpo atravessou o arco? Só o lado conta: por fora, ou por cima, não passa.
fn cruzou(onde: Vec3, dir: Vec3, a: Vec3, b: Vec3) -> bool {
    let (x, y) = ((a - onde).dot(dir), (b - onde).dot(dir));
    if (x > 0.0) == (y > 0.0) || (x - y).abs() < 1e-5 {
        return false;
    }
    let no_arco = a.lerp(b, x / (x - y)) - onde;
    no_arco.dot(dir.cross(Vec3::Y)).abs() < MEIO && no_arco.y < ALTURA
}

type Corpos<'a> = (Entity, &'a mut Transform, Has<Heroi>, Has<Coisa>);

/// Quem anda e quem voa. Roda depois que todo mundo se mexeu.
fn atravessa(q: Query<(Entity, &Passagem)>, mut corpos: Query<Corpos, Or<(With<Andador>, With<Coisa>)>>, mut antes: Local<HashMap<Entity, Vec3>>, mut cam: Option<Single<&mut CameraJogo>>, mut voz: MessageWriter<Voz>, mut faiscas: MessageWriter<Faiscas>, mut fato: MessageWriter<Fato>) {
    if q.is_empty() {
        antes.clear();
        return;
    }
    antes.retain(|e, _| corpos.contains(*e));
    for (e, mut t, heroi, coisa) in &mut corpos {
        let agora = t.translation;
        // salto comprido demais não é passo: é troca de andar, ou outra passagem
        let de = antes.insert(e, agora).filter(|a| a.distance(agora) < 1.6);
        let Some((_, p)) = de.and_then(|de| q.iter().find(|x| x.1.idade > 0.15 && cruzou(x.1.onde, x.1.dir, de, agora))) else { continue };
        let pulo = p.sai - p.onde;
        t.translation += pulo;
        antes.insert(e, t.translation);
        for onde in [p.onde, p.sai] {
            faiscas.write(Faiscas { onde: onde + Vec3::Y * 1.1, dir: Vec3::Y * 0.4, quantas: 8, forca: 1.8, brasa: 0.0 });
        }
        voz.write(Voz { qual: "promessa", onde: t.translation, volume: if heroi { 0.45 } else { 0.25 } });
        if heroi {
            if let Some(c) = &mut cam {
                c.leva(pulo);
            }
            fato.write(Fato("atravessou:heroi".into()));
        } else if coisa {
            fato.write(Fato("atravessou:coisa".into()));
        }
    }
}

/// Troca o que está em dois lugares. Os corpos levam o próprio embalo: garrafa no ar continua voando.
fn troca(mut pedidos: MessageReader<Troca>, mut corpos: Query<Corpos, Or<(With<Andador>, With<Coisa>)>>, mut cam: Option<Single<&mut CameraJogo>>, mut voz: MessageWriter<Voz>, mut faiscas: MessageWriter<Faiscas>, mut fato: MessageWriter<Fato>) {
    for p in pedidos.read() {
        for (_, mut t, heroi, coisa) in &mut corpos {
            let perto = |o: Vec3| (t.translation - o).with_y(0.0).length() < p.raio;
            let pulo = if perto(p.a) { p.b - p.a } else if perto(p.b) { p.a - p.b } else { continue };
            t.translation += pulo.with_y(0.0);
            if heroi {
                // a distância é curta: a câmera corre atrás, e quem joga vê para onde foi
                if let Some(c) = cam.as_mut().filter(|_| pulo.length() > 9.0) {
                    c.leva(pulo);
                }
                fato.write(Fato("trocou:heroi".into()));
            } else if coisa {
                fato.write(Fato("trocou:coisa".into()));
            }
        }
        for onde in [p.a, p.b] {
            voz.write(Voz { qual: "promessa", onde, volume: 0.5 });
            faiscas.write(Faiscas { onde: onde + Vec3::Y * 0.9, dir: Vec3::Y, quantas: 16, forca: 2.6, brasa: 0.0 });
        }
    }
}

/// O que chega perto do topo do pedestal para ali. O que fica, enquanto ninguém está por perto, não está mais.
#[allow(clippy::type_complexity)]
fn pousa(mut cmd: Commands, tempo: Res<Time>, povo: Res<Povo>, cat: Res<Catalogo>, mut j: ResMut<Jornada>, heroi: Single<&Transform, With<Heroi>>, mut q: Query<(Entity, &Coisa, &Transform, &mut LinearVelocity, &mut AngularVelocity), Without<Heroi>>, mut fato: MessageWriter<Fato>, mut dito: Local<Option<Entity>>) {
    let Some(p) = povo.vazio else { return };
    let topo = p + Vec3::Y * VAZIO;
    for (e, c, t, mut v, mut g) in &mut q {
        let d = t.translation - topo;
        if d.with_y(0.0).length() > 0.55 || !(-0.05..1.0).contains(&d.y) || cat.tipos[c.tipo].massa > 12.0 {
            continue;
        }
        let k = 1.0 - (-9.0 * tempo.delta_secs()).exp();
        let calmo = (-d * 2.0).with_y(v.0.y.max(-1.5));
        v.0 = v.0.lerp(calmo, k);
        g.0 *= 1.0 - k;
        if *dito != Some(e) && v.0.length() < 0.3 {
            *dito = Some(e);
            fato.write(Fato("pousou:pedestal".into()));
        }
        if heroi.translation.distance(p) > 7.0 && j.deixou.len() < 4 {
            j.deixou.push(cat.tipos[c.tipo].id.clone());
            cmd.entity(e).despawn();
        }
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn so_passa_quem_cruza_por_dentro() {
        let o = Vec3::new(4.0, 0.0, 2.0);
        let anda = |a: Vec3, b: Vec3| cruzou(o, Vec3::Z, o + a, o + b);
        assert!(anda(Vec3::NEG_Z * 0.1, Vec3::Z * 0.1) && anda(Vec3::Z * 0.1, Vec3::NEG_Z * 0.1));
        // do mesmo lado, por fora do arco, e por cima dele
        assert!(!anda(Vec3::Z * 0.3, Vec3::Z * 0.1));
        assert!(!anda(Vec3::new(0.9, 0.0, -0.1), Vec3::new(0.9, 0.0, 0.1)));
        assert!(!anda(Vec3::new(0.0, 2.4, -0.1), Vec3::new(0.0, 2.4, 0.1)));
        assert!(!anda(Vec3::ZERO, Vec3::ZERO));
    }

    #[test]
    fn quem_sai_nao_volta_no_mesmo_passo() {
        // sai do outro lado do arco de chegada, já para lá da linha
        let (a, b) = (Vec3::ZERO, Vec3::X * 9.0);
        let (de, para) = (Vec3::Z * 0.05, Vec3::NEG_Z * 0.12);
        assert!(cruzou(a, Vec3::Z, de, para));
        let saiu = para + (b - a);
        assert!(!cruzou(b, Vec3::Z, saiu, saiu + Vec3::NEG_Z * 0.17));
    }
}
