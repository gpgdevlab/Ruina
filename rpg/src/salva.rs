//! Salvar e abrir partidas. O arquivo em si está em `partida.rs`; aqui fica a ponte com o mundo e a decisão de quando salvar.
//!
//! O jogo salva sozinho, e só existe a partida de agora: não há "voltar para antes". É de propósito. O que o herói perde
//! pelo caminho, perdeu; se desse para recarregar, perder não queria dizer nada. A tela não explica isso, este comentário sim.
//!
//! Abrir uma partida e começar uma nova são a mesma coisa: `refaz` recebe uma `Partida`, e uma vazia dá o primeiro andar, com alguém que acabou de chegar.
//! Descer e morrer também: `jornada.rs` diz o que muda na foto, e o mundo é refeito a partir dela.
//! Quem criar um sistema novo com estado acrescenta uma parte em `Partida`, uma linha em `tira` e uma em `refaz`.
use std::thread::JoinHandle;

use bevy::ecs::message::Messages;
use bevy::ecs::system::SystemParam;
use bevy::prelude::*;

use crate::andar::{Andar, Povo};
use crate::arma::Fio;
use crate::bicho::{Afago, Bicho, Bichos, Semente};
use crate::bolsa::{Bolsa, Guardado};
use crate::build::{Aviso, Build, Livro};
use crate::caminho::{Dobra, Ritmo};
use crate::camera::CameraJogo;
use crate::carga::Carga;
use crate::cena::DoAndar;
use crate::coisa::{cria, Catalogo, Coisa, Oferenda, Pancada, Poe, Quebrou};
use crate::fatos::{Fato, Fatos, Roteiro};
use crate::fisica::Andador;
use crate::heroi::{Estado, Heroi, VIDA};
use crate::idolo::Idolo;
use crate::impacto::Numeros;
use crate::inimigo::Inimigo;
use crate::jornada::{self, Jornada};
use crate::luta::{Armas, Impeto};
use crate::mapa::Mapa;
use crate::materia::{Chao, Materia, Regras, Vivo};
use crate::matilha::{Brasenho, Matilhas};
use crate::elfo::Elfo;
use crate::guardiao::{Guardiao, Sal};
use crate::deslembrado::Deslembrado;
use crate::desviante::Desviante;
use crate::fauna::Fauna;
use crate::mudados::Mudado;
use crate::forjado::Forjado;
use crate::lume::Lamparina;
use crate::repetido::Repetido;
use crate::raiz::Raiz;
use crate::memoria::{Fala, Memoria};
use crate::mundo::{chao_novo, Espirro, Fornos};
use crate::natureza::Naturezas;
use crate::pano::Pano;
use crate::partida::{self, agora, curto, mistura, rotula, sangue, v3, Corpo, Partida, Pasta, VERSAO};
use crate::raca::Racas;
use crate::ser::Veste;
use crate::vida::Vida;

/// segundos entre uma gravação e outra quando nada de importante acontece
const TANTO: f32 = 60.0;
/// o que o ofício já ensinou, na conta das práticas de `build.json`
const SABE: f32 = 40.0;
/// quilos do herói
const PESO: f32 = 70.0;

/// O que o menu pede. É atendido no começo do quadro seguinte.
#[derive(Resource, Default, Clone, Copy, PartialEq, Debug)]
pub enum Pedido {
    #[default]
    Nada,
    Abre(usize),
    Recomeca(usize),
    /// mais um andar para baixo
    Desce,
    /// a pessoa ficou pelo caminho
    Morre,
    /// acendeu a vela e foi embora
    Chega,
    Sai,
}

#[derive(Resource)]
pub struct Salva {
    pub pasta: Pasta,
    /// `None`: nada está sendo guardado (menu do começo, ou modo de teste)
    pub espaco: Option<usize>,
    /// segundos jogados nesta partida
    pub tempo: f64,
    /// segundos desde a última gravação
    pub desde: f32,
    /// por que a última não deu certo
    pub falha: Option<String>,
    /// salva assim que der, daqui a tantos segundos
    pede: Option<f32>,
    ja: bool,
    saindo: bool,
    /// saiu pelo menu: já está tudo no disco
    guardada: bool,
    escreve: Option<JoinHandle<Result<(), String>>>,
}

impl Salva {
    pub fn pede(&mut self, em: f32) {
        self.pede = Some(self.pede.unwrap_or(em).min(em));
    }
    pub fn gravando(&self) -> bool {
        self.escreve.is_some()
    }
    /// Espera a gravação em andamento, se houver.
    fn espera(&mut self) {
        if let Some(r) = self.escreve.take().map(|x| x.join().unwrap_or_else(|_| Err("a gravação parou no meio".into()))) {
            self.falha = r.err();
        }
    }
}

/// As armas são criadas depois, quando a mão do herói existe: o estado delas espera aqui.
#[derive(Resource, Default)]
struct Mornas(Vec<partida::Fio>);

