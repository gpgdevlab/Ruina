//! Os Forjados: o que Karvan montou para guardar as imagens de Vulkar. Uma caldeira com pernas, que não luta sempre do mesmo jeito.
//!
//! Quem manda na forma é o calor, e o calor é o mesmo do resto do jogo (`Materia::temp`):
//! - **frio**, anda fechado, devagar, com a chapa na frente. Só que bater em ferro esquenta;
//! - **em brasa**, as placas abrem: fica sem guarda, ligeiro, e a chaminé cospe escória;
//! - **com pressão demais**, para e apita. Depois estoura, e quem estiver em volta leva, seja de que lado for. A chapa vai embora junto.
//!
//! Daí saem os jeitos de lidar com ele. Quebrar a postura durante o apito solta a pressão sem estouro. E água em ferro quente trinca:
//! o dano da têmpera já era regra (`Materia::passo`), aqui ela só derruba a guarda também.
use bevy::gltf::GltfMaterialName;
use bevy::light::NotShadowCaster;
use bevy::prelude::*;

use crate::andar::{Dado, Povo};
use crate::aparencia::Propria;
use crate::boneco::{Animador, Corpo};
use crate::camera::{suave, CameraJogo};
use crate::cena::DoAndar;
use crate::coisa::Pancada;
use crate::comando::Fase;
use crate::fatos::Fato;
use crate::fisica::{Andador, Camada, Movimento};
use crate::heroi::{AcaoHeroi, Heroi, Recebeu};
use crate::impacto::Impacto;
use crate::inimigo::{bate_no_heroi, Especies, Fichas, Inimigo, Levou};
use crate::luta::{curva, Armas, Ataque, Postura};
use crate::mapa::Mapa;
use crate::materia::{Materia, Regras};
use crate::mundo::Presenca;
use crate::partida::{self, curto, v3};
use crate::rastro::Faiscas;
use crate::ser::{Ser, Veste};
use crate::som::Voz;
use crate::verde::Verde;
use crate::vida::{Causa, Vida};

#[derive(Clone, Copy, PartialEq, Debug)]
enum Estado {
    /// de joelhos ao lado da imagem, com a fornalha baixa
    Dorme,
    Acorda { t: f32 },
    Caca,
    /// as placas abrem, ou fecham
    Muda { t: f32 },
    Bate { qual: usize, t: f32, valeu: bool },
    Cospe { t: f32, foram: u32 },
    Apita { t: f32 },
    /// depois do estouro, vazio
    Vazio { t: f32 },
    Treme { t: f32, dura: f32 },
    Aberto { t: f32 },
    Volta { t: f32 },
    Cai { t: f32 },
}

struct Batida {
    anim: &'static str,
    vel: f32,
    ativo: (f32, f32),
    fim: f32,
    alcance: f32,
    cone: f32,
    dano: f32,
    forte: bool,
}

/// Frio, uma marretada de cima. Em brasa, em volta.
const BATIDAS: [Batida; 2] = [
    Batida { anim: "pesado", vel: 0.72, ativo: (1.02, 1.28), fim: 2.0, alcance: 2.4, cone: 0.6, dano: 18.0, forte: true },
    Batida { anim: "giro", vel: 0.62, ativo: (0.66, 1.02), fim: 1.5, alcance: 2.3, cone: -0.2, dano: 13.0, forte: false },
];

const VIDA: f32 = 150.0;
const ESCALA: f32 = 1.26;
const REPOUSO: f32 = 120.0;
/// daqui para cima as placas abrem
const BRASA: f32 = 480.0;
/// abaixo disto fecham de novo. A folga evita que ele fique abrindo e fechando
const FRIO: f32 = 380.0;
/// aqui a caldeira não aguenta mais
const ESTOURA: f32 = 880.0;
/// graus por segundo enquanto luta
const SOBE: f32 = 52.0;
/// graus por golpe levado: bater em ferro esquenta
const MALHA: f32 = 26.0;
const APITO: f32 = 1.6;
const RAIO: f32 = 3.1;
/// quanto a temperatura precisa cair de uma vez para trincar
const TEMPERA: f32 = 60.0;

#[derive(Component)]
pub struct Forjado {
    estado: Estado,
    frente: Vec3,
    casa: Vec3,
    /// a posição em `Povo::forjados`
    qual: usize,
    folga: f32,
    /// segundos até poder cuspir de novo
    boca: f32,
    aberto: bool,
    /// já estourou uma vez: a chapa não volta
    pelado: bool,
    antes: f32,
    dado: Dado,
}

/// Uma pelota de escória no ar, e depois no chão.
#[derive(Component)]
struct Escoria {
    de: Vec3,
    para: Vec3,
    t: f32,
    dono: Entity,
    folga: f32,
    marca: Entity,
}
const VOO: f32 = 0.95;
const QUEIMA: f32 = 2.4;

/// O círculo do estouro, que cresce enquanto ele apita.
#[derive(Component)]
struct Aro {
    dono: Entity,
}

/// As partes que o calor mexe.
#[derive(Component)]
struct Caldeira {
    /// o que está dentro, e o que está por fora
    mat: Handle<StandardMaterial>,
    casca: Handle<Ser>,
    /// (calor, água) da última vez que o material mudou
    dita: Vec2,
    /// (peça, onde fica fechada, para onde vai ao abrir)
    placas: Vec<(Entity, Transform, Vec3)>,
    chapa: Option<Entity>,
    abre: f32,
}

