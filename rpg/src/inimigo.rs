//! O que todo inimigo tem em comum: raio, postura, aviso de golpe e o que acabou de levar. Cada espécie decide o que fazer com isso
//! no arquivo dela (`idolo.rs`, `matilha.rs`); quem mira, desenha barra ou toca som só conhece isto aqui.
use bevy::prelude::*;

use crate::camera::suave;
use crate::comando::Fase;
use crate::heroi::{AcaoHeroi, Heroi, Recebeu};
use crate::impacto::{Impacto, Tipo};
use crate::luta::{Ataque, Conta, Golpe, Postura};
use crate::vida::{Causa, Vida};

/// O golpe que acabou de chegar. A espécie lê e limpa.
#[derive(Clone, Copy, Debug)]
pub struct Levou {
    pub forte: bool,
    /// foi este que quebrou a postura
    pub quebrou: bool,
    /// bateu no escudo
    pub travou: bool,
    pub empurra: f32,
}

#[derive(Component)]
pub struct Inimigo {
    /// o nome que entra nos fatos: "caiu:idolo"
    pub id: &'static str,
    /// com a natureza junto: "Brasenho matreiro"
    pub nome: String,
    /// o que esperar dele numa luta, em poucas palavras
    pub modo: String,
    pub raio: f32,
    /// onde fica a cabeça
    pub alto: f32,
    pub postura: Postura,
    pub levou: Option<Levou>,
    /// segundos até o golpe dele chegar; negativo enquanto ainda pode acertar
    pub aviso: Option<f32>,
    /// está usando uma ficha de ataque
    pub atacando: bool,
    pub caiu: bool,
    /// a queda dele já virou fato
    pub contado: bool,
    pub caca: bool,
    /// não está em briga com ninguém: a mira não gruda nele, mas o golpe que chegar, chega
    pub manso: bool,
    /// não se vê: nem ele, nem a vida dele
    pub sumido: bool,
    /// debaixo do chão: lâmina nenhuma chega nele, só o que sacode o chão
    pub fundo: bool,
    /// para onde o escudo está virado, quando há um erguido
    pub escudo: Option<Vec3>,
    pub empurra: Vec3,
    /// treme com a pancada (só desenho)
    pub sacode: Vec3,
    /// quantas vezes seguidas foi interrompido
    seguidos: f32,
    /// ouviu alguém chamar, e ainda não fez nada com isso (`manha.rs`)
    pub chamado: bool,
    /// entrou na briga porque foi avisado: não avisa mais ninguém
    pub avisado: bool,
    pub cacava: bool,
    pub recuou: bool,
    pub vai: Option<crate::manha::Vai>,
    /// foi arremessado e ainda está no ar (`arremesso.rs`)
    pub voa: Option<crate::arremesso::Voa>,
}

impl Inimigo {
    pub fn novo(id: &'static str, nome: &str, raio: f32, alto: f32, postura: Postura) -> Self {
        Self { id, nome: nome.into(), modo: String::new(), raio, alto, postura, levou: None, aviso: None, atacando: false, caiu: false, contado: false, caca: false, manso: false, sumido: false, fundo: false, chamado: false, avisado: false, cacava: false, recuou: false, vai: None, voa: None, escudo: None, empurra: Vec3::ZERO, sacode: Vec3::ZERO, seguidos: 0.0 }
    }
    /// Inteiro de novo, ou no chão desde antes: a queda de quem já estava caído não conta outra vez.
    pub fn refaz(&mut self, caiu: bool) {
        self.postura = Postura::nova(self.postura.cheia, self.postura.dura);
        (self.caiu, self.contado, self.levou, self.aviso, self.atacando, self.caca) = (caiu, caiu, None, None, false, false);
        (self.chamado, self.avisado, self.cacava, self.recuou, self.vai, self.voa) = (false, false, false, false, None, None);
        (self.empurra, self.sacode, self.seguidos, self.escudo) = (Vec3::ZERO, Vec3::ZERO, 0.0, None);
    }
    pub fn vivo(&self) -> bool {
        !self.caiu
    }
    /// A mira pode escolher este?
    pub fn alvo(&self) -> bool {
        !self.caiu && !self.manso
    }
    /// Está atrás do jogador?
    pub fn cacando(&self) -> bool {
        self.caca && !self.caiu
    }
    /// O golpe acerta daqui a menos de `antes` segundos?
    pub fn vai_bater(&self, antes: f32) -> bool {
        !self.caiu && self.aviso.is_some_and(|a| a < antes)
    }
    pub fn aberto(&self) -> bool {
        self.postura.aberto > 0.0
    }
    /// Um golpe que vai para `dir` para no escudo? Só cobre a frente: dar a volta resolve.
    pub fn trava(&self, dir: Vec3) -> bool {
        !self.aberto() && self.escudo.is_some_and(|e| e.dot(dir) < -0.25)
    }
    /// Leva um golpe. Devolve se ele quebrou a postura.
    pub fn apanha(&mut self, vida: &mut Vida, c: &Conta, g: &Golpe, dir: Vec3) -> bool {
        vida.tira(c.dano, Causa::Golpe);
        let travou = self.trava(dir);
        let quebrou = self.postura.bate(c.postura);
        self.levou = Some(Levou { forte: g.forte || c.contra, quebrou, travou, empurra: g.empurra });
        self.empurra = dir * g.empurra * if travou { 0.3 } else { 1.0 };
        quebrou
    }
    /// O golpe dele voltou: perde equilíbrio. Devolve se quebrou.
    pub fn aparado(&mut self, quanto: f32, eu: Entity, onde: Vec3, avisa: &mut MessageWriter<Impacto>) -> bool {
        let quebrou = self.postura.bate(quanto);
        if quebrou {
            avisa.write(Impacto { tipo: Tipo::Quebra, onde: onde + Vec3::Y * self.alto * 0.7, dir: Vec3::Y, forca: 1.0, dano: 0.0, quem: Some(eu), id: self.id, arma: None });
        }
        quebrou
    }
    /// Deu para interromper? Cada vez seguida segura menos: preso na parede, ninguém apanha para sempre.
    /// Devolve por quanto do tempo normal ele fica tonto (0 = não se abala).
    pub fn abala(&mut self) -> f32 {
        let k = 1.0 / (1.0 + (self.seguidos - 2.0).max(0.0) * 0.5);
        self.seguidos += 1.0;
        if k < 0.3 { 0.0 } else { k }
    }
}

