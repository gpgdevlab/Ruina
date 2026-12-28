//! Para onde vai o tempo de cada quadro. F3 mostra na tela; ao sair, o resumo fica em `desempenho.txt`, na pasta do jogador.
//! Serve para achar o que pesa numa máquina que não está aqui: sem isto, otimizar é chute.
use std::sync::atomic::{AtomicU32, Ordering};
use std::time::Instant;

use bevy::diagnostic::DiagnosticsStore;
use bevy::prelude::*;
use bevy::render::diagnostic::RenderDiagnosticsPlugin;
use bevy::render::renderer::RenderAdapterInfo;
use bevy::render::{Render, RenderApp, RenderSystems};
use bevy::window::PrimaryWindow;

use crate::carga::Carga;
use crate::tela::{letra, TINTA};

/// A preparação do desenho roda em outra linha de execução; o tempo dela atravessa por aqui, em microssegundos.
static DESENHO: AtomicU32 = AtomicU32::new(0);

#[derive(Resource, Default)]
pub struct Medidor {
    comeco: Option<Instant>,
    /// quanto durou o quadro anterior. Pelo relógio da máquina: no modo de teste o do jogo é de mentira
    durou: f32,
    /// milissegundos dos últimos quadros: o quadro inteiro, e só a lógica do jogo
    pub quadros: Vec<f32>,
    pub logica: Vec<f32>,
    desenho: Vec<f32>,
    /// quantos quadros duraram cada quantidade de milissegundos, na sessão inteira
    conta: Vec<u32>,
    /// os piores engasgos: quando, quanto durou, e quanto disso foi a lógica
    piores: Vec<(f32, f32, f32)>,
    t: f32,
    aberto: bool,
}

const JANELA: usize = 300;

#[derive(Component)]
struct Painel;

#[derive(Resource)]
struct Inicio(Instant);

pub fn plugin(app: &mut App) {
    app.init_resource::<Medidor>().add_plugins(RenderDiagnosticsPlugin).add_systems(First, marca).add_systems(Last, (anota, mostra, inventario, escreve.run_if(|mut m: MessageReader<AppExit>| m.read().next().is_some())).chain());
    if let Some(r) = app.get_sub_app_mut(RenderApp) {
        r.insert_resource(Inicio(Instant::now()))
            .add_systems(Render, (|mut i: ResMut<Inicio>| i.0 = Instant::now()).before(RenderSystems::ExtractCommands))
            .add_systems(Render, (|i: Res<Inicio>| DESENHO.store(i.0.elapsed().as_micros() as u32, Ordering::Relaxed)).after(RenderSystems::PostCleanup));
    }
}

fn marca(mut m: ResMut<Medidor>) {
    let agora = Instant::now();
    m.durou = m.comeco.map_or(0.0, |c| (agora - c).as_secs_f32() * 1e3);
    m.comeco = Some(agora);
}

fn anota(carga: Res<Carga>, teclas: Res<ButtonInput<KeyCode>>, mut m: ResMut<Medidor>) {
    if teclas.just_pressed(KeyCode::F3) {
        m.aberto = !m.aberto;
    }
    if !carga.pronto {
        return;
    }
    let m = &mut *m;
    let agora = Instant::now();
    let logica = m.comeco.map_or(0.0, |c| (agora - c).as_secs_f32() * 1e3);
    let quadro = m.durou;
    m.t += quadro * 1e-3;
    for (v, x) in [(&mut m.quadros, quadro), (&mut m.logica, logica), (&mut m.desenho, DESENHO.load(Ordering::Relaxed) as f32 * 1e-3)] {
        if v.len() == JANELA {
            v.remove(0);
        }
        v.push(x);
    }
    m.conta.resize(500, 0);
    m.conta[(quadro as usize).min(499)] += 1;
    // os primeiros instantes sempre engasgam
    if m.t > 3.0 && quadro > 40.0 {
        m.piores.push((m.t, quadro, logica));
        m.piores.sort_by(|a, b| b.1.total_cmp(&a.1));
        m.piores.truncate(12);
    }
}