#[derive(Resource)]
struct Formas {
    quente: Handle<StandardMaterial>,
    pelota: Handle<Mesh>,
    marca: Handle<Mesh>,
    aro: Handle<Mesh>,
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, (formas, povoa))
        .add_systems(Update, (pensa, escoria, anima).chain().in_set(Fase::Agir).in_set(Especies).after(AcaoHeroi).before(Movimento))
        .add_systems(Update, (veste, brilha, aro).in_set(Fase::Mostrar));
}

pub fn povoa(mut cmd: Commands, regras: Res<Regras>, povo: Res<Povo>) {
    refaz(&mut cmd, &regras, &povo, &[]);
}

/// Põe todos no lugar. Quem voltou para casa se remontou: a vida fica, a chapa está de volta, e a caldeira, baixa.
pub fn refaz(cmd: &mut Commands, r: &Regras, povo: &Povo, de: &[partida::Raiz]) {
    for (qual, casa) in povo.forjados.iter().enumerate() {
        let s = de.iter().find(|s| s.qual == qual);
        let caiu = s.is_some_and(|s| s.caiu);
        let vida = Vida { atual: VIDA * if caiu { 0.0 } else { s.map_or(1.0, |s| s.vida.clamp(0.01, 1.0)) }, ..Vida::nova(VIDA) };
        let mut ini = Inimigo::novo("forjado", "Forjado", 0.48, 2.25, Postura::nova(70.0, 3.6));
        ini.modo = "muda de forma com o calor".into();
        ini.refaz(caiu);
        ini.manso = true;
        let mut a = Andador::novo(0.44, 2.1, Camada::Corpo);
        a.fantasma = caiu;
        let base = Materia::caldeira(r, REPOUSO, REPOUSO);
        let mut corpo = s.map_or(base.clone(), |s| s.corpo.em(r, base));
        if !caiu {
            corpo.temp = REPOUSO;
        }
        cmd.spawn((
            Forjado { estado: if caiu { Estado::Cai { t: 9.0 } } else { Estado::Dorme }, frente: Vec3::Z, casa: *casa, qual, folga: 0.0, boca: 2.0, aberto: false, pelado: false, antes: corpo.temp, dado: Dado::novo(casa.x * 2.9 + casa.z, 1100 + qual as u64) },
            (Corpo { arquivo: "heroi.glb", escala: ESCALA }, Veste(crate::idolo::DE_FERRO), Propria),
            Transform::from_translation(s.map_or(*casa, |s| s.onde.into())),
            Visibility::default(),
            (ini, vida, corpo, Presenca { raio: 0.46, meio: 1.1, no_chao: true }, a),
        ));
    }
}

impl Forjado {
    pub fn guarda(&self, r: &Regras, t: &Transform, v: &Vida, m: &Materia) -> partida::Raiz {
        let caiu = matches!(self.estado, Estado::Cai { .. });
        partida::Raiz { qual: self.qual, onde: v3(if caiu { t.translation } else { self.casa }), vida: curto(v.fracao()), caiu, corpo: partida::Corpo::de(r, m) }
    }
    /// Uma linha para os roteiros de teste.
    pub fn resume(&self) -> String {
        format!("{}{}{} {:.0}°", format!("{:?}", self.estado).split([' ', '{']).next().unwrap_or(""), if self.aberto { "*" } else { "" }, if self.pelado { "-" } else { "" }, self.antes)
    }
}

type Corpos<'a> = (Entity, &'a mut Forjado, &'a mut Inimigo, &'a mut Transform, &'a mut Andador, &'a mut Vida, &'a mut Materia);
type Outros<'a> = (&'a mut Inimigo, &'a Transform, &'a mut Vida);

