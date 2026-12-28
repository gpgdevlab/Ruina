//! O Ídolo: uma imagem de VULKAR que os fiéis montaram com sucata da frota. Não é o Eco, e o jogo não diz por que ela anda.
use bevy::gltf::GltfMaterialName;
use bevy::prelude::*;

use crate::boneco::{Animador, Corpo};
use crate::camera::{suave, CameraJogo};
use crate::coisa::Pancada;
use crate::comando::Fase;
use crate::fisica::{Andador, Camada, Movimento};
use crate::heroi::{AcaoHeroi, Heroi, Recebeu};
use crate::impacto::Impacto;
use crate::inimigo::{bate_no_heroi, Especies, Inimigo};
use crate::luta::{curva, Ataque, Postura};
use crate::ser::Ser;
use crate::som::Voz;
use crate::materia::{Materia, Regras};
use crate::mundo::Presenca;
use crate::partida::{self, curto, v3};
use crate::rastro::Faiscas;
use crate::vida::Vida;

#[derive(Clone, Copy, PartialEq, Debug)]
enum Estado {
    Espera,
    Persegue,
    /// golpe de martelo: 0 = de cima, 1 = giro
    Bate { qual: usize, t: f32, valeu: bool },
    Descansa { t: f32 },
    /// `dura`: apanhar em sequência prende cada vez menos
    Treme { t: f32, dura: f32 },
    /// a postura quebrou: de joelhos até ela voltar
    Aberto { t: f32 },
    Cai { t: f32 },
}

struct Batida {
    anim: &'static str,
    vel: f32,
    ativo: (f32, f32),
    fim: f32,
    alcance: f32,
    /// abertura do golpe: 1 = só na frente, -1 = em volta
    cone: f32,
    dano: f32,
    forte: bool,
}

const VIDA: f32 = 300.0;
const TAM: f32 = 1.28;

const BATIDAS: [Batida; 2] = [
    Batida { anim: "pesado", vel: 0.85, ativo: (0.98, 1.22), fim: 2.0, alcance: 2.9, cone: 0.55, dano: 24.0, forte: true },
    Batida { anim: "giro", vel: 0.85, ativo: (0.80, 1.10), fim: 1.85, alcance: 2.7, cone: -0.1, dano: 16.0, forte: false },
];

#[derive(Component)]
pub struct Idolo {
    estado: Estado,
    frente: Vec3,
    casa: Vec3,
    conta: usize,
    /// qual dos rostos do arquivo é o dele: cada imagem foi montada por gente diferente
    rosto: usize,
}

/// O que acende nele: a fornalha do peito, os olhos e a boca da marreta.
#[derive(Component)]
struct Fornalha {
    /// (malha, brilho de origem): o brilho só aparece quando o material já é o dos seres
    brasas: Vec<(Entity, Option<LinearRgba>)>,
    luz: Entity,
    forca: f32,
    /// a força que os materiais mostram agora
    dita: f32,
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, nasce).add_systems(Update, (acende, brilha).chain().in_set(Fase::Mostrar)).add_systems(Update, (pensa, anima).chain().in_set(Fase::Agir).in_set(Especies).after(AcaoHeroi).before(Movimento));
}

fn nasce(mut cmd: Commands, regras: Res<Regras>) {
    for (rosto, p) in [Vec3::new(1.4, 0.0, -3.0), Vec3::new(-1.6, 0.0, -14.5)].into_iter().enumerate() {
        cmd.spawn((
            Inimigo::novo("idolo", "Imagem de Vulkar", 0.6, 2.35, Postura::nova(110.0, 4.5)),
            Idolo { estado: Estado::Espera, frente: Vec3::Z, casa: p, conta: 0, rosto },
            Corpo { arquivo: "idolo.glb", escala: TAM },
            Transform::from_translation(p),
            Visibility::default(),
            (Vida::nova(VIDA), Materia::idolo(&regras), Presenca { raio: 0.6, meio: 1.1, no_chao: true }, Andador::novo(0.6, 2.4, Camada::Corpo)),
        ));
    }
}

