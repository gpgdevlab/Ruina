//! Fenótipos: o que faz um felugem não ser igual ao outro. Cada raça é uma linha de `assets/regras/racas.json`, com traços que
//! multiplicam as medidas do corpo comum (1 = comum). O corpo é esculpido a partir deles, então raça nova é linha nova.
//!
//! Os traços vieram de comparar vários bichos lado a lado (gatos, rato, leão, cães, raposa, cavalo): o que muda de um para o
//! outro é sempre a mesma meia dúzia de proporções.
use bevy::prelude::*;
use serde::Deserialize;

use crate::cena::acaso;

#[derive(Deserialize, Clone, Debug)]
#[serde(deny_unknown_fields, default)]
pub struct Felino {
    pub id: String,
    /// gordura, comprimento do tronco e do pescoço
    pub corpo: f32,
    pub comprido: f32,
    pub pescoco: f32,
    pub cabeca: f32,
    pub bochecha: f32,
    /// quanto o focinho sai da cara
    pub focinho: f32,
    pub olho: f32,
    pub afasta: f32,
    /// altura, largura, e quanto é redonda na ponta (0 a 1)
    pub orelha: [f32; 3],
    /// tufo na ponta da orelha, como pavio de vela
    pub pincel: f32,
    pub pelo: f32,
    pub juba: f32,
    pub perna: f32,
    pub rabo: f32,
    pub escova: f32,
    /// manchas: quanto cada parte é mais clara (acima de 1) ou mais escura que o resto
    pub peito: f32,
    pub focinho_cor: f32,
    pub mascara: f32,
    pub luva: f32,
    /// a fuligem não é toda igual
    pub tom: [f32; 3],
    pub iris: Vec<String>,
}

impl Default for Felino {
    fn default() -> Self {
        Self { id: String::new(), corpo: 1.0, comprido: 1.0, pescoco: 1.0, cabeca: 1.0, bochecha: 1.0, focinho: 1.0, olho: 1.0, afasta: 1.0, orelha: [1.0, 1.0, 0.0], pincel: 0.0, pelo: 1.0, juba: 1.0, perna: 1.0, rabo: 1.0, escova: 1.0, peito: 1.0, focinho_cor: 1.0, mascara: 1.0, luva: 1.0, tom: [1.0; 3], iris: vec!["ambar".into(), "verde".into()] }
    }
}

#[derive(Deserialize, Clone, Debug)]
#[serde(deny_unknown_fields, default)]
pub struct Canino {
    pub id: String,
    /// tamanho do bicho inteiro
    pub porte: f32,
    /// grossura do peito e da cintura
    pub peito: f32,
    pub cintura: f32,
    /// quanto a garupa sobe ou desce em relação aos ombros, em metros
    pub garupa: f32,
    pub perna: f32,
    /// grossura das pernas e das patas
    pub osso: f32,
    /// comprimento e grossura do pescoço
    pub pescoco: [f32; 2],
    pub cabeca: f32,
    /// largura do crânio
    pub cranio: f32,
    /// comprimento e altura do focinho
    pub focinho: [f32; 2],
    pub mandibula: f32,
    /// altura, largura, e quanto é redonda na ponta (0 a 1)
    pub orelha: [f32; 3],
    /// 0 em pé, 1 pendurada
    pub caida: f32,
    pub chifre: f32,
    pub pelo: f32,
    pub gola: f32,
    pub rabo: [f32; 2],
    pub crina: f32,
    /// manchas: quanto cada parte é mais clara (acima de 1) ou mais escura que o resto
    pub barriga: f32,
    pub mascara: f32,
    pub luva: f32,
    pub tom: [f32; 3],
}

impl Default for Canino {
    fn default() -> Self {
        Self { id: String::new(), porte: 1.0, peito: 1.0, cintura: 1.0, garupa: 0.0, perna: 1.0, osso: 1.0, pescoco: [1.0, 1.0], cabeca: 1.0, cranio: 1.0, focinho: [1.0, 1.0], mandibula: 1.0, orelha: [1.0, 1.0, 0.0], caida: 0.0, chifre: 1.0, pelo: 1.0, gola: 1.0, rabo: [1.0, 1.0], crina: 1.0, barriga: 1.0, mascara: 1.0, luva: 1.0, tom: [1.0; 3] }
    }
}

#[derive(Resource, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Racas {
    pub felugem: Vec<Felino>,
    pub brasenho: Vec<Canino>,
    /// modo de teste: todo mundo nasce desta raça
    #[serde(skip)]
    pub so: Option<usize>,
}

impl Racas {
    pub fn carrega() -> Self {
        serde_json::from_str(include_str!("../assets/regras/racas.json")).expect("assets/regras/racas.json")
    }
    /// Raça de quem já mora no templo: vizinhos não repetem.
    pub fn da_vez(&self, quantas: usize, i: usize, semente: f32) -> usize {
        self.so.unwrap_or(i + (acaso(semente * 5.3 + 0.7) * quantas as f32) as usize) % quantas
    }
    /// Filhote puxa a alguém do bando; de vez em quando sai diferente de todos.
    pub fn filhote(&self, quantas: usize, bando: &[usize], sorte: f32) -> usize {
        let muda = (sorte * 7.13).fract();
        match self.so {
            Some(x) => x % quantas,
            None if bando.is_empty() || muda < 0.2 => (sorte * quantas as f32) as usize % quantas,
            None => bando[(sorte * bando.len() as f32) as usize % bando.len()],
        }
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn o_filhote_puxa_ao_bando_quase_sempre() {
        let r = Racas::carrega();
        let n = r.felugem.len();
        let igual = (0..500).filter(|i| r.filhote(n, &[2], acaso(*i as f32 * 1.7)) == 2).count();
        assert!((380..=460).contains(&igual), "{igual}");
        assert!((0..500).all(|i| r.filhote(n, &[], acaso(i as f32)) < n));
    }

    /// Todo traço fica numa faixa em que o corpo ainda fecha: raça escrita errada falha aqui, e não na tela.
    #[test]
    fn os_tracos_sao_possiveis() {
        let r = Racas::carrega();
        let bom = |x: f32| (0.2..=3.5).contains(&x);
        for f in &r.felugem {
            assert!([f.corpo, f.comprido, f.pescoco, f.cabeca, f.bochecha, f.focinho, f.olho, f.pelo, f.juba, f.perna, f.rabo, f.escova, f.orelha[0], f.orelha[1]].into_iter().all(bom), "{}", f.id);
        }
        for c in &r.brasenho {
            assert!([c.porte, c.peito, c.cintura, c.perna, c.osso, c.pescoco[0], c.pescoco[1], c.cabeca, c.cranio, c.focinho[0], c.focinho[1], c.mandibula, c.pelo, c.gola, c.crina].into_iter().all(bom), "{}", c.id);
            assert!(c.garupa.abs() < 0.12 && (0.0..=1.0).contains(&c.caida), "{}", c.id);
        }
    }

    #[test]
    fn o_bando_do_templo_tem_todas_as_racas() {
        let r = Racas::carrega();
        let n = r.felugem.len();
        let mut v: Vec<usize> = (0..n).map(|i| r.da_vez(n, i, 3.3)).collect();
        v.sort();
        assert_eq!(v, (0..n).collect::<Vec<_>>());
    }
}