pub fn plugin(app: &mut App) {
    let a: Vec<String> = std::env::args().collect();
    // `--partidas pasta`: guarda em outro lugar
    let outra = a.iter().position(|x| x == "--partidas").and_then(|i| a.get(i + 1));
    let teste = app.world().get_resource::<crate::foto::Teste>();
    // o teste nunca encosta nas partidas de verdade
    let pasta = match outra {
        Some(p) => Pasta(p.into()),
        None if teste.is_some() => Pasta(std::env::temp_dir().join("ruina-rpg-teste")),
        None => Pasta::do_jogador(),
    };
    let (mut espaco, mut pedido) = (None, Pedido::Nada);
    if teste.is_some_and(|t| !t.abertura()) {
        // e abre a dele sem passar pelo menu
        if outra.is_some() {
            if pasta.abre(0).is_some() { pedido = Pedido::Abre(0) } else { espaco = Some(0) }
        }
    } else if pasta.lista().iter().all(|e| *e == partida::Espaco::Vazio) {
        // primeira vez: nada para escolher, já começa
        espaco = Some(0);
    }
    app.insert_resource(Salva { pasta, espaco, tempo: 0.0, desde: 0.0, falha: None, pede: None, ja: false, saindo: false, guardada: false, escreve: None })
        .insert_resource(pedido)
        .init_resource::<Mornas>()
        .add_systems(PreUpdate, atende.run_if(|p: Res<Pedido>| *p != Pedido::Nada))
        .add_systems(Update, (quando, confere, amorna).chain().after(crate::comando::Fase::Mostrar))
        .add_systems(Last, (nota_saida, sozinho.run_if(|s: Res<Salva>| s.ja), na_saida.run_if(|s: Res<Salva>| s.saindo)).chain().after(crate::foto::fotografa));
}

/// O que dá para jogar fora sem perder a partida: coisas marcantes adiantam a gravação, e no meio da luta ela espera.
#[allow(clippy::too_many_arguments)]
fn quando(tempo: Res<Time<Real>>, ritmo: Res<Ritmo>, carga: Res<Carga>, mut s: ResMut<Salva>, heroi: Single<(&Heroi, &Vida)>, mut fatos: MessageReader<Fato>, mut dobras: MessageReader<Dobra>, mut antes: Local<(bool, bool)>) {
    let (h, v) = *heroi;
    const MARCA: [&str; 8] = ["achou:", "prometeu", "caiu:", "apegou:", "perdeu:", "nasceu:", "brotou:", "virou_fuligem:"];
    let marca = fatos.read().filter(|f| MARCA.iter().any(|m| f.0.starts_with(m))).count() + dobras.read().count();
    let acabou = |antes: &mut bool, agora: bool| std::mem::replace(antes, agora) && !agora;
    // acabou a luta, ou fechou a ficha
    let virou = acabou(&mut antes.0, h.em_luta) | acabou(&mut antes.1, ritmo.pausa);
    if s.espaco.is_none() || !carga.pronto {
        return;
    }
    let dt = tempo.delta_secs();
    s.desde += dt;
    if !ritmo.pausa {
        s.tempo += dt as f64;
    }
    if marca > 0 || virou {
        s.pede(2.0);
    } else if s.desde > TANTO {
        s.pede(0.0);
    }
    let calmo = !h.em_luta && v.viva() && !matches!(h.estado, Estado::Caido { .. });
    if let Some(p) = &mut s.pede {
        *p -= dt;
        s.ja = *p <= 0.0 && calmo && s.escreve.is_none();
    }
}

/// Tira a foto na hora e grava em outra linha de execução: disco lento não pode engasgar o jogo.
fn sozinho(w: &mut World) {
    let p = foto(w);
    let mut s = w.resource_mut::<Salva>();
    (s.ja, s.pede, s.desde) = (false, None, 0.0);
    if let Some(i) = s.espaco {
        let pasta = s.pasta.clone();
        s.escreve = Some(std::thread::spawn(move || pasta.grava(i, &p)));
    }
}

fn confere(mut s: ResMut<Salva>, mut avisa: MessageWriter<Aviso>) {
    if s.escreve.as_ref().is_some_and(|e| e.is_finished()) {
        let antes = s.falha.is_some();
        s.espera();
        if let Some(e) = s.falha.clone() {
            error!("não salvou: {e}");
            if !antes {
                avisa.write(Aviso("Não consegui salvar a partida".into()));
            }
            // disco cheio ou pasta fechada: tenta de novo daqui a pouco
            s.pede(15.0);
        }
    }
}

fn foto(w: &mut World) -> Partida {
    let t = std::time::Instant::now();
    let mut p = w.run_system_cached(tira).expect("a foto do mundo não depende de nada que possa faltar");
    // fechar a janela na hora da queda não salva ninguém: quem abrir a partida já é outra pessoa
    let caiu = w.query::<&Heroi>().iter(w).any(|h| matches!(h.estado, Estado::Caido { .. }));
    if caiu {
        jornada::passa(&mut p, true, Semente::nova().0);
    }
    debug!("foto do mundo em {:?}", t.elapsed());
    p
}

/// Grava já, e só volta quando estiver no disco.
fn grava_ja(w: &mut World) -> Result<(), String> {
    let p = foto(w);
    let mut s = w.resource_mut::<Salva>();
    s.espera();
    let Some(i) = s.espaco else { return Ok(()) };
    let r = s.pasta.grava(i, &p);
    (s.falha, s.desde, s.pede, s.ja) = (r.clone().err(), 0.0, None, false);
    r
}

