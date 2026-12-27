//! O roteiro que convive com o que ninguém programou.
//!
//! O jogo não segue uma lista de cenas. Ele anota FATOS ("queimou:bandeira", "bebeu:aguardente") sem saber para quê, e o
//! roteiro (`assets/regras/roteiro.json`) é uma lista de reações que perguntam a esses fatos. Como cada partida junta fatos
//! diferentes, em ordem diferente, cada uma puxa um pedaço diferente do roteiro.
use std::collections::BTreeMap;

use bevy::prelude::*;
use serde::Deserialize;

use crate::bicho::{Bicho, Bichos};
use crate::coisa::{Catalogo, Quebrou};
use crate::comando::Fase;
use crate::heroi::{Estado, Heroi};
use crate::inimigo::Inimigo;
use crate::materia::{Acontece, Materia, Regras, Vivo};
use crate::memoria::Fala;
use crate::mundo::Aconteceu;
use crate::vida::{Causa, Vida};

/// Aconteceu mais uma vez.
#[derive(Message, Clone, Debug)]
pub struct Fato(pub String);

/// Quantas vezes cada coisa aconteceu nesta partida, e como o herói está agora (os que começam com "agora:").
#[derive(Resource, Default, Debug)]
pub struct Fatos(pub BTreeMap<String, u32>);

impl Fatos {
    pub fn quantos(&self, nome: &str) -> u32 {
        self.0.get(nome).copied().unwrap_or(0)
    }
    fn soma(&mut self, nome: &str) {
        *self.0.entry(nome.into()).or_default() += 1;
    }
}

/// Uma reação do roteiro. Vale uma vez por partida.
#[derive(Deserialize, Debug, Clone)]
#[serde(deny_unknown_fields)]
pub struct Reacao {
    /// pelo menos tantas vezes
    #[serde(default)]
    quando: BTreeMap<String, u32>,
    /// menos que tantas vezes
    #[serde(default)]
    enquanto: BTreeMap<String, u32>,
    diz: Option<String>,
    /// fato novo que passa a valer: é assim que um passo da história abre o próximo
    #[serde(default)]
    vira: Vec<String>,
}

#[derive(Resource, Clone)]
pub struct Roteiro(Vec<Reacao>);

impl Roteiro {
    pub fn carrega() -> Self {
        Self(serde_json::from_str(include_str!("../assets/regras/roteiro.json")).expect("assets/regras/roteiro.json"))
    }
    /// A primeira reação que cabe agora. Sai da lista, para não se repetir.
    fn proxima(&mut self, f: &Fatos) -> Option<Reacao> {
        let i = self.0.iter().position(|r| r.quando.iter().all(|(n, q)| f.quantos(n) >= *q) && r.enquanto.iter().all(|(n, q)| f.quantos(n) < *q))?;
        Some(self.0.remove(i))
    }
}

pub fn plugin(app: &mut App) {
    app.add_message::<Fato>().init_resource::<Fatos>().insert_resource(Roteiro::carrega()).add_systems(Update, (observa, anota, sente, reage).chain().in_set(Fase::Mostrar));
}

/// Traduz o que os outros sistemas já avisam. Eles não sabem que existe roteiro.
#[allow(clippy::too_many_arguments)]
fn observa(cat: Res<Catalogo>, mut mundo: MessageReader<Aconteceu>, mut quebras: MessageReader<Quebrou>, mut fato: MessageWriter<Fato>, corpos: Query<(Option<&Inimigo>, Has<Heroi>, Option<&Bicho>)>, mut treino: MessageWriter<crate::build::Treino>, bichos: Res<Bichos>, caidos: Query<(Entity, &Inimigo, &Vida)>, heroi: Single<&Heroi>, mut antes: Local<(Vec<Entity>, bool)>) {
    for a in mundo.read() {
        let (Acontece::Pegou(_), Some(e)) = (a.o, a.quem) else { continue };
        match corpos.get(e) {
            Ok((_, _, Some(b))) => drop(fato.write(Fato(format!("incendiou:{}", bichos.especies[b.especie].id)))),
            Ok((Some(i), ..)) => {
                fato.write(Fato(format!("incendiou:{}", i.id)));
                treino.write(crate::build::Treino { que: "fogo".into(), quanto: 14.0 });
            }
            Ok((_, true, _)) => drop(fato.write(Fato("incendiou:heroi".into()))),
            _ => {}
        }
    }
    for q in quebras.read() {
        fato.write(Fato(format!("{}:{}", if q.por_fogo { "queimou" } else { "quebrou" }, cat.tipos[q.tipo].id)));
    }
    for (e, i, v) in &caidos {
        let ja = antes.0.contains(&e);
        if !i.vivo() && !ja {
            antes.0.push(e);
            fato.write(Fato(format!("caiu:{}", i.id)));
            fato.write(Fato(format!("caiu:{}_{}", i.id, if v.causa == Causa::Calor { "pelo_calor" } else { "pela_lamina" })));
        } else if i.vivo() && ja {
            antes.0.retain(|x| *x != e);
        }
    }
    let caiu = matches!(heroi.estado, Estado::Caido { .. });
    if caiu && !antes.1 {
        fato.write(Fato("caiu:heroi".into()));
    }
    antes.1 = caiu;
}

fn anota(mut novos: MessageReader<Fato>, mut f: ResMut<Fatos>) {
    for x in novos.read() {
        f.soma(&x.0);
    }
}