#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn pensa(
    mut cmd: Commands,
    tempo: Res<Time>,
    (mapa, armas, formas): (Res<Mapa>, Res<Armas>, Option<Res<Formas>>),
    mut fichas: ResMut<Fichas>,
    heroi: Single<(&mut Heroi, &Transform, &mut Vida, &Andador), Without<Inimigo>>,
    mut q: Query<Corpos, Without<Heroi>>,
    mut outros: Query<Outros, (Without<Heroi>, Without<Forjado>)>,
    mut cam: Single<&mut CameraJogo>,
    mut impactos: MessageWriter<Impacto>,
    mut voz: MessageWriter<Voz>,
    mut pancadas: MessageWriter<Pancada>,
    mut faiscas: MessageWriter<Faiscas>,
    mut fato: MessageWriter<Fato>,
) {
    let dt = tempo.delta_secs();
    let (mut h, ht, mut hv, ha) = heroi.into_inner();
    let hp = ht.translation;
    let mut estouros: Vec<(Entity, Vec3)> = vec![];
    for (eu, mut g, mut ini, mut t, mut a, v, mut m) in &mut q {
        let g = &mut *g;
        let p = t.translation;
        let chamine = p - g.frente * 0.25 + Vec3::Y * 2.35;
        let solta = |onde: Vec3, dir: Vec3, n: u32, forca: f32, brasa: f32| Faiscas { onde, dir, quantas: n, forca, brasa };
        if !v.viva() && ini.vivo() {
            g.estado = Estado::Cai { t: 0.0 };
            ini.caiu = true;
            a.fantasma = true;
            // cai quente, e o que tinha dentro se espalha
            voz.write(Voz { qual: "trinca", onde: p, volume: 1.0 });
            faiscas.write(solta(p + Vec3::Y, Vec3::Y * 0.6, 34, 4.0, if g.aberto { 1.2 } else { 0.2 }));
            m.repouso = 20.0;
        }
        let d = (hp - p).with_y(0.0);
        let dist = d.length();
        let dir = d.normalize_or(g.frente);
        let vejo = hv.viva() && dist < 13.0 && mapa.passa(p, hp, 0.0);
        // esfriou de uma vez: a têmpera já tirou vida, e a casca não segura
        let trincou = ini.vivo() && g.antes - m.temp > TEMPERA && g.antes > 250.0 && !matches!(g.estado, Estado::Vazio { .. });
        if trincou {
            ini.postura.bate(999.0);
            g.estado = Estado::Aberto { t: 0.0 };
            voz.write(Voz { qual: "trinca", onde: p, volume: 1.0 });
            fato.write(Fato("trincou:forjado".into()));
        }
        if let Some(l) = ini.levou.take().filter(|_| ini.vivo()) {
            m.temp += MALHA * if l.travou { 1.8 } else { 1.0 };
            if l.quebrou {
                if matches!(g.estado, Estado::Apita { .. }) {
                    // a pressão sai pelo lugar errado, e não machuca ninguém
                    m.temp = 300.0;
                    voz.write(Voz { qual: "vapor", onde: p, volume: 1.0 });
                    fato.write(Fato("aliviou:forjado".into()));
                }
                g.estado = Estado::Aberto { t: 0.0 };
            } else if matches!(g.estado, Estado::Dorme | Estado::Volta { .. }) {
                g.estado = Estado::Acorda { t: 0.0 };
            } else if l.travou {
                faiscas.write(solta(p + dir * 0.6 + Vec3::Y * 1.2, dir, 8, 3.0, 0.2));
            } else if matches!(g.estado, Estado::Caca | Estado::Cospe { .. }) && (l.forte || g.aberto) {
                let k = ini.abala();
                if k > 0.0 {
                    g.estado = Estado::Treme { t: 0.0, dura: 0.35 * k };
                }
            }
        }
        g.folga -= dt;
        g.boca -= dt;
        let luta = matches!(g.estado, Estado::Caca | Estado::Bate { .. } | Estado::Cospe { .. } | Estado::Treme { .. });
        if luta {
            m.temp += SOBE * if g.pelado { 1.5 } else { 1.0 } * dt;
        }
        g.antes = m.temp;
        let mut anda = Vec3::ZERO;
        let mut vira = 0.0;
        let mut olhar = dir;
        ini.aviso = None;
        match g.estado {
            Estado::Dorme => {
                let perto = vejo && (dist < 3.4 || dist < 6.0 && ha.real.with_y(0.0).length() > 6.0);
                if std::mem::take(&mut ini.chamado) || perto || m.temp > FRIO || v.ferido < 0.1 {
                    g.estado = Estado::Acorda { t: 0.0 };
                }
            }
            Estado::Acorda { t: ta } => {
                if ta == 0.0 {
                    voz.write(Voz { qual: "acende", onde: p, volume: 0.9 });
                    faiscas.write(solta(chamine, Vec3::Y, 16, 2.6, 0.2));
                    fato.write(Fato("acordou:forjado".into()));
                }
                vira = 2.0;
                g.estado = Estado::Acorda { t: ta + dt };
                if ta > 0.9 {
                    g.folga = 0.7;
                    g.estado = Estado::Caca;
                }
            }
            Estado::Caca if !hv.viva() || dist > 14.0 => g.estado = Estado::Volta { t: 0.0 },
            Estado::Caca if m.temp >= ESTOURA => {
                g.estado = Estado::Apita { t: 0.0 };
                voz.write(Voz { qual: "vapor", onde: p, volume: 1.0 });
                fato.write(Fato("apitou:forjado".into()));
                if let Some(f) = &formas {
                    cmd.spawn((Aro { dono: eu }, Mesh3d(f.aro.clone()), MeshMaterial3d(f.quente.clone()), Transform::from_translation(p.with_y(0.02)).with_scale(Vec3::splat(0.3)), NotShadowCaster, DoAndar));
                }
            }
            Estado::Caca if !g.aberto && m.temp >= BRASA || g.aberto && m.temp < FRIO => {
                g.aberto = !g.aberto;
                g.estado = Estado::Muda { t: 0.0 };
                voz.write(Voz { qual: "baque", onde: p, volume: 0.8 });
                if g.aberto {
                    faiscas.write(solta(p + Vec3::Y * 1.3, Vec3::Y * 0.5, 24, 3.2, 0.3));
                }
            }
            Estado::Caca => {
                vira = if g.aberto { 5.0 } else { 2.3 };
                let ve_bem = vejo && g.frente.dot(dir) > 0.5 && fichas.0 < armas.modo().fichas;
                if ve_bem && dist < 2.3 && g.folga <= 0.0 {
                    fichas.0 += 1;
                    g.estado = Estado::Bate { qual: g.aberto as usize, t: 0.0, valeu: false };
                } else if g.aberto && ve_bem && dist > 3.0 && dist < 9.0 && g.boca <= 0.0 {
                    fichas.0 += 1;
                    g.estado = Estado::Cospe { t: 0.0, foram: 0 };
                } else if dist > 1.8 || !vejo {
                    olhar = mapa.rumo(p, hp).normalize_or(dir);
                    anda = olhar * if g.aberto { 2.5 } else { 1.3 };
                }
            }
            Estado::Muda { t: tm } => g.estado = if tm > 0.6 { Estado::Caca } else { Estado::Muda { t: tm + dt } },
            Estado::Bate { qual, t: tb, mut valeu } => {
                let b = &BATIDAS[qual];
                let tb = tb + dt;
                if tb < b.ativo.0 * 0.7 {
                    vira = 3.0;
                    anda = dir * if dist > 1.7 { 1.0 } else { 0.0 };
                }
                if !valeu && tb < b.ativo.1 {
                    ini.aviso = Some(b.ativo.0 - tb);
                }
                let mut aparado = false;
                if !valeu && tb > b.ativo.0 && tb < b.ativo.1 && dist < b.alcance && g.frente.dot(dir) > b.cone && vejo {
                    valeu = true;
                    let golpe = Ataque { dano: b.dano, dir, de: p, forte: b.forte };
                    aparado = bate_no_heroi(&mut h, &mut hv, &golpe, eu, hp - dir * 0.4 + Vec3::Y * 1.2, &mut impactos) == Recebeu::Aparou;
                }
                let chega = b.ativo.0 + 0.08;
                if qual == 0 && tb - dt < chega && tb >= chega && !aparado {
                    let onde = p + g.frente * 1.6 + Vec3::Y * 0.2;
                    voz.write(Voz { qual: "martelo", onde: p, volume: 0.9 });
                    pancadas.write(Pancada { onde, raio: 1.2, impulso: g.frente * 3.0 + Vec3::Y * 3.0, de: eu });
                    faiscas.write(solta(onde, Vec3::Y, 10, 3.0, 0.2));
                }
                g.estado = if tb > b.fim { Estado::Caca } else { Estado::Bate { qual, t: tb, valeu } };
                if tb > b.fim {
                    g.folga = if g.aberto { g.dado.de(0.6, 1.3) } else { g.dado.de(1.2, 2.2) };
                }
                if aparado {
                    ini.empurra = -dir * 2.0;
                    let quebrou = ini.aparado(32.0, eu, p, &mut impactos);
                    g.estado = if quebrou { Estado::Aberto { t: 0.0 } } else { Estado::Treme { t: 0.0, dura: 1.1 } };
                }
            }
            Estado::Cospe { t: tc, mut foram } => {
                vira = 3.0;
                // três, uma atrás da outra: a segunda onde você está, a terceira onde vai estar
                if foram < 3 && tc > 0.45 + 0.32 * foram as f32 {
                    let vel = ha.real.with_y(0.0) * VOO;
                    let alvo = hp + vel * [0.0, 0.45, 0.9][foram as usize] + Vec3::new(g.dado.de(-0.5, 0.5), 0.0, g.dado.de(-0.5, 0.5));
                    let alvo = mapa.resolve(alvo, 0.3).with_y(0.0);
                    foram += 1;
                    voz.write(Voz { qual: "fogo", onde: p, volume: 0.6 });
                    faiscas.write(solta(chamine, Vec3::Y, 6, 2.5, 0.2));
                    if let Some(f) = &formas {
                        let marca = cmd.spawn((Mesh3d(f.marca.clone()), MeshMaterial3d(f.quente.clone()), Transform::from_translation(alvo + Vec3::Y * 0.02).with_scale(Vec3::splat(0.2)), NotShadowCaster, DoAndar)).id();
                        cmd.spawn((Escoria { de: chamine, para: alvo, t: 0.0, dono: eu, folga: 0.0, marca }, Mesh3d(f.pelota.clone()), MeshMaterial3d(f.quente.clone()), Transform::from_translation(chamine), DoAndar));
                    }
                }
                g.estado = Estado::Cospe { t: tc + dt, foram };
                if tc > 1.7 {
                    g.boca = g.dado.de(3.0, 5.0);
                    g.folga = 0.4;
                    g.estado = Estado::Caca;
                }
            }
            Estado::Apita { t: ta } => {
                ini.aviso = Some(APITO - ta);
                g.estado = Estado::Apita { t: ta + dt };
                if g.dado.chance(dt * 22.0) {
                    faiscas.write(solta(chamine, Vec3::Y, 3, 4.5, 0.0));
                }
                if ta > APITO {
                    estouros.push((eu, p));
                    m.temp = 200.0;
                    g.antes = m.temp;
                    g.aberto = false;
                    g.pelado = true;
                    g.estado = Estado::Vazio { t: 0.0 };
                    cam.tremor = cam.tremor.max(0.9);
                    voz.write(Voz { qual: "quebra", onde: p, volume: 1.2 });
                    pancadas.write(Pancada { onde: p + Vec3::Y * 0.3, raio: RAIO, impulso: Vec3::Y * 4.5, de: eu });
                    for k in 0..8 {
                        let r = Quat::from_rotation_y(k as f32 * std::f32::consts::FRAC_PI_4) * Vec3::Z;
                        faiscas.write(solta(p + r * 1.1 + Vec3::Y * 0.4, r + Vec3::Y * 0.3, 8, 6.0, 0.9));
                    }
                    if hv.viva() && dist < RAIO && mapa.passa(p, hp, 0.0) {
                        let golpe = Ataque { dano: 24.0, dir, de: p, forte: true };
                        bate_no_heroi(&mut h, &mut hv, &golpe, eu, hp + Vec3::Y, &mut impactos);
                    }
                }
            }
            Estado::Vazio { t: tv } => g.estado = if tv > 1.5 { Estado::Caca } else { Estado::Vazio { t: tv + dt } },
            Estado::Treme { t: tt, dura } => g.estado = if tt > dura { Estado::Caca } else { Estado::Treme { t: tt + dt, dura } },
            Estado::Aberto { t: ta } => g.estado = if ini.aberto() { Estado::Aberto { t: ta + dt } } else { Estado::Caca },
            Estado::Volta { t: tv } => {
                let falta = (g.casa - p).with_y(0.0);
                olhar = if falta.length() > 0.3 { mapa.rumo(p, g.casa).normalize_or(g.frente) } else { Vec3::Z };
                vira = 3.0;
                anda = if falta.length() > 0.3 { olhar * 1.4 } else { Vec3::ZERO };
                g.estado = Estado::Volta { t: tv + dt };
                if vejo && dist < 6.0 {
                    g.estado = Estado::Caca;
                } else if falta.length() <= 0.3 && g.frente.dot(Vec3::Z) > 0.98 || tv > 40.0 {
                    g.aberto = false;
                    g.estado = Estado::Dorme;
                }
            }
            Estado::Cai { t: tc } => g.estado = Estado::Cai { t: tc + dt },
        }
        if g.aberto && ini.vivo() && g.dado.chance(dt * 4.0) {
            faiscas.write(solta(chamine, Vec3::Y, 1, 2.0, 0.0));
        }
        ini.escudo = (!g.pelado && !g.aberto && g.estado == Estado::Caca).then_some(g.frente);
        ini.atacando = matches!(g.estado, Estado::Bate { .. } | Estado::Cospe { .. });
        ini.manso = matches!(g.estado, Estado::Dorme);
        ini.caca = ini.vivo() && !matches!(g.estado, Estado::Dorme | Estado::Volta { .. });
        if vira > 0.0 {
            g.frente = g.frente.lerp(olhar, suave(vira, dt)).normalize_or(dir);
        }
        a.quer = anda + ini.empurra * 0.45;
        t.rotation = Quat::from_rotation_y(g.frente.x.atan2(g.frente.z));
    }
    // o estouro não escolhe lado
    for (_, p) in estouros {
        for (mut i, it, mut iv) in outros.iter_mut().filter(|x| x.0.vivo()) {
            let d = (it.translation - p).with_y(0.0);
            if d.length() > RAIO || !mapa.passa(p, it.translation, 0.0) {
                continue;
            }
            let dir = d.normalize_or(Vec3::Z);
            iv.tira(30.0, Causa::Golpe);
            let quebrou = i.postura.bate(40.0);
            i.levou = Some(Levou { forte: true, quebrou, travou: false, empurra: 6.0 });
            i.empurra = dir * 6.0;
            fato.write(Fato(format!("estourou_em:{}", i.id)));
        }
    }
}

