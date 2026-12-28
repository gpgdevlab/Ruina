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

impl Reacao {
    /// O que a reação pergunta serve de nome: dá para corrigir a frase sem ela se repetir numa partida que já a ouviu.
    fn chave(&self) -> String {
        self.quando.iter().map(|(n, q)| format!("{n}>{q}")).chain(self.enquanto.iter().map(|(n, q)| format!("{n}<{q}"))).collect::<Vec<_>>().join(" ")
    }
}

#[derive(Resource, Clone)]
pub struct Roteiro {
    falta: Vec<Reacao>,
    /// as que já aconteceram
    pub ditas: Vec<String>,
}

impl Roteiro {
    pub fn carrega() -> Self {
        Self { falta: serde_json::from_str(include_str!("../assets/regras/roteiro.json")).expect("assets/regras/roteiro.json"), ditas: vec![] }
    }
    /// De onde a partida parou.
    pub fn depois_de(ditas: Vec<String>) -> Self {
        let mut r = Self::carrega();
        r.falta.retain(|x| !ditas.contains(&x.chave()));
        r.ditas = ditas;
        r
    }
    /// A primeira reação que cabe agora. Sai da lista, para não se repetir.
    fn proxima(&mut self, f: &Fatos) -> Option<Reacao> {
        let i = self.falta.iter().position(|r| r.quando.iter().all(|(n, q)| f.quantos(n) >= *q) && r.enquanto.iter().all(|(n, q)| f.quantos(n) < *q))?;
        let r = self.falta.remove(i);
        self.ditas.push(r.chave());
        Some(r)
    }
}

pub fn plugin(app: &mut App) {
    app.add_message::<Fato>().init_resource::<Fatos>().insert_resource(Roteiro::carrega()).add_systems(Update, (observa, quedas, anota, sente, reage).chain().in_set(Fase::Mostrar));
}

/// metros: mais longe que isso, ele nem viu
pub const LONGE: f32 = 11.0;