fn atende(w: &mut World) {
    let pedido = std::mem::take(&mut *w.resource_mut::<Pedido>());
    // a partida de agora fica guardada antes de dar lugar a outra; se não der, ninguém sai do lugar
    let atual = w.resource::<Salva>().espaco;
    if matches!(pedido, Pedido::Desce | Pedido::Morre | Pedido::Chega) {
        let mut p = foto(w);
        match pedido {
            Pedido::Desce => jornada::desce(&mut p),
            Pedido::Chega => {
                if let Some(j) = &mut p.jornada {
                    let antes = j.acesas;
                    j.acesas += 1 + j.velas;
                    if crate::andar::POVOS.iter().any(|x| antes < x.0 && j.acesas >= x.0) {
                        w.write_message(Aviso("Lá embaixo, uma porta destrancou.".into()));
                    }
                }
                jornada::passa(&mut p, false, Semente::nova().0);
            }
            // a foto de quem caiu já é a da pessoa seguinte
            _ => {}
        }
        abre(w, p);
        w.resource_mut::<Salva>().pede(0.5);
        return;
    }
    // (só sair é que passa na segunda vez: disco cheio não pode prender ninguém no jogo)
    let insiste = pedido == Pedido::Sai && w.resource::<Salva>().falha.is_some();
    if pedido != Pedido::Recomeca(atual.unwrap_or(usize::MAX)) {
        if let Err(e) = grava_ja(w) {
            error!("não salvou: {e}");
            if !insiste {
                w.write_message(Aviso("Não consegui salvar. Nada mudou.".into()));
                return;
            }
        }
    }
    let mut s = w.resource_mut::<Salva>();
    s.espera();
    let (i, p) = match pedido {
        Pedido::Nada | Pedido::Desce | Pedido::Morre | Pedido::Chega => return,
        Pedido::Sai => {
            s.guardada = true;
            w.write_message(AppExit::Success);
            return;
        }
        Pedido::Abre(i) => match s.pasta.abre(i) {
            Some(Ok(p)) => (i, p),
            r => {
                error!("a partida {} não abriu: {r:?}", i + 1);
                w.write_message(Aviso("Essa partida não abriu.".into()));
                return;
            }
        },
        Pedido::Recomeca(i) => {
            if let Err(e) = s.pasta.aposenta(i) {
                error!("não deu para tirar a partida {}: {e}", i + 1);
                w.write_message(Aviso("Não consegui recomeçar. Nada mudou.".into()));
                return;
            }
            s.pede(1.0);
            let j = Jornada::nova(Semente::nova().0);
            (i, Partida { semente: j.semente_do_andar(), jornada: Some(j), ..default() })
        }
    };
    (s.espaco, s.tempo, s.desde) = (Some(i), p.tempo, 0.0);
    info!("partida {}: {}", i + 1, partida::resumo(&p));
    abre(w, p);
}

/// Troca o mundo inteiro pelo desta partida: primeiro o andar, depois quem está nele.
fn abre(w: &mut World, p: Partida) {
    let j = p.jornada.clone().unwrap_or_else(|| Jornada::nova(p.semente));
    let mut a = Andar::de(j.semente, j.andar, j.rota, w.resource::<Catalogo>());
    j.recebe(&mut a);
    info!("{}, andar {} ({})", j.quem().apresenta(), j.andar, j.lugar());
    let velhos: Vec<Entity> = w.query_filtered::<Entity, With<DoAndar>>().iter(w).collect();
    velhos.into_iter().for_each(|e| _ = w.try_despawn(e));
    w.insert_resource(Fornos::do_mapa(&a.mapa));
    w.insert_resource(a.mapa);
    w.insert_resource(a.povo);
    w.insert_resource(j);
    const OK: &str = "refazer o mundo não depende de nada que possa faltar";
    w.run_system_cached(crate::cena::monta).expect(OK);
    w.run_system_cached(crate::fisica::paredes).expect(OK);
    w.run_system_cached(jornada::monta).expect(OK);
    w.run_system_cached(crate::passagem::poe).expect(OK);
    w.run_system_cached(crate::pista::poe).expect(OK);
    w.run_system_cached(crate::mobilia::poe).expect(OK);
    w.run_system_cached_with(refaz, p).expect(OK);
    w.run_system_cached(crate::manchas::prepara).expect(OK);
    w.run_system_cached(crate::menu::clareia).expect("a cortina não depende de nada");
}

fn nota_saida(mut m: MessageReader<AppExit>, mut s: ResMut<Salva>) {
    if m.read().next().is_some() {
        s.saindo = true;
    }
}

/// Fechou a janela: guarda como está, mesmo no meio da briga.
fn na_saida(w: &mut World) {
    let guardada = w.resource::<Salva>().guardada;
    if let Some(e) = (!guardada).then(|| grava_ja(w).err()).flatten() {
        error!("não salvou ao sair: {e}");
    }
    let mut s = w.resource_mut::<Salva>();
    (s.saindo, s.guardada) = (false, true);
}

/// O que não muda: as tabelas que dão nome às coisas.
#[derive(SystemParam)]
struct Tabelas<'w> {
    regras: Res<'w, Regras>,
    cat: Res<'w, Catalogo>,
    livro: Res<'w, Livro>,
    bichos: Res<'w, Bichos>,
    racas: Res<'w, Racas>,
    naturezas: Res<'w, Naturezas>,
    mapa: Res<'w, Mapa>,
    fornos: Res<'w, Fornos>,
    povo: Res<'w, Povo>,
    jornada: Res<'w, Jornada>,
}

