//! Os sons. Este módulo só observa o que aconteceu no jogo e toca: a luta não sabe que existe áudio.
use std::collections::HashMap;

use bevy::audio::Volume;
use bevy::prelude::*;

use crate::caminho::Dobra;
use crate::boneco::Animador;
use crate::camera::CameraJogo;
use crate::carga::Carga;
use crate::cena::acaso;
use crate::comando::Fase;
use crate::coisa::{Catalogo, Quebrou};
use crate::fisica::Andador;
use crate::heroi::{Estado, Gesto, Heroi};
use crate::impacto::{Impacto, Tipo};
use crate::inimigo::Inimigo;
use crate::luta::Armas;
use crate::materia::Acontece;
use crate::mundo::Aconteceu;

#[derive(Resource)]
struct Sons(HashMap<&'static str, Vec<Handle<AudioSource>>>);

pub fn plugin(app: &mut App) {
    app.add_message::<Voz>().add_systems(Startup, carrega).add_systems(Update, (ambiente, do_heroi, dos_inimigos, dos_impactos, do_mundo, vozes).in_set(Fase::Mostrar));
}

fn carrega(mut cmd: Commands, arquivos: Res<AssetServer>) {
    let mut m = HashMap::new();
    for (nome, n) in [("corte", 3), ("acerto", 3), ("passo", 4), ("pesado", 2), ("vidro", 2), ("barro", 2), ("madeira", 2), ("trina", 3), ("guincho", 2), ("soluco", 2), ("lambida", 2), ("vento", 2), ("fino", 2), ("baque", 2), ("talho", 2), ("rosna", 2), ("morde", 2), ("ganido", 2)] {
        m.insert(nome, (1..=n).map(|i| arquivos.load(format!("sons/{nome}{i}.ogg"))).collect());
    }
    for nome in ["martelo", "rola", "dor", "cai", "caminho", "ambiente", "vapor", "acende", "trinca", "gole", "fogo", "ronrona", "puf", "aparo", "bloqueio", "quebra", "uiva", "impeto", "menu", "escolhe", "ponto", "promessa"] {
        m.insert(nome, vec![arquivos.load(format!("sons/{nome}.ogg"))]);
    }
    cmd.insert_resource(Sons(m));
}

impl Sons {
    fn toca(&self, cmd: &mut Commands, nome: &str, volume: f32, semente: f32) {
        let v = &self.0[nome];
        let som = v[(acaso(semente) * v.len() as f32) as usize % v.len()].clone();
        // um pouco mais grave ou mais agudo a cada vez: repetição idêntica cansa rápido
        let ajuste = PlaybackSettings::DESPAWN.with_volume(Volume::Linear(volume)).with_speed(0.93 + 0.14 * acaso(semente + 0.3));
        cmd.spawn((AudioPlayer::new(som), ajuste));
    }
}

fn ambiente(mut cmd: Commands, sons: Res<Sons>, carga: Res<Carga>, mut feito: Local<bool>) {
    if carga.pronto && !*feito {
        *feito = true;
        cmd.spawn((AudioPlayer::new(sons.0["ambiente"][0].clone()), PlaybackSettings::LOOP.with_volume(Volume::Linear(0.55))));
        // a chama toca sempre, muda; quem dá volume a ela é o fogo que houver por perto
        cmd.spawn((AudioPlayer::new(sons.0["fogo"][0].clone()), PlaybackSettings::LOOP.with_volume(Volume::Linear(0.0)), Chama(0.0)));
    }
}

/// Mais longe, mais baixo.
fn longe(a: Vec3, b: Vec3) -> f32 {
    1.0 / (1.0 + (a.distance(b) / 6.0).powi(2))
}

/// Alguém fez um barulho. `qual` é o nome de um som de `carrega`.
#[derive(Message, Clone, Copy)]
pub struct Voz {
    pub qual: &'static str,
    pub onde: Vec3,
    pub volume: f32,
}

fn vozes(mut cmd: Commands, sons: Res<Sons>, real: Res<Time<Real>>, cam: Single<&Transform, With<CameraJogo>>, mut q: MessageReader<Voz>) {
    // o que está longe demais não conta, e um bando inteiro assustado de uma vez não pode virar gritaria
    let perto = q.read().map(|v| (v.qual, v.volume * longe(v.onde, cam.translation))).filter(|v| v.1 > 0.02);
    for (i, (qual, volume)) in perto.enumerate().take(4) {
        sons.toca(&mut cmd, qual, volume, real.elapsed_secs() + i as f32 * 0.37);
    }
}

#[derive(Component)]
struct Chama(f32);

#[allow(clippy::too_many_arguments)]
fn do_mundo(
    mut cmd: Commands,
    sons: Res<Sons>,
    cat: Res<Catalogo>,
    real: Res<Time<Real>>,
    cam: Single<&Transform, With<CameraJogo>>,
    mut quebrou: MessageReader<Quebrou>,
    mut mundo: MessageReader<Aconteceu>,
    mut chama: Query<(&mut Chama, &mut AudioSink)>,
    mut ultimo: Local<HashMap<&'static str, f32>>,
) {
    let (s, dt) = (real.elapsed_secs(), real.delta_secs());
    for q in quebrou.read() {
        let nome = match cat.tipos[q.tipo].material.as_str() {
            "vidro" => "vidro",
            "barro" => "barro",
            _ => "madeira",
        };
        sons.toca(&mut cmd, nome, longe(q.onde, cam.translation) * 1.1, s);
    }
    // muita célula acende no mesmo instante: um som de cada tipo por vez, o do lugar mais perto
    let (mut perto, mut fogo, mut ouviu) = (HashMap::<&'static str, f32>::new(), 0.0, false);
    for a in mundo.read() {
        ouviu = true;
        let v = longe(a.onde, cam.translation);
        let (nome, v) = match a.o {
            Acontece::Arde(_, kw) => {
                fogo += v * (kw / 60.0).min(1.0);
                continue;
            }
            Acontece::Pegou(_) => ("acende", v * 0.7),
            Acontece::Vapor(_, q) => ("vapor", v * (q * 40.0).clamp(0.15, 0.8)),
            Acontece::Trincou(_, dano) => ("trinca", v * (dano / 25.0).clamp(0.3, 1.0)),
            Acontece::Apagou(_) => continue,
        };
        let maior = perto.entry(nome).or_insert(0.0);
        *maior = maior.max(v);
    }
    for (nome, v) in perto {
        if ultimo.get(nome).is_none_or(|t| s - t > 0.35) {
            ultimo.insert(nome, s);
            sons.toca(&mut cmd, nome, v, s);
        }
    }
    for (mut c, mut som) in &mut chama {
        // as regras rodam a 10 Hz; entre um tique e outro o volume só desliza
        if ouviu {
            c.0 = 1.0 - (-fogo * 0.5).exp();
        } else {
            c.0 *= (-1.5 * dt).exp();
        }
        let agora = som.volume().to_linear();
        som.set_volume(Volume::Linear(agora + (c.0 * 0.9 - agora) * (1.0 - (-5.0 * dt).exp())));
    }
}

#[derive(Default)]
struct Antes {
    estado: Option<Estado>,
    corta: Option<u8>,
    barras: u8,
    passos: u32,
}

#[allow(clippy::too_many_arguments)]
fn do_heroi(mut cmd: Commands, sons: Res<Sons>, armas: Res<Armas>, real: Res<Time<Real>>, q: Single<(&Heroi, &Animador, &Andador)>, mut dobras: MessageReader<Dobra>, mut a: Local<Antes>) {
    let (h, anim, anda) = *q;
    let s = real.elapsed_secs();
    // o som sai quando o pé da animação toca o chão, e correndo pisa mais forte
    if anim.passos != a.passos && h.estado == Estado::Livre {
        let v = anda.real.length();
        sons.toca(&mut cmd, "passo", 0.28 + 0.045 * v.min(8.0), s);
    }
    a.passos = anim.passos;
    // golpe de duas mãos seguidas são dois sons
    if h.cortando() && h.corta != a.corta {
        let vento = match armas.armas[h.arma].massa {
            m if m > 2.0 => "vento",
            m if m < 0.7 => "fino",
            _ => "corte",
        };
        sons.toca(&mut cmd, vento, 0.6, s);
    }
    a.corta = h.corta;
    if h.impeto.0 as u8 > a.barras {
        sons.toca(&mut cmd, "impeto", 0.5, 0.5);
    }
    a.barras = h.impeto.0 as u8;
    let mudou = a.estado.is_none_or(|x| std::mem::discriminant(&x) != std::mem::discriminant(&h.estado));
    match h.estado {
        Estado::Esquiva { .. } if mudou => sons.toca(&mut cmd, "rola", 0.6, s),
        Estado::Apanha { .. } | Estado::Caido { .. } if mudou => sons.toca(&mut cmd, "dor", 0.9, s),
        Estado::Gesto { qual, .. } if mudou => match qual {
            Gesto::Bebe => sons.toca(&mut cmd, "gole", 0.7, s),
            Gesto::Pega | Gesto::Joga | Gesto::Carinho | Gesto::Forja => sons.toca(&mut cmd, "rola", 0.25, s),
        },
        _ => {}
    }
    a.estado = Some(h.estado);
    for _ in dobras.read() {
        sons.toca(&mut cmd, "caminho", 0.8, 0.5);
    }
}

/// O que a pancada pegou, e com o quê.
fn dos_impactos(mut cmd: Commands, sons: Res<Sons>, armas: Res<Armas>, real: Res<Time<Real>>, mut v: MessageReader<Impacto>) {
    let s = real.elapsed_secs();
    for (n, i) in v.read().enumerate().take(5) {
        let s = s + n as f32 * 0.31;
        let mut toca = |nome, volume| sons.toca(&mut cmd, nome, volume, s);
        match i.tipo {
            Tipo::Acerta | Tipo::Aberto | Tipo::Contra => {
                let pesada = i.arma.is_none_or(|a| armas.armas[a as usize].massa > 2.0);
                // só o ídolo é de chapa
                toca(if matches!(i.id, "guardiao" | "aureth" | "deslembrado" | "nhevar" | "desviante" | "serpe" | "casqueiro") { "barro" } else if matches!(i.id, "repetido" | "sylth" | "peregrino") { "vidro" } else if pesada { "baque" } else if matches!(i.id, "raiz" | "elyndra" | "mascarada" | "musgueiro") { "madeira" } else if i.id == "idolo" { "acerto" } else { "talho" }, 0.65 + 0.35 * i.forca);
                if i.tipo == Tipo::Contra {
                    toca("trinca", 0.5);
                }
            }
            Tipo::Quebra => toca("quebra", 1.0),
            Tipo::Apara => toca("aparo", 0.9),
            Tipo::Segura | Tipo::Trava => toca("bloqueio", 0.8),
            Tipo::Mata | Tipo::Machuca | Tipo::Triz => {}
        }
    }
}

fn dos_inimigos(mut cmd: Commands, sons: Res<Sons>, real: Res<Time<Real>>, cam: Single<&Transform, With<CameraJogo>>, q: Query<(Entity, &Inimigo, &Transform, &crate::vida::Vida, Option<&Animador>)>, mut antes: Local<HashMap<Entity, (bool, Vec3, f32)>>) {
    let s = real.elapsed_secs();
    for (e, i, t, vida, anim) in &q {
        let (vivo, pos, andou) = antes.entry(e).or_insert((true, t.translation, 0.0));
        let v = longe(t.translation, cam.translation);
        let chapa = i.id == "idolo";
        // já estava no chão quando a partida abriu? então não faz barulho
        if *vivo && !i.vivo() && chapa && vida.ferido < 1.0 {
            sons.toca(&mut cmd, "cai", v, s);
        }
        // quem tem passada gravada soa quando o pé cai; os outros, a cada metro
        let pisou = match anim {
            Some(a) => std::mem::replace(andou, a.passos as f32) != a.passos as f32,
            None => {
                *andou += t.translation.distance(*pos);
                *andou > 1.0 && std::mem::take(andou) > 0.0
            }
        };
        if pisou && v > 0.1 {
            sons.toca(&mut cmd, if chapa { "pesado" } else { "passo" }, v * if chapa { 0.8 } else { 0.3 }, s);
        }
        (*vivo, *pos) = (i.vivo(), t.translation);
    }
}
