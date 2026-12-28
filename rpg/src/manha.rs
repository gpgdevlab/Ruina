//! O que os inimigos fazem uns pelos outros. Vale para todas as espécies ao mesmo tempo, porque mexe só no que elas têm em comum:
//!
//! - **chamar**: quem percebe você avisa quem está perto, e quem foi avisado vem ver (mas não avisa mais ninguém);
//! - **recuar**: ferido, uma vez na vida, vai para onde sara: o brasenho para um fogareiro, quem é de planta para uma poça, os outros
//!   para trás de um companheiro;
//! - **cercar**: quem espera a vez se espalha em volta em vez de formar fila.
//!
//! Cada espécie continua decidindo o golpe e a hora dele; aqui só se troca para onde o corpo anda.
use bevy::light::NotShadowCaster;
use bevy::prelude::*;

use crate::cena::DoAndar;
use crate::comando::Fase;
use crate::fatos::Fato;
use crate::fisica::{Andador, Movimento};
use crate::heroi::{AcaoHeroi, Heroi};
use crate::inimigo::{Especies, Inimigo};
use crate::mapa::Mapa;
use crate::materia::{Chao, Regras};
use crate::mundo::Fornos;
use crate::som::Voz;
use crate::vida::Vida;

/// Barulho que chama quem ouvir.
#[derive(Message, Clone, Copy)]
pub struct Grito {
    pub onde: Vec3,
    pub raio: f32,
    /// sino acorda até estátua
    pub sino: bool,
}

/// Para onde alguém vai antes de pensar em outra coisa.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Vai {
    pub onde: Vec3,
    pub resta: f32,
    pub recuo: bool,
}

/// Quem avisa os outros, e com que som.
const CHAMA: [(&str, &str); 5] = [("duelista", "trina"), ("mascarada", "madeira"), ("forjado", "vapor"), ("brasenho", "uiva"), ("raiz", "madeira")];
/// Quem só acorda com sino.
const SURDO: [&str; 3] = ["guardiao", "idolo", "oco"];
/// Quem recua quando a vida acaba, e a que velocidade.
const RECUA: [(&str, f32); 3] = [("brasenho", 4.6), ("duelista", 3.4), ("mascarada", 3.8)];
/// Quem se espalha em volta. Os outros têm formação própria.
const CERCA: [&str; 7] = ["oco", "duelista", "mascarada", "deslembrado", "desviante", "forjado", "raiz"];

const OUVE: f32 = 8.0;
const POUCO: f32 = 0.35;
/// em metros: mais perto que isto do fogareiro, ele sara
const COLO: f32 = 1.5;

#[derive(Component)]
struct Onda {
    t: f32,
    raio: f32,
}

#[derive(Resource)]
struct Aro(Handle<Mesh>, Handle<StandardMaterial>);

pub fn plugin(app: &mut App) {
    app.add_message::<Grito>()
        .add_systems(Startup, |mut cmd: Commands, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>| {
            let cor = StandardMaterial { base_color: Color::BLACK, emissive: LinearRgba::rgb(1.6, 1.2, 0.5), unlit: false, ..default() };
            cmd.insert_resource(Aro(malhas.add(Torus::new(0.97, 1.0)), mats.add(cor)));
        })
        .add_systems(Update, ouve.in_set(Fase::Agir).after(AcaoHeroi).before(Especies))
        .add_systems(Update, leva.in_set(Fase::Agir).after(Especies).before(Movimento))
        .add_systems(Update, ondas.in_set(Fase::Mostrar));
}

