//! A folha do personagem (I ou Start) e a hora de prometer, diante da imagem. As duas param o jogo.
//!
//! Aqui só se mostra e se escolhe. O que cada escolha muda está em `build.rs` e em `assets/regras/build.json`.
use bevy::prelude::*;

use crate::build::{Aviso, Build, Livro};
use crate::caminho::Ritmo;
use crate::coisa::Catalogo;
use crate::comando::{Comando, Fase, Menus};
use crate::fatos::{Fato, Fatos};
use crate::heroi::{Estado, Heroi};
use crate::impacto::Numeros;
use crate::luta::Armas;
use crate::memoria::{Fala, Memoria};
use crate::pessoa::IMAGEM;
use crate::som::Voz;
use crate::tela::{LETRA, LINHA, letra, FUNDO, OURO, TINTA};

#[derive(Clone, Copy, PartialEq, Debug, Default)]
pub enum Folha {
    #[default]
    Fechada,
    /// coluna e linha escolhidas
    Ficha(IVec2),
    /// as três ofertas, a escolhida e se já perguntou "tem certeza?"
    Promessa { ofertas: [usize; 3], i: usize, certeza: bool },
    /// a peça na mão e a arma no fogo: o que fazer dela
    Melhoria { ofertas: [usize; 3], i: usize },
}

#[derive(Resource, Default)]
pub struct Aberta {
    folha: Folha,
    /// o que ele disse ao olhar para a imagem
    frase: String,
}

#[derive(Component)]
struct Raiz;

/// O que dá para escolher na ficha.
#[derive(Clone, Copy, PartialEq, Debug)]
enum Item {
    No(usize),
    Amuleto(usize),
    Modo,
    Numeros,
}

const COLUNAS: i32 = 4;

/// Os ramos ocupam as três primeiras colunas; amuletos e ajustes, a última.
fn colunas(l: &Livro, armas: &Armas, b: &Build) -> [Vec<Item>; COLUNAS as usize] {
    // golpe de arma que ele não tem não ocupa lugar na folha
    let serve = |n: &crate::build::No| n.habilidade.as_ref().is_none_or(|h| {
        let mut donas = armas.armas.iter().enumerate().filter(|a| a.1.habilidades.contains(h)).peekable();
        donas.peek().is_none() || donas.any(|a| b.armas.contains(&a.0))
    });
    let ramo = |r: usize| l.nos.iter().enumerate().filter(|(_, n)| n.ramo == r && serve(n)).map(|(i, _)| Item::No(i)).collect::<Vec<_>>();
    let ultima = b.achados.iter().map(|a| Item::Amuleto(*a)).chain([Item::Modo, Item::Numeros]).collect();
    [ramo(0), ramo(1), ramo(2), ultima]
}

fn anda(p: IVec2, nav: IVec2, c: &[Vec<Item>; COLUNAS as usize]) -> IVec2 {
    let x = (p.x + nav.x).rem_euclid(COLUNAS);
    let n = c[x as usize].len() as i32;
    // mudar de coluna mantém a altura, até onde ela existir
    IVec2::new(x, if nav.y != 0 { (p.y + nav.y).rem_euclid(n) } else { p.y.clamp(0, n - 1) })
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Aberta>().add_systems(Update, (escolhe.in_set(Menus).before(crate::tatico::escolhe), desenha.in_set(Fase::Mostrar)));
}