/// Quantos estão atacando agora.
#[derive(Resource, Default)]
pub struct Fichas(pub usize);

/// Um inimigo acerta o herói: resolve guarda, esquiva e firmeza, e avisa quem mostra. Todas as espécies batem por aqui.
pub fn bate_no_heroi(h: &mut Heroi, vida: &mut Vida, a: &Ataque, quem: Entity, onde: Vec3, avisa: &mut MessageWriter<Impacto>) -> Recebeu {
    let r = h.recebe(vida, a);
    let tipo = match r {
        Recebeu::Escapou => return r,
        Recebeu::Triz => Tipo::Triz,
        Recebeu::Aparou => Tipo::Apara,
        Recebeu::Segurou => Tipo::Segura,
        Recebeu::Aguentou | Recebeu::Machucou => Tipo::Machuca,
    };
    avisa.write(Impacto { tipo, onde, dir: a.dir, forca: (a.dano / 24.0).min(1.0), dano: a.dano, quem: Some(quem), id: "", arma: None });
    r
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Fichas>().add_systems(Update, passa.in_set(Fase::Agir).after(AcaoHeroi).before(Especies));
}

/// Cada espécie pensa aqui dentro: depois do herói e antes de os corpos andarem.
#[derive(SystemSet, Debug, Clone, PartialEq, Eq, Hash)]
pub struct Especies;

fn passa(tempo: Res<Time>, real: Res<Time<Real>>, mut fichas: ResMut<Fichas>, mut q: Query<&mut Inimigo>) {
    let dt = tempo.delta_secs();
    fichas.0 = q.iter().filter(|i| i.atacando && !i.caiu).count();
    for mut i in &mut q {
        i.postura.passa(dt);
        i.empurra *= 1.0 - suave(7.0, dt);
        i.seguidos = (i.seguidos - dt * 0.6).max(0.0);
        // o tremor corre no relógio de verdade: é durante a parada do golpe que ele aparece
        let some = 1.0 - suave(16.0, real.delta_secs().min(0.05));
        i.sacode *= some;
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn o_escudo_cobre_a_frente_e_mais_nada() {
        let mut i = Inimigo::novo("x", "x", 0.5, 1.0, Postura::nova(100.0, 3.0));
        assert!(!i.trava(Vec3::NEG_Z), "sem escudo, passa");
        i.escudo = Some(Vec3::Z);
        assert!(i.trava(Vec3::NEG_Z) && !i.trava(Vec3::Z) && !i.trava(Vec3::X));
        i.postura.bate(100.0);
        assert!(!i.trava(Vec3::NEG_Z), "de postura quebrada ninguém segura nada");
    }

    #[test]
    fn ninguem_fica_preso_apanhando_para_sempre() {
        let mut i = Inimigo::novo("x", "x", 0.5, 1.0, Postura::nova(100.0, 3.0));
        let v: Vec<f32> = (0..9).map(|_| i.abala()).collect();
        assert_eq!(&v[..3], [1.0, 1.0, 1.0], "a primeira sequência inteira pega");
        assert!(v[4] < 0.7 && *v.last().unwrap() == 0.0, "{v:?}");
    }
}