type Ser = (&'static Transform, &'static Vida, &'static Materia);

/// A foto do mundo.
#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn tira(
    x: Tabelas,
    s: Res<Salva>,
    (semente, fatos, roteiro, memoria, build, bolsa): (Res<Semente>, Res<Fatos>, Res<Roteiro>, Res<Memoria>, Res<Build>, Res<Bolsa>),
    (armas, numeros, matilha, afago, chao): (Res<Armas>, Res<Numeros>, Res<Matilhas>, Res<Afago>, Res<Chao>),
    cam: Single<&CameraJogo>,
    heroi: Single<(&Heroi, &Vivo, Ser)>,
    fios: Query<(&Fio, &Materia)>,
    bichos: Query<(Entity, &Bicho, &Vivo, Ser)>,
    lobos: Query<(&Brasenho, &Inimigo, Ser)>,
    idolos: Query<(&Idolo, &Inimigo, Ser)>,
    (elfos, raizes, guardioes): (Query<(&Elfo, &Transform, Option<&Vida>, Option<&Materia>)>, Query<(&Raiz, Ser)>, Query<(&Guardiao, Ser)>),
    (repetidos, luzes, sumidos, caldeiras, estatuas, mudados, fauna): (Query<(&Repetido, Ser)>, Query<&Lamparina>, Query<(&Deslembrado, Ser)>, Query<(&Forjado, Ser)>, Query<(&Desviante, Ser)>, Query<(&Mudado, Ser)>, Query<(&Fauna, Ser)>),
    coisas: Query<(&Coisa, &Transform, &Materia, Has<Oferenda>)>,
    panos: Query<&Pano>,
    materias: Query<&Materia>,
) -> Partida {
    let r = &*x.regras;
    let (h, vivo, (t, v, m)) = *heroi;
    // a ordem das entidades muda a cada partida aberta: aqui quem manda é algo que é deles
    let mut bando: Vec<_> = bichos.iter().filter(|b| b.3.1.viva()).collect();
    bando.sort_by(|a, b| a.1.nasceu.total_cmp(&b.1.nasceu));
    let mut soltas: Vec<_> = coisas.iter().collect();
    let chave = |c: &(&Coisa, &Transform, &Materia, bool)| (c.0.tipo, (c.1.translation * 100.0).as_ivec3().to_array());
    soltas.sort_by_key(chave);
    let mut imagens: Vec<_> = idolos.iter().map(|(i, ini, (t, v, m))| i.guarda(r, ini, t, v, m)).collect();
    imagens.sort_by_key(|i| i.qual);
    let mut moradores: Vec<_> = elfos.iter().map(|(e, t, v, m)| e.guarda(r, t, v, m)).collect();
    moradores.sort_by_key(|m| m.qual);
    let mut raizes: Vec<_> = raizes.iter().filter_map(|(x, (t, v, m))| x.guarda(r, t, v, m)).collect();
    raizes.sort_by_key(|x| x.qual);
    let mut guardioes: Vec<_> = guardioes.iter().map(|(x, (t, v, m))| x.guarda(r, t, v, m)).collect();
    guardioes.sort_by_key(|x| x.qual);
    let mut repetidos: Vec<_> = repetidos.iter().map(|(x, (t, v, m))| x.guarda(r, t, v, m)).collect();
    repetidos.sort_by_key(|x| x.qual);
    let mut deslembrados: Vec<_> = sumidos.iter().map(|(x, (t, v, m))| x.guarda(r, t, v, m)).collect();
    deslembrados.sort_by_key(|x| x.qual);
    let mut forjados: Vec<_> = caldeiras.iter().map(|(x, (t, v, m))| x.guarda(r, t, v, m)).collect();
    forjados.sort_by_key(|x| x.qual);
    let mut desviantes: Vec<_> = estatuas.iter().map(|(x, (t, v, m))| x.guarda(r, t, v, m)).collect();
    desviantes.sort_by_key(|x| x.qual);
    let mut mudados: Vec<_> = mudados.iter().map(|(x, (t, v, m))| x.guarda(r, t, v, m)).collect();
    mudados.sort_by_key(|x| x.qual);
    // o que um casqueiro carrega é guardado como se estivesse no chão, ao lado dele
    let mut levado: Vec<_> = fauna.iter().flat_map(|(f, (t, _, _))| f.juntou().iter().map(|(tipo, c)| partida::Coisa { oferenda: false, id: x.cat.tipos[*tipo].id.clone(), onde: v3(t.translation + Vec3::Y * 0.4), giro: Quat::IDENTITY.to_array(), conteudo: rotula(r, c), corpo: Corpo::default() })).collect();
    let mut fauna: Vec<_> = fauna.iter().map(|(x, (t, v, m))| x.guarda(r, t, v, m)).collect();
    fauna.sort_by_key(|x| x.qual);
    let mut apagadas: Vec<_> = luzes.iter().filter_map(|l| l.apagada()).collect();
    apagadas.sort();
    let mut na_mao: Vec<_> = fios.iter().map(|(f, m)| partida::Fio { arma: armas.armas[f.arma].id.clone(), mao: f.mao, corpo: Corpo::de(r, m) }).collect();
    na_mao.sort_by(|a, b| (&a.arma, a.mao).cmp(&(&b.arma, b.mao)));
    let mexida = |m: &Materia| m.arde || m.resta < 0.999 || m.total() > 1e-5 || (m.temp - m.repouso).abs() > 5.0;
    Partida {
        versao: VERSAO,
        tempo: s.tempo,
        quando: agora(),
        semente: semente.0,
        // como ele está agora se descobre sozinho no primeiro quadro
        fatos: fatos.0.iter().filter(|f| !f.0.starts_with("agora:")).map(|(n, q)| (n.clone(), *q)).collect(),
        ditas: roteiro.ditas.clone(),
        lembrancas: memoria.0.iter().map(|l| (l.nome.to_string(), partida::Lembranca { gasto: l.gasto, ouvida: l.ouvida })).collect(),
        build: Some(guarda_build(&build, &x.livro, &armas)),
        bolsa: partida::Bolsa {
            espacos: bolsa.espacos.iter().map(|e| e.as_ref().map(|g| partida::Guardado { id: x.cat.tipos[g.tipo].id.clone(), conteudo: rotula(r, &g.conteudo) })).collect(),
            mao: bolsa.mao,
            colecao: bolsa.colecao.iter().map(|(i, n)| (x.cat.tipos[*i].id.clone(), *n)).collect(),
        },
        ajustes: Some(partida::Ajustes { luta: armas.modo().nome.clone(), numeros: numeros.0 }),
        heroi: Some(partida::Heroi {
            onde: Some(v3(t.translation)),
            frente: v3(h.frente),
            giro: curto(cam.giro),
            vida: curto(v.fracao()),
            impeto: curto(h.impeto.0),
            arma: armas.armas[h.arma].id.clone(),
            corpo: Corpo::de(r, m),
            sangue: rotula(r, &vivo.sangue),
        }),
        jornada: Some(x.jornada.clone()),
        companheiro: None,
        fios: na_mao,
        bichos: Some(bando.into_iter().map(|(e, b, vivo, (t, v, m))| b.guarda((r, &x.bichos, &x.racas, &x.naturezas), t.translation, v, m, vivo, afago.apegado == Some(e))).collect()),
        matilhas: Some(matilha.guarda((r, &x.racas, &x.naturezas, &x.mapa), lobos.iter().map(|(b, i, (t, v, m))| (b, i, t, v, m)))),
        idolos: imagens,
        moradores,
        raizes,
        guardioes,
        repetidos,
        deslembrados,
        forjados,
        desviantes,
        mudados,
        fauna,
        apagadas,
        coisas: Some(soltas.into_iter().map(|(c, t, m, oferenda)| partida::Coisa { oferenda, id: x.cat.tipos[c.tipo].id.clone(), onde: v3(t.translation), giro: t.rotation.to_array().map(curto), conteudo: rotula(r, &c.conteudo), corpo: Corpo::de(r, m) }).chain(levado.drain(..)).collect()),
        chao: Some(guarda_chao(r, &chao)),
        bandeiras: panos
            .iter()
            .filter(|p| !p.vestido() && (!p.cortes.is_empty() || p.partes().iter().any(|e| materias.get(*e).is_ok_and(mexida))))
            .map(|p| partida::Bandeira { lugar: p.lugar, cortes: p.cortes.iter().map(|c| c.map(curto)).collect(), retalhos: p.partes().iter().map(|e| materias.get(*e).map_or(Corpo::default(), |m| Corpo::de(r, m))).collect() })
            .collect(),
    }
}

