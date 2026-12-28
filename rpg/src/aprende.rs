//! Aprender com o que acontece. Ninguém proíbe um bicho de brincar do lado do fogo: ele se queima e tira a conclusão dele.
//!
//! Cada um guarda um rastro do que estava por perto nos últimos segundos. Quando sente dor ou prazer, o que está no rastro
//! leva a culpa ou o crédito. Só surpresa ensina: dor que ele já esperava não muda nada, e por isso o fogo, que explica a
//! queimadura, livra a sopa que estava do lado. E medo que nunca se confirma vai passando. (É o modelo de Rescorla e Wagner,
//! de 1972, feito para explicar cachorro que saliva com sineta.)
//!
//! Dá para aprender errado, e é de propósito: levar um susto comendo sopa pode estragar a sopa por um tempo.
use std::collections::BTreeMap;

use crate::materia::{Regras, N};

/// As pistas: as substâncias da tabela, na ordem dela, e mais estas.
pub const FOGO: usize = N;
pub const BARULHO: usize = N + 1;
/// o próprio ataque: brasenho aparado muitas vezes desconfia do bote
pub const BOTE: usize = N + 2;
const PISTAS: usize = N + 3;

/// segundos para o rastro cair a um terço
const RASTRO: f32 = 4.0;
/// quanto do medo some por segundo com a coisa por perto e nada acontecendo
const PASSA: f32 = 0.015;

#[derive(Clone, Debug)]
pub struct Licoes {
    /// −1 é pavor, 1 é adorar
    valor: [f32; PISTAS],
    rastro: [f32; PISTAS],
}

impl Default for Licoes {
    fn default() -> Self {
        let mut valor = [0.0; PISTAS];
        // de barulho todo mundo nasce com medo
        valor[BARULHO] = -0.5;
        Self { valor, rastro: [0.0; PISTAS] }
    }
}

impl Licoes {
    /// Isto está acontecendo agora, com força de 0 a 1.
    pub fn nota(&mut self, pista: usize, quanto: f32) {
        self.rastro[pista] = self.rastro[pista].max(quanto.clamp(0.0, 1.0));
    }
    /// O tempo passa: o rastro esfria, e o que não se confirma enfraquece.
    pub fn passa(&mut self, dt: f32) {
        self.ajusta(0.0, PASSA * dt, 1.0);
        let k = (-dt / RASTRO).exp();
        self.rastro.iter_mut().for_each(|r| *r *= k);
    }
    /// Sentiu algo: −1 é dor, 1 é prazer. `taxa` diz quanto uma vez só ensina.
    pub fn sente(&mut self, quanto: f32, taxa: f32) {
        // medo entra depressa e sai devagar: um prato de sopa do lado do fogo não desfaz uma queimadura
        self.ajusta(quanto, taxa, 0.08);
    }
    fn ajusta(&mut self, quanto: f32, taxa: f32, alivio: f32) {
        let espera: f32 = self.valor.iter().zip(self.rastro).map(|(v, r)| v * r).sum();
        let surpresa = quanto - espera.clamp(-1.0, 1.0);
        for (v, r) in self.valor.iter_mut().zip(self.rastro) {
            let k = if surpresa > 0.0 && *v < 0.0 { alivio } else { 1.0 };
            *v = (*v + taxa * k * r * surpresa).clamp(-1.0, 1.0);
        }
    }
    /// Viu outro sofrer com isto. Ensina menos do que na própria pele.
    pub fn viu(&mut self, pista: usize, taxa: f32) {
        // só a pista vista entra na conta: ele não estava sentindo nada
        self.valor[pista] += taxa * (-0.8 - self.valor[pista]).min(0.0);
    }
    pub fn valor(&self, pista: usize) -> f32 {
        self.valor[pista]
    }
    pub fn medo(&self, pista: usize) -> f32 {
        (-self.valor[pista]).max(0.0)
    }
    /// Tudo que ele aprendeu, com nome. O que é igual a quando nasceu não precisa ser guardado.
    pub fn guarda(&self, r: &Regras) -> BTreeMap<String, f32> {
        let nasceu = Self::default();
        nomes(r).filter(|(i, _)| (self.valor[*i] - nasceu.valor[*i]).abs() > 1e-3).map(|(i, n)| (n.to_string(), crate::partida::curto(self.valor[i]))).collect()
    }
    pub fn refaz(r: &Regras, sabia: &BTreeMap<String, f32>) -> Self {
        let mut l = Self::default();
        nomes(r).filter_map(|(i, n)| Some((i, sabia.get(n)?))).for_each(|(i, v)| l.valor[i] = v.clamp(-1.0, 1.0));
        l
    }
    /// O filhote sai com metade do que a mãe sabe.
    pub fn ensina(&self) -> Self {
        Self { valor: self.valor.map(|v| v * 0.5), rastro: [0.0; PISTAS] }
    }
}