/// Traduz o que os outros sistemas já avisam. Eles não sabem que existe roteiro.
#[allow(clippy::too_many_arguments)]
fn observa(cat: Res<Catalogo>, mut mundo: MessageReader<Aconteceu>, mut quebras: MessageReader<Quebrou>, mut fato: MessageWriter<Fato>, corpos: Query<(Option<&Inimigo>, Has<Heroi>, Option<&Bicho>)>, mut treino: MessageWriter<crate::build::Treino>, bichos: Res<Bichos>, heroi: Single<&Transform, With<Heroi>>, lugares: Query<&GlobalTransform>) {
    // o que acontece longe não conta: o templo queima e molha sozinho, e ninguém ganha ponto por isso
    let perto = |e: Entity| lugares.get(e).is_ok_and(|t| t.translation().distance(heroi.translation) < LONGE);
    for a in mundo.read() {
        let (Acontece::Pegou(_), Some(e)) = (a.o, a.quem) else { continue };
        if !perto(e) {
            continue;
        }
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
    for q in quebras.read().filter(|q| q.onde.distance(heroi.translation) < LONGE) {
        fato.write(Fato(format!("{}:{}", if q.por_fogo { "queimou" } else { "quebrou" }, cat.tipos[q.tipo].id)));
    }
}

/// Quem caiu, e como.
fn quedas(mut q: Query<(&mut Inimigo, &Vida)>, heroi: Single<&Heroi>, mut fato: MessageWriter<Fato>, mut antes: Local<bool>) {
    for (mut i, v) in &mut q {
        if !i.vivo() && !i.contado {
            i.contado = true;
            fato.write(Fato(format!("caiu:{}", i.id)));
            fato.write(Fato(format!("caiu:{}_{}", i.id, if v.causa == Causa::Calor { "pelo_calor" } else { "pela_lamina" })));
        } else if i.vivo() && i.contado {
            i.contado = false;
        }
    }
    let caiu = matches!(heroi.estado, Estado::Caido { .. });
    if caiu && !*antes {
        fato.write(Fato("caiu:heroi".into()));
    }
    *antes = caiu;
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
        "queimou:bandeira", "cortou:bandeira", "incendiou:heroi", "caiu:heroi", "agora:calmo", "agora:em_chamas", "agora:bebado", "agora:molhado", "agora:com_oleo", "agora:vida", "agora:bando", "agora:bando_bebado", "lambeu:heroi", "lambeu:idolo",
        "melhorou", "respondeu", "arremessou", "ouviu:elfo", "ouviu:ossara", "ouviu:nocthera", "acendeu:lamparina", "apagou:lamparina", "seguiu:repetido", "quebrou:vulto", "acertou:repetido_com_o_vulto", "voltou:sylth", "ouviu:sem_nome", "ouviu:aureon", "atravessou:heroi", "atravessou:coisa", "trocou:heroi", "trocou:coisa", "bateu:desviante", "ofendeu:oco", "parou:duelista", "arrancou:serpe", "jogou:mao", "jogou:oco", "virou:casqueiro", "juntou:casqueiro", "tocou:sineiro", "calou:sineiro", "zangou:musgueiro", "atropelou:musgueiro", "furou:agulheiro", "recuou:brasenho", "recuou:duelista", "recuou:mascarada", "atropelou:desviante", "desviou:coisa", "pousou:pedestal", "viu:pista_1", "viu:pista_2", "viu:pista_3", "viu:pista_4", "viu:pista_5", "achou:deslembrado", "caiu_no_vao:alguem", "enganou:nhevar", "acordou:forjado", "apitou:forjado", "aliviou:forjado", "trincou:forjado", "estourou_em:brasenho", "estourou_em:idolo", "travou", "acordou:guardiao", "feriu:guardiao", "segurou:aureth", "esquivou", "aparou", "defendeu", "contra", "forjou", "banhou", "soprou", "prometeu", "achou_as_promessas", "apagou:brasenho", "acendeu:brasenho",
    ]
    .map(String::from)
    .into();
    for i in ["idolo", "elyndra", "brasenho", "elfo", "raiz", "aureth", "ossara", "guardiao", "sylth", "nocthera", "repetido", "nhevar", "sem_nome", "deslembrado", "forjado", "aureon", "desviante"].into_iter().chain(crate::mudados::IDS).chain(crate::fauna::IDS) {
        existe.extend([format!("incendiou:{i}"), format!("abriu:{i}"), format!("caiu:{i}"), format!("caiu:{i}_pelo_calor"), format!("caiu:{i}_pela_lamina")]);
    }
    existe.extend(crate::build::Livro::carrega().melhorias.iter().map(|m| format!("melhorou:{}", m.id)));
    existe.extend(crate::luta::Armas::carrega().armas.iter().map(|a| format!("bateu:{}", a.id)));
    existe.extend(crate::build::Livro::carrega().promessas.iter().map(|p| format!("prometeu:{}", p.id)));
    for t in Catalogo::carrega().tipos {
        existe.extend(["pegou", "jogou", "quebrou", "queimou"].map(|v| format!("{v}:{}", t.id)));
    }
    for e in Bichos::carrega().especies {
        existe.extend(["viu", "carinho", "apegou", "perdeu", "feriu", "incendiou", "nasceu", "brotou", "virou_fuligem"].map(|v| format!("{v}:{}", e.id)));
    }
    existe.extend(Regras::carrega().substancias.iter().map(|s| format!("bebeu:{}", s.nome)));
    existe.extend(Regras::carrega().substancias.iter().map(|s| format!("passou:{}", s.nome)));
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

    /// O save guarda as reações pelo que elas perguntam: duas iguais sumiriam juntas.
    #[test]
    fn partida_aberta_nao_repete_o_que_ja_foi_dito() {
        let mut chaves: Vec<String> = Roteiro::carrega().falta.iter().map(Reacao::chave).collect();
        let n = chaves.len();
        chaves.sort();
        chaves.dedup();
        assert_eq!(chaves.len(), n);
        let (mut r, mut f) = (Roteiro::carrega(), Fatos::default());
        f.0.insert("agora:calmo".into(), 1);
        f.soma("queimou:bandeira");
        let disse = r.proxima(&f).unwrap().diz;
        let mut r = Roteiro::depois_de(r.ditas);
        assert!(r.falta.len() == n - 1 && r.proxima(&f).is_none_or(|x| x.diz != disse));
    }

    /// Erro de digitação no roteiro passaria calado: a reação só nunca aconteceria.
    #[test]
    fn o_roteiro_so_pergunta_por_fatos_que_existem() {
        let mut existe = conhecidos();
        let r = Roteiro::carrega().falta;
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
