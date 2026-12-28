//! O preço do Caminho: cada vez que ele se dobra, uma lembrança do protagonista se gasta.
//!
//! O jogo nunca avisa. O jogador só percebe se olhar de novo para algo que já olhou: o herói fala como se
//! nunca tivesse sabido mais do que aquilo. Por isso nenhuma frase gasta pode dizer "esqueci" ou "não lembro".
//!
//! Quem quiser escrever mais lembranças: é só acrescentar em `do_templo`.
use bevy::prelude::*;

use crate::caminho::Dobra;
use crate::comando::{Comando, Fase};
use crate::heroi::{Estado, Heroi};
use crate::inimigo::Inimigo;

pub struct Lembranca {
    pub nome: &'static str,
    /// onde ele precisa estar para olhar
    pub ponto: Vec2,
    pub raio: f32,
    /// a mesma lembrança inteira, gasta e vazia
    pub frases: [&'static str; 3],
    /// 0 = inteira, 2 = já não sobrou nada
    pub gasto: usize,
    /// o jogador já ouviu alguma vez?
    pub ouvida: bool,
}

#[derive(Resource)]
pub struct Memoria(pub Vec<Lembranca>);

/// O que está ao alcance agora e o que ele está dizendo.
#[derive(Resource, Default)]
pub struct Fala {
    pub perto: Option<usize>,
    pub texto: String,
    /// segundos que a frase ainda fica na tela
    pub resta: f32,
}

impl Fala {
    pub fn diz(&mut self, texto: impl Into<String>) {
        self.texto = texto.into();
        // frase comprida fica mais tempo
        self.resta = 1.8 + self.texto.chars().count() as f32 * 0.05;
    }
}

impl Memoria {
    /// diante dela ele pode prometer
    pub const IMAGEM: &str = "a imagem";
    pub fn do_templo() -> Self {
        let nova = |nome, x, z, raio, frases| Lembranca { nome, ponto: Vec2::new(x, z), raio, frases, gasto: 0, ouvida: false };
        Self(vec![
            nova("a lanterna", 2.2, 12.4, 2.5, [
                "Minha mãe pendurava uma dessas na porta. Era para eu achar a casa no escuro.",
                "Tinha uma dessas na porta de casa. Alguém pendurava.",
                "Uma lanterna.",
            ]),
            nova("os caixotes", -5.6, 6.4, 2.4, [
                "Vim para cá dormindo em cima de uns caixotes assim. Onze dias. Meu irmão ria do meu ronco.",
                "Vim para cá num cargueiro. Onze dias dormindo em caixote.",
                "Caixotes da frota. Vazios.",
            ]),
            nova("o fogareiro", -2.75, -4.5, 1.7, [
                "Meu irmão queimou a mão num desses. Riu antes de chorar.",
                "Alguém queimou a mão num desses. Lembro da risada.",
                "Quente. Melhor não encostar.",
            ]),
            nova("os martelinhos", 0.0, -10.0, 2.0, [
                "Cada martelinho é um pedido. Um desses, em algum templo, é da minha avó. Ela pediu por mim.",
                "Cada martelinho é um pedido. Alguém já pediu por mim.",
                "Martelinhos. Um monte deles.",
            ]),
            nova(Self::IMAGEM, 3.6, -22.6, 1.7, [
                "Lá em casa o rosto dele era outro, mais velho. Meu pai jurava que o nosso é que era o certo.",
                "Já vi outro rosto para ele. Mais velho.",
                "Uma estátua. Deve ser importante para alguém.",
            ]),
            nova("as velas", 0.0, -22.6, 2.0, [
                "Eu vim acender uma vela para a minha irmã. Prometi.",
                "Eu vim acender uma vela. Prometi para alguém.",
                "Quanta vela. Alguém devia apagar isso.",
            ]),
        ])
    }