fn ouve(mut cmd: Commands, aro: Res<Aro>, mapa: Res<Mapa>, mut gritos: MessageReader<Grito>, mut q: Query<(&mut Inimigo, &Transform)>) {
    for g in gritos.read() {
        cmd.spawn((Onda { t: 0.0, raio: g.raio }, Mesh3d(aro.0.clone()), MeshMaterial3d(aro.1.clone()), Transform::from_translation(g.onde.with_y(0.06)).with_scale(Vec3::splat(0.1)), NotShadowCaster, DoAndar));
        let sala = mapa.sala_de(g.onde);
        for (mut i, t) in &mut q {
            let p = t.translation;
            // parede abafa voz, e não abafa sino
            let chega = p.distance(g.onde) < g.raio && (g.sino || mapa.sala_de(p) == sala || mapa.passa(p, g.onde, 0.0));
            if chega && i.vivo() && !i.caca && (g.sino || !SURDO.contains(&i.id)) {
                (i.chamado, i.avisado) = (true, true);
                i.vai = Some(Vai { onde: g.onde, resta: 4.0, recuo: false });
            }
        }
    }
}

/// Onde este aqui sara, se houver lugar assim por perto.
fn refugio(id: &str, p: Vec3, hp: Vec3, fornos: &Fornos, chao: &Chao, regras: &Regras, amigos: &[Vec3]) -> Option<Vec3> {
    let perto = |v: &mut dyn Iterator<Item = Vec3>| v.filter(|x| x.distance(p) < 11.0).min_by(|a, b| a.distance(p).total_cmp(&b.distance(p)));
    match id {
        "brasenho" => perto(&mut fornos.0.iter().map(|f| f.pos.with_y(0.0))),
        "mascarada" => {
            let agua = regras.sub("agua");
            // uma grade de passos de um metro em volta basta para achar poça
            perto(&mut (-7..=7).flat_map(|x| (-7..=7).map(move |z| p + Vec3::new(x as f32, 0.0, z as f32))).filter(|q| chao.em(*q).is_some_and(|i| chao.cel[i].cobre[agua] > 0.002)))
        }
        _ => None,
    }
    .or_else(|| perto(&mut amigos.iter().copied()).map(|a| a + (a - hp).with_y(0.0).normalize_or(Vec3::Z) * 1.4))
}