pub fn media(v: &[f32]) -> f32 {
    v.iter().sum::<f32>() / v.len().max(1) as f32
}

/// O tempo que 99 em cada 100 quadros não passam.
fn p99(v: &[f32]) -> f32 {
    let mut v = v.to_vec();
    v.sort_by(f32::total_cmp);
    v.get(v.len() * 99 / 100).copied().unwrap_or(0.0)
}

/// Quanto cada passada custou à placa de vídeo, da mais cara para a mais barata: milissegundos, e milhares de vértices e de pixels.
fn placa(d: &DiagnosticsStore) -> Vec<(String, f64, [f64; 2])> {
    // só o que é de agora: o quadro em que tudo ainda carregava não conta
    let recente = |x: &bevy::diagnostic::Diagnostic| {
        let v: Vec<f64> = x.values().copied().collect();
        let v = &v[v.len().saturating_sub(12)..];
        (!v.is_empty() && x.measurement().is_some_and(|m| m.time.elapsed().as_secs_f32() < 3.0)).then(|| v.iter().sum::<f64>() / v.len() as f64)
    };
    let conta = |n: &str, o: &str| d.iter().find(|x| x.path().as_str() == format!("render/{n}/{o}_shader_invocations")).and_then(recente).unwrap_or(0.0) / 1e3;
    let mut v: Vec<_> = d.iter().filter_map(|x| Some((x.path().as_str().strip_prefix("render/")?.strip_suffix("/elapsed_gpu")?.to_string(), recente(x)?))).map(|(n, ms)| (n.clone(), ms, [conta(&n, "vertex"), conta(&n, "fragment")])).collect();
    v.sort_by(|a, b| b.1.total_cmp(&a.1));
    v
}

pub fn texto(m: &Medidor, d: &DiagnosticsStore, info: Option<&RenderAdapterInfo>, q: &str) -> String {
    let (quadro, passadas) = (media(&m.quadros), placa(d));
    let total: f64 = passadas.iter().filter(|x| !x.0.contains('/')).map(|x| x.1).sum();
    let mut s = String::new();
    if let Some(i) = info {
        s += &format!("{} ({:?}, {:?})\n", i.name, i.device_type, i.backend);
    }
    s += &format!("{q}\n{:.0} quadros por segundo · média {quadro:.1} ms · 1% piores {:.1} ms\n", 1000.0 / quadro.max(0.01), p99(&m.quadros));
    s += &format!("lógica {:.1} ms (1% piores {:.1}) · preparar o desenho {:.1} ms · placa de vídeo {total:.1} ms\n", media(&m.logica), p99(&m.logica), media(&m.desenho));
    for (n, ms, [v, p]) in passadas.iter().take(16) {
        s += &format!("{ms:6.2} ms  {n}");
        s += &if v + p > 0.0 { format!("  ({v:.0} mil vértices, {p:.0} mil pixels)\n") } else { "\n".into() };
    }
    s
}

fn mostra(mut cmd: Commands, m: Res<Medidor>, d: Res<DiagnosticsStore>, info: Option<Res<RenderAdapterInfo>>, q: Res<crate::qualidade::Ponto>, janela: Option<Single<&Window, With<PrimaryWindow>>>, arquivos: Res<AssetServer>, mut painel: Query<(Entity, &mut Text), With<Painel>>, mut espera: Local<u32>) {
    *espera = (*espera + 1) % 20;
    let descreve = || texto(&m, &d, info.as_deref(), &format!("desenho {}x{}, {} por ponto · janela {}", q.tela.x, q.tela.y, q.lado, janela.as_ref().map_or(String::new(), |j| format!("{}x{}", j.physical_width(), j.physical_height()))));
    match (m.aberto, painel.single_mut()) {
        (true, Err(_)) => {
            cmd.spawn((Text::new(descreve()), letra(&arquivos, 11.0), TextColor(TINTA), BackgroundColor(Color::srgba(0.0, 0.0, 0.0, 0.7)), Node { position_type: PositionType::Absolute, left: px(20), top: px(20), padding: UiRect::all(px(10)), ..default() }, GlobalZIndex(20), Painel));
        }
        (true, Ok((_, mut t))) if *espera == 0 => t.0 = descreve(),
        (false, Ok((e, _))) => cmd.entity(e).despawn(),
        _ => {}
    }
}

