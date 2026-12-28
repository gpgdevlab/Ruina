//! Modo de teste: joga sozinho um roteiro e tira fotos em momentos marcados. É como a gente confere o jogo sem abrir a janela.
//!
//!     ruina-rpg --roteiro luta --fotos 0.5,1.2,2.0 --saida capturas/luta
use std::time::Duration;

use bevy::prelude::*;
use bevy::render::view::screenshot::{save_to_disk, Screenshot};
use bevy::time::TimeUpdateStrategy;

use crate::boneco::Animador;
use crate::bicho::Bicho;
use crate::bolsa::{Bolsa, Guardado};
use crate::camera::CameraJogo;
use crate::coisa::{Catalogo, Coisa};
use crate::comando::{Comando, Fase, Leitura, Menus};
use crate::fatos::Fatos;
use crate::heroi::Heroi;
use crate::inimigo::Inimigo;
use crate::mapa::Mapa;
use crate::materia::{Chao, Materia, Regras};
use crate::vida::Vida;

#[derive(Resource, Clone)]
pub struct Teste {
    roteiro: String,
    fotos: Vec<f32>,
    saida: String,
    passo: f32,
    lado: (u32, u32),
    /// `--medir`: câmera ligada o tempo todo, para `medidor.rs` contar quadros de verdade
    pub medir: bool,
    /// `--sem-tela`: só simula, até o último tempo de `--fotos`
    pub sem_tela: bool,
    /// `--semente N`: a mesma semente dá o mesmo bando
    pub semente: f32,
    /// `--andar 2`: em qual da descida. Sem isso, a nave, que é sempre igual; `jornada`: tudo de verdade, com morte e descida
    andar: Option<usize>,
    /// `--arma martelo`: já começa com ela
    arma: Option<String>,
    /// `--estudio`: some com o templo e a tela, põe chão quadriculado e luz neutra. Para olhar corpo e movimento
    estudio: bool,
    /// `--quem brasenho --olho lado,altura,frente,alvo[,alvo_frente]`: câmera presa a um ser, em metros a partir dos pés dele
    quem: String,
    /// `--raca 3`: todo ser com fenótipo nasce desta linha de `racas.json`
    raca: Option<usize>,
    /// `--natureza arteiro`: todos nascem com esta
    natureza: Option<String>,
    /// `--faz dorme`: com `--esteira 0`, o felugem fica preso nesta ação
    faz: String,
    /// `--esteira 2.0`: o `--quem` anda reto nessa velocidade, sozinho no estúdio. `--frio`: apagado
    esteira: Option<f32>,
    frio: bool,
    olho: Option<[f32; 5]>,
}

/// O que some no estúdio.
#[derive(Component)]
pub struct Cenario;

#[derive(Resource, Default)]
pub struct Relogio {
    t: f32,
    comecou: bool,
    /// quando o último ídolo caiu
    calma: Option<f32>,
    fim: u32,
}

impl Teste {
    /// Está testando este bicho?
    pub fn mudado(&self, id: &str) -> bool {
        self.roteiro == "mudado" && self.quem == id
    }
    /// O roteiro começa na escolha de partida, como o jogo de verdade.
    pub fn abertura(&self) -> bool {
        self.roteiro == "abertura"
    }

    pub fn andar(&self) -> usize {
        self.andar.unwrap_or(if self.jornada() { 0 } else { crate::andar::SORTEADOS })
    }
    /// Morrer e descer valem neste roteiro?
    pub fn jornada(&self) -> bool {
        self.abertura() || self.roteiro == "jornada"
    }

    /// O número que vem depois deste argumento.
    pub fn numero(nome: &str) -> Option<f32> {
        std::env::args().skip_while(|a| a != nome).nth(1)?.parse().ok()
    }

    pub fn dos_argumentos() -> Option<Self> {
        let a: Vec<String> = std::env::args().collect();
        let pega = |n: &str| a.iter().position(|x| x == n).and_then(|i| a.get(i + 1)).cloned();
        let roteiro = pega("--roteiro")?;
        let fotos = pega("--fotos").unwrap_or("0.5".into()).split(',').filter_map(|x| x.parse().ok()).collect();
        let lado = pega("--lado").and_then(|x| x.split_once('x').and_then(|(l, h)| Some((l.parse().ok()?, h.parse().ok()?)))).unwrap_or((1280, 720));
        // `--filme 1.0,1.8,12`: doze fotos espalhadas entre os dois tempos
        let filme: Vec<f32> = pega("--filme").unwrap_or_default().split(',').filter_map(|x| x.parse().ok()).collect();
        let fotos = if let [a, b, n] = filme[..] { (0..n as usize).map(|i| a + (b - a) * i as f32 / (n - 1.0).max(1.0)).collect() } else { fotos };
        let olho = pega("--olho").and_then(|x| {
            let mut v = x.split(',').map(|n| n.parse().ok()).collect::<Option<Vec<f32>>>()?;
            v.resize(5, 0.0);
            v.try_into().ok()
        });
        Some(Self { andar: pega("--andar").and_then(|x| x.parse().ok()), estudio: a.iter().any(|x| x == "--estudio"), quem: pega("--quem").unwrap_or("heroi".into()), faz: pega("--faz").unwrap_or_default(), natureza: pega("--natureza"), raca: pega("--raca").and_then(|x| x.parse().ok()), esteira: pega("--esteira").and_then(|x| x.parse().ok()), frio: a.iter().any(|x| x == "--frio"), olho, arma: pega("--arma"), semente: pega("--semente").and_then(|x| x.parse().ok()).unwrap_or(1.0), sem_tela: a.iter().any(|x| x == "--sem-tela"), medir: a.iter().any(|x| x == "--medir"), roteiro, fotos, lado, saida: pega("--saida").unwrap_or("capturas/foto".into()), passo: pega("--passo").and_then(|x| x.parse().ok()).unwrap_or(1.0 / 30.0) })
    }
}

impl Plugin for Teste {
    fn build(&self, app: &mut App) {
        app.world_mut().resource_mut::<crate::raca::Racas>().so = self.raca;
        let mut n = app.world_mut().resource_mut::<crate::natureza::Naturezas>();
        n.so = self.natureza.as_ref().map(|x| n.todas.iter().position(|y| y.nome == *x).unwrap_or_else(|| panic!("não existe a natureza {x}")));
        app.insert_resource(self.clone())
            .init_resource::<Relogio>()
            .insert_resource(TimeUpdateStrategy::ManualDuration(Duration::from_secs_f32(self.passo)))
            .add_systems(Startup, janela)
            .add_systems(PostStartup, (arma, estudio))
            .add_systems(Update, (limpa_estudio, segue_quem).chain().after(enquadra))
            .add_systems(Update, dirige.in_set(Fase::Ler).after(Leitura).before(Menus))
            .add_systems(Update, joga.in_set(Fase::Ler).after(dirige).before(Menus))
            .add_systems(Update, (dirige_base, visita, cais, pista, talho, bolo, gente, casas, mudado, melhora).in_set(Fase::Ler).after(dirige).before(Menus))
            .add_systems(Update, (anota, anota_mundo, anota_bando).after(Fase::Mostrar))
            .add_systems(Update, enquadra.after(Fase::Mostrar))
            .add_systems(Update, esteira.after(Fase::Agir).after(crate::fisica::Movimento).before(Fase::Mostrar))
            .add_systems(Update, poupa.after(Fase::Mostrar))
            .add_systems(Last, (fotografa, ouve));
    }
}

/// `SONS=1`: escreve que som tocou e quando, para montar a trilha de um `--filme` depois. O teste roda sem placa de som.
fn ouve(r: Res<Relogio>, novos: Query<(&AudioPlayer, &PlaybackSettings), Added<AudioPlayer>>) {
    if std::env::var("SONS").is_err() {
        return;
    }
    for (a, p) in &novos {
        if let Some(arquivo) = a.0.path() {
            println!("som {:.3} {arquivo} {:.3} {:.3} {}", r.t, p.volume.to_linear(), p.speed, matches!(p.mode, bevy::audio::PlaybackMode::Loop) as u8);
        }
    }
}

fn janela(t: Res<Teste>, mut j: Single<&mut Window>) {
    j.resolution.set(t.lado.0 as f32, t.lado.1 as f32);
}

fn arma(t: Res<Teste>, armas: Res<crate::luta::Armas>, mut b: ResMut<crate::build::Build>, mut h: Query<&mut Heroi>) {
    let Some(a) = t.arma.as_ref().map(|a| armas.acha(a)) else { return };
    if !b.armas.contains(&a) {
        b.armas.push(a);
    }
    for mut h in &mut h {
        h.arma = a;
    }
}

