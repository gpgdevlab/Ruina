//! Quem está jogando. Cada partida é alguém novo: nome, de onde vem, a cor da roupa, a arma que trouxe, para quem é a vela e o que
//! lembra. Tudo sai de um número só, então quem morreu continua sendo quem era quando o próximo o encontra.
use bevy::prelude::*;

use crate::andar::Dado;

/// De onde a pessoa vem: decide com que arma ela chega e o que traz no bolso.
pub struct Oficio {
    pub nome: &'static str,
    pub arma: &'static str,
    pub traz: &'static [&'static str],
    /// em qual prática de `build.json` ela já chega sabendo alguma coisa
    pub sabe: &'static str,
}

const OFICIOS: [Oficio; 8] = [
    Oficio { nome: "da fundição", arma: "martelo", traz: &["botija"], sabe: "fogo" },
    Oficio { nome: "da cozinha", arma: "laminas", traz: &["marmita", "garrafa"], sabe: "laminas" },
    Oficio { nome: "do cais", arma: "arpao", traz: &["garrafa", "moringa"], sabe: "arpao" },
    Oficio { nome: "das cisternas", arma: "facao", traz: &["moringa", "moringa"], sabe: "esquiva" },
    Oficio { nome: "da costura", arma: "laminas", traz: &["fita"], sabe: "esquiva" },
    Oficio { nome: "do sino", arma: "martelo", traz: &["guizo"], sabe: "guarda" },
    Oficio { nome: "da guarda do porto", arma: "sabre", traz: &["marmita"], sabe: "sabre" },
    Oficio { nome: "do ferro-velho", arma: "punhos", traz: &["botija", "prego"], sabe: "punhos" },
];

const NOMES: [&str; 32] = [
    "Ruvo", "Kelda", "Tamsa", "Orvek", "Milka", "Dorna", "Vesko", "Ilda", "Brann", "Sovka", "Nilo", "Zarka", "Tibor", "Welda", "Goro", "Anka", "Petra", "Lutz", "Marga", "Edda", "Fenko", "Rilda", "Osmar", "Juna", "Kasimo",
    "Bruna", "Teodo", "Vilka", "Hedo", "Irsa", "Damo", "Sefa",
];

const PARA: [&str; 8] = ["a minha irmã", "o meu pai", "a minha filha", "o meu irmão", "a minha avó", "a minha mãe", "um amigo do cais", "o pessoal do cargueiro"];

const PELES: [&str; 6] = ["f0c4a0", "d8a074", "b87848", "8c5530", "633a22", "44281a"];
const CABELOS: [&str; 6] = ["1c1420", "3a2018", "6a3a20", "b8763a", "8c8894", "a83a24"];
/// (roupa, camisa)
const ROUPAS: [(&str, &str); 7] = [("a83e24", "d0a878"), ("2f6a6a", "c0b0ac"), ("5a4a8c", "d0a878"), ("7e5638", "c0b0ac"), ("3c4a72", "e08a50"), ("8a2c40", "93808a"), ("5a7038", "d0a878")];
const LENCOS: [&str; 6] = ["58b48c", "f7bd6a", "c42818", "5a7a9e", "f4d8c0", "e08a50"];

/// O que há para olhar pelo caminho. `andar.rs` espalha por número.
pub const TEMAS: [&str; 6] = ["a bandeira", "os caixotes", "o fogareiro", "os martelinhos", "a imagem", "as velas"];
pub const IMAGEM: usize = 4;
pub const VELAS: usize = 5;