    /// O Caminho cobra. Gasta primeiro a mais inteira e, entre iguais, uma que o jogador já ouviu:
    /// assim nenhuma some de uma vez e sempre há uma perda que dá para notar.
    fn cobra(&mut self) {
        let vitima = self.0.iter_mut().filter(|l| l.gasto < 2).min_by_key(|l| (l.gasto, !l.ouvida));
        if let Some(l) = vitima {
            l.gasto += 1;
        }
    }

    pub fn olha(&mut self, i: usize) -> &'static str {
        let l = &mut self.0[i];
        l.ouvida = true;
        l.frases[l.gasto]
    }
}

pub fn plugin(app: &mut App) {
    app.insert_resource(Memoria::do_templo()).init_resource::<Fala>().add_systems(Update, (cobra, olha).chain().in_set(Fase::Mostrar));
}

fn cobra(mut dobras: MessageReader<Dobra>, mut m: ResMut<Memoria>) {
    for _ in dobras.read() {
        m.cobra();
    }
}

fn olha(comando: Res<Comando>, tempo: Res<Time>, mut m: ResMut<Memoria>, mut f: ResMut<Fala>, heroi: Single<(&Heroi, &Transform)>, inimigos: Query<&Inimigo>, bolsa: Res<crate::bolsa::Bolsa>, afago: Res<crate::bicho::Afago>) {
    let (h, t) = *heroi;
    let aqui = t.translation.xz();
    f.resta = (f.resta - tempo.delta_secs()).max(0.0);
    // no meio da luta ninguém para e fica olhando lanterna
    let calmo = h.estado == Estado::Livre && !inimigos.iter().any(|i| i.cacando());
    f.perto = if calmo {
        m.0.iter()
            .enumerate()
            .map(|(i, l)| (i, l.ponto.distance(aqui) / l.raio))
            .filter(|(_, d)| *d < 1.0)
            .min_by(|a, b| a.1.total_cmp(&b.1))
            .map(|(i, _)| i)
    } else {
        None
    };
    // o mesmo botão pega, afaga e olha: o que está ao alcance da mão vem primeiro
    if bolsa.perto.is_some() || afago.perto.is_some() {
        f.perto = None;
    }
    if let (true, Some(i)) = (comando.olha, f.perto) {
        f.diz(m.olha(i));
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn a_primeira_perda_e_de_algo_que_o_jogador_ja_ouviu() {
        let mut m = Memoria::do_templo();
        let inteira = m.olha(3);
        m.cobra();
        assert_eq!(m.0[3].gasto, 1);
        assert_ne!(m.olha(3), inteira);
    }

    #[test]
    fn nenhuma_some_antes_de_todas_se_gastarem_um_pouco() {
        let mut m = Memoria::do_templo();
        for _ in 0..m.0.len() {
            m.cobra();
        }
        assert!(m.0.iter().all(|l| l.gasto == 1));
    }

    #[test]
    fn depois_de_tudo_perdido_o_caminho_continua_funcionando() {
        let mut m = Memoria::do_templo();
        for _ in 0..50 {
            m.cobra();
        }
        assert!(m.0.iter().all(|l| l.gasto == 2));
        assert_eq!(m.olha(0), "Uma lanterna.");
    }

    #[test]
    fn ele_nunca_percebe() {
        for l in Memoria::do_templo().0 {
            for f in &l.frases[1..] {
                let f = f.to_lowercase();
                assert!(!f.contains("esqueci") && !f.contains("não lembro"), "a frase entrega o segredo: {f}");
            }
        }
    }

    #[test]
    fn da_para_chegar_em_todas() {
        let mapa: crate::mapa::Mapa = serde_json::from_str(include_str!("../assets/templo.json")).unwrap();
        for l in Memoria::do_templo().0 {
            // chega andando a partir do meio da nave, já empurrado para fora de parede e obstáculo
            let p = mapa.resolve(Vec3::new(l.ponto.x * 0.8, 0.0, l.ponto.y), 0.35).xz();
            assert!(p.distance(l.ponto) < l.raio, "{} fora de alcance", l.nome);
        }
    }
}