#[allow(clippy::too_many_arguments, clippy::type_complexity)]
pub fn leva(tempo: Res<Time>, (mapa, fornos, chao, regras): (Res<Mapa>, Res<Fornos>, Res<Chao>, Res<Regras>), heroi: Single<(&Transform, &Vida), (With<Heroi>, Without<Inimigo>)>, mut q: Query<(Entity, &mut Inimigo, &Transform, &mut Andador, &mut Vida), Without<Heroi>>, mut gritos: MessageWriter<Grito>, mut voz: MessageWriter<Voz>, mut fato: MessageWriter<Fato>) {
    let dt = tempo.delta_secs();
    if dt == 0.0 {
        return;
    }
    let (ht, hv) = *heroi;
    let hp = ht.translation;
    let luta: Vec<(Entity, Vec3)> = q.iter().filter(|x| x.1.cacando() && !x.1.fundo && x.2.translation.distance(hp) < 6.0).map(|x| (x.0, x.2.translation)).collect();
    for (e, mut i, t, mut a, mut v) in &mut q {
        let p = t.translation;
        if !i.vivo() || !hv.viva() {
            (i.vai, i.chamado) = (None, false);
            continue;
        }
        let vejo = p.distance(hp) < 7.0 && mapa.passa(p, hp, 0.0);
        // começou a caçar agora?
        if i.caca != i.cacava {
            i.cacava = i.caca;
            if i.caca && !std::mem::take(&mut i.avisado) {
                if let Some((_, som)) = CHAMA.iter().find(|c| c.0 == i.id) {
                    gritos.write(Grito { onde: p, raio: OUVE, sino: false });
                    voz.write(Voz { qual: som, onde: p, volume: 0.6 });
                }
            }
        }
        if let Some((_, passo)) = RECUA.iter().find(|c| c.0 == i.id).filter(|_| i.caca && !i.recuou && !i.atacando && !i.aberto() && v.fracao() < POUCO) {
            i.recuou = true;
            let amigos: Vec<Vec3> = luta.iter().filter(|x| x.0 != e).map(|x| x.1).collect();
            if let Some(onde) = refugio(i.id, p, hp, &fornos, &chao, &regras, &amigos) {
                i.vai = Some(Vai { onde: mapa.resolve(onde, a.raio), resta: 3.0 + p.distance(onde) / passo, recuo: true });
                fato.write(Fato(format!("recuou:{}", i.id)));
            }
        }
        if i.voa.is_some() {
            continue;
        }
        if let Some(mut g) = i.vai {
            g.resta -= dt;
            let longe = (g.onde - p).with_y(0.0).length();
            if g.recuo && longe < COLO && i.id != "duelista" {
                // sara no colo do fogo, ou com o pé na água; quem for atrás não deixa
                v.atual = (v.atual + 7.0 * dt).min(v.cheia * 0.6);
            }
            let acabou = g.resta <= 0.0 || !g.recuo && (vejo || longe < 1.0) || g.recuo && v.ferido < 0.1;
            i.vai = (!acabou).then_some(g);
            if !acabou && !i.atacando && !i.aberto() {
                let passo = RECUA.iter().find(|c| c.0 == i.id).map_or(if i.id == "forjado" { 1.5 } else { 2.8 }, |c| c.1);
                a.quer = if longe > 0.7 { mapa.rumo(p, g.onde).normalize_or_zero() * passo } else { Vec3::ZERO } + i.empurra;
            }
            continue;
        }
        // cercar: cada um foge do ângulo do vizinho
        let d = (p - hp).with_y(0.0);
        if i.caca && !i.atacando && !i.aberto() && CERCA.contains(&i.id) && luta.len() > 1 && d.length() < 4.5 {
            let meu = d.x.atan2(d.z);
            let empurra: f32 = luta.iter().filter(|x| x.0 != e).map(|x| {
                let o = x.1 - hp;
                let falta = (meu - o.x.atan2(o.z) + std::f32::consts::PI).rem_euclid(std::f32::consts::TAU) - std::f32::consts::PI;
                let largo = (std::f32::consts::TAU / luta.len() as f32).min(2.0);
                falta.signum() * (1.0 - falta.abs() / largo).max(0.0)
            }).sum();
            a.quer += Vec3::Y.cross(d.normalize_or_zero()) * empurra.clamp(-1.0, 1.0) * 1.7;
        }
    }
}

fn ondas(mut cmd: Commands, tempo: Res<Time>, mut q: Query<(Entity, &mut Onda, &mut Transform)>) {
    for (e, mut o, mut t) in &mut q {
        o.t += tempo.delta_secs() * 1.8;
        t.scale = Vec3::new(1.0, 0.4, 1.0) * (o.raio * 0.55 * (1.0 - (1.0 - o.t.min(1.0)).powi(2))).max(0.1);
        if o.t > 1.0 {
            cmd.entity(e).despawn();
        }
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn o_ferido_sabe_para_onde_ir() {
        let regras = Regras::carrega();
        let fornos = Fornos(vec![crate::materia::Fonte { pos: Vec3::new(4.0, 0.75, 0.0), raio: 0.45, potencia: 25.0 }]);
        let chao = Chao::novo(&regras, Vec2::ZERO, Vec2::splat(2.0), 0.5);
        let vai = |id: &str, amigos: &[Vec3]| refugio(id, Vec3::ZERO, Vec3::Z * 2.0, &fornos, &chao, &regras, amigos);
        assert_eq!(vai("brasenho", &[]), Some(Vec3::X * 4.0));
        assert_eq!(vai("duelista", &[]), None, "sozinho, ele fica e luta");
        let atras = vai("duelista", &[Vec3::NEG_Z]).unwrap();
        assert!(atras.z < -2.0, "atrás do amigo, e não na frente: {atras}");
    }
}