/// O caminho contrário: joga fora o que há e põe no lugar o que a partida diz. Parte que ela não tem fica como no começo.
#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn refaz(
    In(p): In<Partida>,
    mut cmd: Commands,
    x: Tabelas,
    (mut semente, mut fatos, mut roteiro, mut memoria, mut build, mut bolsa): (ResMut<Semente>, ResMut<Fatos>, ResMut<Roteiro>, ResMut<Memoria>, ResMut<Build>, ResMut<Bolsa>),
    (mut armas, mut numeros, mut matilha, mut afago, mut chao, mut fala, mut ritmo, mut mornas): (ResMut<Armas>, ResMut<Numeros>, ResMut<Matilhas>, ResMut<Afago>, ResMut<Chao>, ResMut<Fala>, ResMut<Ritmo>, ResMut<Mornas>),
    // recado da partida de antes não pode ser lido na de agora
    (mut a, mut b, mut c, mut d, mut e): (ResMut<Messages<Poe>>, ResMut<Messages<Fato>>, ResMut<Messages<Quebrou>>, ResMut<Messages<Pancada>>, ResMut<Messages<Espirro>>),
    mut cam: Single<&mut CameraJogo>,
    heroi: Single<(&mut Heroi, &mut Transform, &mut Vida, &mut Materia, &mut Vivo, &mut Andador, &mut Veste), Without<Inimigo>>,
    soltos: Query<Entity, Or<(With<Bicho>, With<Brasenho>, With<Elfo>, With<Raiz>, With<Guardiao>, With<Repetido>, With<Deslembrado>, With<Forjado>, With<Desviante>, Or<(With<Mudado>, With<Fauna>)>, With<Sal>, With<crate::idolo::Broca>, With<Idolo>, With<Coisa>, With<Fio>)>>,
    panos: Query<(Entity, &Pano)>,
) {
    let r = &*x.regras;
    (a.clear(), b.clear(), c.clear(), d.clear(), e.clear());
    soltos.iter().for_each(|e| cmd.entity(e).despawn());
    for (e, pano) in panos.iter().filter(|x| !x.1.vestido()) {
        pano.partes().iter().for_each(|x| cmd.entity(*x).despawn());
        cmd.entity(e).despawn();
    }

    semente.0 = p.semente;
    fatos.0 = p.fatos;
    *roteiro = Roteiro::depois_de(p.ditas);
    let quem = x.jornada.quem();
    *memoria = Memoria::de(&quem, &x.povo);
    for l in &mut memoria.0 {
        if let Some(s) = p.lembrancas.get(l.nome) {
            (l.gasto, l.ouvida) = (s.gasto.min(2), s.ouvida);
        }
    }
    *build = p.build.map_or_else(
        || {
            // quem chega agora traz o que aprendeu no ofício
            let mut b = Build::nova(&x.livro, armas.acha(quem.oficio.arma));
            b.xp.iter_mut().zip(&x.livro.praticas).filter(|(_, p)| p.id == quem.oficio.sabe).for_each(|(x, _)| *x = SABE);
            b
        },
        |b| abre_build(&b, &x.livro, &armas),
    );
    *bolsa = Bolsa::default();
    let tipo = |id: &str| x.cat.tipos.iter().position(|t| t.id == id);
    for (e, g) in bolsa.espacos.iter_mut().zip(p.bolsa.espacos) {
        *e = g.and_then(|g| Some(Guardado { tipo: tipo(&g.id)?, conteudo: mistura(r, &g.conteudo) }));
    }
    bolsa.mao = p.bolsa.mao.min(bolsa.espacos.len() - 1);
    bolsa.colecao = p.bolsa.colecao.iter().filter_map(|(id, n)| Some((tipo(id)?, *n))).collect();
    if p.heroi.is_none() {
        for (e, id) in bolsa.espacos.iter_mut().zip(quem.oficio.traz) {
            let tipo = x.cat.acha(id);
            if let Some(i) = x.livro.amuletos.iter().position(|a| a.id == *id) {
                build.achados.push(i);
                build.usa.push(i);
            } else {
                *e = Some(Guardado { tipo, conteudo: x.cat.cheio(r, tipo) });
            }
        }
    }
    // ajuste é de quem joga, não da partida: numa nova, fica como está
    if let Some(a) = p.ajustes {
        armas.poe_modo(&a.luta);
        numeros.0 = a.numeros;
    }
    *fala = Fala::default();
    (ritmo.lento, ritmo.trava, ritmo.tatico) = (0.0, 0.0, false);

    let (mut h, mut t, mut v, mut m, mut vivo, mut anda, mut veste) = heroi.into_inner();
    veste.set_if_neq(Veste(x.jornada.pessoa));
    let s = p.heroi.unwrap_or_else(|| partida::Heroi { onde: None, arma: quem.oficio.arma.into(), frente: [0.0, 0.0, -1.0], vida: 1.0, corpo: Corpo::de(r, &Materia::gente(r)), ..default() });
    *h = Heroi::novo();
    h.arma = armas.armas.iter().position(|a| a.id == s.arma).filter(|a| build.armas.contains(a)).unwrap_or(build.armas[0]);
    h.impeto = Impeto(s.impeto.clamp(0.0, Impeto::CHEIO));
    h.frente = Vec3::from(s.frente).with_y(0.0).normalize_or(Vec3::NEG_Z);
    *t = Transform::from_translation(s.onde.map_or(x.mapa.entrada, Vec3::from)).with_rotation(Quat::from_rotation_y(h.frente.x.atan2(h.frente.z)));
    // a vida cheia muda com a build, e quem acerta isso é o herói, no quadro seguinte
    *v = Vida::nova(VIDA);
    v.atual *= s.vida.clamp(0.01, 1.0);
    *m = s.corpo.em(r, Materia::gente(r));
    *vivo = sangue(r, PESO, &s.sangue);
    anda.firma();
    cam.pula(t.translation, s.giro);
    mornas.0 = p.fios;

    crate::idolo::refaz(&mut cmd, r, &x.povo, &p.idolos);
    crate::elfo::refaz(&mut cmd, r, &x.povo, &p.moradores);
    crate::raiz::refaz(&mut cmd, r, &x.povo, &p.raizes);
    crate::guardiao::refaz(&mut cmd, r, &x.povo, &p.guardioes);
    crate::repetido::refaz(&mut cmd, r, &x.povo, &p.repetidos);
    crate::deslembrado::refaz(&mut cmd, r, &x.povo, &p.deslembrados);
    crate::forjado::refaz(&mut cmd, r, &x.povo, &p.forjados);
    crate::desviante::refaz(&mut cmd, r, &x.povo, &p.desviantes);
    crate::mudados::refaz(&mut cmd, r, &x.povo, &p.mudados);
    crate::fauna::refaz(&mut cmd, r, &x.povo, &p.fauna);
    let apagadas = p.apagadas;
    cmd.queue(move |w: &mut World| crate::lume::volta(w, apagadas));
    *afago = Afago::default();
    match p.bichos {
        Some(bando) => {
            for b in &bando {
                let e = Bicho::volta(&mut cmd, (r, &x.bichos, &x.racas, &x.naturezas), b);
                if b.apegado {
                    afago.apegado = e;
                }
            }
        }
        None => {
            cmd.run_system_cached(crate::bicho::povoa);
            // o que andava com quem caiu aqui ainda está por perto, com tudo que aprendeu
            for (i, onde) in x.jornada.caidos(&x.povo) {
                if let Some(b) = &x.jornada.antes[i].bicho {
                    let b = partida::Bicho { onde: v3(x.mapa.resolve(onde + Vec3::new(0.8, 0.0, 0.5), 0.2)), apegado: false, apego: b.apego * 0.6, ..b.clone() };
                    Bicho::volta(&mut cmd, (r, &x.bichos, &x.racas, &x.naturezas), &b);
                }
            }
        }
    }
    if let Some(b) = &p.companheiro {
        let b = partida::Bicho { onde: v3(x.mapa.resolve(t.translation + Vec3::new(0.7, 0.0, 0.4), 0.2)), ..b.clone() };
        afago.apegado = Bicho::volta(&mut cmd, (r, &x.bichos, &x.racas, &x.naturezas), &b);
    }
    match &p.matilhas {
        Some(s) => matilha.refaz(&mut cmd, (r, &x.racas, &x.naturezas), &x.povo, s),
        None => cmd.run_system_cached(crate::matilha::nasce),
    }
    match p.coisas {
        Some(coisas) => {
            for s in coisas {
                let Some(tipo) = tipo(&s.id) else { continue };
                let e = cria(&mut cmd, &x.cat, r, &Poe { tipo, conteudo: mistura(r, &s.conteudo), onde: s.onde.into(), vel: Vec3::ZERO });
                if s.oferenda {
                    cmd.entity(e).insert(Oferenda);
                }
                let giro = Quat::from_array(s.giro);
                let cobre = mistura(r, &s.corpo.cobre);
                let giro = if giro.length_squared() > 0.5 { giro.normalize() } else { Quat::IDENTITY };
                cmd.entity(e).insert(Transform::from_translation(s.onde.into()).with_rotation(giro)).entry::<Materia>().and_modify(move |mut m| (m.temp, m.resta, m.arde, m.cobre) = (s.corpo.temp, s.corpo.resta, s.corpo.arde, cobre));
            }
        }
        None => cmd.run_system_cached(crate::coisa::arruma),
    }
    *chao = chao_novo(r, &x.mapa, &x.povo, &x.fornos);
    if let Some(s) = &p.chao {
        abre_chao(r, &mut chao, s);
    }
    cmd.run_system_cached_with(crate::pano::pendura, p.bandeiras);
}