/// A pelota sobe, cai onde o chão avisou, e fica queimando um pouco.
#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn escoria(mut cmd: Commands, tempo: Res<Time>, heroi: Single<(&mut Heroi, &Transform, &mut Vida), Without<Escoria>>, mut q: Query<(Entity, &mut Escoria, &mut Transform)>, mut marcas: Query<&mut Transform, (Without<Escoria>, Without<Heroi>)>, mut impactos: MessageWriter<Impacto>, mut voz: MessageWriter<Voz>, mut faiscas: MessageWriter<Faiscas>) {
    let dt = tempo.delta_secs();
    let (mut h, ht, mut hv) = heroi.into_inner();
    for (e, mut x, mut t) in &mut q {
        let antes = x.t;
        x.t += dt;
        x.folga -= dt;
        let k = (x.t / VOO).min(1.0);
        t.translation = x.de.lerp(x.para, k) + Vec3::Y * (4.0 * k * (1.0 - k) * 1.6);
        if let Ok(mut m) = marcas.get_mut(x.marca) {
            m.scale = Vec3::splat(0.2 + 0.8 * k);
        }
        let d = (ht.translation - x.para).with_y(0.0);
        if antes < VOO && x.t >= VOO {
            voz.write(Voz { qual: "baque", onde: x.para, volume: 0.6 });
            faiscas.write(Faiscas { onde: x.para + Vec3::Y * 0.2, dir: Vec3::Y, quantas: 14, forca: 3.4, brasa: QUEIMA });
            cmd.entity(x.marca).despawn();
            if d.length() < 0.95 && hv.viva() {
                x.folga = 0.8;
                let golpe = Ataque { dano: 10.0, dir: d.normalize_or(Vec3::Z), de: x.para, forte: false };
                bate_no_heroi(&mut h, &mut hv, &golpe, x.dono, ht.translation + Vec3::Y * 0.6, &mut impactos);
            }
        }
        if x.t > VOO {
            // esparramada no chão, some aos poucos
            let resta = 1.0 - (x.t - VOO) / QUEIMA;
            t.scale = Vec3::new(2.2, 0.35, 2.2) * resta.max(0.05).sqrt();
            if resta <= 0.0 {
                cmd.entity(e).despawn();
            } else if d.length() < 0.55 && x.folga <= 0.0 && hv.viva() {
                x.folga = 0.8;
                let golpe = Ataque { dano: 4.0, dir: d.normalize_or(Vec3::Z), de: x.para, forte: false };
                bate_no_heroi(&mut h, &mut hv, &golpe, x.dono, ht.translation + Vec3::Y * 0.4, &mut impactos);
            }
        }
    }
}