fn estudio(mut cmd: Commands, t: Res<Teste>, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>, mut amb: ResMut<GlobalAmbientLight>) {
    if !t.estudio {
        return;
    }
    amb.brightness = 420.0;
    amb.color = Color::WHITE;
    // quadrados de meio metro: pé que escorrega aparece na hora
    let piso = malhas.add(Cuboid::new(0.5, 0.04, 0.5));
    let cor = [0.16, 0.24].map(|c| mats.add(StandardMaterial { base_color: Color::linear_rgb(c, c, c * 1.05), perceptual_roughness: 0.95, ..default() }));
    for i in 0..18 {
        for j in 0..76 {
            cmd.spawn((Mesh3d(piso.clone()), MeshMaterial3d(cor[(i + j) % 2].clone()), Transform::from_xyz(i as f32 * 0.5 - 4.25, -0.02, 15.0 - j as f32 * 0.5)));
        }
    }
    cmd.spawn((DirectionalLight { color: Color::srgb(1.0, 0.94, 0.86), illuminance: 9000.0, ..default() }, Transform::from_xyz(-3.0, 5.0, 4.0).looking_at(Vec3::ZERO, Vec3::Y)));
}

fn limpa_estudio(t: Res<Teste>, mut q: Query<&mut Visibility, (Or<(With<Cenario>, With<Node>)>, Without<crate::qualidade::Quadro>)>) {
    if t.estudio {
        q.iter_mut().filter(|v| **v != Visibility::Hidden).for_each(|mut v| *v = Visibility::Hidden);
    }
}

/// Um ser só, andando reto: é onde se vê se o passo dele presta.
#[allow(clippy::type_complexity)]
fn esteira(teste: Res<Teste>, r: Res<Relogio>, mut q: Query<(Entity, &mut Transform, &mut Materia, Option<&mut Bicho>, Option<&mut crate::matilha::Brasenho>), Or<(With<Bicho>, With<crate::matilha::Brasenho>, With<Heroi>)>>) {
    let Some(v) = teste.esteira else { return };
    let quem = q.iter().filter(|x| x.3.is_some() == (teste.quem == "felugem") && x.4.is_some() == (teste.quem == "brasenho")).map(|x| x.0).min();
    for (e, mut t, mut m, bicho, lobo) in &mut q {
        if Some(e) != quem {
            t.translation = Vec3::new(60.0 + (e.index_u32() % 50) as f32 * 2.0, 0.0, 60.0);
            continue;
        }
        t.translation = Vec3::new(0.0, 0.0, 14.0 - v * r.t.max(0.0));
        t.rotation = Quat::from_rotation_y(std::f32::consts::PI);
        if let Some(mut b) = bicho {
            use crate::bicho::Acao::*;
            let chao = t.translation + Vec3::NEG_Z * 0.35;
            (b.frente, b.olhar, b.susto, b.bebado, b.desde) = (Vec3::NEG_Z, None, 0.0, 0.0, 20.0);
            b.acao = match teste.faz.as_str() {
                "dorme" => Dorme(t.translation),
                "lambe" => SeLambe,
                "come" => { b.olhar = Some(chao); Come(chao) }
                "carinho" => { b.apego = 1.0; Carinho }
                "bebado" => { b.bebado = 1.5; Passeia(Vec3::ZERO) }
                "tomba" => { b.bebado = 1.8; Tomba }
                "assusta" => { b.susto = 1.0; Passeia(Vec3::ZERO) }
                "bufa" => { b.desde = 0.5; Bufa(chao) }
                "espreita" => { b.fase = 0.5; b.olhar = Some(chao * Vec3::new(1.0, 0.0, 1.0) + Vec3::new(0.0, 0.15, -1.0)); Brinca(e) }
                "xereta" => { b.olhar = Some(chao); Xereta(chao) }
                "filhote" => { b.tamanho = 0.5; Passeia(Vec3::ZERO) }
                _ => Passeia(Vec3::ZERO),
            };
        }
        if let Some(mut b) = lobo {
            use crate::matilha::Acao::*;
            b.frente = Vec3::NEG_Z;
            b.acao = match teste.faz.as_str() {
                "sacode" => Sacode { t: r.t.max(0.0) % crate::matilha::SACODE },
                _ => Ronda { para: Vec3::ZERO, espera: 9.0 },
            };
        }
        if teste.frio {
            m.temp = 20.0;
        }
    }
}

/// Câmera presa a um ser: `--olho` é (lado, altura, frente, altura do alvo), girando junto com ele.
fn segue_quem(teste: Res<Teste>, cam: Single<&mut Transform, With<CameraJogo>>, quem: Query<(Entity, &Transform, Option<&Heroi>, Option<&Inimigo>, Option<&Bicho>), Without<CameraJogo>>) {
    let Some([l, a, f, alvo, longe]) = teste.olho else { return };
    let e_ele = |h: Option<&Heroi>, i: Option<&Inimigo>, b: Option<&Bicho>| match teste.quem.as_str() {
        _ if teste.roteiro == "gente" => h.is_some(),
        "heroi" => h.is_some(),
        "felugem" => b.is_some(),
        q => i.is_some_and(|i| i.id == q),
    };
    // quem está caçando vem na frente: é ele que tem o que mostrar
    let Some((_, t, ..)) = quem.iter().filter(|x| e_ele(x.2, x.3, x.4)).min_by_key(|x| (!x.3.is_some_and(|i| i.cacando()), x.0)) else { return };
    *cam.into_inner() = Transform::from_translation(t.translation + t.rotation * Vec3::new(l, a, f)).looking_at(t.translation + t.rotation * Vec3::new(0.0, alvo, longe), Vec3::Y);
}

#[allow(clippy::too_many_arguments)]
/// Faz o papel do jogador: em que segundo aperta o quê.
fn dirige(teste: Res<Teste>, mut r: ResMut<Relogio>, tempo: Res<Time<Real>>, mut c: ResMut<Comando>, heroi: Single<(&mut Transform, Option<&Animador>, &Heroi, &Vida), Without<Inimigo>>, inimigos: Query<(&Transform, &Inimigo, Option<&Animador>, &Vida)>, carga: Res<crate::carga::Carga>, memoria: Res<crate::memoria::Memoria>, mapa: Res<Mapa>) {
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
    let mut roteiro = if teste.roteiro == "trocas" { "joga" } else { teste.roteiro.as_str() };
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
                ht.translation = mapa.resolve(Vec3::new(l.pontos[0].0.x * 0.8, 0.0, l.pontos[0].0.y), 0.35);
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

/// Roteiro "jornada": alguém que joga de verdade, só que mal. Vai até quem guarda a descida, briga com quem aparecer, desce, morre e
/// começa de novo. Roda horas de jogo em minutos (`--sem-tela`) e acha o que ninguém pensou em testar.
#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn joga(teste: Res<Teste>, r: Res<Relogio>, tempo: Res<Time<Real>>, mut c: ResMut<Comando>, heroi: Single<(&Transform, &Heroi, &Vida)>, inimigos: Query<(&Transform, &Inimigo)>, (mapa, povo, j, lugar, fala): (Res<Mapa>, Res<crate::andar::Povo>, Res<crate::jornada::Jornada>, Res<crate::jornada::Lugar>, Res<crate::memoria::Fala>), mut diario: Local<(i32, usize, u32)>) {
    if teste.roteiro != "jornada" || r.t <= 0.0 {
        return;
    }
    let (t, h, v) = *heroi;
    let (p, dt) = (t.translation, tempo.delta_secs());
    // para onde se vai: a tela é o mundo visto de cima
    let anda = |c: &mut Comando, d: Vec3| c.mover = Vec2::new(d.x, -d.z).normalize_or_zero();
    let vez = |cada: f32| (r.t / cada) as u32 != ((r.t - dt) / cada) as u32;
    let briga = inimigos.iter().filter(|x| x.1.vivo() && x.1.cacando() && x.0.translation.distance(p) < 9.0).min_by(|a, b| a.0.translation.distance(p).total_cmp(&b.0.translation.distance(p)));
    if let Some((e, _)) = briga {
        let d = (e.translation - p).with_y(0.0);
        c.mira = crate::comando::Mira::Lado(Vec2::new(d.x, -d.z).normalize_or(Vec2::Y));
        if d.length() > 1.9 {
            anda(&mut c, mapa.rumo(p, e.translation));
        }
        c.golpe = vez(0.24) && d.length() < 2.6;
        // às vezes demora a reagir
        let vem = inimigos.iter().any(|x| x.1.vai_bater(0.16) && x.0.translation.distance(p) < 4.0);
        if vem && !h.invulneravel() && crate::cena::acaso((r.t * 1.3).floor()) > 0.35 {
            anda(&mut c, Vec3::new(d.z, 0.0, -d.x));
            c.esquiva = true;
        }
    } else if lugar.perto.is_some_and(|p| !matches!(p, crate::jornada::Perto::Gente(_) | crate::jornada::Perto::Luz(..))) {
        c.olha = vez(0.5);
    } else {
        // de passagem, às vezes mexe numa luz
        c.olha = matches!(lugar.perto, Some(crate::jornada::Perto::Luz(..))) && vez(3.0);
        let guarda = povo.imagens.iter().find(|i| i.guarda).map(|i| i.onde).or(povo.vazio);
        let altar = povo.olhares.iter().find(|o| o.tema == crate::pessoa::VELAS).map(|o| Vec3::new(o.onde.x, 0.0, o.onde.y));
        let corpo = j.caidos(&povo).into_iter().find(|x| !j.antes[x.0].achado).map(|x| x.1);
        if let Some(q) = if j.na_nave() { altar } else { corpo.or(if lugar.aberta { mapa.boca } else { guarda }) } {
            anda(&mut c, mapa.rumo(p, q));
            c.correr = q.distance(p) > 9.0;
        }
    }
    let agora = (r.t as i32 / 10, j.andar, j.pessoa);
    if agora != *diario && std::env::var("DIARIO").is_ok() {
        println!("jornada t={:.0} {} em {} ({}) vida {:.0} em ({:.1} {:.1}) inimigos {} velas {} antes {} acesas {} semente {} | {}", r.t, j.quem().nome, j.lugar(), j.andar, v.atual, p.x, p.z, inimigos.iter().filter(|x| x.1.vivo()).count(), j.velas, j.antes.len(), j.acesas, j.semente, if fala.resta > 0.0 { &fala.texto } else { "" });
        *diario = agora;
    }
}