/// A arma que estava em brasa continua em brasa.
fn amorna(regras: Res<Regras>, armas: Res<Armas>, mut mornas: ResMut<Mornas>, mut q: Query<(&Fio, &mut Materia), Added<Fio>>) {
    for (f, mut m) in &mut q {
        if let Some(i) = mornas.0.iter().position(|x| x.arma == armas.armas[f.arma].id && x.mao == f.mao) {
            *m = mornas.0.remove(i).corpo.em(&regras, m.clone());
        }
    }
}

fn guarda_build(b: &Build, l: &Livro, armas: &Armas) -> partida::Build {
    let promessa = |i: &usize| l.promessas[*i].id.clone();
    let amuleto = |i: &usize| l.amuletos[*i].id.clone();
    partida::Build {
        pratica: l.praticas.iter().zip(&b.xp).map(|(p, x)| (p.id.clone(), curto(*x))).collect(),
        sabe: b.sabe.iter().map(|i| l.nos[*i].id.clone()).collect(),
        feitos: b.feitos.iter().map(|i| l.feitos[*i].nome.clone()).collect(),
        promessa: b.promessa.as_ref().map(promessa),
        quebradas: b.quebradas.iter().map(promessa).collect(),
        achados: b.achados.iter().map(amuleto).collect(),
        usa: b.usa.iter().map(amuleto).collect(),
        armas: b.armas.iter().map(|i| armas.armas[*i].id.clone()).collect(),
        pecas: b.pecas,
        melhorias: b.melhorias.iter().map(|(a, v)| (a.clone(), v.iter().map(|i| l.melhorias[*i].id.clone()).collect())).collect(),
    }
}