/// A mesma lembrança inteira, gasta e vazia. A gasta e a vazia nunca dizem que falta alguma coisa: quem fala não sabe.
type Tres = [&'static str; 3];

const FRASES: [&[Tres]; 5] = [
    &[
        ["Minha mãe bordava uma dessas todo inverno. O martelo dela saía sempre torto, e ela deixava.", "Conheço esse bordado. O martelo saía torto.", "Pano velho. Queima fácil."],
        ["Carreguei uma dessas na festa, com dez anos. Pesava mais que eu, e não deixei ninguém ajudar.", "Já carreguei uma dessas. Era pesada.", "Um martelo dentro do fogo. Bonito."],
        ["Embrulharam meu avô numa igual. Ele pediu.", "Já vi embrulharem alguém numa igual.", "Dava uma boa coberta."],
        ["Lá em casa essa bandeira tapava o buraco da janela. Meu pai dizia que a fé também esquenta.", "Uma dessas tapava uma janela. Entrava vento do mesmo jeito.", "Pano grosso. Bom contra vento."],
    ],
    &[
        ["Vim para cá dormindo em cima de uns caixotes assim. Onze dias. Meu irmão ria do meu ronco.", "Vim para cá num cargueiro. Onze dias dormindo em caixote.", "Caixotes da frota. Vazios."],
        ["Meu primeiro barco foi um caixote desses. Afundou com a minha irmã dentro, e ela ria.", "Dá para fazer um barco com isso. Afunda, mas dá.", "Madeira boa. Barulhenta."],
        ["Tem um nome riscado na tampa. Eu também riscava, para o meu pai achar a carga dele.", "Riscaram a tampa. Tem quem faça isso para achar a carga.", "Um caixote riscado."],
        ["Minha avó guardava as cartas dele num desses. A chave ela engoliu.", "Num desses cabem muitas cartas.", "Trancado ou não, é só bater."],
    ],
    &[
        ["Meu irmão queimou a mão num desses. Riu antes de chorar.", "Alguém queimou a mão num desses. Lembro da risada.", "Quente. Melhor não encostar."],
        ["Minha filha assava batata na beira de um assim. Queimava por fora, crua por dentro, a melhor do mundo.", "Batata na brasa. Queimada por fora, crua por dentro.", "Dá para assar alguma coisa aqui."],
        ["Foi em volta de um desses que pediram a minha mão. Eu disse que ia pensar, e já tinha pensado.", "Em volta de um fogo desses as pessoas prometem coisas.", "Fogo bem cuidado. Alguém põe óleo."],
        ["Meu pai acendia o dele com três assopros. Nunca vi errar.", "Três assopros e pega.", "Está aceso. Que bom."],
    ],
    &[
        ["Cada martelinho é um pedido. Um desses, em algum templo, é da minha avó. Ela pediu por mim.", "Cada martelinho é um pedido. Alguém já pediu por mim.", "Um martelinho de madeira."],
        ["Eu fazia esses para vender na porta. Dois por moeda. Nunca pendurei um meu.", "Dois por moeda, na porta do templo.", "Dá para vender isso?"],
        ["Pendurei um quando a minha irmã ficou doente. Ela sarou, e eu nunca voltei para agradecer.", "Pendurei um desses uma vez. Deu certo.", "Penduram isso no teto. Costume daqui."],
        ["Meu pai dizia que pedido bom é pedido curto. No dele só cabia um nome.", "Pedido bom é pedido curto.", "Tem um nome escrito. Bem pequeno."],
    ],
    &[
        ["Lá em casa o rosto dele era outro, mais velho. Meu pai jurava que o nosso é que era o certo.", "Já vi outro rosto para ele. Mais velho.", "Uma estátua. Deve ser importante para alguém."],
        ["Minha mãe falava com ele como quem fala com vizinho. Reclamava até do preço do peixe.", "Tem quem converse com ele como se fosse vizinho.", "Quem é esse?"],
        ["Eu tinha medo dele. Meu irmão botou um chapéu na imagem, e aí passou.", "Com um chapéu ele dá menos medo.", "Grande. Ficaria bem num salão."],
        ["Diziam que ele olha para as mãos da gente, não para o rosto. Cresci escondendo as minhas.", "Ele olha para as mãos da gente. É o que dizem.", "Ele está olhando para baixo."],
    ],
];

pub struct Pessoa {
    pub nome: &'static str,
    pub oficio: &'static Oficio,
    /// para quem é a vela
    para: &'static str,
    frases: [usize; 5],
    pub careca: bool,
    /// pele, cabelo, roupa, camisa, lenço
    cores: [&'static str; 5],
}

impl Pessoa {
    pub fn de(n: u32) -> Self {
        let mut d = Dado::novo(n as f32 + 0.5, 77);
        let nome = d.um(&NOMES);
        let oficio = d.um(&OFICIOS);
        let para = d.um(&PARA);
        let (roupa, camisa) = *d.um(&ROUPAS);
        let cores = [*d.um(&PELES), *d.um(&CABELOS), roupa, camisa, *d.um(&LENCOS)];
        Self { nome, oficio, para, frases: std::array::from_fn(|t| d.entre(0, FRASES[t].len() as i32 - 1) as usize), careca: d.chance(0.15), cores }
    }

    /// Um número que ainda não foi de ninguém desta partida.
    pub fn nova(usados: impl Fn(u32) -> bool) -> u32 {
        let agora = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(1, |d| d.as_millis() as u32);
        (0..).map(|k| agora.wrapping_add(k * 7919) % 100_000).find(|n| !usados(*n)).unwrap_or(1)
    }

    pub fn apresenta(&self) -> String {
        format!("{}, {}", self.nome, self.oficio.nome)
    }

    pub fn lembra(&self, tema: usize) -> [String; 3] {
        match FRASES.get(tema) {
            Some(v) => v[self.frases[tema]].map(String::from),
            None => [format!("Eu vim acender uma vela para {}. Prometi.", self.para), "Eu vim acender uma vela. Prometi para alguém.".into(), "Quanta vela. Alguém devia apagar isso.".into()],
        }
    }

    /// O que se diz com a vela já acesa, conforme o que ainda se tem.
    pub fn acende(&self, gasto: usize) -> String {
        match gasto {
            0 => format!("Pronto. É para {}. Eu disse que vinha.", self.para),
            1 => "Pronto. Falei que vinha, e vim.".into(),
            _ => "Tinha uma vela no meu bolso. Agora tem uma a mais aqui.".into(),
        }
    }

    pub fn cor_pele(&self) -> &'static str {
        self.cores[0]
    }
    pub fn cor_cabelo(&self) -> &'static str {
        self.cores[1]
    }

    /// A cor de cada parte do corpo, pelo nome do material no modelo. `None`: fica como o modelo traz.
    pub fn cor(&self, material: &str) -> Option<Color> {
        let i = match material {
            "maos" | "cabeca" => 0,
            "cabelo" => 1,
            "sarja" => 2,
            "malha" => 3,
            "lenco" => 4,
            _ => return None,
        };
        Some(Color::from(Srgba::hex(self.cores[i]).unwrap()))
    }
}