/// `--roteiro melhora`: com três peças no bolso, ao lado do fogareiro, melhora a arma três vezes. As sobras ficam no chão, em volta.
fn melhora(teste: Res<Teste>, r: Res<Relogio>, tempo: Res<Time<Real>>, fornos: Res<crate::mundo::Fornos>, cat: Res<crate::coisa::Catalogo>, mapa: Res<Mapa>, mut b: ResMut<crate::build::Build>, mut c: ResMut<Comando>, heroi: Single<(&mut Transform, &mut Heroi)>, mut poe: MessageWriter<crate::coisa::Poe>) {
    if teste.roteiro != "melhora" || r.t <= 0.0 {
        return;
    }
    let (mut t, mut h) = heroi.into_inner();
    let antes = r.t - tempo.delta_secs();
    let em = |x: f32| antes < x && r.t >= x;
    let Some(f) = fornos.0.iter().map(|f| f.pos.with_y(0.0)).min_by(|a, b| a.distance(t.translation).total_cmp(&b.distance(t.translation))) else { return };
    if em(0.1) || (antes <= 0.0 && r.t < 0.1) {
        b.pecas = 3;
        t.translation = mapa.resolve(f + Vec3::Z * 1.2, 0.35);
        h.frente = Vec3::NEG_Z;
        for (k, id) in ["arpao", "sabre", "punhos", "peca", "martelo", "laminas"].iter().enumerate() {
            let onde = mapa.resolve(t.translation + Vec3::new(k as f32 * 1.1 - 2.75, 0.0, 1.7), 0.3) + Vec3::Y * 0.3;
            poe.write(crate::coisa::Poe { tipo: cat.acha(id), conteudo: [0.0; crate::materia::N], onde, vel: Vec3::ZERO });
        }
    }
    for k in 0..3 {
        let x = 2.0 + k as f32 * 3.0;
        c.olha |= em(x);
        if em(x + 0.8) {
            c.nav = IVec2::X;
        }
        c.confirma |= em(x + 1.2);
    }
}

/// `--roteiro mudado --quem ID`: um dos bichos de `mudados.rs` na frente de quem joga, que não morre. `--faz luta`: bate nele; `defende`:
/// só segura; `costas`: vira as costas; `ofende`: quebra a casa; `fogo` e `agua`: aos 3 segundos.
fn mudado(teste: Res<Teste>, r: Res<Relogio>, tempo: Res<Time>, mapa: Res<Mapa>, mut c: ResMut<Comando>, claro: Res<crate::lume::Claro>, heroi: Single<(&mut Transform, &mut Heroi, &mut Vida)>, armas: Res<crate::luta::Armas>, mut q: Query<((Option<&crate::mudados::Mudado>, Option<&crate::fauna::Fauna>, &Inimigo), &mut Transform, &Vida, &mut Materia), Without<Heroi>>, mut fato: MessageWriter<crate::fatos::Fato>) {
    if teste.roteiro != "mudado" || r.t <= 0.0 {
        return;
    }
    let (mut t, mut h, mut v) = heroi.into_inner();
    v.atual = v.atual.max(v.cheia * 0.3);
    let antes = r.t - tempo.delta_secs();
    let em = |x: f32| antes < x && r.t >= x;
    let Some((g, mut gt, gv, mut m)) = q.iter_mut().filter(|x| teste.mudado(x.0.0.map_or_else(|| x.0.1.map_or("", |f| f.id()), |m| m.id()))).min_by(|a, b| a.1.translation.distance(t.translation).total_cmp(&b.1.translation.distance(t.translation))) else { return };
    let d = (gt.translation - t.translation).with_y(0.0);
    if (r.t * 2.0) as u32 != (antes * 2.0) as u32 {
        println!("mudado t={:.1} eu {:.0} | {:.1}m vida {:.0} | {} | temp {:.0}", r.t, v.atual, d.length(), gv.atual, g.0.map_or_else(|| g.1.map_or(String::new(), |f| f.resume()), |m| m.resume()), m.temp);
    }
    let olha = |c: &mut Comando, d: Vec3| c.mira = crate::comando::Mira::Lado(Vec2::new(d.x, -d.z).normalize_or(Vec2::Y));
    // `escuro`: os dois num canto que luz nenhuma alcança
    if teste.faz == "escuro" && em(0.5) {
        let escuro = |p: Vec3| !claro.em(p, &mapa) && claro.luzes().iter().all(|l| l.distance(p) > 5.0);
        let canto = (0..mapa.nx * mapa.nz).map(|i| mapa.centro(IVec2::new((i % mapa.nx) as i32, (i / mapa.nx) as i32))).find(|p| mapa.anda(mapa.quadrado(*p)) && escuro(*p) && escuro(*p + Vec3::X * 3.0) && mapa.passa(*p, *p + Vec3::X * 3.0, 0.3));
        println!("canto escuro: {canto:?}");
        if let Some(p) = canto {
            t.translation = p.with_y(0.0);
            gt.translation = p.with_y(0.0) + Vec3::X * 3.0;
        }
        return;
    }
    match teste.faz.as_str() {
        "costas" => {
            let para = if (r.t * 0.4) as u32 % 2 == 1 { -d } else { d };
            h.frente = para.normalize_or(h.frente);
            olha(&mut c, para);
        }
        "ofende" if em(3.0) => _ = fato.write(crate::fatos::Fato("pegou:marmita".into())),
        "fogo" if em(3.0) => m.temp = 700.0,
        "agua" if em(3.0) => m.cobre[0] = m.cabe(),
        "defende" => {
            olha(&mut c, d);
            c.defesa = true;
        }
        // `pesado`: só o golpe pesado; `apara`: guarda na hora certa e responde
        "luta" | "pesado" | "apara" if r.t > 2.0 && gv.viva() => {
            olha(&mut c, d);
            let rumo = mapa.rumo(t.translation, gt.translation);
            let perto = if armas.armas[h.arma].id == "arpao" { 2.4 } else { 1.5 };
            c.mover = if d.length() > perto { Vec2::new(rumo.x, -rumo.z).normalize_or_zero() } else { Vec2::ZERO };
            let pode = d.length() < perto + 0.7 && h.estado == crate::heroi::Estado::Livre;
            match teste.faz.as_str() {
                "luta" => c.golpe = pode,
                "pesado" => c.pesado = pode,
                _ => {
                    c.defesa = g.2.aviso.is_some_and(|a| a < 0.12);
                    c.golpe = h.resposta > 0.0;
                }
            }
        }
        _ => {}
    }
}

