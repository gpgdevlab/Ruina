//! O preço do Caminho: cada vez que ele se dobra, uma lembrança de quem está jogando se gasta.
//!
//! O jogo nunca avisa. O jogador só percebe se olhar de novo para algo que já olhou: a pessoa fala como se nunca tivesse sabido
//! mais do que aquilo. Por isso nenhuma frase gasta pode dizer "esqueci" ou "não lembro".
//!
//! As frases estão em `pessoa.rs`: cada um lembra de coisas suas. Quem quiser escrever mais, é só acrescentar lá.
use bevy::prelude::*;

use crate::andar::Povo;
use crate::caminho::Dobra;
use crate::comando::{Comando, Fase};
use crate::heroi::{Estado, Heroi};
use crate::inimigo::Inimigo;
use crate::pessoa::{Pessoa, TEMAS};

pub struct Lembranca {
    pub nome: &'static str,
    /// onde é preciso estar para olhar, e de quão perto: muda a cada andar
    pub pontos: Vec<(Vec2, f32)>,
    /// a mesma lembrança inteira, gasta e vazia
    pub frases: [String; 3],
    /// 0 = inteira, 2 = já não sobrou nada
    pub gasto: usize,
    /// o jogador já ouviu alguma vez?
    pub ouvida: bool,
}

/// Uma por tema, na ordem de `pessoa::TEMAS`.
#[derive(Resource)]
pub struct Memoria(pub Vec<Lembranca>);

/// O que está ao alcance agora e o que está sendo dito.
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
    /// O que esta pessoa lembra, e onde ela pode lembrar neste andar.
    pub fn de(quem: &Pessoa, povo: &Povo) -> Self {
        let pontos = |t: usize| povo.olhares.iter().filter(|o| o.tema == t).map(|o| (o.onde, o.raio)).collect();
        Self(TEMAS.iter().enumerate().map(|(t, nome)| Lembranca { nome, pontos: pontos(t), frases: quem.lembra(t), gasto: 0, ouvida: false }).collect())
    }

    /// O Caminho cobra. Gasta primeiro a mais inteira e, entre iguais, uma que o jogador já ouviu:
    /// assim nenhuma some de uma vez e sempre há uma perda que dá para notar.
    fn cobra(&mut self) {
        let vitima = self.0.iter_mut().filter(|l| l.gasto < 2).min_by_key(|l| (l.gasto, !l.ouvida));
        if let Some(l) = vitima {
            l.gasto += 1;
        }
    }

    pub fn olha(&mut self, i: usize) -> String {
        let l = &mut self.0[i];
        l.ouvida = true;
        l.frases[l.gasto].clone()
    }
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Fala>().add_systems(Update, (cobra, olha).chain().in_set(Fase::Mostrar));
}

fn cobra(mut dobras: MessageReader<Dobra>, mut m: ResMut<Memoria>) {
    for _ in dobras.read() {
        m.cobra();
    }
}

#[allow(clippy::too_many_arguments)]
fn olha(comando: Res<Comando>, tempo: Res<Time>, mut m: ResMut<Memoria>, mut f: ResMut<Fala>, heroi: Single<(&Heroi, &Transform)>, inimigos: Query<&Inimigo>, bolsa: Res<crate::bolsa::Bolsa>, afago: Res<crate::bicho::Afago>, lugar: Res<crate::jornada::Lugar>) {
    let (h, t) = *heroi;
    let aqui = t.translation.xz();
    f.resta = (f.resta - tempo.delta_secs()).max(0.0);
    // no meio da luta ninguém para e fica olhando bandeira
    let calmo = h.estado == Estado::Livre && !inimigos.iter().any(|i| i.cacando());
    let perto = |l: &Lembranca| l.pontos.iter().map(|(p, r)| p.distance(aqui) / r).fold(f32::INFINITY, f32::min);
    // o mesmo botão pega, afaga, desce e olha: o que está ao alcance da mão vem primeiro
    f.perto = if calmo && bolsa.perto.is_none() && afago.perto.is_none() && lugar.perto.is_none() {
        m.0.iter().map(perto).enumerate().filter(|(_, d)| *d < 1.0).min_by(|a, b| a.1.total_cmp(&b.1)).map(|(i, _)| i)
    } else {
        None
    };
    if let (true, Some(i)) = (comando.olha, f.perto) {
        let frase = m.olha(i);
        f.diz(frase);
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    fn alguem() -> Memoria {
        Memoria::de(&Pessoa::de(5), &crate::andar::Andar::nave(&crate::coisa::Catalogo::carrega()).povo)
    }

    #[test]
    fn a_primeira_perda_e_de_algo_que_o_jogador_ja_ouviu() {
        let mut m = alguem();
        let inteira = m.olha(3);
        m.cobra();
        assert_eq!(m.0[3].gasto, 1);
        assert_ne!(m.olha(3), inteira);
    }

    #[test]
    fn nenhuma_some_antes_de_todas_se_gastarem_um_pouco() {
        let mut m = alguem();
        for _ in 0..m.0.len() {
            m.cobra();
        }
        assert!(m.0.iter().all(|l| l.gasto == 1));
    }

    #[test]
    fn depois_de_tudo_perdido_o_caminho_continua_funcionando() {
        let mut m = alguem();
        for _ in 0..50 {
            m.cobra();
        }
        assert!(m.0.iter().all(|l| l.gasto == 2 && !l.frases[2].is_empty()));
    }

    /// Na nave dá para olhar tudo: é lá que a descida acaba.
    #[test]
    fn na_nave_ha_lugar_para_cada_lembranca() {
        assert!(alguem().0.iter().all(|l| !l.pontos.is_empty()));
    }
}
