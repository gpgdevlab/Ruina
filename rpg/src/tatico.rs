//! O momento de pensar: a luta quase para e ele escolhe uma habilidade. Bater enche o ímpeto, habilidade gasta.
//!
//! O menu não faz nada sozinho: ele só pede (`Heroi::pede`), e quem decide se dá é a máquina de estados do herói.
use bevy::prelude::*;

use crate::bolsa::Bolsa;
use crate::build::{Build, Livro};
use crate::camera::{vizinho, CameraJogo};
use crate::caminho::Ritmo;
use crate::comando::{Comando, Fase, Menus};
use crate::heroi::{Estado, Heroi, Pedido};
use crate::inimigo::Inimigo;
use crate::luta::{Armas, Efeito};
use crate::materia::Regras;
use crate::som::Voz;
use crate::tela::{letra, FUNDO, OURO, TINTA};

/// Uma linha da lista.
#[derive(Clone, PartialEq)]
struct Linha {
    /// posição em `Armas::habilidades`
    qual: usize,
    /// por que não dá agora
    falta: Option<&'static str>,
}

#[derive(Resource, Default)]
pub struct Tatico {
    pub aberto: bool,
    i: usize,
    linhas: Vec<Linha>,
}

#[derive(Component)]
struct Painel;
#[derive(Component)]
struct Veu;

pub fn plugin(app: &mut App) {
    app.init_resource::<Tatico>().add_systems(Startup, cria).add_systems(Update, (escolhe.in_set(Menus), desenha.in_set(Fase::Mostrar)));
}

/// O que ele pode fazer agora: as da arma na mão, as que valem com qualquer arma e as aprendidas nos ramos.
fn lista(armas: &Armas, arma: usize, build: &Build, livro: &Livro, bolsa: &Bolsa, regras: &Regras, h: &Heroi) -> Vec<Linha> {
    let da_arma = armas.armas[arma].habilidades.iter().map(|id| armas.habilidade(id));
    let gerais = armas.habilidades.iter().enumerate().filter(|(_, x)| x.sempre || x.ramo && !armas.armas.iter().any(|a| a.habilidades.contains(&x.id))).map(|x| x.0);
    da_arma
        .chain(gerais)
        .filter(|&i| !armas.habilidades[i].ramo || build.sabe_golpe(livro, &armas.habilidades[i].id))
        .map(|qual| {
            let x = &armas.habilidades[qual];
            let falta = match x.efeito {
                _ if !h.impeto.tem(x.custo) => Some("falta ímpeto"),
                Efeito::Banha if !bolsa.serve(x.efeito, regras) => Some("precisa de algo cheio na mão"),
                Efeito::Sopro if !bolsa.serve(x.efeito, regras) => Some("precisa de aguardente na mão"),
                _ => None,
            };
            Linha { qual, falta }
        })
        .collect()
}

#[allow(clippy::too_many_arguments)]
pub fn escolhe(
    mut c: ResMut<Comando>,
    mut t: ResMut<Tatico>,
    mut ritmo: ResMut<Ritmo>,
    armas: Res<Armas>,
    build: Res<Build>,
    livro: Res<Livro>,
    bolsa: Res<Bolsa>,
    regras: Res<Regras>,
    heroi: Single<(&mut Heroi, &Transform)>,
    mut cam: Single<&mut CameraJogo>,
    inimigos: Query<(Entity, &Transform, &Inimigo)>,
    mut voz: MessageWriter<Voz>,
) {
    let (mut h, ht) = heroi.into_inner();
    let fora = ritmo.pausa || matches!(h.estado, Estado::Caido { .. });
    let mut toca = |qual| {
        voz.write(Voz { qual, onde: ht.translation, volume: 0.8 });
    };
    if !t.aberto {
        if !c.tatico || fora {
            return;
        }
        *t = Tatico { aberto: true, i: 0, linhas: vec![] };
        toca("menu");
        // sem alvo escolhido, já mira em quem está mais perto
        if cam.alvo.is_none() {
            cam.alvo = inimigos.iter().filter(|x| x.2.cacando()).map(|x| (x.0, x.1.translation.distance(ht.translation))).filter(|x| x.1 < 9.0).min_by(|a, b| a.1.total_cmp(&b.1)).map(|x| x.0);
        }
        c.cala();
    }
    let linhas = lista(&armas, h.arma, &build, &livro, &bolsa, &regras, &h);
    if t.linhas != linhas {
        t.linhas = linhas;
    }
    let n = t.linhas.len();
    let anda = c.nav.y + c.roda;
    if anda != 0 {
        t.i = (t.i as i32 + anda).rem_euclid(n as i32) as usize;
        toca("menu");
    }
    if c.nav.x != 0 {
        let vivos: Vec<(Entity, Vec3)> = inimigos.iter().filter(|x| x.2.vivo()).map(|x| (x.0, (x.1.translation - ht.translation).with_y(0.0))).filter(|x| x.1.length() < 12.0).collect();
        if let Some(i) = vivos.iter().position(|x| Some(x.0) == cam.alvo) {
            if let Some(j) = vizinho(&vivos.iter().map(|x| x.1).collect::<Vec<_>>(), i, c.nav.x as f32) {
                cam.alvo = Some(vivos[j].0);
                toca("menu");
            }
        }
    }
    let direto = c.escolhe.filter(|i| *i < n);
    if let Some(i) = direto {
        t.i = i;
    }
    let mut fecha = c.volta || c.tatico || fora;
    if c.confirma || direto.is_some() {
        let l = &t.linhas[t.i.min(n - 1)];
        if l.falta.is_none() {
            h.pede(Pedido::Habilidade(l.qual as u8));
            toca("escolhe");
            fecha = true;
        } else {
            toca("bloqueio");
        }
    }
    if fecha {
        t.aberto = false;
    }
    if ritmo.tatico != t.aberto {
        ritmo.tatico = t.aberto;
    }
    // a câmera continua dele; o corpo, não
    let olhar = c.olhar;
    c.cala();
    c.olhar = olhar;
}