#[allow(clippy::too_many_arguments)]
pub fn escolhe(
    mut c: ResMut<Comando>,
    mut a: ResMut<Aberta>,
    mut ritmo: ResMut<Ritmo>,
    livro: Res<Livro>,
    mut build: ResMut<Build>,
    mut armas: ResMut<Armas>,
    mut numeros: ResMut<Numeros>,
    fatos: Res<Fatos>,
    mut memoria: ResMut<Memoria>,
    mut fala: ResMut<Fala>,
    heroi: Single<(&mut Heroi, &Transform)>,
    (brasa, jornada): (Res<crate::arma::Brasa>, Res<crate::jornada::Jornada>),
    (mut voz, mut fato, mut avisa): (MessageWriter<Voz>, MessageWriter<Fato>, MessageWriter<Aviso>),
) {
    let (mut h, ht) = heroi.into_inner();
    let mut toca = |qual, volume| {
        voz.write(Voz { qual, onde: ht.translation, volume });
    };
    let abriu = a.folha == Folha::Fechada;
    match a.folha {
        // tratada logo abaixo
        Folha::Melhoria { .. } => {}
        Folha::Fechada => {
            // prometer só depois de ter olhado para a imagem uma vez, e uma promessa de cada vez
            let imagem = fala.perto.filter(|i| *i == IMAGEM && memoria.0[*i].ouvida && build.promessa.is_none());
            if let (true, Some(i)) = (c.olha, imagem) {
                if let Ok(ofertas) = <[usize; 3]>::try_from(build.ofertas(&livro, &fatos)) {
                    a.frase = memoria.olha(i);
                    a.folha = Folha::Promessa { ofertas, i: 0, certeza: false };
                    toca("menu", 0.8);
                }
            } else if c.olha && brasa.0.is_some() && build.pode_melhorar(&armas.armas[h.arma].id) {
                let ofertas = build.pecas_para(&livro, &armas.armas[h.arma], jornada.semente_do_andar());
                a.folha = Folha::Melhoria { ofertas, i: 0 };
                toca("menu", 0.8);
            } else if c.ficha && !ritmo.tatico && !matches!(h.estado, Estado::Caido { .. }) {
                a.folha = Folha::Ficha(IVec2::ZERO);
                toca("menu", 0.8);
            }
            if a.folha == Folha::Fechada {
                return;
            }
        }
        Folha::Ficha(p) => {
            let colunas = colunas(&livro, &armas, &build);
            let novo = if c.nav != IVec2::ZERO { anda(p, c.nav, &colunas) } else { p };
            if novo != p {
                a.folha = Folha::Ficha(novo);
                toca("menu", 0.8);
            }
            if c.confirma {
                let deu = match colunas[novo.x as usize][novo.y as usize] {
                    Item::No(i) => build.aprende(&livro, i),
                    Item::Amuleto(i) => {
                        build.amuleto(&livro, i);
                        true
                    }
                    Item::Modo => {
                        armas.troca_modo();
                        true
                    }
                    Item::Numeros => {
                        numeros.0 = !numeros.0;
                        true
                    }
                };
                toca(if deu { "escolhe" } else { "bloqueio" }, 0.8);
                a.set_changed();
            }
            if c.ficha || c.volta {
                a.folha = Folha::Fechada;
                toca("menu", 0.6);
            }
        }
        Folha::Promessa { ofertas, i, certeza } => {
            if c.nav.x != 0 {
                a.folha = Folha::Promessa { ofertas, i: (i as i32 + c.nav.x).rem_euclid(3) as usize, certeza: false };
                toca("menu", 0.8);
            } else if c.confirma && !certeza {
                a.folha = Folha::Promessa { ofertas, i, certeza: true };
                toca("menu", 0.8);
            } else if c.confirma {
                let p = &livro.promessas[ofertas[i]];
                build.promessa = Some(ofertas[i]);
                fala.diz(p.diz.clone());
                avisa.write(Aviso("Prometido".into()));
                fato.write(Fato("prometeu".into()));
                // o roteiro pode reagir a uma promessa em especial
                fato.write(Fato(format!("prometeu:{}", p.id)));
                toca("promessa", 1.0);
                a.folha = Folha::Fechada;
            } else if c.volta || c.ficha {
                a.folha = Folha::Fechada;
                toca("menu", 0.6);
            }
        }
    }
    if let (Folha::Melhoria { ofertas, i }, false) = (a.folha, abriu) {
        if c.nav.x != 0 {
            a.folha = Folha::Melhoria { ofertas, i: (i as i32 + c.nav.x).rem_euclid(3) as usize };
            toca("menu", 0.8);
        } else if c.confirma {
            let (arma, m) = (&armas.armas[h.arma], &livro.melhorias[ofertas[i]]);
            build.melhora(&arma.id, ofertas[i]);
            avisa.write(Aviso(format!("{} · {}", arma.nome, m.nome)));
            fato.write(Fato("melhorou".into()));
            fato.write(Fato(format!("melhorou:{}", m.id)));
            toca("escolhe", 1.0);
            // e ele bate o ferro na hora: a arma sai quente
            h.gesto(crate::heroi::Gesto::Forja);
            a.folha = Folha::Fechada;
        } else if c.volta || c.ficha {
            a.folha = Folha::Fechada;
            toca("menu", 0.6);
        }
    }
    let pausa = a.folha != Folha::Fechada;
    if ritmo.pausa != pausa {
        ritmo.pausa = pausa;
    }
    c.cala();
}