/// O que se diz ao achar alguém que não chegou.
pub fn diante_de(quem: &Pessoa, n: usize) -> String {
    match n % 4 {
        0 => format!("Alguém {}. Ainda segurava uma vela.", quem.oficio.nome),
        1 => format!("Tem um nome costurado na gola: {}. E uma vela que ninguém acendeu.", quem.nome),
        2 => "Veio pelo mesmo motivo que eu. A vela está inteira.".into(),
        _ => format!("{}. Está escrito na vela. Eu levo.", quem.nome),
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn o_mesmo_numero_e_sempre_a_mesma_pessoa() {
        let [a, b] = [0, 1].map(|_| Pessoa::de(4321));
        assert_eq!((a.apresenta(), a.cores, a.lembra(2)), (b.apresenta(), b.cores, b.lembra(2)));
        let todas: std::collections::HashSet<_> = (0..500).map(|n| Pessoa::de(n)).map(|p| (p.nome, p.oficio.nome, p.cores)).collect();
        assert!(todas.len() > 480, "gente repetida demais: {}", todas.len());
    }

    /// O jogo nunca avisa que uma lembrança se foi, nem fala do que a levou.
    #[test]
    fn ninguem_percebe_o_que_perdeu() {
        for n in 0..300 {
            let p = Pessoa::de(n);
            for f in (0..TEMAS.len()).flat_map(|t| p.lembra(t)).chain((0..3).map(|g| p.acende(g))) {
                let f = f.to_lowercase();
                assert!(["esqueci", "não lembro", "caminho", "memória"].iter().all(|x| !f.contains(x)), "a frase entrega o segredo: {f}");
            }
        }
    }

    #[test]
    fn todo_oficio_usa_coisas_que_existem() {
        let (cat, armas, livro) = (crate::coisa::Catalogo::carrega(), crate::luta::Armas::carrega(), crate::build::Livro::carrega());
        for o in &OFICIOS {
            o.traz.iter().for_each(|t| _ = cat.acha(t));
            armas.acha(o.arma);
            assert!(livro.praticas.iter().any(|p| p.id == o.sabe), "{}", o.sabe);
        }
        for h in PELES.iter().chain(&CABELOS).chain(&LENCOS).chain(ROUPAS.iter().flat_map(|(a, b)| [a, b])) {
            Srgba::hex(h).unwrap();
        }
    }
}