fn aro(mut cmd: Commands, q: Query<&Forjado>, mut aros: Query<(Entity, &Aro, &mut Transform)>) {
    for (e, a, mut t) in &mut aros {
        match q.get(a.dono).map(|g| g.estado) {
            Ok(Estado::Apita { t: ta }) => t.scale = Vec3::splat(RAIO * (0.15 + 0.85 * (ta / APITO).min(1.0).sqrt())).with_y(1.0),
            _ => cmd.entity(e).despawn(),
        }
    }
}

fn formas(mut cmd: Commands, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>) {
    let em = Vec3::new;
    let pelota = Verde::default().bola(Vec3::ZERO, em(0.17, 0.15, 0.17), "ffffff").bola(em(0.10, 0.05, 0.04), Vec3::splat(0.09), "ffffff").bola(em(-0.08, 0.0, -0.09), Vec3::splat(0.10), "ffffff");
    let marca = Torus { minor_radius: 0.045, major_radius: 0.88 }.mesh().major_resolution(18).minor_resolution(4).build();
    let aro = Torus { minor_radius: 0.045, major_radius: 0.96 }.mesh().major_resolution(36).minor_resolution(4).build();
    cmd.insert_resource(Formas {
        quente: mats.add(StandardMaterial { base_color: Color::BLACK, emissive: LinearRgba::rgb(6.0, 1.5, 0.15), ..default() }),
        pelota: malhas.add(pelota.malha()),
        marca: malhas.add(marca),
        aro: malhas.add(aro),
    });
}