/// Roteiro "visita": chega perto de quem mora no andar, puxa conversa, e depois faz o que não devia. `--quem` escolhe o quê:
/// "vaso" quebra uma planta, "elfo" bate em alguém; sem isso, só conversa.
fn visita(teste: Res<Teste>, r: Res<Relogio>, tempo: Res<Time>, mapa: Res<Mapa>, mut c: ResMut<Comando>, heroi: Single<(&mut Transform, &mut Heroi)>, gente: Query<(&crate::elfo::Elfo, &Transform), Without<Heroi>>, coisas: Query<(&crate::coisa::Coisa, &Transform), Without<Heroi>>, cat: Res<Catalogo>, (raizes, avos, reps, vazios, ferros, estatuas): (Query<(&crate::raiz::Raiz, &Transform, &Inimigo), Without<Heroi>>, Query<(&crate::guardiao::Guardiao, &Transform, &Inimigo), Without<Heroi>>, Query<(&crate::repetido::Repetido, &Transform, &Inimigo), Without<Heroi>>, Query<(&crate::deslembrado::Deslembrado, &Transform, &Inimigo), Without<Heroi>>, Query<(&crate::forjado::Forjado, &Transform, &Inimigo), Without<Heroi>>, Query<(&crate::desviante::Desviante, &Transform, &Inimigo), Without<Heroi>>), idolos: Query<(&Transform, &crate::idolo::Idolo), Without<Heroi>>, luzes: Query<&Transform, (With<crate::lume::Lamparina>, Without<Heroi>)>, mut v: Single<&mut Vida, With<Heroi>>, mut bolsa: ResMut<Bolsa>, mut alvos: Query<(&Transform, &mut Materia, &Vida), (With<Inimigo>, Without<Heroi>)>) {
    if teste.roteiro != "visita" || r.t <= 0.0 {
        return;
    }
    let (mut t, h) = heroi.into_inner();
    let antes = r.t - tempo.delta_secs();
    let em = |x: f32| antes < x && r.t >= x;
    let gosta = |p: crate::andar::Papel| if teste.faz == "vigia" { p == crate::andar::Papel::Vigia } else { p == crate::andar::Papel::Jardineiro };
    // `--quem raiz`, `--quem imagem` e `--quem guarda` (a imagem da descida): parado na frente de um deles, e batendo a partir dos 6 segundos (`--faz fogo`: em vez de bater, põe fogo nele e assiste; `--faz longe`: começa a 5 m e só vai aos 9 segundos; `--faz duro`: não cai nunca; `--faz assiste`: não cai nem bate; `--faz foge`: nem bate nem deixa chegar perto)
    if ["raiz", "imagem", "guardiao", "repetido", "deslembrado", "guarda", "forjado", "desviante", "pedestal"].contains(&teste.quem.as_str()) {
        let perto = |v: Vec<Vec3>| v.into_iter().min_by(|a, b| a.distance(t.translation).total_cmp(&b.distance(t.translation)));
        let alvo = if ["desviante", "pedestal"].contains(&teste.quem.as_str()) { perto(estatuas.iter().filter(|x| x.2.vivo() && x.0.guarda == (teste.quem == "pedestal")).map(|x| x.1.translation).collect()) } else if teste.quem == "forjado" { perto(ferros.iter().filter(|x| x.2.vivo()).map(|x| x.1.translation).collect()) } else if teste.quem == "deslembrado" { perto(vazios.iter().filter(|x| x.2.vivo()).map(|x| x.1.translation).collect()) } else if teste.quem == "repetido" { perto(reps.iter().filter(|x| x.2.vivo()).map(|x| x.1.translation).collect()) } else if teste.quem == "guardiao" { perto(avos.iter().filter(|x| x.2.vivo()).map(|x| x.1.translation).collect()) } else if teste.quem == "raiz" { perto(raizes.iter().filter(|x| x.2.vivo()).map(|x| x.1.translation).collect()) } else { perto(idolos.iter().filter(|x| teste.quem != "guarda" || x.1.guarda).map(|x| x.0.translation).collect()) };
        if em(0.05) {
            // `--faz luz`: ao lado da lamparina mais perto dele, para ver os golpes que ficam no ar
            let p = alvo.unwrap_or_default();
            let p = if teste.faz == "luz" { luzes.iter().map(|l| l.translation).min_by(|a, b| a.distance(p).total_cmp(&b.distance(p))).unwrap_or(p) - Vec3::Z } else { p };
            t.translation = mapa.resolve(p + if teste.faz == "longe" { Vec3::new(0.5, 0.0, 5.0) } else { Vec3::new(0.6, 0.0, 2.4) }, 0.4);
            bolsa.espacos[0] = Some(Guardado { tipo: cat.acha("garrafa"), conteudo: [0.0; crate::materia::N] });
        }
        // `--faz trota` e `--faz corre`: passa na frente da fila dos avós. `--faz agua`: molha um deles, que é o que uma moringa faz
        if ["trota", "corre"].contains(&teste.faz.as_str()) {
            let meio = alvo.unwrap_or_default();
            if em(0.05) {
                t.translation = mapa.resolve(meio + Vec3::new(-3.0, 0.0, 1.8), 0.4);
            }
            c.mover = if r.t > 2.0 && r.t < 3.2 { Vec2::X } else { Vec2::ZERO };
            c.correr = teste.faz == "corre";
            if (r.t * 2.0) as u32 != (antes * 2.0) as u32 {
                println!("avos t={:.1} x {:.1} | {}", r.t, t.translation.x - meio.x, avos.iter().map(|x| x.0.resume()).collect::<Vec<_>>().join(" "));
            }
            return;
        }
        if teste.faz == "agua" {
            v.atual = v.cheia;
            if (r.t * 2.0) as u32 != (antes * 2.0) as u32 {
                let s: Vec<String> = vazios.iter().filter_map(|x| alvos.iter().find(|a| a.0.translation == x.1.translation).map(|a| format!("{} agua {:.2}", x.0.resume(), a.1.cobre[0]))).collect();
                println!("molhados t={:.1} {}", r.t, s.join(" | "));
            }
            if let Some((_, mut m, v)) = alvo.and_then(|p| alvos.iter_mut().find(|x| x.0.translation.distance(p) < 0.1)) {
                if em(if teste.quem == "forjado" { 12.0 } else { 3.0 }) {
                    let b = m.cabe();
                    m.cobre[0] = b;
                }
                if (r.t * 2.0) as u32 != (antes * 2.0) as u32 {
                    println!("agua t={:.1} vida {:.0}/{:.0} agua {:.2} | {}", r.t, v.atual, v.cheia, m.cobre[0], avos.iter().map(|x| x.0.resume()).collect::<Vec<_>>().join(" "));
                }
            }
            if teste.quem == "forjado" && (r.t * 2.0) as u32 != (antes * 2.0) as u32 {
                println!("ferros t={:.1} {}", r.t, ferros.iter().map(|x| x.0.resume()).collect::<Vec<_>>().join(" | "));
            }
            return;
        }
        let queima = teste.faz == "fogo";
        // luta que se quer ver até o fim
        if ["duro", "assiste", "foge"].contains(&teste.faz.as_str()) {
            v.atual = v.cheia;
        }
        if let Some((_, mut m, v)) = alvo.filter(|_| queima).and_then(|p| alvos.iter_mut().find(|x| x.0.translation.distance(p) < 0.1)) {
            if em(3.0) {
                m.temp = 700.0;
            }
            if (r.t * 0.5) as u32 != (antes * 0.5) as u32 {
                println!("fogo t={:.0} vida {:.0}/{:.0} temp {:.0} arde {} resta {:.2}", r.t, v.atual, v.cheia, m.temp, m.arde, m.resta);
            }
        }
        if let Some(p) = alvo.filter(|p| teste.faz == "foge" && r.t > 2.0 && p.distance(t.translation) < 5.0) {
            let foge = (t.translation - p).with_y(0.0).normalize_or(Vec3::Z);
            // encostou na parede? corre de lado
            let foge = if mapa.passa(t.translation, t.translation + foge * 1.5, 0.4) { foge } else { foge.cross(Vec3::Y) };
            c.mover = Vec2::new(foge.x, -foge.z);
        }
        if let Some(p) = alvo.filter(|_| r.t > if teste.faz == "longe" { 9.0 } else { 6.0 } && !queima && !["assiste", "foge"].contains(&teste.faz.as_str())) {
            let d = (p - t.translation).with_y(0.0);
            c.mira = crate::comando::Mira::Lado(Vec2::new(d.x, -d.z).normalize_or(Vec2::Y));
            let rumo = mapa.rumo(t.translation, p);
            c.mover = if d.length() > 1.5 { Vec2::new(rumo.x, -rumo.z).normalize_or_zero() } else { Vec2::ZERO };
            c.golpe = d.length() < 2.2 && h.estado == crate::heroi::Estado::Livre;
        }
        if (r.t * 0.5) as u32 != (antes * 0.5) as u32 {
            let s: Vec<String> = raizes.iter().map(|x| x.0.resume()).collect();
            let g: Vec<String> = avos.iter().map(|x| x.0.resume()).collect();
            let p: Vec<String> = reps.iter().map(|x| format!("{} {:.1}m", x.0.resume(), x.1.translation.distance(t.translation))).chain(vazios.iter().map(|x| format!("{} {:.1}m", x.0.resume(), x.1.translation.distance(t.translation)))).chain(ferros.iter().map(|x| format!("{} {:.1}m", x.0.resume(), x.1.translation.distance(t.translation)))).chain(estatuas.iter().map(|x| format!("{} {:.1}m", x.0.resume(), x.1.translation.distance(t.translation)))).collect();
            println!("raizes t={:.0} vida {:.0} | {}{}{}", r.t, v.atual, s.join(" | "), g.join(" | "), p.join(" | "));
        }
        return;
    }
    let Some((_, e)) = gente.iter().filter(|g| gosta(g.0.papel)).min_by(|a, b| a.1.translation.x.total_cmp(&b.1.translation.x)) else { return };
    if em(0.05) {
        t.translation = mapa.resolve(e.translation + Vec3::new(1.3, 0.0, 0.9), 0.4);
    }
    c.olha = em(2.0) || em(6.0) || em(10.0);
    if (r.t * 0.5) as u32 != (antes * 0.5) as u32 {
        let v: Vec<String> = gente.iter().map(|g| format!("{} {:.1}m", g.0.resume(), g.1.translation.distance(t.translation))).collect();
        println!("gente t={:.0} eu {:.1},{:.1} vejo {:?} {}", r.t, t.translation.x, t.translation.z, gente.iter().map(|g| mapa.passa(g.1.translation, t.translation, 0.0) as u8).collect::<Vec<_>>(), v.join(" | "));
    }
    let moita = cat.acha("moita");
    let alvo = match teste.quem.as_str() {
        "vaso" => coisas.iter().filter(|x| x.0.tipo == moita).map(|x| x.1.translation).min_by(|a, b| a.distance(t.translation).total_cmp(&b.distance(t.translation))),
        "elfo" => Some(e.translation),
        _ => None,
    };
    if let Some(p) = alvo.filter(|_| r.t > 13.0 && r.t < 17.0) {
        let d = (p - t.translation).with_y(0.0);
        c.mira = crate::comando::Mira::Lado(Vec2::new(d.x, -d.z).normalize_or(Vec2::Y));
        if d.length() > 1.3 {
            let rumo = mapa.rumo(t.translation, p);
            c.mover = Vec2::new(rumo.x, -rumo.z).normalize_or_zero();
        } else {
            c.golpe = h.estado == crate::heroi::Estado::Livre;
        }
    }
}

