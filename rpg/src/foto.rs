//! Modo de teste: joga sozinho um roteiro e tira fotos em momentos marcados. É como a gente confere o jogo sem abrir a janela.
//!
//!     ruina-rpg --roteiro luta --fotos 0.5,1.2,2.0 --saida capturas/luta
use std::time::Duration;

use bevy::prelude::*;
use bevy::render::view::screenshot::{save_to_disk, Screenshot};
use bevy::time::TimeUpdateStrategy;

use crate::boneco::Animador;
use crate::camera::CameraJogo;
use crate::comando::{Comando, Fase, Leitura};
use crate::heroi::Heroi;
use crate::inimigo::Inimigo;
use crate::vida::Vida;

#[derive(Resource, Clone)]
pub struct Teste {
    roteiro: String,
    fotos: Vec<f32>,
    saida: String,
    passo: f32,
    lado: (u32, u32),
    /// `--leve`: qualidade baixa, para o render por software andar mais rápido
    leve: bool,
    /// `--sem-tela`: só simula, até o último tempo de `--fotos`
    pub sem_tela: bool,
}

#[derive(Resource, Default)]
struct Relogio {
    t: f32,
    comecou: bool,
    /// quando o último ídolo caiu
    calma: Option<f32>,
    fim: u32,
}

impl Teste {
    pub fn dos_argumentos() -> Option<Self> {
        let a: Vec<String> = std::env::args().collect();
        let pega = |n: &str| a.iter().position(|x| x == n).and_then(|i| a.get(i + 1)).cloned();
        let roteiro = pega("--roteiro")?;
        let fotos = pega("--fotos").unwrap_or("0.5".into()).split(',').filter_map(|x| x.parse().ok()).collect();
        let lado = pega("--lado").and_then(|x| x.split_once('x').and_then(|(l, h)| Some((l.parse().ok()?, h.parse().ok()?)))).unwrap_or((1280, 720));
        Some(Self { sem_tela: a.iter().any(|x| x == "--sem-tela"), leve: a.iter().any(|x| x == "--leve"), roteiro, fotos, lado, saida: pega("--saida").unwrap_or("capturas/foto".into()), passo: pega("--passo").and_then(|x| x.parse().ok()).unwrap_or(1.0 / 30.0) })
    }
}

impl Plugin for Teste {
    fn build(&self, app: &mut App) {
        app.insert_resource(self.clone())
            .init_resource::<Relogio>()
            .insert_resource(TimeUpdateStrategy::ManualDuration(Duration::from_secs_f32(self.passo)))
            .add_systems(Startup, janela)
            .add_systems(Update, dirige.in_set(Fase::Ler).after(Leitura))
            .add_systems(Update, anota.after(Fase::Mostrar))
            .add_systems(Update, enquadra.after(Fase::Mostrar))
            .add_systems(Last, fotografa);
    }
}

fn janela(t: Res<Teste>, mut j: Single<&mut Window>, mut q: ResMut<crate::qualidade::Qualidade>) {
    if t.leve {
        *q = crate::qualidade::Qualidade::Baixa;
    }
    j.resolution.set(t.lado.0 as f32, t.lado.1 as f32);
}