fn anima(tempo: Res<Time>, mut q: Query<(&Forjado, &mut Animador, &Andador)>) {
    for (g, mut a, anda) in &mut q {
        let v = anda.real.with_y(0.0).length();
        match g.estado {
            Estado::Dorme => {
                a.toca("reza", 0.5, 1.0, false);
                a.ponto(1.6);
            }
            Estado::Acorda { t } if t < 0.05 => a.toca("defende", 0.7, 0.4, false),
            Estado::Acorda { .. } => {}
            Estado::Bate { qual, t, .. } => {
                let b = &BATIDAS[qual];
                if t < 0.05 && a.atual != b.anim {
                    a.toca(b.anim, 0.14, b.vel, false);
                }
                a.ponto(b.vel * curva(t, b.ativo.0, b.ativo.1, b.fim));
            }
            // curvado para a frente: a chaminé aponta para você
            Estado::Cospe { .. } | Estado::Apita { .. } => {
                a.toca("defende", 0.25, 1.0, false);
                a.ponto(0.43);
            }
            Estado::Treme { t, .. } if t < 0.03 => a.toca("apanha", 0.05, 0.8, false),
            Estado::Treme { .. } => {}
            Estado::Aberto { t } if t < 0.05 && a.atual != "apanha" => a.toca("apanha", 0.10, 0.4, false),
            Estado::Aberto { .. } => {}
            Estado::Cai { t } if a.atual != "morre" => {
                a.toca("morre", if t < 0.05 { 0.1 } else { 0.0 }, 1.0, false);
                if t > 1.5 {
                    a.ponto(f32::MAX);
                }
            }
            Estado::Cai { .. } => {}
            _ if v > 0.3 => {
                let rumo = Quat::from_rotation_y(g.frente.x.atan2(g.frente.z)).inverse() * anda.real;
                a.anda(v, rumo.x.atan2(rumo.z), ESCALA, 0.3, tempo.delta_secs());
            }
            _ => a.toca("guarda", 0.30, 0.7, true),
        }
    }
}