/// Roteiro "pista": vai para a frente da primeira pista do andar. `--velas N` escolhe de que povo ela é.
fn pista(teste: Res<Teste>, r: Res<Relogio>, mapa: Res<Mapa>, mut cam: Single<&mut CameraJogo>, pistas: Query<&Transform, (With<crate::pista::Pista>, Without<Heroi>)>, mut t: Single<&mut Transform, With<Heroi>>) {
    if teste.roteiro != "pista" || r.t <= 0.0 {
        return;
    }
    cam.giro = 0.0;
    if let Some(p) = pistas.iter().next().filter(|_| r.t < 0.3) {
        t.translation = mapa.resolve(p.translation + Vec3::new(1.0, 0.0, 0.9), 0.4);
    }
}

/// Roteiro "cais": `--quem arco` anda para o norte através de um arco e joga uma garrafa por ele; `--quem vazio` esvazia a sala do
/// pedestal, joga uma coisa em cima dele e vai embora.
#[allow(clippy::type_complexity)]
fn cais(teste: Res<Teste>, r: Res<Relogio>, tempo: Res<Time>, povo: Res<crate::andar::Povo>, j: Res<crate::jornada::Jornada>, mapa: Res<Mapa>, mut c: ResMut<Comando>, mut cam: Single<&mut CameraJogo>, mut t: Single<&mut Transform, With<Heroi>>, mut bolsa: ResMut<Bolsa>, cat: Res<Catalogo>, coisas: Query<(&crate::coisa::Coisa, &Transform), Without<Heroi>>, mut vidas: Query<&mut Vida, With<crate::desviante::Desviante>>) {
    if teste.roteiro != "cais" || r.t <= 0.0 {
        return;
    }
    let antes = r.t - tempo.delta_secs();
    let em = |x: f32| antes < x && r.t >= x;
    let garrafa = cat.acha("garrafa");
    if em(0.05) {
        vidas.iter_mut().for_each(|mut v| v.atual = 0.0);
        let p = if teste.quem == "vazio" { povo.vazio.unwrap_or_default() + Vec3::Z * 2.6 } else { povo.passagens[0][0] + Vec3::Z * 2.0 };
        t.translation = mapa.resolve(p, 0.4);
        bolsa.espacos[0] = Some(Guardado { tipo: garrafa, conteudo: [0.0; crate::materia::N] });
    }
    cam.giro = 0.0;
    if teste.quem == "vazio" {
        c.mira = crate::comando::Mira::Lado(Vec2::Y);
        if let Some(p) = povo.vazio.filter(|_| r.t < 6.0) {
            cam.ponto = Some(p);
        }
        c.joga = em(2.0);
        if r.t > 6.0 {
            let rumo = mapa.rumo(t.translation, mapa.entrada);
            (c.mover, c.correr) = (Vec2::new(rumo.x, -rumo.z).normalize_or_zero(), true);
        }
    } else {
        c.mira = crate::comando::Mira::Lado(Vec2::Y);
        c.joga = em(1.5);
        c.mover = if r.t > 4.0 && r.t < 5.2 { Vec2::Y } else if r.t > 6.5 && r.t < 7.7 { Vec2::NEG_Y } else { Vec2::ZERO };
    }
    if (r.t * 2.0) as u32 != (antes * 2.0) as u32 {
        let g: Vec<String> = coisas.iter().filter(|x| x.0.tipo == garrafa).map(|x| x.1.translation).filter(|p| p.distance(t.translation) < 14.0).map(|p| format!("{:.1} {:.1} {:.1}", p.x, p.y, p.z)).collect();
        println!("cais t={:.1} eu {:.1} {:.1} arcos {:?} vazio {:?} deixou {:?} garrafas {}", r.t, t.translation.x, t.translation.z, povo.passagens.iter().map(|p| p.map(|q| (q.x, q.z))).collect::<Vec<_>>(), povo.vazio.map(|p| (p.x, p.z)), j.deixou, g.join(" | "));
    }
}

/// Roteiro "talho": vai até a bandeira mais perto e bate nela. `--quem lado` bate em pé, com o golpe pesado.
fn talho(teste: Res<Teste>, r: Res<Relogio>, tempo: Res<Time>, mapa: Res<Mapa>, mut c: ResMut<Comando>, mut cam: Single<&mut CameraJogo>, mut t: Single<&mut Transform, With<Heroi>>, mut vidas: Query<&mut Vida, With<Inimigo>>, panos: Query<&crate::pano::Pano>) {
    if teste.roteiro != "talho" || r.t <= 0.0 {
        return;
    }
    let antes = r.t - tempo.delta_secs();
    let em = |x: f32| antes < x && r.t >= x;
    let entrada = mapa.entrada;
    let Some(b) = mapa.bandeiras.iter().min_by(|a, b| Vec2::new(a[0], a[2]).distance(entrada.xz()).total_cmp(&Vec2::new(b[0], b[2]).distance(entrada.xz()))) else { return };
    if em(0.05) {
        vidas.iter_mut().for_each(|mut v| v.atual = 0.0);
        t.translation = Vec3::new(b[0], 0.0, b[2] + 1.3);
    }
    cam.giro = 0.0;
    c.mira = crate::comando::Mira::Lado(Vec2::Y);
    c.golpe = teste.quem != "lado" && em(1.5) || em(4.5);
    c.pesado = teste.quem == "lado" && em(1.5) || em(6.0);
    // depois se afasta, para dar para ver
    c.mover = if r.t > 2.2 && r.t < 2.6 || r.t > 7.2 && r.t < 7.6 { Vec2::new(0.6, -0.5) } else if r.t > 4.1 && r.t < 4.4 { Vec2::new(-0.5, 0.6) } else { Vec2::ZERO };
    if (r.t * 2.0) as u32 != (antes * 2.0) as u32 {
        println!("talho t={:.1} cortes {:?}", r.t, panos.iter().map(|p| p.cortes.len()).filter(|n| *n > 0).collect::<Vec<_>>());
    }
}