fn desenha(mut cmd: Commands, a: Res<Aberta>, livro: Res<Livro>, build: Res<Build>, armas: Res<Armas>, numeros: Res<Numeros>, cat: Res<Catalogo>, arquivos: Res<AssetServer>, heroi: Single<&Heroi>, velho: Query<Entity, With<Raiz>>) {
    if !a.is_changed() {
        return;
    }
    velho.iter().for_each(|e| cmd.entity(e).despawn());
    let texto = |s: String, cor: Color| (Text::new(s), letra(&arquivos, LETRA), LINHA, TextColor(cor));
    let fraca = TINTA.with_alpha(0.62);
    let raiz = (
        Node { position_type: PositionType::Absolute, width: percent(100), height: percent(100), flex_direction: FlexDirection::Column, justify_content: JustifyContent::Center, align_items: AlignItems::Center, row_gap: px(6), ..default() },
        BackgroundColor(Color::srgba(0.02, 0.02, 0.035, 0.90)),
        GlobalZIndex(10),
        Raiz,
    );
    let coluna = |larg: i32| Node { width: px(larg), flex_direction: FlexDirection::Column, row_gap: px(1), ..default() };
    match a.folha {
        Folha::Fechada => {}
        Folha::Ficha(p) => {
            let colunas = colunas(&livro, &armas, &build);
            let agora = colunas[p.x as usize][(p.y as usize).min(colunas[p.x as usize].len() - 1)];
            let pontos = build.pontos(&livro);
            cmd.spawn(raiz).with_children(|c| {
                c.spawn(Node { column_gap: px(6), align_items: AlignItems::FlexStart, ..default() }).with_children(|c| {
                    for (x, itens) in colunas.iter().enumerate() {
                        c.spawn(coluna(if x < 3 { 94 } else { 110 })).with_children(|c| {
                            c.spawn(texto(livro.ramos.get(x).cloned().unwrap_or("Amuletos".into()), OURO));
                            if x == 3 && build.achados.is_empty() {
                                c.spawn(texto("nenhum ainda".into(), fraca));
                            }
                            for (y, item) in itens.iter().enumerate() {
                                let eu = p == IVec2::new(x as i32, y as i32);
                                if *item == Item::Modo {
                                    c.spawn((texto("Ajustes".into(), OURO), Node { margin: UiRect::top(px(4)), ..default() }));
                                }
                                let (nome, custo, tem, pode) = match *item {
                                    Item::No(i) => {
                                        let n = &livro.nos[i];
                                        let tem = build.sabe.contains(&i);
                                        (n.nome.clone(), if tem { "✓".into() } else { n.custo.to_string() }, tem, build.abre(&livro, i) && pontos >= n.custo)
                                    }
                                    Item::Amuleto(i) => {
                                        let usa = build.usa.contains(&i);
                                        (cat.tipos[cat.acha(&livro.amuletos[i].id)].nome.clone(), if usa { "em uso".into() } else { String::new() }, usa, true)
                                    }
                                    Item::Modo => (format!("Luta: {}", armas.modo().nome), String::new(), false, true),
                                    Item::Numeros => (format!("Dano na tela: {}", if numeros.0 { "sim" } else { "não" }), String::new(), false, true),
                                };
                                c.spawn((
                                    Node { padding: UiRect::axes(px(3), px(2)), justify_content: JustifyContent::SpaceBetween, border: UiRect::all(px(1)), ..default() },
                                    BackgroundColor(if tem { OURO.with_alpha(0.22) } else { FUNDO.with_alpha(0.8) }),
                                    BorderColor::all(if eu { TINTA } else if tem { OURO.with_alpha(0.6) } else { TINTA.with_alpha(0.12) }),
                                ))
                                .with_children(|c| {
                                    let cor = if tem { OURO } else if pode { TINTA } else { TINTA.with_alpha(0.40) };
                                    c.spawn(texto(nome, cor));
                                    // a fonte não tem o sinal de certo: um quadradinho cheio resolve
                                    if custo == "✓" {
                                        c.spawn((Node { width: px(4), height: px(4), align_self: AlignSelf::Center, ..default() }, BackgroundColor(OURO)));
                                    } else {
                                        c.spawn(texto(custo, cor));
                                    }
                                });
                            }
                        });
                    }
                });
                // o que a linha escolhida faz
                let (diz, tecla) = match agora {
                    Item::No(i) => {
                        let n = &livro.nos[i];
                        let falta = if build.sabe.contains(&i) {
                            "Já sabe.".into()
                        } else if !build.abre(&livro, i) {
                            "Precisa de outra coisa deste ramo antes.".into()
                        } else if pontos < n.custo {
                            format!("Custa {}. Ponto vem de fazer algo pela primeira vez.", n.custo)
                        } else {
                            format!("E aprende por {}.", n.custo)
                        };
                        (n.diz.clone(), falta)
                    }
                    Item::Amuleto(i) => (livro.amuletos[i].diz.clone(), if build.usa.contains(&i) { "E tira.".into() } else { format!("E usa. Cabem {}.", livro.espacos) }),
                    Item::Modo => ("Muda o dano que você leva, a janela para aparar e quantos atacam juntos.".into(), "E troca.".into()),
                    Item::Numeros => ("Mostra quanto cada golpe tirou.".into(), "E troca.".into()),
                };
                // o que ele pratica: sobe sozinho, não se escolhe
                c.spawn(Node { width: px(410), column_gap: px(8), ..default() }).with_children(|c| {
                    for (x, xp) in livro.praticas.iter().zip(&build.xp).filter(|(p, xp)| **xp > 0.0 || p.arma.as_ref().is_none_or(|a| build.armas.iter().any(|i| armas.armas[*i].id == *a))) {
                        let n = livro.nivel(*xp);
                        c.spawn(Node { flex_grow: 1.0, flex_basis: px(0), ..coluna(0) }).with_children(|c| {
                            c.spawn(Node { justify_content: JustifyContent::SpaceBetween, ..default() }).with_children(|c| {
                                c.spawn(texto(x.nome.clone(), if n > 0 { TINTA } else { fraca }));
                                c.spawn(texto(n.to_string(), if n > 0 { OURO } else { fraca }));
                            });
                            c.spawn((Node { height: px(2), ..default() }, BackgroundColor(TINTA.with_alpha(0.15)))).with_child((Node { width: percent(100.0 * livro.parte(*xp)), height: percent(100), ..default() }, BackgroundColor(OURO)));
                        });
                    }
                });
                c.spawn((Node { width: px(410), min_height: px(48), padding: UiRect::all(px(5)), column_gap: px(8), justify_content: JustifyContent::SpaceBetween, ..default() }, BackgroundColor(FUNDO))).with_children(|c| {
                    c.spawn(Node { flex_direction: FlexDirection::Column, row_gap: px(2), max_width: px(210), ..default() }).with_children(|c| {
                        c.spawn(texto(diz, TINTA));
                        c.spawn(texto(tecla, fraca));
                    });
                    c.spawn(Node { flex_direction: FlexDirection::Column, row_gap: px(2), align_items: AlignItems::FlexEnd, max_width: px(184), ..default() }).with_children(|c| {
                        c.spawn(texto(match pontos { 1 => "1 ponto".into(), n => format!("{n} pontos") }, if pontos > 0 { OURO } else { fraca }));
                        let promessa = build.promessa.map_or("Nenhuma promessa.".into(), |i| format!("“{}”", livro.promessas[i].diz));
                        c.spawn((texto(promessa, TINTA), TextLayout { justify: Justify::Right, ..default() }));
                        if let Some(i) = build.promessa {
                            c.spawn((texto(format!("{} {}", livro.promessas[i].da, livro.promessas[i].cobra), fraca), TextLayout { justify: Justify::Right, ..default() }));
                        }
                    });
                });
            });
        }
        Folha::Melhoria { ofertas, i } => {
            let arma = &armas.armas[heroi.arma];
            cmd.spawn(raiz).with_children(|c| {
                let tem = build.melhorias(&arma.id).iter().map(|m| livro.melhorias[*m].nome.as_str()).collect::<Vec<_>>().join(", ");
                c.spawn(texto(format!("{} no fogo", maiuscula(&arma.nome)), TINTA));
                c.spawn(texto(if tem.is_empty() { arma.diz.clone() } else { format!("Já tem: {tem}.") }, fraca));
                c.spawn(Node { column_gap: px(6), margin: UiRect::vertical(px(3)), ..default() }).with_children(|c| {
                    for (k, o) in ofertas.iter().enumerate() {
                        let (x, eu) = (&livro.melhorias[*o], k == i);
                        c.spawn((
                            Node { width: px(132), min_height: px(100), padding: UiRect::all(px(7)), border: UiRect::all(px(1)), flex_direction: FlexDirection::Column, row_gap: px(4), ..default() },
                            BackgroundColor(if eu { FUNDO } else { FUNDO.with_alpha(0.55) }),
                            BorderColor::all(if eu { OURO } else { TINTA.with_alpha(0.14) }),
                        ))
                        .with_children(|c| {
                            let forte = if eu { 1.0 } else { 0.55 };
                            c.spawn(Node { column_gap: px(5), align_items: AlignItems::Center, ..default() }).with_children(|c| {
                                c.spawn((Node { width: px(5), height: px(5), ..default() }, BackgroundColor(Color::from(Srgba::hex(&x.cor).unwrap()).with_alpha(forte))));
                                c.spawn(texto(x.nome.clone(), TINTA.with_alpha(forte)));
                            });
                            c.spawn(texto(x.da.clone(), OURO.with_alpha(forte)));
                            if !x.cobra.is_empty() {
                                c.spawn(texto(x.cobra.clone(), Color::srgb(0.94, 0.50, 0.36).with_alpha(forte)));
                            }
                        });
                    }
                });
                c.spawn(texto(format!("E põe na arma. Cabem {}, e vão embora com você.", crate::build::CABEM), fraca));
            });
        }
        Folha::Promessa { ofertas, i, certeza } => {
            cmd.spawn(raiz).with_children(|c| {
                c.spawn((texto(a.frase.clone(), TINTA), Node { max_width: px(320), ..default() }, TextLayout { justify: Justify::Center, ..default() }));
                c.spawn(Node { column_gap: px(6), margin: UiRect::vertical(px(3)), ..default() }).with_children(|c| {
                    for (k, o) in ofertas.iter().enumerate() {
                        let (x, eu) = (&livro.promessas[*o], k == i);
                        c.spawn((
                            Node { width: px(132), min_height: px(124), padding: UiRect::all(px(7)), border: UiRect::all(px(1)), flex_direction: FlexDirection::Column, justify_content: JustifyContent::SpaceBetween, row_gap: px(5), ..default() },
                            BackgroundColor(if eu { FUNDO } else { FUNDO.with_alpha(0.55) }),
                            BorderColor::all(if eu { OURO } else { TINTA.with_alpha(0.14) }),
                        ))
                        .with_children(|c| {
                            let forte = if eu { 1.0 } else { 0.55 };
                            c.spawn(texto(format!("“{}”", x.diz), TINTA.with_alpha(forte)));
                            c.spawn(Node { flex_direction: FlexDirection::Column, row_gap: px(4), ..default() }).with_children(|c| {
                                c.spawn(texto(x.da.clone(), OURO.with_alpha(forte)));
                                c.spawn(texto(x.cobra.clone(), Color::srgb(0.94, 0.50, 0.36).with_alpha(forte)));
                            });
                        });
                    }
                });
                let pe = if certeza { "E de novo para prometer." } else { "Uma de cada vez. Quebrou, acabou: essa não volta." };
                c.spawn(texto(pe.into(), if certeza { OURO } else { fraca }));
            });
        }
    }
}

