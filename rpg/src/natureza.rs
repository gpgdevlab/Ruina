//! Naturezas: cinco impulsos, e cada natureza sobe um e desce outro. É a ideia de Pokémon com uma diferença: aqui não muda
//! número nenhum de ataque ou defesa, muda o que o bicho FAZ. A mesma tabela serve para todos, e cada espécie age do jeito dela:
//! o felugem arteiro chama os outros para brincar, o brasenho arteiro finge que vai morder.
//!
//! A tabela fica em `assets/regras/naturezas.json`. Quem lê os impulsos é a decisão (`bicho.rs`, `matilha.rs`) e o corpo
//! (`felugem.rs`, `brasenho.rs`): se só a decisão lesse, ninguém perceberia a diferença olhando.
use std::collections::BTreeMap;

use bevy::prelude::*;
use serde::{Deserialize, Serialize};

use crate::cena::acaso;

#[derive(Deserialize, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Debug)]
#[serde(rename_all = "lowercase")]
pub enum Impulso {
    Coragem,
    Gula,
    Grude,
    Preguica,
    Arte,
}

/// Nasce com ele e não muda. Tudo de 0 a 1, e 0,5 é o bicho comum.
#[derive(Serialize, Deserialize, Clone, Copy, Debug, PartialEq)]
pub struct Jeito {
    pub coragem: f32,
    pub gula: f32,
    /// quanto gosta de companhia
    pub grude: f32,
    pub preguica: f32,
    /// curiosidade e brincadeira
    pub arte: f32,
}

impl Jeito {
    pub const COMUM: Self = Self { coragem: 0.5, gula: 0.5, grude: 0.5, preguica: 0.5, arte: 0.5 };
    pub fn com(mut self, i: Impulso, quanto: f32) -> Self {
        *match i {
            Impulso::Coragem => &mut self.coragem,
            Impulso::Gula => &mut self.gula,
            Impulso::Grude => &mut self.grude,
            Impulso::Preguica => &mut self.preguica,
            Impulso::Arte => &mut self.arte,
        } = quanto;
        self
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Natureza {
    pub nome: String,
    pub sobe: Impulso,
    pub desce: Impulso,
}

#[derive(Resource, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Naturezas {
    /// quanto vale o impulso que sobe e o que desce
    sobe: f32,
    desce: f32,
    /// dois da mesma natureza ainda são dois bichos
    varia: f32,
    pub todas: Vec<Natureza>,
    /// como cada impulso aparece numa caçada: [em baixa, em alta]
    caca: BTreeMap<Impulso, [String; 2]>,
    /// modo de teste: todos nascem com esta
    #[serde(skip)]
    pub so: Option<usize>,
}

impl Naturezas {
    pub fn carrega() -> Self {
        serde_json::from_str(include_str!("../assets/regras/naturezas.json")).expect("assets/regras/naturezas.json")
    }
    /// Quem nasce junto não repete: sete pulos de cada vez, e 7 não divide 20.
    pub fn da_vez(&self, i: usize, semente: f32) -> usize {
        let n = self.todas.len();
        self.so.unwrap_or(i * 7 + (acaso(semente * 2.9 + 0.3) * n as f32) as usize) % n
    }
    /// Metade das vezes o filhote sai ao pai.
    pub fn herda(&self, pai: Option<usize>, sorte: f32) -> usize {
        let n = self.todas.len();
        let outra = (sorte * n as f32) as usize % n;
        self.so.unwrap_or(pai.filter(|_| (sorte * 11.7).fract() < 0.5).unwrap_or(outra)) % n
    }
    /// Pelo nome. Um que não existe mais vira o primeiro da tabela.
    pub fn acha(&self, nome: &str) -> usize {
        self.todas.iter().position(|n| n.nome == nome).unwrap_or(0)
    }
    pub fn jeito(&self, qual: usize, semente: f32) -> Jeito {
        use Impulso::*;
        let x = &self.todas[qual];
        [Coragem, Gula, Grude, Preguica, Arte].into_iter().enumerate().fold(Jeito::COMUM, |j, (k, i)| {
            let base = if i == x.sobe { self.sobe } else if i == x.desce { self.desce } else { 0.5 };
            j.com(i, (base + (acaso(semente * 3.7 + k as f32 * 1.1) * 2.0 - 1.0) * self.varia).clamp(0.0, 1.0))
        })
    }
    /// O que dá para dizer de quem caça com esta natureza.
    pub fn caca(&self, qual: usize) -> String {
        let x = &self.todas[qual];
        format!("{} · {}", self.caca[&x.sobe][1], self.caca[&x.desce][0])
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    /// Vinte pares, vinte nomes: um par esquecido ou repetido é um jeito de ser que nunca aparece.
    #[test]
    fn cada_par_de_impulsos_tem_um_nome_so_seu() {
        let n = Naturezas::carrega();
        let mut pares: Vec<_> = n.todas.iter().map(|x| (x.sobe, x.desce)).collect();
        assert!(pares.iter().all(|p| p.0 != p.1));
        pares.sort();
        pares.dedup();
        let mut nomes: Vec<_> = n.todas.iter().map(|x| &x.nome).collect();
        nomes.sort();
        nomes.dedup();
        assert_eq!((pares.len(), nomes.len(), n.todas.len()), (20, 20, 20));
        assert!((0..20).all(|i| !n.caca(i).is_empty()));
    }

    #[test]
    fn a_natureza_manda_e_o_individuo_so_varia() {
        let n = Naturezas::carrega();
        let i = n.todas.iter().position(|x| x.nome == "arisco").unwrap();
        for s in 0..60 {
            let j = n.jeito(i, s as f32 * 1.3);
            assert!(j.arte > 0.8 && j.coragem < 0.21 && (0.41..=0.59).contains(&j.gula), "{j:?}");
        }
        assert_ne!(n.jeito(i, 1.0), n.jeito(i, 2.0));
    }

    #[test]
    fn o_bando_do_templo_nao_repete_natureza() {
        let n = Naturezas::carrega();
        for s in 0..40 {
            let mut v: Vec<_> = (0..7).map(|i| n.da_vez(i, s as f32 * 0.7)).collect();
            v.sort();
            v.dedup();
            assert_eq!(v.len(), 7);
        }
    }
}