/// Roteiro "gente": uma fila de pessoas sorteadas em volta de quem joga, para ver se são diferentes mesmo. `--quem N` escolhe a primeira.
fn gente(mut cmd: Commands, teste: Res<Teste>, r: Res<Relogio>, heroi: Single<&Transform, With<Heroi>>, mut feito: Local<bool>) {
    if teste.roteiro != "gente" || r.t <= 0.0 || std::mem::replace(&mut *feito, true) {
        return;
    }
    let de = teste.quem.parse::<u32>().unwrap_or(1);
    for i in 0..21 {
        let (x, z) = ((i % 7) as f32 - 3.0, (i / 7) as f32);
        let giro = heroi.rotation * Quat::from_rotation_y(if i / 7 == 2 { std::f32::consts::PI } else { 0.0 });
        let p = heroi.translation + heroi.rotation * Vec3::new(x * 1.05, 0.0, 1.5 + z * 1.9);
        cmd.spawn((crate::ser::Veste(de + i), crate::boneco::Corpo { arquivo: "heroi.glb", escala: crate::heroi::ESCALA }, Transform::from_translation(p).with_rotation(giro), Visibility::default()));
    }
}

/// Roteiro "casas": de segundo em segundo, na frente do próximo poço, varal, cama ou fogão do andar.
fn casas(teste: Res<Teste>, r: Res<Relogio>, tempo: Res<Time>, mapa: Res<Mapa>, povo: Res<crate::andar::Povo>, mut t: Single<&mut Transform, With<Heroi>>) {
    if teste.roteiro != "casas" || r.t <= 0.0 {
        return;
    }
    let mut onde: Vec<Vec3> = povo.enfeites.iter().filter(|e| matches!(e.0, crate::mobilia::Enfeite::Poco(_) | crate::mobilia::Enfeite::Varal(_))).map(|e| e.1).collect();
    onde.extend(povo.mobilia.iter().filter(|m| matches!(m.0.as_str(), "mesa" | "fogao")).map(|m| Vec3::new(m.1.x, 0.0, m.1.y)));
    let (k, antes) = (r.t as usize, (r.t - tempo.delta_secs()).max(0.0) as usize);
    if k != antes || r.t < 0.1 {
        t.translation = mapa.resolve(onde.get(k % onde.len().max(1)).copied().unwrap_or(mapa.entrada) + Vec3::new(0.7, 0.0, 1.5), 0.4);
        println!("casas {k} de {}: {}", onde.len(), t.translation);
    }
}

/// Roteiro "bolo": quatro brasenhos em volta de quem joga, briga colada, e aos 6 segundos a pessoa cai.
fn bolo(teste: Res<Teste>, r: Res<Relogio>, tempo: Res<Time>, mapa: Res<Mapa>, mut c: ResMut<Comando>, heroi: Single<(&Transform, &mut Vida), With<Heroi>>, mut inimigos: Query<(&mut Transform, &mut Vida, &Inimigo), Without<Heroi>>) {
    if teste.roteiro != "bolo" || r.t <= 0.0 {
        return;
    }
    let antes = r.t - tempo.delta_secs();
    let em = |x: f32| antes < x && r.t >= x;
    let (t, mut v) = heroi.into_inner();
    if em(0.05) {
        for (i, (mut x, ..)) in inimigos.iter_mut().filter(|x| x.2.id == "brasenho").take(4).enumerate() {
            let a = i as f32 * 1.7 + 0.4;
            x.translation = mapa.resolve(t.translation + Vec3::new(a.cos(), 0.0, a.sin()) * 2.6, 0.4);
        }
    }
    let perto = inimigos.iter().filter(|x| x.2.vivo()).map(|x| x.0.translation - t.translation).min_by(|a, b| a.length().total_cmp(&b.length())).unwrap_or(Vec3::NEG_Z);
    c.mira = crate::comando::Mira::Lado(Vec2::new(perto.x, -perto.z).normalize_or(Vec2::Y));
    c.golpe = r.t < 6.0 && (r.t * 1.6) as u32 != (antes * 1.6) as u32;
    // ninguém morre antes da hora
    v.atual = if r.t < 6.0 { v.atual.max(40.0) } else if em(6.0) { 0.0 } else { v.atual };
    inimigos.iter_mut().filter(|x| r.t < 6.0 && x.2.vivo()).for_each(|mut x| x.1.atual = x.1.atual.max(20.0));
}