impl Idolo {
    pub fn guarda(&self, r: &Regras, ini: &Inimigo, t: &Transform, v: &Vida, m: &Materia) -> partida::Idolo {
        let caiu = if let Estado::Cai { t } = self.estado { Some(curto(t)) } else { None };
        // no meio da briga, ele volta para o lugar dele: ninguém abre a partida debaixo de uma marreta
        let onde = if ini.cacando() { self.casa } else { t.translation };
        partida::Idolo { rosto: self.rosto, onde: v3(onde), frente: v3(self.frente), vida: curto(v.fracao()), caiu, corpo: partida::Corpo::de(r, m) }
    }
    /// Como estava na partida guardada, ou como nasce se ela não falar dele.
    pub fn refaz(&mut self, r: &Regras, de: &[partida::Idolo], ini: &mut Inimigo, t: &mut Transform, a: &mut Andador, v: &mut Vida, m: &mut Materia) {
        let salvo = de.iter().find(|x| x.rosto == self.rosto);
        let caiu = salvo.and_then(|x| x.caiu);
        (self.estado, self.conta) = (caiu.map_or(Estado::Espera, |t| Estado::Cai { t: t.max(1.0) }), 0);
        self.frente = salvo.map_or(Vec3::Z, |x| Vec3::from(x.frente)).normalize_or(Vec3::Z);
        *t = Transform::from_translation(salvo.map_or(self.casa, |x| x.onde.into())).with_rotation(Quat::from_rotation_y(self.frente.x.atan2(self.frente.z)));
        *v = Vida::nova(v.cheia);
        v.atual = v.cheia * if caiu.is_some() { 0.0 } else { salvo.map_or(1.0, |x| x.vida.clamp(0.01, 1.0)) };
        *m = salvo.map_or(Materia::idolo(r), |x| x.corpo.em(r, Materia::idolo(r)));
        a.firma();
        a.fantasma = caiu.is_some();
        ini.refaz(caiu.is_some());
    }
}

type Corpos<'a> = (Entity, &'a mut Idolo, &'a mut Inimigo, &'a mut Transform, &'a mut Andador, &'a mut Vida, &'a mut Materia, Option<&'a Animador>);

#[allow(clippy::too_many_arguments)]
fn pensa(tempo: Res<Time>, regras: Res<Regras>, mut faiscas: MessageWriter<Faiscas>, mut pancadas: MessageWriter<Pancada>, mut impactos: MessageWriter<Impacto>, mut voz: MessageWriter<Voz>, mut cam: Single<&mut CameraJogo>, heroi: Single<(&mut Heroi, &Transform, &mut Vida), Without<Inimigo>>, mut q: Query<Corpos>) {
    let dt = tempo.delta_secs();
    let (mut h, ht, mut hv) = heroi.into_inner();
    for (eu, mut i, mut ini, mut t, mut a, mut v, mut corpo, anim) in &mut q {
        // não importa se foi lâmina, fogo ou água fria: sem vida, cai
        if !v.viva() && ini.vivo() {
            i.estado = Estado::Cai { t: 0.0 };
            ini.caiu = true;
            a.fantasma = true;
        }
        if let Some(l) = ini.levou.take().filter(|_| ini.vivo()) {
            if l.quebrou {
                i.estado = Estado::Aberto { t: 0.0 };
            } else if !ini.aberto() && (l.forte || !matches!(i.estado, Estado::Bate { .. })) {
                // golpe fraco não interrompe a martelada: dá motivo para esquivar, aparar ou bater forte
                let k = ini.abala();
                if k > 0.0 {
                    i.estado = Estado::Treme { t: 0.0, dura: 0.45 * k };
                }
            }
        }
        let d = (ht.translation - t.translation).with_y(0.0);
        let dist = d.length();
        let dir = d.normalize_or(i.frente);
        let mut anda = Vec3::ZERO;
        let mut mira = 0.0;
        let vivo = hv.viva();
        ini.aviso = None;
        match i.estado {
            Estado::Espera => {
                if dist < 9.0 && vivo {
                    i.estado = Estado::Persegue;
                }
            }
            Estado::Persegue => {
                mira = 5.0;
                if !vivo || dist > 15.0 {
                    let volta = (i.casa - t.translation).with_y(0.0);
                    anda = volta.clamp_length_max(1.3);
                    if volta.length() < 0.3 {
                        i.estado = Estado::Espera;
                    }
                } else if dist < 2.3 {
                    let qual = i.conta % 3 % 2;
                    i.conta += 1;
                    i.estado = Estado::Bate { qual, t: 0.0, valeu: false };
                } else {
                    anda = dir * 1.75;
                }
            }
            Estado::Bate { qual, t: tb, mut valeu } => {
                let b = &BATIDAS[qual];
                let tb = tb + dt;
                if tb < b.ativo.0 * 0.75 {
                    mira = 3.0;
                    anda = dir * if dist > 1.7 { 0.9 } else { 0.0 };
                }
                if !valeu && tb < b.ativo.1 {
                    ini.aviso = Some(b.ativo.0 - tb);
                }
                let mut aparado = false;
                if !valeu && tb > b.ativo.0 && tb < b.ativo.1 && dist < b.alcance && i.frente.dot(dir) > b.cone && vivo {
                    valeu = true;
                    let golpe = Ataque { dano: b.dano, dir, de: t.translation, forte: b.forte };
                    aparado = bate_no_heroi(&mut h, &mut hv, &golpe, eu, ht.translation - dir * 0.45 + Vec3::Y * 1.3, &mut impactos) == Recebeu::Aparou;
                }
                if qual == 0 && tb - dt < b.ativo.0 + 0.08 && tb >= b.ativo.0 + 0.08 && !aparado {
                    cam.tremor = cam.tremor.max(0.6);
                    voz.write(Voz { qual: "martelo", onde: t.translation, volume: 1.2 });
                    faiscas.write(Faiscas { onde: t.translation + i.frente * 1.9 + Vec3::Y * 0.1, dir: Vec3::Y * 0.9, quantas: 34, forca: 6.0, brasa: 0.5 });
                    pancadas.write(Pancada { onde: t.translation + i.frente * 1.9 + Vec3::Y * 0.2, raio: 1.7, impulso: i.frente * 5.0 + Vec3::Y * 4.0, de: eu });
                }
                i.estado = if tb > b.fim { Estado::Descansa { t: 0.0 } } else { Estado::Bate { qual, t: tb, valeu } };
                if aparado {
                    // a própria força volta para ele
                    ini.empurra = -dir * 3.5;
                    let quebrou = ini.aparado(38.0, eu, t.translation, &mut impactos);
                    i.estado = if quebrou { Estado::Aberto { t: 0.0 } } else { Estado::Treme { t: 0.0, dura: 1.0 } };
                }
            }
            Estado::Descansa { t: td } => {
                mira = 2.0;
                i.estado = if td + dt > 0.9 { Estado::Persegue } else { Estado::Descansa { t: td + dt } };
            }
            Estado::Treme { t: tt, dura } => i.estado = if tt + dt > dura { Estado::Persegue } else { Estado::Treme { t: tt + dt, dura } },
            Estado::Aberto { t: ta } => i.estado = if ini.aberto() { Estado::Aberto { t: ta + dt } } else { Estado::Descansa { t: 0.2 } },
            Estado::Cai { t: tc } => {
                i.estado = Estado::Cai { t: tc + dt };
                // cena de teste: ele se remonta, mas só depois de dar tempo de explorar o templo com calma
                if tc > 45.0 && dist > 7.0 {
                    *v = Vida::nova(v.cheia);
                    *corpo = Materia::idolo(&regras);
                    a.fantasma = false;
                    ini.caiu = false;
                    ini.postura = Postura::nova(ini.postura.cheia, ini.postura.dura);
                    i.estado = Estado::Espera;
                    t.translation = i.casa;
                }
            }
        }
        ini.atacando = matches!(i.estado, Estado::Bate { .. });
        ini.caca = !matches!(i.estado, Estado::Espera | Estado::Cai { .. });
        if mira > 0.0 {
            i.frente = i.frente.lerp(dir, suave(mira, dt)).normalize_or(dir);
        }
        let engrena = if i.estado == Estado::Persegue { anim.map_or(1.0, |x| tranco(x.fase)) } else { 1.0 };
        a.quer = anda * engrena + ini.empurra;
        t.rotation = Quat::from_rotation_y(i.frente.x.atan2(i.frente.z));
    }
}