fn abre_build(s: &partida::Build, l: &Livro, armas: &Armas) -> Build {
    let acha = |v: &[String], f: &dyn Fn(&str) -> Option<usize>| v.iter().filter_map(|n| f(n)).collect::<Vec<_>>();
    let promessa = |n: &str| l.promessas.iter().position(|p| p.id == n);
    let amuleto = |n: &str| l.amuletos.iter().position(|a| a.id == n);
    let mut b = Build::nova(l, 0);
    b.xp = l.praticas.iter().map(|p| s.pratica.get(&p.id).copied().unwrap_or(0.0)).collect();
    b.feitos = acha(&s.feitos, &|n| l.feitos.iter().position(|f| f.nome == n));
    // compra tudo de novo, na mesma ordem: se um golpe ficou mais caro ou saiu do jogo, o ponto volta em vez de a conta quebrar
    for i in acha(&s.sabe, &|n| l.nos.iter().position(|x| x.id == n)) {
        b.aprende(l, i);
    }
    b.promessa = s.promessa.as_deref().and_then(promessa);
    b.quebradas = acha(&s.quebradas, &promessa);
    b.achados = acha(&s.achados, &amuleto);
    b.usa = acha(&s.usa, &amuleto).into_iter().filter(|a| b.achados.contains(a)).take(l.espacos).collect();
    let tem = acha(&s.armas, &|n| armas.armas.iter().position(|a| a.id == n));
    if !tem.is_empty() {
        b.armas = tem;
    }
    b.pecas = s.pecas;
    b.melhorias = s.melhorias.iter().map(|(a, v)| (a.clone(), acha(v, &|n| l.melhorias.iter().position(|x| x.id == n)))).collect();
    b
}