fn nomes(r: &Regras) -> impl Iterator<Item = (usize, &str)> {
    r.substancias.iter().map(|s| s.nome.as_str()).enumerate().chain([(FOGO, "fogo"), (BARULHO, "barulho"), (BOTE, "bote")])
}

/// Uma queimadura basta para o medroso; o valente precisa de duas ou três.
pub fn taxa_da_dor(coragem: f32) -> f32 {
    0.90 - 0.60 * coragem
}

#[cfg(test)]
mod testes {
    use super::*;

    fn espera(l: &mut Licoes, segundos: f32) {
        (0..(segundos * 10.0) as usize).for_each(|_| l.passa(0.1));
    }

    fn queima(l: &mut Licoes, coragem: f32) {
        l.nota(FOGO, 1.0);
        l.sente(-1.0, taxa_da_dor(coragem));
        espera(l, 30.0);
    }

    #[test]
    fn queimar_ensina_e_o_medroso_aprende_antes() {
        let (mut medroso, mut valente) = (Licoes::default(), Licoes::default());
        queima(&mut medroso, 0.12);
        queima(&mut valente, 0.9);
        assert!(medroso.medo(FOGO) > 0.5 && valente.medo(FOGO) < 0.4, "{} {}", medroso.medo(FOGO), valente.medo(FOGO));
        queima(&mut valente, 0.9);
        queima(&mut valente, 0.9);
        assert!(valente.medo(FOGO) > 0.5);
        // dor sem nada por perto não ensina nada
        let mut l = Licoes::default();
        l.sente(-1.0, 0.8);
        assert_eq!(l.medo(FOGO), 0.0);
    }

    /// Quem já sabe que foi o fogo não põe a culpa na sopa.
    #[test]
    fn o_que_ja_explica_a_dor_livra_o_resto() {
        let (sopa, taxa) = (0, 0.6);
        let mut sabe = Licoes::default();
        (0..4).for_each(|_| queima(&mut sabe, 0.3));
        let mut novato = Licoes::default();
        for l in [&mut sabe, &mut novato] {
            l.nota(FOGO, 1.0);
            l.nota(sopa, 1.0);
            l.sente(-1.0, taxa);
        }
        assert!(novato.medo(sopa) > 0.3 && sabe.medo(sopa) < 0.15, "{} {}", novato.medo(sopa), sabe.medo(sopa));
    }

    #[test]
    fn prazer_do_lado_nao_apaga_o_medo_na_hora() {
        let mut l = Licoes::default();
        queima(&mut l, 0.5);
        let antes = l.medo(FOGO);
        for _ in 0..12 {
            l.nota(FOGO, 1.0);
            l.sente(0.5, 0.06);
            espera(&mut l, 0.5);
        }
        assert!(l.medo(FOGO) > antes * 0.75, "{antes} -> {}", l.medo(FOGO));
    }

    #[test]
    fn medo_que_nao_se_confirma_passa() {
        let mut l = Licoes::default();
        queima(&mut l, 0.1);
        let antes = l.medo(FOGO);
        // longe do fogo ele não esquece
        espera(&mut l, 60.0);
        assert!((l.medo(FOGO) - antes).abs() < 0.02);
        // dois minutos perto dele, sem nada acontecer
        (0..1200).for_each(|_| {
            l.nota(FOGO, 1.0);
            l.passa(0.1);
        });
        assert!(l.medo(FOGO) < antes * 0.25, "{antes} -> {}", l.medo(FOGO));
        // e barulho à toa acaba não assustando mais
        let mut l = Licoes::default();
        for _ in 0..20 {
            l.nota(BARULHO, 1.0);
            espera(&mut l, 8.0);
        }
        assert!(l.medo(BARULHO) < 0.3, "{}", l.medo(BARULHO));
    }
}