#[allow(clippy::too_many_arguments)]
/// Faz o papel do jogador: em que segundo aperta o quê.
fn dirige(teste: Res<Teste>, mut r: ResMut<Relogio>, tempo: Res<Time<Real>>, mut c: ResMut<Comando>, heroi: Single<(&mut Transform, Option<&Animador>, &Heroi, &Vida), Without<Inimigo>>, inimigos: Query<(&Transform, &Inimigo, Option<&Animador>, &Vida)>, mut cam: Single<&mut CameraJogo>, carga: Res<crate::carga::Carga>, memoria: Res<crate::memoria::Memoria>, mapa: Res<crate::mapa::Mapa>) {
    *c = Comando::default();
    let (mut ht, anim, h, hv) = heroi.into_inner();
    if !r.comecou {
        r.comecou = carga.pronto;
        return;
    }
    let antes = r.t;
    r.t += tempo.delta_secs();
    let t = r.t;
    let em = |x: f32| antes < x && t >= x;
    // "memoria": olha as duas coisas da entrada, vence os ídolos (usando o Caminho) e volta para olhar tudo de novo
    let mut roteiro = teste.roteiro.as_str();
    if roteiro == "memoria" {
        let venceu = inimigos.iter().all(|i| !i.1.vivo());
        if venceu && r.calma.is_none() {
            // espera o último golpe terminar
            r.calma = Some(t + 1.5);
        }
        let olhando = if t < 1.0 { Some((t, 2)) } else { r.calma.map(|c| ((t - c).max(0.0), memoria.0.len())) };
        roteiro = "joga";
        if em(1.0) {
            ht.translation = Vec3::new(1.4, 0.0, -1.0);
        }
        if let Some((k, quantas)) = olhando {
            roteiro = "";
            if let Some(l) = memoria.0[..quantas].get((k / 0.5) as usize) {
                // chega pelo lado do meio da nave, espera um pouco e olha
                ht.translation = mapa.resolve(Vec3::new(l.ponto.x * 0.8, 0.0, l.ponto.y), 0.35);
                c.olha = (k % 0.5) > 0.3 && (k % 0.5) - tempo.delta_secs() <= 0.3;
            }
        }
    }
    match roteiro {
        "lanterna" => c.olha = em(0.2),
        "corre" => {
            c.mover = Vec2::new(0.0, 1.0);
            c.correr = t > 1.2;
        }
        "golpes" => c.golpe = [0.05, 0.3, 0.7].iter().any(|&x| em(x)),
        "pesado" => c.pesado = em(0.05),
        "rola" => {
            c.mover = Vec2::new(0.0, 1.0);
            c.esquiva = em(0.4);
        }
        // chega no primeiro ídolo e bate até cair
        "luta" | "caminho" | "apanha" | "joga" => {
            if em(0.034) || t <= 0.05 {
                ht.translation = Vec3::new(1.4, 0.0, -1.0);
                cam.dist = 4.8;
            }
            c.trava = em(0.1);
            if roteiro == "luta" {
                c.golpe = (t * 5.0) as u32 != (antes * 5.0) as u32 && t > 0.3;
            }
            if roteiro == "joga" {
                // um jogador razoável: bate quando pode, esquiva quando o martelo vem, avança se está longe
                c.golpe = (t * 5.0) as u32 != (antes * 5.0) as u32;
                c.mover = Vec2::new(0.0, 0.0);
                if !inimigos.iter().any(|i| i.0.translation.distance(ht.translation) < 2.3) {
                    c.mover.y = 1.0;
                }
            }
            if roteiro == "caminho" || roteiro == "joga" {
                // esquiva para o lado logo antes de o martelo descer
                c.mover += Vec2::new(1.0, 0.0) * (inimigos.iter().any(|i| i.1.vai_bater(0.12)) as i32 as f32);
                c.esquiva = inimigos.iter().any(|i| i.1.vai_bater(0.12)) && !h.invulneravel();
            }
        }
        _ => {}
    }
    if (t * 10.0) as u32 != (antes * 10.0) as u32 && std::env::var("DIARIO").is_ok() {
        let i = inimigos.iter().map(|(p, _, a, v)| format!("[{:.1} {:.1} vida {:.0} {}]", p.translation.x, p.translation.z, v.atual, a.map_or("", |a| &a.atual))).collect::<Vec<_>>().join(" ");
        println!("t={t:.2} heroi ({:.2} {:.2}) vida {:.0} {:?} {} | {i}", ht.translation.x, ht.translation.z, hv.atual, h.estado, anim.map_or("", |a| &a.atual));
    }
}

/// Com DIARIO=1, escreve cada frase e cada lembrança cobrada.
fn anota(fala: Res<crate::memoria::Fala>, memoria: Res<crate::memoria::Memoria>, mut antes: Local<(&'static str, usize)>) {
    if std::env::var("DIARIO").is_err() {
        return;
    }
    if fala.texto != antes.0 {
        println!("fala: {}", fala.texto);
    }
    let gasto = memoria.0.iter().map(|l| l.gasto).sum();
    if gasto != antes.1 {
        println!("cobrou: {}", memoria.0.iter().map(|l| format!("{} {}", l.nome, l.gasto)).collect::<Vec<_>>().join(", "));
    }
    *antes = (fala.texto, gasto);
}

/// Enquadramentos fixos para ver o herói e o cenário parados.
fn enquadra(teste: Res<Teste>, cam: Single<&mut Transform, (With<CameraJogo>, Without<Heroi>)>, heroi: Single<&Transform, With<Heroi>>) {
    let mut c = cam.into_inner();
    let h = heroi.translation;
    let (p, a) = match teste.roteiro.as_str() {
        "retrato" => (h + Vec3::new(0.5, 1.62, -1.5), h + Vec3::new(0.0, 1.60, 0.0)),
        "corpo" => (h + Vec3::new(-1.7, 1.35, -3.4), h + Vec3::new(0.0, 0.98, 0.0)),
        "nave" => (Vec3::new(0.6, 2.2, 14.0), Vec3::new(0.0, 3.2, -10.0)),
        "altar" => (Vec3::new(2.4, 1.7, -13.5), Vec3::new(0.0, 3.4, -26.0)),
        "idolo" => (Vec3::new(3.1, 1.6, 0.6), Vec3::new(1.4, 1.35, -3.0)),
        _ => return,
    };
    *c = Transform::from_translation(p).looking_at(a, Vec3::Y);
}

fn fotografa(mut cmd: Commands, teste: Res<Teste>, mut r: ResMut<Relogio>, mut feitas: Local<usize>, mut sair: MessageWriter<AppExit>) {
    if !r.comecou {
        return;
    }
    if teste.sem_tela {
        if teste.fotos.last().is_none_or(|&x| r.t >= x) {
            sair.write(AppExit::Success);
        }
        return;
    }
    if let Some(&x) = teste.fotos.get(*feitas) {
        if r.t >= x {
            *feitas += 1;
            let arq = format!("{}_{x:.2}.png", teste.saida);
            if let Some(d) = std::path::Path::new(&arq).parent() {
                let _ = std::fs::create_dir_all(d);
            }
            cmd.spawn(Screenshot::primary_window()).observe(save_to_disk(arq));
        }
    } else {
        // espera a última foto ir para o disco
        let ultima = teste.fotos.last().map(|x| format!("{}_{x:.2}.png", teste.saida));
        r.fim += 1;
        if r.fim > 4 && ultima.is_none_or(|a| std::path::Path::new(&a).exists()) || r.fim > 200 {
            sair.write(AppExit::Success);
        }
    }
}