impl Idolo {
    /// Quanto a cabeça dele obedece ao olhar: no meio de um golpe, o corpo inteiro é da marreta.
    pub fn atento(&self) -> f32 {
        match self.estado {
            Estado::Espera | Estado::Persegue | Estado::Descansa { .. } => 1.0,
            Estado::Bate { .. } => 0.5,
            _ => 0.0,
        }
    }
}

/// Ele não anda, ele engrena: cada passo é um tranco e uma parada. A média no tempo continua 1 (há um teste
/// para isso), então ele chega na mesma hora de antes.
fn tranco(fase: f32) -> f32 {
    let u = (fase * 2.0).fract();
    // o pé toca em u = 0: ali ele trava, e solta o peso no meio do passo
    0.45 + 1.772 * (u * std::f32::consts::PI).sin().powi(2)
}

/// Quando o modelo chega: cada ídolo ganha brasas só dele e fica com um rosto só.
#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn acende(mut cmd: Commands, nomes: Query<&Name>, novos: Query<(Entity, &Idolo, &Animador), Added<Animador>>, filhos: Query<&Children>, materiais: Query<&GltfMaterialName>) {
    for (e, i, a) in &novos {
        let mut brasas = vec![];
        for f in filhos.iter_descendants(e) {
            if let Some(r) = nomes.get(f).ok().and_then(|n| n.strip_prefix("rosto")) {
                if !r.starts_with(&i.rosto.to_string()) {
                    cmd.entity(f).insert(Visibility::Hidden);
                }
            }
            if materiais.get(f).is_ok_and(|n| n.0 == "brasa") {
                brasas.push((f, None));
            }
        }
        let luz = cmd.spawn((PointLight { color: Color::srgb(1.0, 0.45, 0.14), range: 4.5, intensity: 0.0, radius: 0.12, ..default() }, Transform::from_xyz(0.0, 0.12, 0.45), Visibility::default())).id();
        if let Some(p) = a.osso("spine_03") {
            cmd.entity(p).add_child(luz);
        }
        cmd.entity(e).insert(Fornalha { brasas, luz, forca: 0.0, dita: 0.0 });
    }
}