/// No modo `--medir`: quem são os donos dos vértices que a placa desenha.
fn inventario(teste: Option<Res<crate::foto::Teste>>, carga: Res<Carga>, malhas: Res<Assets<Mesh>>, q: Query<(&Mesh3d, &ViewVisibility, Option<&Name>, Has<bevy::light::NotShadowCaster>, Option<&ChildOf>)>, nomes: Query<&Name>, mut feito: Local<u32>) {
    if !carga.pronto || !teste.is_some_and(|t| t.medir) {
        return;
    }
    *feito += 1;
    if *feito != 4 {
        return;
    }
    let mut conta: std::collections::HashMap<AssetId<Mesh>, (String, usize, usize, usize, usize, bool)> = default();
    for (h, v, nome, sem_sombra, pai) in &q {
        let Some(m) = malhas.get(&h.0) else { continue };
        let c = conta.entry(h.0.id()).or_insert_with(|| {
            let n = nome.or_else(|| pai.and_then(|p| nomes.get(p.parent()).ok())).map_or("?".into(), |n| n.to_string());
            // a malha que já foi para a placa não sabe mais o próprio tamanho
            let aqui = m.asset_usage.contains(bevy::asset::RenderAssetUsages::MAIN_WORLD);
            (if aqui { n } else { format!("{n} (só na placa)") }, if aqui { m.count_vertices() } else { 0 }, if aqui { m.indices().map_or(0, |i| i.len() / 3) } else { 0 }, 0, 0, sem_sombra)
        });
        c.3 += 1;
        c.4 += v.get() as usize;
    }
    let mut v: Vec<_> = conta.into_values().collect();
    v.sort_by_key(|x| std::cmp::Reverse(x.1 * x.4));
    println!("malhas {} | desenhos {} dos quais {} visíveis | vértices visíveis {} mil", v.len(), v.iter().map(|x| x.3).sum::<usize>(), v.iter().map(|x| x.4).sum::<usize>(), v.iter().map(|x| x.1 * x.4).sum::<usize>() / 1000);
    v.iter().take(40).for_each(|(n, vert, tri, tem, ve, s)| println!("  {:>7} vértices {tri:>6} triângulos  {ve:>3} de {tem:<3} {}{n}", vert, if *s { "(sem sombra) " } else { "" }));
}

fn escreve(m: Res<Medidor>, d: Res<DiagnosticsStore>, info: Option<Res<RenderAdapterInfo>>, q: Res<crate::qualidade::Ponto>, teste: Option<Res<crate::foto::Teste>>) {
    let n: u32 = m.conta.iter().sum();
    if n < 5 {
        return;
    }
    let mut s = texto(&m, &d, info.as_deref(), &format!("desenho {}x{}, {} por ponto", q.tela.x, q.tela.y, q.lado));
    s += &format!("\nna sessão inteira ({:.0} s, {n} quadros):\n", m.t);
    for (nome, de, ate) in [("60 ou mais", 0, 17), ("30 a 60", 17, 34), ("15 a 30", 34, 67), ("menos de 15", 67, 500)] {
        s += &format!("  {nome} quadros por segundo: {:.1}%\n", m.conta.get(de..ate).unwrap_or_default().iter().sum::<u32>() as f32 / n as f32 * 100.0);
    }
    s += "piores engasgos (quando, duração, quanto disso foi a lógica):\n";
    m.piores.iter().for_each(|(t, q, l)| s += &format!("  {t:.0} s  {q:.0} ms  {l:.0} ms\n"));
    if teste.is_some() {
        println!("{s}");
    } else if let Some(p) = crate::partida::Pasta::do_jogador().0.parent() {
        let _ = std::fs::create_dir_all(p).and_then(|_| std::fs::write(p.join("desempenho.txt"), s));
    }
}