fn maiuscula(s: &str) -> String {
    let mut c = s.chars();
    c.next().map_or(String::new(), |p| p.to_uppercase().chain(c).collect())
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn o_cursor_nunca_sai_da_folha() {
        let l = Livro::carrega();
        let armas = Armas::carrega();
        let mut b = Build::nova(&l, 0);
        for achados in [vec![], vec![0, 1, 2, 3]] {
            b.achados = achados;
            let c = colunas(&l, &armas, &b);
            let mut p = IVec2::ZERO;
            for k in 0..400 {
                p = anda(p, [IVec2::X, IVec2::Y, -IVec2::X, -IVec2::Y, IVec2::X][(k * 7 + k / 5) % 5], &c);
                assert!(p.y >= 0 && (p.y as usize) < c[p.x as usize].len(), "{p}");
            }
        }
    }

    #[test]
    fn todo_no_aparece_na_folha() {
        let l = Livro::carrega();
        let armas = Armas::carrega();
        let mut b = Build::nova(&l, 0);
        let poucas = colunas(&l, &armas, &b).iter().flatten().count();
        b.armas = (0..armas.armas.len()).collect();
        let c = colunas(&l, &armas, &b);
        assert!(c.iter().flatten().count() > poucas, "sem a arma, o golpe dela não aparece");
        assert_eq!(c.iter().flatten().filter(|i| matches!(i, Item::No(_))).count(), l.nos.len());
    }
}