/// Uma caldeira com pernas: por baixo das placas só há fogo, e as placas correm para o lado quando ele esquenta.
fn veste(mut cmd: Commands, novos: Query<(Entity, &Animador), (With<Forjado>, Added<Animador>)>, filhos: Query<&Children>, materiais: Query<&GltfMaterialName>, mut malhas: ResMut<Assets<Mesh>>, mut seres: ResMut<Assets<Ser>>, mut mats: ResMut<Assets<StandardMaterial>>) {
    let em = Vec3::new;
    let aqui = |y: f32, r: f32| (Vec3::new(0.0, y, 0.0), r);
    for (e, a) in &novos {
        for f in filhos.iter_descendants(e) {
            if materiais.get(f).is_ok_and(|n| ["cabeca", "cabelo", "olho", "pelo", "casco", "latao", "lenco"].contains(&n.0.as_str())) {
                cmd.entity(f).insert(Visibility::Hidden);
            }
        }
        // o material dos seres limita o brilho pela cor de base; o que brilha sozinho usa o comum
        let mat = mats.add(StandardMaterial { base_color: Color::BLACK, emissive: LinearRgba::rgb(0.3, 0.05, 0.0), ..default() });
        let casca = seres.add(crate::ser::pano(StandardMaterial { perceptual_roughness: 0.8, reflectance: 0.3, ..default() }));
        let mut placas = vec![];
        let mut poe = |osso: &str, solto: bool, v: Verde, quente: bool| -> Option<(Entity, Transform)> {
            let (o, t) = if solto { a.osso(osso).map(|o| (o, Transform::default())) } else { a.prende(osso, Transform::IDENTITY) }?;
            let mut peca = cmd.spawn((Mesh3d(malhas.add(v.malha())), t, ChildOf(o)));
            if quente {
                peca.insert(MeshMaterial3d(mat.clone()));
            } else {
                peca.insert(MeshMaterial3d(casca.clone()));
            }
            Some((peca.id(), t))
        };
        // cabeça: uma bigorna, com a fresta por onde ele olha
        let cabeca = Verde::default()
            .cano(&[aqui(1.56, 0.10), aqui(1.66, 0.085), aqui(1.70, 0.15), aqui(1.84, 0.16), aqui(1.86, 0.0)], 6, FERRO[1])
            .cano(&[(em(0.0, 1.80, 0.10), 0.085), (em(0.0, 1.82, 0.30), 0.045), (em(0.0, 1.83, 0.38), 0.0)], 5, FERRO[2])
            .cano(&[(em(0.0, 1.80, -0.10), 0.095), (em(0.0, 1.80, -0.24), 0.090), (em(0.0, 1.80, -0.25), 0.0)], 4, FERRO[1]);
        poe("head", false, cabeca, false);
        poe("head", false, Verde::default().cano(&[(em(-0.10, 1.735, 0.125), 0.022), (em(0.10, 1.735, 0.125), 0.022)], 4, "ffffff"), true);
        // o tronco é a fornalha: brasa por dentro, aros por fora
        poe("spine_03", false, Verde::default().cano(&[aqui(1.10, 0.14), aqui(1.18, 0.235), aqui(1.48, 0.250), aqui(1.60, 0.19), aqui(1.61, 0.0)], 9, "ffffff").cano(&[(em(0.12, 1.985, -0.27), 0.088), (em(0.12, 2.015, -0.27), 0.080), (em(0.12, 2.016, -0.27), 0.0)], 7, "ffffff"), true);
        let mut aros = Verde::default();
        for (y, r) in [(1.12, 0.235), (1.52, 0.245)] {
            aros = aros.cano(&[aqui(y - 0.035, r), aqui(y + 0.035, r)], 9, FERRO[2]);
        }
        // a chaminé, nas costas, um pouco torta
        aros = aros.cano(&[(em(0.06, 1.40, -0.20), 0.085), (em(0.07, 1.74, -0.24), 0.075), (em(0.12, 1.92, -0.27), 0.080), (em(0.12, 1.94, -0.27), 0.105), (em(0.12, 2.00, -0.27), 0.105)], 7, FERRO[0]);
        poe("spine_03", false, aros, false);
        // quatro placas em volta: fechadas, só sobra uma fresta
        for k in 0..4 {
            let gira = (k as f32 + 0.5) * std::f32::consts::FRAC_PI_2;
            let r = em(gira.sin(), 0.0, gira.cos());
            let l = r.cross(Vec3::Y);
            let mut v = Verde::default();
            for j in 0..3 {
                let x = (j as f32 - 1.0) * 0.105;
                v = v.cano(&[(r * 0.24 + l * x * 1.2 + Vec3::Y * 1.17, 0.068), (r * (0.27 - x.abs() * 0.25) + l * x * 1.2 + Vec3::Y * 1.34, 0.072), (r * 0.24 + l * x * 1.2 + Vec3::Y * 1.49, 0.060)], 4, FERRO[(j + k) % 2]);
            }
            // um rebite em cada ponta
            for y in [1.21, 1.45] {
                v = v.bola(r * 0.32 + Vec3::Y * y, Vec3::splat(0.018), FERRO[2]);
            }
            placas.extend(poe("spine_03", false, v, false).map(|(e, t)| (e, t, r * 0.20 - Vec3::Y * 0.10)));
        }
        // ombros
        for x in [-1.0, 1.0] {
            let v = Verde::default().cano(&[(em(x * 0.18, 1.58, 0.0), 0.10), (em(x * 0.30, 1.56, 0.0), 0.15), (em(x * 0.40, 1.44, 0.0), 0.11), (em(x * 0.41, 1.42, 0.0), 0.0)], 6, FERRO[0]);
            placas.extend(poe("spine_03", false, v, false).map(|(e, t)| (e, t, em(x * 0.17, 0.10, 0.0))));
        }
        // saia de chapa, curta
        let mut saia = Verde::default().cano(&[aqui(1.08, 0.16), aqui(1.00, 0.19)], 8, FERRO[2]);
        for k in 0..6 {
            let gira = (k as f32 + 0.5) / 6.0 * std::f32::consts::TAU;
            let r = em(gira.cos(), 0.0, gira.sin());
            saia = saia.cano(&[(r * 0.17 + Vec3::Y * 1.02, 0.085), (r * 0.25 + Vec3::Y * 0.72, 0.095), (r * 0.25 + Vec3::Y * 0.70, 0.0)], 4, FERRO[k % 2]);
        }
        poe("pelvis", false, saia, false);
        let eixo = |z: f32, x: f32| em(-0.031 + x, 0.12, z);
        // malho: um bloco atravessado no cabo
        poe("hand_r", true, Verde::default().cano(&[(eixo(-0.30, 0.0), 0.022), (eixo(0.86, 0.0), 0.026)], 5, "5a3a2a").cano(&[(eixo(0.84, -0.24), 0.0), (eixo(0.84, -0.235), 0.125), (eixo(0.84, 0.235), 0.125), (eixo(0.84, 0.24), 0.0)], 6, FERRO[1]).cano(&[(eixo(0.84, -0.17), 0.135), (eixo(0.84, -0.13), 0.135)], 6, FERRO[2]).cano(&[(eixo(0.84, 0.13), 0.135), (eixo(0.84, 0.17), 0.135)], 6, FERRO[2]), false);
        poe("hand_r", true, Verde::default().cano(&[(eixo(0.84, -0.07), 0.140), (eixo(0.84, 0.07), 0.140)], 6, "ffffff"), true);
        // a chapa: porta de fornalha arrancada, com as dobradiças
        let mut chapa = Verde::default().cano(&[(eixo(-0.46, 0.0), 0.0), (eixo(-0.45, 0.0), 0.30), (eixo(0.10, 0.0), 0.34), (eixo(0.45, 0.0), 0.30), (eixo(0.46, 0.0), 0.0)], 8, FERRO[1]);
        for z in [-0.28, 0.02, 0.30] {
            chapa = chapa.cano(&[(eixo(z - 0.045, 0.0), 0.355), (eixo(z + 0.045, 0.0), 0.355)], 8, FERRO[2]);
        }
        let chapa = poe("hand_l", true, chapa.escala(em(1.0, 0.24, 1.0), em(-0.031, 0.22, 0.0)), false).map(|x| x.0);
        cmd.entity(e).insert(Caldeira { mat, casca, dita: Vec2::NEG_ONE, placas, chapa, abre: 0.0 });
    }
}