fn cria(mut cmd: Commands) {
    // o mundo esfria de cor enquanto ele pensa
    cmd.spawn((Node { position_type: PositionType::Absolute, width: percent(100), height: percent(100), ..default() }, BackgroundColor(Color::srgba(0.02, 0.07, 0.16, 0.0)), GlobalZIndex(-1), Visibility::Hidden, Veu));
}

fn desenha(mut cmd: Commands, t: Res<Tatico>, real: Res<Time<Real>>, h: Single<&Heroi>, armas: Res<Armas>, arquivos: Res<AssetServer>, velho: Query<Entity, With<Painel>>, veu: Single<(&mut BackgroundColor, &mut Visibility), With<Veu>>) {
    let (mut veu, mut ve) = veu.into_inner();
    let quer = if t.aberto { 0.34 } else { 0.0 };
    let a = veu.0.alpha();
    if (a - quer).abs() > 0.002 {
        veu.0.set_alpha(a + (quer - a) * (1.0 - (-14.0 * real.delta_secs()).exp()));
    }
    // transparente ou não, a placa pintaria a tela inteira
    ve.set_if_neq(if t.aberto || a > 0.004 { Visibility::Inherited } else { Visibility::Hidden });
    if !t.is_changed() {
        return;
    }
    velho.iter().for_each(|e| cmd.entity(e).despawn());
    if !t.aberto || t.linhas.is_empty() {
        return;
    }
    let tem = h.impeto.0;
    cmd.spawn((Node { position_type: PositionType::Absolute, left: px(36), bottom: px(128), width: px(370), flex_direction: FlexDirection::Column, row_gap: px(3), ..default() }, Painel)).with_children(|c| {
        c.spawn((Text::new("Clique usa · A e D trocam o alvo · Tab volta"), letra(&arquivos, 18.0), TextColor(TINTA.with_alpha(0.65)), TextShadow::default()));
        for (i, l) in t.linhas.iter().enumerate() {
            let (x, eu) = (&armas.habilidades[l.qual], i == t.i);
            let forte = if l.falta.is_none() { 1.0 } else { 0.42 };
            c.spawn((
                Node { padding: UiRect::axes(px(12), px(5)), justify_content: JustifyContent::SpaceBetween, align_items: AlignItems::Center, border: UiRect::left(px(if eu { 4 } else { 0 })), margin: UiRect::left(px(if eu { 0 } else { 4 })), ..default() },
                BackgroundColor(if eu { FUNDO.with_alpha(0.92) } else { FUNDO.with_alpha(0.62) }),
                BorderColor::all(OURO),
            ))
            .with_children(|c| {
                c.spawn((Text::new(format!("{}  {}", i + 1, x.nome)), letra(&arquivos, 25.0), TextColor(TINTA.with_alpha(forte))));
                c.spawn(Node { column_gap: px(5), ..default() }).with_children(|c| {
                    for k in 0..x.custo {
                        let cheio = tem >= k as f32 + 1.0;
                        c.spawn((Node { width: px(20), height: px(8), border: UiRect::all(px(1)), ..default() }, BackgroundColor(if cheio { OURO } else { Color::NONE }), BorderColor::all(OURO.with_alpha(0.7))));
                    }
                    if x.custo == 0 {
                        c.spawn((Text::new("de graça"), letra(&arquivos, 17.0), TextColor(TINTA.with_alpha(0.55))));
                    }
                });
            });
        }
        let l = &t.linhas[t.i.min(t.linhas.len() - 1)];
        let mut diz = armas.habilidades[l.qual].diz.clone();
        if let Some(f) = l.falta {
            diz += &format!(" ({f})");
        }
        c.spawn((Text::new(diz), letra(&arquivos, 20.0), TextColor(TINTA.with_alpha(0.9)), TextShadow::default(), Node { margin: UiRect::top(px(5)), ..default() }));
    });
}