/// Roteiros que exercitam os sistemas de base: bolsa, fogo, água, bebida, pano. Cada um é uma lista de "em tal segundo, faça isto".
#[allow(clippy::too_many_arguments)]
fn dirige_base(teste: Res<Teste>, r: Res<Relogio>, tempo: Res<Time<Real>>, mut c: ResMut<Comando>, heroi: Single<(&mut Transform, &mut Heroi), Without<Inimigo>>, mut cam: Single<&mut CameraJogo>, mut bolsa: ResMut<Bolsa>, cat: Res<Catalogo>, regras: Res<Regras>, mut inimigos: Query<(&mut Transform, &Inimigo)>, bando: Query<(Entity, &Transform), (With<Bicho>, Without<Heroi>, Without<Inimigo>)>, (mut amigo, salva): (Local<Option<Entity>>, Res<crate::salva::Salva>), mut build: ResMut<crate::build::Build>) {
    let (mut ht, mut h) = heroi.into_inner();
    let (t, antes) = (r.t, r.t - tempo.delta_secs());
    let em = |x: f32| antes < x && t >= x;
    let comeco = t > 0.0 && antes <= 0.0;
    let mut leva = |v: &[&str]| {
        for (i, id) in v.iter().enumerate() {
            let tipo = cat.acha(id);
            bolsa.espacos[i] = Some(Guardado { tipo, conteudo: cat.cheio(&regras, tipo) });
        }
    };
    let livre = h.estado == crate::heroi::Estado::Livre;
    let ht_pos = ht.translation;
    let mut lugar = |x: f32, z: f32, olha: Vec3, giro: f32| {
        ht.translation = Vec3::new(x, 0.0, z);
        h.frente = olha;
        cam.giro = giro;
    };
    match teste.roteiro.as_str() {
        // pega duas moringas do chão, bebe de uma e arremessa a outra
        "pega" => {
            if comeco {
                lugar(-4.4, 8.75, Vec3::Z, 2.6);
            }
            c.olha = em(0.3) || em(1.6);
            c.usa = em(2.8);
            c.joga = em(4.6);
        }
        // óleo no ídolo, aguardente em cima, e o golpe pesado dá a faísca. Depois, água no ferro em brasa
        "brasa" => {
            if comeco {
                lugar(1.4, 0.6, Vec3::NEG_Z, 0.0);
                leva(&["botija", "garrafa", "moringa", "moringa"]);
            }
            c.trava = em(0.1);
            c.joga = [0.4, 1.6, 9.0, 10.2].iter().any(|x| em(*x));
            c.escolhe = if em(1.45) { Some(1) } else if em(8.8) { Some(2) } else if em(10.05) { Some(3) } else { None };
            c.pesado = em(2.7);
            // depois de acender, recua
            c.mover.y = if t > 4.2 && t < 5.4 { -1.0 } else { 0.0 };
            c.esquiva = em(4.3) || em(5.6);
        }
        // botija no fogareiro que fica embaixo da bandeira
        "bandeira" => {
            if comeco {
                lugar(1.1, 5.4, Vec3::new(0.57, 0.0, -0.82), -0.60);
                leva(&["botija", "botija"]);
                inimigos.iter_mut().for_each(|(mut t, _)| t.translation.z = -19.0);
            }
            c.joga = em(0.4) || em(1.8);
            c.escolhe = em(1.5).then_some(1);
        }
        // rastro de óleo do fogareiro até longe
        "pavio" => {
            if comeco {
                lugar(3.05, 9.55, Vec3::new(-0.3, 0.0, 0.95), 0.0);
                leva(&["botija"]);
            }
            c.usando = t > 0.2 && t < 5.0;
            if t > 5.0 {
                lugar(-0.6, 10.6, Vec3::NEG_Z, -0.75);
            }
            c.mover = if t > 0.7 && t < 4.4 { Vec2::new(0.08, 0.45) } else { Vec2::ZERO };
        }
        // poça de óleo e moringa quebrada lado a lado, vistas de cima
        "poca" => {
            if comeco {
                lugar(3.6, 12.9, Vec3::NEG_Z, 0.0);
                leva(&["botija", "moringa"]);
            }
            c.usando = t > 0.1 && t < 3.0;
            c.mover = if t > 0.6 && t < 1.2 { Vec2::new(0.4, 0.1) } else if t > 3.0 && t < 3.15 { Vec2::new(0.0, -0.4) } else { Vec2::ZERO };
            c.escolhe = em(3.1).then_some(1);
            c.joga = em(3.2);
        }
        // os três gestos, vistos de frente
        "gestos" => {
            if comeco {
                lugar(0.0, 12.6, Vec3::NEG_Z, 0.0);
                leva(&["garrafa", "moringa"]);
            }
            if em(0.05) {
                h.gesto(crate::heroi::Gesto::Pega);
            }
            c.usa = em(1.2);
            c.joga = em(2.8);
        }
        "bebado" => {
            if comeco {
                lugar(0.0, 12.0, Vec3::NEG_Z, 0.0);
                leva(&["garrafa", "garrafa"]);
            }
            c.usa = [0.2, 1.6, 3.0, 4.4].iter().any(|x| em(*x));
            c.mover.y = (t > 5.7) as i32 as f32;
        }
        // ele mesmo coberto de óleo, em cima do fogo; rola para se livrar
        "tocha" => {
            if comeco {
                lugar(3.9, 9.2, Vec3::NEG_X, 2.2);
                leva(&["botija"]);
            }
            c.joga = em(0.3);
            c.mover = if t > 1.4 && t < 2.2 { Vec2::new(-0.2, 1.0) } else { Vec2::ZERO };
            c.esquiva = [3.4, 4.4, 5.4].iter().any(|x| em(*x));
        }
        // ninguém mexe em nada: o bando vive sozinho. "felugem" é o mesmo, visto de perto
        "bando" | "felugem" => {
            if comeco {
                lugar(-3.6, 13.6, Vec3::NEG_Z, 0.0);
            }
        }
        // duas garrafas quebradas perto do bando, e nada mais
        // óleo em cima do bando, e depois a segunda botija no fogareiro ao lado
        "vela" => {
            if comeco {
                lugar(3.1, 14.4, Vec3::NEG_Z, 0.0);
                leva(&["botija", "botija"]);
            }
            c.joga = em(0.4) || em(6.4);
            if em(6.0) {
                lugar(3.9, 9.2, Vec3::NEG_X, 2.2);
            }
            c.escolhe = em(6.2).then_some(1);
            if em(7.5) {
                lugar(-3.6, 13.6, Vec3::NEG_Z, 0.0);
            }
        }
        "epidemia" => {
            if comeco {
                lugar(3.1, 14.4, Vec3::NEG_Z, 0.0);
                leva(&["garrafa", "garrafa"]);
            }
            c.joga = em(0.4) || em(1.8);
            c.escolhe = em(1.5).then_some(1);
            if em(3.0) {
                lugar(-3.6, 13.6, Vec3::NEG_Z, 0.0);
            }
        }
        // chega perto do mais próximo, faz carinho quatro vezes e vai embora: ele vem atrás?
        "carinho" => {
            if t < 9.0 {
                let perto = |e: &Option<Entity>| e.and_then(|e| bando.get(e).ok()).or_else(|| bando.iter().min_by(|a, b| a.1.translation.distance(Vec3::new(3.0, 0.0, 11.6)).total_cmp(&b.1.translation.distance(Vec3::new(3.0, 0.0, 11.6)))));
                if let Some((e, p)) = perto(&amigo).filter(|_| livre) {
                    *amigo = Some(e);
                    lugar(p.translation.x - 0.55, p.translation.z + 0.55, Vec3::new(0.7, 0.0, -0.7), 0.6);
                }
            }
            c.olha = [0.2, 0.5, 2.5, 4.5, 6.5].iter().any(|x| em(*x));
            if t > 9.0 && t < 12.0 {
                c.mover = Vec2::new(-0.6, 0.8);
            }
        }
        // três jeitos de encarar a matilha: aparando, esquivando e só batendo
        "matilha" | "matilha_esquiva" | "matilha_bruta" => {
            if comeco {
                lugar(-2.6, -3.6, Vec3::NEG_Z, 0.1);
                inimigos.iter_mut().filter(|x| x.1.id == "idolo").for_each(|mut x| x.0.translation.z = -21.0);
            }
            let bicho: Vec<(Vec3, bool)> = inimigos.iter().filter(|x| x.1.vivo() && x.1.id == "brasenho").map(|x| (x.0.translation, x.1.vai_bater(0.17))).collect();
            let aqui = ht_pos;
            let perto = bicho.iter().map(|b| b.0.distance(aqui)).fold(99.0, f32::min);
            c.trava = em(0.3) || t > 1.0 && cam.alvo.is_none() && !bicho.is_empty() && (t * 2.0) as u32 != (antes * 2.0) as u32;
            c.golpe = perto < 3.2 && (t * 5.0) as u32 != (antes * 5.0) as u32;
            c.mover.y = (perto > 2.4 && perto < 90.0) as i32 as f32;
            let vem = bicho.iter().any(|b| b.1 && b.0.distance(aqui) < 5.0);
            match teste.roteiro.as_str() {
                "matilha" => c.defesa = vem,
                "matilha_esquiva" => {
                    c.esquiva = vem && !h.invulneravel();
                    if vem {
                        c.mover = Vec2::X;
                    }
                }
                _ => {}
            }
            // viu agachar, para de bater
            if inimigos.iter().any(|x| x.1.vai_bater(0.62)) && teste.roteiro != "matilha_bruta" {
                c.golpe = false;
            }
        }
        // para o tempo no meio da matilha, troca de alvo e solta uma habilidade
        // em volta do ídolo com a mira travada: esquerda, direita, para trás e para a frente
        "rodeia" => {
            if comeco {
                lugar(1.4, 1.6, Vec3::NEG_Z, 0.1);
            }
            c.trava = em(0.15);
            c.mover = if t < 1.2 { Vec2::X } else if t < 2.4 { Vec2::NEG_X } else if t < 3.4 { Vec2::NEG_Y } else { Vec2::Y };
        }
        "tatico" => {
            if comeco {
                lugar(-4.1, -5.2, Vec3::NEG_Z, 0.1);
                h.impeto.0 = 2.0;
                leva(&["garrafa"]);
            }
            c.trava = em(0.5);
            c.tatico = em(1.2) || em(4.6);
            c.nav.x = em(1.5) as i32;
            c.nav.y = em(1.7) as i32 - em(1.8) as i32 + em(4.8) as i32 + em(4.9) as i32;
            c.confirma = em(2.2) || em(5.4);
        }
        // abre a ficha, compra dois nós e troca um amuleto
        "ficha" => {
            if comeco {
                build.feitos = vec![0, 1, 2, 3];
                build.xp = vec![130.0, 20.0, 60.0, 45.0, 90.0, 10.0];
                build.achados = vec![0, 3];
            }
            c.ficha = em(0.4) || em(3.0);
            c.confirma = em(0.8) || em(1.4) || em(2.2);
            c.nav.y = em(1.0) as i32 + em(1.2) as i32 + em(1.3) as i32;
            c.nav.x = -(em(1.8) as i32);
        }
        // passeia pelo menu: pausa, partidas, e quase recomeça a segunda
        "pausa" => {
            c.menu = em(0.4);
            c.nav.y = em(0.8) as i32 + em(1.6) as i32;
            c.confirma = em(1.2) || em(2.4);
            c.nav.x = em(2.0) as i32;
            c.volta = em(2.8) || em(3.0) || em(3.2);
        }
        // "Salvar e sair", e insiste se não deu para salvar
        "sai" => {
            c.menu = em(0.4);
            c.nav.y = -(em(0.6) as i32);
            c.confirma = em(0.8) || em(1.6);
        }
        // a escolha do começo (com `--partidas`), e continua a última
        "abertura" => c.confirma = em(1.0),
        // joga, vai para a outra partida, volta para a primeira, recomeça a primeira, e assim por diante, sem parar a luta para isso
        "trocas" => {
            let k = t % 6.0;
            let em = |x: f32| k - tempo.delta_secs() < x && k >= x;
            let recomeca = (t / 6.0) as u32 % 3 == 2;
            c.menu = em(4.0);
            c.nav.y = em(4.2) as i32 + (em(4.6) && !recomeca) as i32 * if salva.espaco == Some(0) { 1 } else { -1 };
            c.nav.x = (em(4.6) && recomeca) as i32;
            c.confirma = em(4.4) || em(4.8) || ((em(5.0) || em(5.5)) && recomeca);
        }
        // olha a imagem, promete, e quebra a promessa se der
        "promessa" => {
            if comeco {
                lugar(3.4, -21.6, Vec3::NEG_Z, 0.0);
                inimigos.iter_mut().filter(|x| x.1.id == "idolo").for_each(|mut x| x.0.translation.z = 13.0);
            }
            c.olha = em(0.4) || em(1.6);
            c.nav.x = em(2.2) as i32;
            c.confirma = em(2.8) || em(3.4);
        }
        // põe a arma na brasa, banha de aguardente e bate no caixote
        "forja" => {
            if comeco {
                lugar(-2.6, 4.2, Vec3::NEG_Z, 0.0);
                leva(&["garrafa"]);
                inimigos.iter_mut().for_each(|mut x| x.0.translation.z = -21.0);
            }
            c.olha = em(0.4);
            c.tatico = em(3.2);
            c.nav.y = em(3.35) as i32;
            c.confirma = em(3.6);
            c.golpe = em(6.4) || em(6.9);
        }
        // junta tudo que o templo tem para lutar e passa de uma arma para a outra
        "armas" => {
            for (i, (x, z)) in [(-2.5, 7.0), (2.3, 10.6), (-5.2, -6.6), (5.3, 8.4), (-4.9, -20.9)].iter().enumerate() {
                let k = 0.3 + i as f32 * 0.9;
                if em(k) {
                    lugar(*x, *z + 0.5, Vec3::NEG_Z, 0.0);
                    inimigos.iter_mut().for_each(|mut x| x.0.translation = Vec3::new(4.0, 0.0, -3.0));
                }
                c.olha |= em(k + 0.4);
            }
            c.troca = em(5.0) || em(5.8) || em(6.6);
            if (t * 2.0) as u32 != (antes * 2.0) as u32 {
                println!("armas t={t:.1} na mão {} tem {:?} amuletos {:?}", h.arma, build.armas, build.achados);
            }
        }
        // chega batendo
        "pancada" => {
            if comeco {
                lugar(3.0, 12.7, Vec3::NEG_Z, 0.0);
            }
            c.golpe = (t * 3.0) as u32 != (antes * 3.0) as u32 && t < 2.5;
        }
        _ => return,
    }
    // os roteiros dizem "para a frente" de quem olha para `giro`; o jogo quer o lado da tela
    let d = Quat::from_rotation_y(cam.giro) * Vec3::new(c.mover.x, 0.0, -c.mover.y);
    c.mover = Vec2::new(d.x, -d.z);
}