fn guarda_chao(r: &Regras, c: &Chao) -> partida::Chao {
    let cel = || c.cel.iter().enumerate();
    let cobre = r.substancias.iter().enumerate().map(|(k, s)| (s.nome.clone(), cel().filter(|(_, m)| m.cobre[k] > 5e-6).map(|(i, m)| (i, (m.cobre[k] * 1e6).round() / 1e6)).collect::<Vec<_>>()));
    partida::Chao {
        nx: c.nx,
        lado: c.lado,
        origem: c.origem.to_array(),
        cobre: cobre.filter(|x| !x.1.is_empty()).collect(),
        temp: cel().filter(|(_, m)| (m.temp - m.repouso).abs() > 1.0).map(|(i, m)| (i, curto(m.temp))).collect(),
        arde: cel().filter(|(_, m)| m.arde).map(|(i, _)| i).collect(),
    }
}

/// Cada quadrado vai para o lugar em que estava no mundo, mesmo que o templo tenha mudado de tamanho.
fn abre_chao(r: &Regras, c: &mut Chao, s: &partida::Chao) {
    if s.nx == 0 {
        return;
    }
    let igual = s.nx == c.nx && s.lado == c.lado && s.origem == c.origem.to_array();
    let lugar = |c: &Chao, i: usize| {
        let p = Vec2::from(s.origem) + (Vec2::new((i % s.nx) as f32, (i / s.nx) as f32) + 0.5) * s.lado;
        if igual { Some(i).filter(|i| *i < c.cel.len()) } else { c.em(Vec3::new(p.x, 0.0, p.y)) }
    };
    c.cel.iter_mut().for_each(|m| m.cobre = default());
    for (k, sub) in r.substancias.iter().enumerate() {
        for (i, q) in s.cobre.get(&sub.nome).into_iter().flatten() {
            if let Some(i) = lugar(c, *i) {
                c.cel[i].cobre[k] += q.max(0.0);
            }
        }
    }
    for (i, t) in &s.temp {
        if let Some(i) = lugar(c, *i) {
            c.cel[i].temp = *t;
        }
    }
    for i in &s.arde {
        if let Some(i) = lugar(c, *i) {
            c.cel[i].arde = true;
        }
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    fn tabelas() -> (Livro, Armas, Regras) {
        (Livro::carrega(), Armas::carrega(), Regras::carrega())
    }

    #[test]
    fn a_build_volta_igual() {
        let (l, a, _) = tabelas();
        let mut b = Build::nova(&l, 0);
        b.feitos = (0..l.feitos.len()).collect();
        while let Some(n) = (0..l.nos.len()).find(|n| b.clone().aprende(&l, *n)) {
            b.aprende(&l, n);
        }
        b.xp.iter_mut().enumerate().for_each(|(i, x)| *x = i as f32 * 7.5);
        (b.promessa, b.quebradas, b.achados, b.usa, b.armas) = (Some(1), vec![0], vec![2, 0], vec![0], vec![0, 2]);
        b.pecas = 2;
        b.melhorias.insert("laminas".into(), vec![4, 1]);
        assert!(b.sabe.len() > 3);
        let volta = abre_build(&guarda_build(&b, &l, &a), &l, &a);
        assert_eq!(format!("{b:?}"), format!("{volta:?}"));
    }

    /// Um feito que saiu do jogo leva o ponto dele junto. A conta não pode ficar negativa: ela é sem sinal, e estourava.
    #[test]
    fn build_de_um_jogo_diferente_ainda_fecha_a_conta() {
        let (l, a, _) = tabelas();
        let s = partida::Build { sabe: l.nos.iter().map(|n| n.id.clone()).chain(["voar".into()]).collect(), feitos: vec![l.feitos[0].nome.clone(), "domou um peixe".into()], usa: vec![l.amuletos[0].id.clone()], armas: vec!["estilingue".into()], ..default() };
        let b = abre_build(&s, &l, &a);
        assert!(b.pontos(&l) <= 1 && b.sabe.len() <= 1);
        assert!(b.usa.is_empty(), "não usa o que não achou");
        assert_eq!(b.armas, vec![0], "nunca fica de mão vazia");
    }

    #[test]
    fn o_chao_volta_para_o_lugar_mesmo_se_o_templo_crescer() {
        let r = Regras::carrega();
        let mut c = Chao::novo(&r, Vec2::new(-2.0, -2.0), Vec2::new(2.0, 2.0), 0.2);
        let p = Vec3::new(0.7, 0.0, -1.1);
        c.derrama(p, 0.3, &r.mistura("oleo", 0.05));
        let i = c.em(p).unwrap();
        (c.cel[i].temp, c.cel[i].arde) = (300.0, true);
        let s = guarda_chao(&r, &c);
        assert!(s.temp.len() == 1 && s.arde.len() == 1 && s.cobre.len() == 1, "só o que não está limpo");
        for (min, max) in [(Vec2::splat(-2.0), Vec2::splat(2.0)), (Vec2::new(-4.0, -6.0), Vec2::new(4.0, 3.0))] {
            let mut novo = Chao::novo(&r, min, max, 0.2);
            abre_chao(&r, &mut novo, &s);
            let total = |c: &Chao| c.cel.iter().map(|m| m.total()).sum::<f32>();
            assert!((total(&novo) - total(&c)).abs() < 1e-4);
            let m = &novo.cel[novo.em(p).unwrap()];
            assert!(m.arde && m.temp == 300.0 && m.cobre[r.sub("oleo")] > 0.0);
        }
    }
}