/// Como ele está agora vira fato também, em porcentagem: o roteiro pergunta tudo do mesmo jeito.
fn sente(regras: Res<Regras>, mut f: ResMut<Fatos>, h: Single<(&Heroi, &Materia, &Vivo, &Vida)>, inimigos: Query<&Inimigo>) {
    let (heroi, m, vivo, vida) = *h;
    let parte = |n: &str| (m.cobre[regras.sub(n)] / m.cabe() * 100.0) as u32;
    let calmo = heroi.estado == Estado::Livre && !inimigos.iter().any(|i| i.cacando());
    for (nome, v) in [
        ("agora:calmo", calmo as u32),
        ("agora:em_chamas", m.arde as u32),
        ("agora:bebado", (vivo.efeitos(&regras).embriaguez * 100.0) as u32),
        ("agora:molhado", parte("agua")),
        ("agora:com_oleo", parte("oleo")),
        ("agora:vida", (vida.fracao() * 100.0) as u32),
    ] {
        f.0.insert(nome.into(), v);
    }
}

fn reage(tempo: Res<Time>, mut roteiro: ResMut<Roteiro>, mut f: ResMut<Fatos>, mut fala: ResMut<Fala>, mut folga: Local<f32>) {
    // uma reação por vez, com um respiro entre elas
    *folga = if fala.resta > 0.0 { 1.5 } else { *folga - tempo.delta_secs() };
    if *folga > 0.0 {
        return;
    }
    if let Some(r) = roteiro.proxima(&f) {
        r.vira.iter().for_each(|x| f.soma(x));
        if let Some(d) = r.diz {
            fala.diz(d);
        }
    }
}

/// Todo fato que o jogo sabe anotar. Serve para os testes acharem erro de digitação no roteiro e na build.
#[cfg(test)]
pub fn conhecidos() -> Vec<String> {
    let mut existe: Vec<String> = [
        "queimou:bandeira", "incendiou:heroi", "caiu:heroi", "agora:calmo", "agora:em_chamas", "agora:bebado", "agora:molhado", "agora:com_oleo", "agora:vida", "agora:bando", "agora:bando_bebado", "lambeu:heroi", "lambeu:idolo",
        "esquivou", "aparou", "defendeu", "contra", "forjou", "banhou", "soprou", "prometeu", "achou_as_promessas", "apagou:brasenho", "acendeu:brasenho",
    ]
    .map(String::from)
    .into();
    for i in ["idolo", "brasenho"] {
        existe.extend([format!("incendiou:{i}"), format!("abriu:{i}"), format!("caiu:{i}"), format!("caiu:{i}_pelo_calor"), format!("caiu:{i}_pela_lamina")]);
    }
    existe.extend(crate::luta::Armas::carrega().armas.iter().map(|a| format!("bateu:{}", a.id)));
    existe.extend(crate::build::Livro::carrega().promessas.iter().map(|p| format!("prometeu:{}", p.id)));
    for t in Catalogo::carrega().tipos {
        existe.extend(["pegou", "jogou", "quebrou", "queimou"].map(|v| format!("{v}:{}", t.id)));
    }
    for e in Bichos::carrega().especies {
        existe.extend(["viu", "carinho", "apegou", "perdeu", "feriu", "incendiou", "nasceu", "brotou", "virou_fuligem"].map(|v| format!("{v}:{}", e.id)));
    }
    existe.extend(Regras::carrega().substancias.iter().map(|s| format!("bebeu:{}", s.nome)));
    existe
}

#[cfg(test)]
mod testes {
    use super::*;

    /// Uma partida: fatos na ordem em que aconteceram, e o que o roteiro respondeu.
    fn partida(fatos: &[&str]) -> Vec<String> {
        let (mut r, mut f) = (Roteiro::carrega(), Fatos::default());
        f.0.insert("agora:calmo".into(), 1);
        f.0.insert("agora:vida".into(), 100);
        let mut falas = vec![];
        for x in fatos {
            f.soma(x);
            while let Some(a) = r.proxima(&f) {
                a.vira.iter().for_each(|x| f.soma(x));
                falas.extend(a.diz);
            }
        }
        falas
    }

    #[test]
    fn partidas_diferentes_contam_historias_diferentes() {
        let lamina = partida(&["caiu:idolo", "caiu:idolo_pela_lamina", "caiu:idolo", "caiu:idolo_pela_lamina"]);
        let calor = partida(&["caiu:idolo", "caiu:idolo_pelo_calor", "queimou:bandeira"]);
        assert!(!lamina.is_empty() && !calor.is_empty());
        assert!(calor.iter().any(|x| !lamina.contains(x)));
    }

    #[test]
    fn nada_se_repete_na_mesma_partida() {
        let mut f = partida(&["queimou:bandeira"; 12]);
        let n = f.len();
        f.sort();
        f.dedup();
        assert_eq!(f.len(), n);
    }

    /// Erro de digitação no roteiro passaria calado: a reação só nunca aconteceria.
    #[test]
    fn o_roteiro_so_pergunta_por_fatos_que_existem() {
        let mut existe = conhecidos();
        let r = Roteiro::carrega().0;
        existe.extend(r.iter().flat_map(|x| x.vira.clone()));
        for x in &r {
            for n in x.quando.keys().chain(x.enquanto.keys()) {
                assert!(existe.contains(n), "o roteiro pergunta por \"{n}\", que nunca acontece");
            }
            if let Some(frase) = &x.diz {
                assert!(!frase.to_lowercase().contains("esqueci"), "a frase entrega o segredo: {frase}");
            }
        }
    }
}