/// Com DIARIO=1, uma linha por bicho a cada dois segundos.
fn anota_bando(r: Res<Relogio>, naturezas: Res<crate::natureza::Naturezas>, regras: Res<Regras>, q: Query<(Entity, &Bicho, &Transform, &Materia, &Vida)>, mut antes: Local<i32>) {
    let t = (r.t * 0.5) as i32;
    if std::env::var("DIARIO").is_err() || !r.comecou || t == *antes {
        return;
    }
    *antes = t;
    let mut todos: Vec<_> = q.iter().collect();
    todos.sort_by_key(|x| x.0);
    for (i, b, p, m, v) in todos {
        let pelo = regras.substancias.iter().zip(m.cobre).filter(|x| x.1 > 0.0005).map(|(s, q)| format!("{} {:.0}ml", s.nome, q * 1000.0)).collect::<Vec<_>>().join(" ");
        let acao = format!("{:?}", b.acao);
        println!("bicho t={:.0} #{i} {} ({:.1} {:.1}) {} barriga {:.2} bebado {:.2} apego {:.2} sono {:.2} susto {:.2} fogo {:.2} pinga {:.2} vida {:.0} {:.0}°{} [{pelo}]", r.t, naturezas.todas[b.natureza].nome, p.translation.x, p.translation.z, acao.split(['(', ' ']).next().unwrap_or(""), b.barriga, b.bebado, b.apego, b.sono, b.susto, b.licoes.valor(crate::aprende::FOGO), b.licoes.valor(regras.sub("aguardente")), v.atual, m.temp, if m.arde { " ARDE" } else { "" });
    }
}

/// Com DIARIO=1, o que há de matéria no mundo: fogo, poças, temperatura e cada fato novo.
fn anota_mundo(r: Res<Relogio>, chao: Res<Chao>, regras: Res<Regras>, fatos: Res<Fatos>, bolsa: Res<Bolsa>, q: Query<(&Materia, &Transform, Has<Heroi>, Has<Inimigo>, Has<Coisa>)>, mut antes: Local<(i32, String)>) {
    if std::env::var("DIARIO").is_err() || !r.comecou {
        return;
    }
    let f = fatos.0.iter().filter(|x| !x.0.starts_with("agora:")).map(|(n, q)| format!("{n}={q}")).collect::<Vec<_>>().join(" ");
    if f != antes.1 {
        println!("fatos: {f}");
        antes.1 = f;
    }
    let t = (r.t * 2.0) as i32;
    if t == antes.0 {
        return;
    }
    antes.0 = t;
    let cobre = |m: &Materia| regras.substancias.iter().zip(m.cobre).filter(|x| x.1 > 0.002).map(|(s, q)| format!("{} {q:.2}", s.nome)).collect::<Vec<_>>().join(" ");
    let corpos = q.iter().filter(|x| x.2 || x.3).map(|(m, _, h, ..)| format!("{} {:.0}°{} [{}]", if h { "heroi" } else { "inimigo" }, m.temp, if m.arde { " ARDE" } else { "" }, cobre(m))).collect::<Vec<_>>().join(" | ");
    let (panos, coisas) = (q.iter().filter(|x| !x.2 && !x.3 && !x.4 && x.0.arde).count(), q.iter().filter(|x| x.4).count());
    let bolso = bolsa.espacos.iter().flatten().map(|g| format!("{}:{:.2}", g.tipo, g.litros())).collect::<Vec<_>>().join(",");
    println!("mundo t={:.1} chão em fogo {} molhado {} | panos em fogo {panos} | coisas {coisas} | bolsa {bolso} | {corpos}", r.t, chao.cel.iter().filter(|c| c.arde).count(), chao.cel.iter().filter(|c| c.total() > 0.001).count());
}

/// Com DIARIO=1, escreve cada frase e cada lembrança cobrada.
fn anota(fala: Res<crate::memoria::Fala>, memoria: Res<crate::memoria::Memoria>, mut antes: Local<(String, usize)>) {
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
    *antes = (fala.texto.clone(), gasto);
}

/// Roteiros em que a câmera fica em outro lugar que não o herói.
fn enquadra(teste: Res<Teste>, cam: Single<&mut Transform, (With<CameraJogo>, Without<Heroi>)>, heroi: Single<&Transform, With<Heroi>>, bando: Query<(Entity, &Transform, &Bicho), (Without<Heroi>, Without<CameraJogo>)>, lobos: Query<(Entity, &Transform, &crate::matilha::Brasenho), Without<CameraJogo>>) {
    let mut c = cam.into_inner();
    let h = heroi.translation;
    let a = match teste.roteiro.as_str() {
        "retrato" | "corpo" | "gestos" | "carinho" => h + Vec3::Y * 0.6,
        "felugem" => bando.iter().min_by_key(|x| x.0).map_or(h, |x| x.1.translation),
        "bando" | "epidemia" | "vela" => {
            let v: Vec<Vec3> = bando.iter().map(|x| x.1.translation).filter(|p| p.z > 6.0).collect();
            v.iter().sum::<Vec3>() / v.len().max(1) as f32
        }
        "nave" => Vec3::new(0.0, 0.0, 6.0),
        "altar" => Vec3::new(0.0, 0.0, -22.0),
        "idolo" => Vec3::new(1.4, 1.0, -3.0),
        "brasenho" => lobos.iter().min_by_key(|x| x.0).map_or(h, |x| x.1.translation),
        _ => return,
    };
    *c = crate::camera::de_cima(a);
}

/// Desenhar por software é lento: só liga a câmera um pouco antes de cada foto. A simulação não muda.
fn poupa(teste: Res<Teste>, r: Res<Relogio>, mut cam: Single<&mut Camera, With<CameraJogo>>) {
    let antes = 0.07;
    let perto = teste.fotos.iter().any(|x| r.t > x - antes && r.t < x + 0.04);
    let liga = !r.comecou || perto || teste.medir;
    if cam.is_active != liga {
        cam.is_active = liga;
    }
}

pub fn fotografa(mut cmd: Commands, teste: Res<Teste>, mut r: ResMut<Relogio>, mut feitas: Local<usize>, mut sair: MessageWriter<AppExit>) {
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