/// O fogo dele conta o que vem: respira enquanto dorme, sobe quando a marreta sobe, some quando ele cai.
fn brilha(tempo: Res<Time>, mut q: Query<(&Idolo, &mut Fornalha)>, mut malhas: Query<&mut MeshMaterial3d<Ser>>, mut mats: ResMut<Assets<Ser>>, mut luzes: Query<&mut PointLight>) {
    let t = tempo.elapsed_secs();
    for (i, mut f) in &mut q {
        let treme = (t * 17.0).sin() * (t * 11.3 + 1.0).sin();
        let (quer, pressa) = match i.estado {
            Estado::Espera => (0.42 + 0.14 * (t * 1.3 + i.rosto as f32 * 2.0).sin(), 2.0),
            Estado::Persegue | Estado::Descansa { .. } => (0.95 + 0.08 * treme, 5.0),
            Estado::Bate { qual, t, .. } => {
                let a = BATIDAS[qual].ativo;
                if t < a.1 { (1.0 + 1.2 * (t / a.0).min(1.0).powi(2), 14.0) } else { (0.6, 5.0) }
            }
            Estado::Treme { .. } => (1.5, 20.0),
            Estado::Aberto { .. } => (0.22 + 0.16 * treme.abs(), 9.0),
            Estado::Cai { .. } => (0.0, 1.1),
        };
        f.forca += (quer - f.forca) * suave(pressa, tempo.delta_secs());
        let forca = f.forca;
        // cada troca de material é um envio para a placa: só quando dá para ver
        let muda = (forca - f.dita).abs() > 0.015;
        if muda {
            f.dita = forca;
        }
        for (e, cor) in &mut f.brasas {
            if !muda && cor.is_some() {
                continue;
            }
            let Ok(mut h) = malhas.get_mut(*e) else { continue };
            // na primeira vez, uma cópia só dele: senão os dois ídolos pulsam juntos
            if cor.is_none() {
                let Some(m) = mats.get(&h.0).cloned() else { continue };
                *cor = Some(m.base.emissive);
                h.0 = mats.add(m);
            }
            if let (Some(mut m), Some(cor)) = (mats.get_mut(&h.0), *cor) {
                // laranja é o normal; branco de tão quente é aviso de pancada
                m.base.emissive = cor * forca * forca * 0.30;
            }
        }
        if let Ok(mut l) = luzes.get_mut(f.luz) {
            l.intensity = 26_000.0 * f.forca;
        }
    }
}

fn anima(tempo: Res<Time>, mut q: Query<(&Idolo, &mut Animador, &Andador)>) {
    for (i, mut a, anda) in &mut q {
        match i.estado {
            Estado::Persegue if anda.real.length() > 0.12 => {
                let rumo = Quat::from_rotation_y(i.frente.x.atan2(i.frente.z)).inverse() * anda.real;
                a.anda(anda.real.length(), rumo.x.atan2(rumo.z) * 0.5, TAM, 0.30, tempo.delta_secs());
            }
            Estado::Espera | Estado::Descansa { .. } | Estado::Persegue => a.toca("parado", 0.35, 0.8, true),
            Estado::Bate { qual, t, .. } => {
                let b = &BATIDAS[qual];
                if t < 0.05 && a.atual != b.anim {
                    a.toca(b.anim, 0.14, b.vel, false);
                }
                a.ponto(b.vel * curva(t, b.ativo.0, b.ativo.1, b.fim));
            }
            Estado::Treme { t, .. } if t < 0.03 => a.toca("apanha", 0.05, 0.9, false),
            Estado::Aberto { t } if t < 0.05 && a.atual != "ajoelha" => a.toca("ajoelha", 0.12, 1.7, false),
            Estado::Cai { t } if a.atual != "morre" => {
                a.toca("morre", if t < 0.05 { 0.1 } else { 0.0 }, 1.1, false);
                // já estava no chão quando a partida abriu
                if t > 0.9 {
                    a.ponto(f32::MAX);
                }
            }
            _ => {}
        }
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn andar_aos_trancos_nao_atrasa_ninguem() {
        let (mut fase, mut t) = (0.0, 0.0);
        while fase < 10.0 {
            fase += tranco(fase) * 0.001;
            t += 0.001;
        }
        assert!((t - 10.0f32).abs() < 0.1, "{t}");
    }
}