const FERRO: [&str; 3] = ["33283e", "5a4462", "7e5638"];

/// A cor do ferro diz em que pé está a luta: vermelho escuro, laranja, e quase branco antes do estouro.
fn brilha(tempo: Res<Time>, mut q: Query<(&Forjado, &Materia, &mut Caldeira)>, mut seres: ResMut<Assets<Ser>>, mut mats: ResMut<Assets<StandardMaterial>>, mut pecas: Query<(&mut Transform, &mut Visibility)>) {
    let dt = tempo.delta_secs();
    for (g, m, mut c) in &mut q {
        let apita = if let Estado::Apita { t } = g.estado { 0.5 + 0.5 * (t * 26.0).sin() } else { 0.0 };
        let k = ((m.temp - 60.0) / 760.0).clamp(0.0, 1.1) + apita * 0.6;
        let k = if matches!(g.estado, Estado::Cai { .. }) { k * 0.4 } else { k };
        // trocar material custa um envio à placa: só quando dá para ver
        let agora = Vec2::new(k, (m.total() / m.cabe()).min(1.0));
        if (agora - c.dita).abs().max_element() > 0.03 {
            c.dita = agora;
            // por fora só fica rubro quando está quase no limite; molhado, escurece
            if let Some(mut s) = seres.get_mut(&c.casca) {
                let r = ((k - 0.84) / 0.3).clamp(0.0, 1.0);
                s.base.emissive = LinearRgba::rgb(1.1 * r * r, 0.10 * r * r, 0.0);
                s.base.base_color = LinearRgba::gray(1.0 - 0.4 * agora.y).into();
            }
            if let Some(mut s) = mats.get_mut(&c.mat) {
                s.emissive = LinearRgba::rgb(0.25 + 6.0 * k * k, 0.03 + 2.2 * k * k * k, 0.02 + 0.5 * k.powi(5));
            }
        }
        let quer = if g.aberto || matches!(g.estado, Estado::Apita { .. }) { 1.0 } else { 0.0 };
        if (quer - c.abre).abs() > 0.004 {
            c.abre += (quer - c.abre) * suave(9.0, dt);
            for (e, base, vai) in &c.placas {
                if let Ok((mut t, _)) = pecas.get_mut(*e) {
                    *t = *base * Transform::from_translation(*vai * c.abre);
                }
            }
        }
        if let Some((_, mut v)) = c.chapa.and_then(|e| pecas.get_mut(e).ok()) {
            v.set_if_neq(if g.pelado { Visibility::Hidden } else { Visibility::Inherited });
        }
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn da_tempo_de_sair_do_estouro() {
        // andando depressa, do centro até fora do círculo, com folga
        assert!(RAIO / APITO < 5.2 * 0.5);
        assert!(BATIDAS.iter().all(|b| b.ativo.0 >= 0.6 && b.ativo.1 > b.ativo.0 && b.fim > b.ativo.1));
    }

    #[test]
    fn as_formas_vem_em_ordem() {
        assert!(REPOUSO < FRIO && FRIO < BRASA && BRASA < ESTOURA);
        // a primeira abertura não demora mais que uma luta
        assert!((BRASA - REPOUSO) / SOBE < 12.0);
    }

    #[test]
    fn agua_em_ferro_quente_trinca_e_em_frio_nao() {
        let r = Regras::carrega();
        let joga = |temp: f32| {
            let mut m = Materia::caldeira(&r, REPOUSO, temp);
            let mut agua = [0.0; crate::materia::N];
            agua[r.sub("agua")] = m.cabe();
            m.molha(&agua);
            m.passo(&r, 0.0, false, 1.0 / 30.0);
            (temp - m.temp, m.dano)
        };
        let (queda, dano) = joga(700.0);
        assert!(queda > TEMPERA && dano > 20.0 && dano < VIDA * 0.7, "{queda} {dano}");
        assert!(joga(REPOUSO).1 < 1.0);
    }
}
