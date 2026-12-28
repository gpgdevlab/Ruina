//! O corpo e a roupa de cada pessoa: porte, penteado, barba, o que veste e o que leva na cabeça. Sai do mesmo número de `pessoa.rs`,
//! mas de outro dado: assim quem já existia numa partida salva continua com o nome, as cores e as lembranças que tinha.
//!
//! O modelo é um só. O que muda é a malha dele, apertada e esticada antes de o osso puxar (`molda`), e uma peça nova por cima, feita
//! das mesmas formas das plantas (`verde.rs`) e presa em vários ossos. Cabelo, barba e roupa são uma malha só: um desenho por pessoa.
use std::collections::HashMap;
use std::f32::consts::{PI, TAU};

use bevy::gltf::GltfMaterialName;
use bevy::mesh::skinning::SkinnedMesh;
use bevy::mesh::VertexAttributeValues;
use bevy::prelude::*;

use crate::andar::Dado;
use crate::boneco::{Animador, Corpo};
use crate::heroi::Heroi;
use crate::pano::Pano;
use crate::pessoa::Pessoa;
use crate::ser::{Ser, Veste};
use crate::verde::Verde;

#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug)]
pub enum Corte {
    Careca,
    Raspado,
    Curto,
    Topete,
    Franja,
    Chanel,
    Solto,
    Rabo,
    Coque,
    Trancas,
    Tranca,
    Crespo,
    Dreads,
    Moicano,
}

#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug)]
pub enum Barba {
    Nenhuma,
    Bigode,
    Cavanhaque,
    Cheia,
    Comprida,
}

#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug)]
pub enum Roupa {
    /// calça, jaqueta e o pano solto na cintura, que tem física própria (`pano.rs`)
    Andarilho,
    Saia,
    Saiote,
    Vestido,
    Avental,
    Casaco,
    Poncho,
    Capa,
}

#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug)]
pub enum Cabeca {
    Nada,
    Lenco,
    Aba,
    Gorro,
    Faixa,
    Oculos,
    Capuz,
    Flor,
}

#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug)]
pub enum Porte {
    Magro,
    Medio,
    Forte,
    Cheio,
}

/// Nomes de homem. O resto da lista de `pessoa.rs` é nome de mulher.
const DELES: [&str; 14] = ["Ruvo", "Orvek", "Vesko", "Brann", "Nilo", "Tibor", "Goro", "Lutz", "Fenko", "Osmar", "Kasimo", "Teodo", "Hedo", "Damo"];

/// O que cada ofício costuma vestir e pôr na cabeça. Quem vem da fundição quase sempre chega de avental.
const COSTUME: [(&str, [Roupa; 3], [Cabeca; 3]); 8] = [
    ("da fundição", [Roupa::Avental, Roupa::Avental, Roupa::Andarilho], [Cabeca::Oculos, Cabeca::Lenco, Cabeca::Nada]),
    ("da cozinha", [Roupa::Avental, Roupa::Vestido, Roupa::Saiote], [Cabeca::Lenco, Cabeca::Lenco, Cabeca::Nada]),
    ("do cais", [Roupa::Casaco, Roupa::Andarilho, Roupa::Capa], [Cabeca::Gorro, Cabeca::Aba, Cabeca::Nada]),
    ("das cisternas", [Roupa::Poncho, Roupa::Capa, Roupa::Saiote], [Cabeca::Capuz, Cabeca::Aba, Cabeca::Nada]),
    ("da costura", [Roupa::Saia, Roupa::Vestido, Roupa::Casaco], [Cabeca::Faixa, Cabeca::Flor, Cabeca::Nada]),
    ("do sino", [Roupa::Casaco, Roupa::Poncho, Roupa::Capa], [Cabeca::Gorro, Cabeca::Faixa, Cabeca::Nada]),
    ("da guarda do porto", [Roupa::Casaco, Roupa::Casaco, Roupa::Capa], [Cabeca::Aba, Cabeca::Faixa, Cabeca::Nada]),
    ("do ferro-velho", [Roupa::Andarilho, Roupa::Avental, Roupa::Saiote], [Cabeca::Oculos, Cabeca::Gorro, Cabeca::Nada]),
];
const ROUPAS: [Roupa; 8] = [Roupa::Andarilho, Roupa::Saia, Roupa::Saiote, Roupa::Vestido, Roupa::Avental, Roupa::Casaco, Roupa::Poncho, Roupa::Capa];
const DELAS: [Corte; 12] = [Corte::Franja, Corte::Chanel, Corte::Solto, Corte::Solto, Corte::Rabo, Corte::Coque, Corte::Trancas, Corte::Tranca, Corte::Crespo, Corte::Dreads, Corte::Curto, Corte::Raspado];
const DELES_CORTE: [Corte; 10] = [Corte::Curto, Corte::Curto, Corte::Topete, Corte::Raspado, Corte::Franja, Corte::Crespo, Corte::Dreads, Corte::Moicano, Corte::Rabo, Corte::Solto];
/// (pano, barra) da peça de cima
const PANOS: [(&str, &str); 9] = [("8f4448", "f7bd6a"), ("5a7a9e", "d6e6da"), ("5a7038", "f4d8c0"), ("a8794a", "5a3a2a"), ("4a3a5e", "e08a50"), ("d0a878", "8f4448"), ("2f6a6a", "f7bd6a"), ("c0b0ac", "5a7a9e"), ("b86048", "f4d8c0")];
/// O couro do modelo tem quase a cor da pele: também de longe, parece que não há jaqueta.
const JAQUETAS: [Option<&str>; 7] = [Some("34506a"), Some("4a3a2e"), Some("5a3a2a"), Some("3a3040"), Some("7a3a40"), Some("5a6a4a"), Some("93808a")];
/// Camisa cor de pele, de longe, parece peito nu.
const CAMISAS: [&str; 7] = ["c0b0ac", "d6e6da", "5a7a9e", "93808a", "3c4a72", "8f4448", "2f6a6a"];
const BOTAS: [Option<&str>; 4] = [None, None, Some("3a2a30"), Some("7e5638")];

#[derive(Clone, Copy, PartialEq, Debug)]
pub struct Traje {
    pub mulher: bool,
    pub porte: Porte,
    /// quanto a pessoa é mais alta ou mais baixa que o modelo
    alto: f32,
    pub corte: Corte,
    pub barba: Barba,
    pub roupa: Roupa,
    pub cabeca: Cabeca,
    pano: (&'static str, &'static str),
    /// cabelo que já embranqueceu
    grisalho: bool,
    ombreira: bool,
    lenco: bool,
    bolsa: bool,
    jaqueta: Option<&'static str>,
    bota: Option<&'static str>,
    camisa: &'static str,
}

impl Traje {
    pub fn de(n: u32) -> Self {
        let p = Pessoa::de(n);
        let mut d = Dado::novo(n as f32 + 0.5, 83);
        let mulher = !DELES.contains(&p.nome);
        let porte = *d.um(&[Porte::Magro, Porte::Medio, Porte::Medio, Porte::Forte, Porte::Cheio]);
        let alto = if mulher { d.de(0.90, 1.0) } else { d.de(0.95, 1.06) };
        let costume = COSTUME.iter().find(|c| c.0 == p.oficio.nome).expect("todo ofício tem um costume");
        let roupa = if d.chance(0.7) { *d.um(&costume.1) } else { *d.um(&ROUPAS) };
        // saia comprida é coisa de mulher neste mundo; homem usa a curta, por cima da calça
        let roupa = if mulher || !matches!(roupa, Roupa::Saia | Roupa::Vestido) { roupa } else { Roupa::Saiote };
        let cabeca = *d.um(&costume.2);
        let cabeca = if !mulher && cabeca == Cabeca::Flor { Cabeca::Nada } else { cabeca };
        let corte = if mulher { *d.um(&DELAS) } else { *d.um(&DELES_CORTE) };
        let corte = if p.careca { if mulher { Corte::Raspado } else { Corte::Careca } } else { corte };
        let barba = if mulher { Barba::Nenhuma } else { *d.um(&[Barba::Nenhuma, Barba::Nenhuma, Barba::Nenhuma, Barba::Bigode, Barba::Cavanhaque, Barba::Cheia, Barba::Cheia, Barba::Comprida]) };
        let pano = *d.um(&PANOS);
        let jaqueta = *d.um(&JAQUETAS);
        Self {
            mulher,
            porte,
            alto,
            corte,
            barba,
            roupa,
            cabeca,
            pano,
            grisalho: d.chance(0.16),
            ombreira: matches!(roupa, Roupa::Andarilho | Roupa::Avental) && d.chance(0.5),
            lenco: !matches!(roupa, Roupa::Poncho | Roupa::Capa) && cabeca != Cabeca::Capuz && d.chance(0.6),
            bolsa: !matches!(roupa, Roupa::Poncho | Roupa::Capa) && d.chance(0.45),
            jaqueta: if roupa == Roupa::Casaco { Some(pano.0) } else { jaqueta },
            bota: *d.um(&BOTAS),
            camisa: d.um(&CAMISAS),
        }
    }

    /// A cor de uma parte do modelo, quando o traje manda nela. O resto quem diz é `Pessoa::cor`.
    pub fn cor(&self, material: &str) -> Option<Color> {
        let h = match material {
            "couro" => self.jaqueta?,
            "couro_escuro" => self.bota?,
            "malha" => if self.roupa == Roupa::Vestido { self.pano.0 } else { self.camisa },
            _ => return None,
        };
        Some(Color::from(Srgba::hex(h).unwrap()))
    }
}

/// `k` de uma cor e o resto de outra.
fn mescla(a: &str, b: &str, k: f32) -> String {
    let [a, b] = [a, b].map(|h| Srgba::hex(h).unwrap());
    let c = |x: f32, y: f32| ((x * k + y * (1.0 - k)) * 255.0).round() as u8;
    format!("{:02x}{:02x}{:02x}", c(a.red, b.red), c(a.green, b.green), c(a.blue, b.blue))
}

fn suave(a: f32, b: f32, x: f32) -> f32 {
    let t = ((x - a) / (b - a)).clamp(0.0, 1.0);
    t * t * (3.0 - 2.0 * t)
}

/// Lê uma tabela (altura, largura, fundura) numa altura qualquer.
fn perfil(t: &[(f32, f32, f32)], y: f32) -> (f32, f32) {
    let i = t.iter().position(|p| p.0 > y).unwrap_or(t.len());
    if i == 0 || i == t.len() {
        let p = t[i.min(t.len() - 1)];
        return (p.1, p.2);
    }
    let (a, b) = (t[i - 1], t[i]);
    let k = suave(a.0, b.0, y);
    (a.1 + (b.1 - a.1) * k, a.2 + (b.2 - a.2) * k)
}

/// Onde vai parar um ponto do modelo (de pé, braços abertos) no corpo de outra pessoa. O esqueleto não muda: só a carne em volta.
pub fn molda(p: Vec3, mulher: bool, porte: Porte) -> Vec3 {
    let base: &[(f32, f32, f32)] = if mulher { &[(0.0, 0.92, 0.92), (0.55, 0.92, 0.92), (0.86, 1.06, 1.04), (0.98, 1.10, 1.06), (1.14, 0.84, 0.88), (1.32, 0.86, 0.94), (1.48, 0.78, 0.90), (1.60, 0.80, 0.86)] } else { &[(0.0, 1.0, 1.0)] };
    let mais: &[(f32, f32, f32)] = match porte {
        Porte::Medio => &[(0.0, 1.0, 1.0)],
        Porte::Magro => &[(0.0, 0.92, 0.92), (1.0, 0.92, 0.90), (1.15, 0.88, 0.86), (1.5, 0.94, 0.92)],
        Porte::Forte => &[(0.0, 1.04, 1.04), (1.0, 1.02, 1.02), (1.15, 1.02, 1.04), (1.40, 1.12, 1.12), (1.55, 1.10, 1.10)],
        Porte::Cheio => &[(0.0, 1.06, 1.06), (0.8, 1.12, 1.12), (1.0, 1.16, 1.20), (1.16, 1.24, 1.34), (1.35, 1.12, 1.18), (1.55, 1.06, 1.08)],
    };
    let (a, b) = (perfil(base, p.y), perfil(mais, p.y));
    let (kx, kz) = (a.0 * b.0, a.1 * b.1);
    if p.y > 1.62 && p.x.abs() < 0.3 {
        // a cabeça é quase a mesma: só o queixo e as maçãs mudam
        let k = if mulher { 0.90 + 0.08 * suave(1.64, 1.74, p.y) } else { 1.0 } * if porte == Porte::Cheio { 1.05 } else { 1.0 };
        return Vec3::new(p.x * k, p.y, 0.05 + (p.z - 0.05) * k);
    }
    let mut q = p;
    let braco = if p.y > 1.28 { suave(0.19, 0.28, p.x.abs()) } else { 0.0 };
    // perna engorda em volta do próprio osso, para as duas não se atravessarem
    let perna = 1.0 - suave(0.72, 0.96, p.y);
    let eixo = p.x.signum() * 0.11 * perna;
    let ombro = p.x.signum() * (kx - 1.0) * 0.22;
    q.x = (eixo + (p.x - eixo) * kx) * (1.0 - braco) + (p.x + ombro) * braco;
    q.z = 0.015 + (p.z - 0.015) * kz;
    if mulher && p.z > 0.0 {
        let u = (p.x.abs() - 0.085) / 0.075;
        let v = (p.y - 1.335) / 0.085;
        q.z += 0.040 * (-(u * u + v * v)).exp() * suave(0.0, 0.10, p.z);
    }
    let grosso = if mulher { 0.76 } else { 1.0 } * match porte { Porte::Magro => 0.90, Porte::Medio => 1.0, Porte::Forte => 1.16, Porte::Cheio => 1.12 };
    q.y += (1.485 + (p.y - 1.485) * grosso - p.y) * braco;
    q.z += (0.018 + (p.z - 0.018) * grosso - q.z) * braco;
    q
}

/// Os ossos em que a roupa se prende, na ordem dos números que `presa` devolve.
const OSSOS: [&str; 7] = ["head", "spine_03", "spine_02", "pelvis", "thigh_l", "thigh_r", "neck_01"];
type Presa = [(usize, f32); 4];

fn so(o: usize) -> Presa {
    [(o, 1.0), (0, 0.0), (0, 0.0), (0, 0.0)]
}

/// Cabelo: o que passa do ombro acompanha mais as costas do que a cabeça.
fn no_cabelo(p: Vec3) -> Presa {
    let k = suave(1.42, 1.66, p.y);
    [(0, k), (1, 1.0 - k), (0, 0.0), (0, 0.0)]
}

/// Tronco: cada altura no osso dela.
fn no_tronco(p: Vec3) -> Presa {
    let (a, b) = (suave(1.22, 1.38, p.y), 1.0 - suave(1.04, 1.18, p.y));
    [(1, a), (2, 1.0 - a - b), (3, b), (0, 0.0)]
}

/// Saia: a cintura é da bacia, e dali para baixo cada lado vai com a sua coxa. É isso que faz o pano abrir no passo.
fn na_perna(p: Vec3) -> Presa {
    if p.y > 1.04 {
        return no_tronco(p);
    }
    let k = suave(1.02, 0.55, p.y) * 0.88;
    let lado = suave(-0.13, 0.13, p.x);
    [(3, 1.0 - k), (4, k * lado), (5, k * (1.0 - lado)), (0, 0.0)]
}

/// As peças de uma pessoa, já com o osso de cada ponto.
#[derive(Default)]
struct Montagem {
    v: Verde,
    presas: Vec<Presa>,
}

impl Montagem {
    fn poe(&mut self, peca: Verde, presa: fn(Vec3) -> Presa) {
        self.presas.extend(peca.pontos().map(presa));
        self.v.junta(peca);
    }
}

fn em(x: f32, y: f32, z: f32) -> Vec3 {
    Vec3::new(x, y, z)
}

/// Um ponto em volta do corpo. Ângulo zero é a frente. Gente é mais larga que funda.
fn volta(g: f32, y: f32, r: f32) -> Vec3 {
    em(g.sin() * r, y, g.cos() * r * 0.86 + 0.012)
}

fn penteado(m: &mut Montagem, t: &Traje, cor: &str, pele: &str, d: &mut Dado) {
    let c = cor;
    let escuro = mescla(cor, "120c18", 0.62);
    let e = escuro.as_str();
    let claro = mescla(cor, "f4d8c0", 0.80);
    let l = claro.as_str();
    // debaixo do capuz e do gorro só aparece o que escapa
    let coberto = matches!(t.cabeca, Cabeca::Capuz | Cabeca::Gorro);
    let casquete = |v: Verde, k: f32, cor: &str| v.bola(em(0.0, 1.792, 0.028), em(0.107, 0.100, 0.113) * k, cor);
    let mut v = Verde::default();
    // mecha que nasce na nuca e cai: `g` é o lado (0 = atrás), `ate` onde termina
    let mecha = |v: Verde, g: f32, ate: f32, grosso: f32, cor: &str| {
        let r = em(g.sin(), 0.0, -g.cos());
        let (a, b) = (r * 0.088 + em(0.0, 1.84, 0.03), r * 0.112 + em(0.0, 1.73, 0.02));
        let fim = r * em(0.135, 0.0, 0.17) + em(0.0, ate, 0.0);
        v.cano(&[(a, grosso * 0.8), (b, grosso), (b.lerp(fim, 0.6) - Vec3::Z * 0.012, grosso), (fim, grosso * 0.35)], 5, cor)
    };
    match t.corte {
        Corte::Careca => return,
        Corte::Raspado => v = casquete(v, 0.94, &mescla(cor, pele, 0.6)),
        Corte::Curto => {
            v = casquete(v, 1.0, c);
            if !coberto {
                for i in 0..5 {
                    let x = (i as f32 - 2.0) * 0.036;
                    v = v.cano(&[(em(x, 1.875, 0.03), 0.026), (em(x * 1.2, 1.88, 0.10), 0.024), (em(x * 1.3, 1.835, 0.145), 0.004)], 4, if i % 2 == 0 { l } else { c });
                }
            }
        }
        Corte::Topete => {
            v = casquete(v, 0.98, e);
            if !coberto {
                let vira = if d.chance(0.5) { 0.05 } else { -0.05 };
                for i in 0..4 {
                    let x = (i as f32 - 1.5) * 0.040;
                    v = v.cano(&[(em(x, 1.86, 0.02), 0.034), (em(x + vira * 0.4, 1.925, 0.085), 0.036), (em(x + vira, 1.95, 0.15), 0.012)], 5, if i % 2 == 0 { c } else { l });
                }
            }
        }
        Corte::Franja | Corte::Chanel => {
            v = casquete(v, 1.03, c);
            let ate = if t.corte == Corte::Chanel { 1.60 } else { 1.68 };
            for i in 0..9 {
                v = mecha(v, (i as f32 - 4.0) * 0.46, ate + d.de(-0.015, 0.015), 0.042, if i % 3 == 1 { e } else { c });
            }
            if !coberto {
                for i in 0..5 {
                    let x = (i as f32 - 2.0) * 0.038;
                    v = v.cano(&[(em(x * 0.8, 1.885, 0.06), 0.028), (em(x * 1.15, 1.855, 0.145), 0.026), (em(x * 1.25, 1.79, 0.168), 0.008)], 4, if i % 2 == 0 { c } else { l });
                }
            }
        }
        Corte::Solto => {
            v = casquete(v, 1.03, c);
            let ate = d.de(1.24, 1.44);
            for i in 0..9 {
                let g = (i as f32 - 4.0) * 0.40;
                v = mecha(v, g, ate + g.abs() * 0.07 + d.de(-0.03, 0.03), 0.046, [c, e, c, l][i % 4]);
            }
            if !coberto && d.chance(0.6) {
                // repartido no meio
                for x in [-1.0, 1.0] {
                    v = v.cano(&[(em(0.0, 1.89, 0.06), 0.022), (em(x * 0.07, 1.86, 0.135), 0.028), (em(x * 0.108, 1.76, 0.10), 0.022), (em(x * 0.112, 1.62, 0.07), 0.008)], 5, l);
                }
            }
        }
        Corte::Rabo => {
            v = casquete(v, 1.0, c);
            let ate = d.de(1.38, 1.58);
            v = v.cano(&[(em(0.0, 1.87, -0.06), 0.030), (em(0.0, 1.88, -0.135), 0.046), (em(0.0, 1.76, -0.195), 0.052), (em(0.0, ate + 0.08, -0.20), 0.040), (em(0.0, ate, -0.18), 0.004)], 6, l).bola(em(0.0, 1.872, -0.095), em(0.034, 0.034, 0.020), t.pano.1);
        }
        Corte::Coque => {
            v = casquete(v, 1.0, c);
            let y = d.de(1.84, 1.95);
            v = v.bola(em(0.0, y, -0.085 + (y - 1.84) * 0.6), Vec3::splat(0.064), l).bola(em(0.0, y - 0.03, -0.06 + (y - 1.84) * 0.6), em(0.050, 0.022, 0.050), t.pano.1);
        }
        Corte::Trancas => {
            v = casquete(v, 1.02, c);
            for x in [-1.0, 1.0] {
                for k in 0..7 {
                    let u = k as f32 / 6.0;
                    v = v.bola(em(x * (0.108 + 0.022 * u), 1.72 - 0.32 * u, 0.02 + 0.13 * u), Vec3::splat(0.036 - 0.010 * u), if k % 2 == 0 { c } else { l });
                }
                v = v.bola(em(x * 0.13, 1.375, 0.155), em(0.022, 0.026, 0.022), t.pano.1);
            }
        }
        Corte::Tranca => {
            v = casquete(v, 1.02, c);
            for k in 0..9 {
                let u = k as f32 / 8.0;
                v = v.bola(em((k % 2) as f32 * 0.012 - 0.006, 1.74 - 0.52 * u, -0.115 - 0.055 * (u * PI).sin() - 0.03 * u), Vec3::splat(0.046 - 0.018 * u), if k % 2 == 0 { c } else { l });
            }
            v = v.bola(em(0.0, 1.195, -0.15), em(0.026, 0.030, 0.026), t.pano.1);
        }
        Corte::Crespo => {
            if coberto {
                v = casquete(v, 1.04, c);
            }
            let k = if coberto { 0.0 } else { d.de(0.85, 1.12) };
            if k > 0.0 {
                v = v.bola(em(0.0, 1.845, -0.012), em(0.158, 0.140, 0.150) * k, c);
                for i in 0..9 {
                    let g = i as f32 / 9.0 * TAU;
                    let (s, co) = g.sin_cos();
                    // na frente os cachos sobem, para não tapar o rosto
                    v = v.bola(em(s * 0.115 * k, 1.84 + 0.055 * co.max(0.0) + 0.03 * (i % 2) as f32, co * 0.105 * k - 0.012), Vec3::splat(0.062 * k), if i % 3 == 0 { l } else { c });
                }
            }
        }
        Corte::Dreads => {
            v = casquete(v, 1.03, e);
            let ate = d.de(1.46, 1.60);
            for i in 0..11 {
                let g = (i as f32 - 5.0) * 0.36;
                v = mecha(v, g, ate + d.de(-0.05, 0.05), 0.027, if i % 2 == 0 { c } else { l });
            }
        }
        Corte::Moicano => {
            v = casquete(v, 0.94, &mescla(cor, pele, 0.45));
            if !coberto {
                for k in 0..6 {
                    let g = -0.75 + k as f32 * 0.42;
                    let b = em(0.0, 1.79 + g.cos() * 0.095, 0.03 - g.sin() * 0.105);
                    v = v.cano(&[(b, 0.030), (b + em(0.0, g.cos() * 0.095 + 0.02, -g.sin() * 0.095 - 0.02), 0.004)], 5, if k % 2 == 0 { l } else { c });
                }
            }
        }
    }
    m.poe(v, no_cabelo);
}

fn barba(m: &mut Montagem, t: &Traje, cor: &str) {
    let escuro = mescla(cor, "120c18", 0.8);
    let v = Verde::default();
    let bigode = |v: Verde| v.cano(&[(em(-0.052, 1.668, 0.140), 0.005), (em(-0.026, 1.682, 0.168), 0.013), (em(0.0, 1.686, 0.176), 0.012), (em(0.026, 1.682, 0.168), 0.013), (em(0.052, 1.668, 0.140), 0.005)], 5, cor);
    let v = match t.barba {
        Barba::Nenhuma => return,
        Barba::Bigode => bigode(v),
        Barba::Cavanhaque => bigode(v).bola(em(0.0, 1.622, 0.148), em(0.028, 0.034, 0.024), cor),
        Barba::Cheia => bigode(v).bola(em(0.0, 1.640, 0.095), em(0.078, 0.050, 0.076), &escuro),
        Barba::Comprida => bigode(v).bola(em(0.0, 1.640, 0.095), em(0.078, 0.050, 0.076), &escuro).cano(&[(em(0.0, 1.63, 0.125), 0.062), (em(0.0, 1.54, 0.155), 0.050), (em(0.0, 1.45, 0.165), 0.006)], 6, cor),
    };
    m.poe(v, |_| so(0));
}

fn chapeu(m: &mut Montagem, t: &Traje) {
    let (pano, barra) = t.pano;
    let v = Verde::default();
    let v = match t.cabeca {
        Cabeca::Nada => return,
        Cabeca::Lenco => v.bola(em(0.0, 1.812, 0.022), em(0.116, 0.096, 0.122), pano).cano(&[(em(-0.112, 1.815, 0.03), 0.017), (em(0.0, 1.842, 0.142), 0.018), (em(0.112, 1.815, 0.03), 0.017)], 5, barra).cano(&[(em(0.0, 1.76, -0.085), 0.030), (em(0.03, 1.70, -0.135), 0.030), (em(0.05, 1.63, -0.145), 0.004)], 5, pano).cano(&[(em(0.0, 1.76, -0.085), 0.026), (em(-0.04, 1.71, -0.13), 0.026), (em(-0.07, 1.66, -0.14), 0.004)], 5, barra),
        Cabeca::Aba => v.cano(&[(em(0.0, 1.862, 0.03), 0.205), (em(0.0, 1.885, 0.03), 0.200), (em(0.0, 1.892, 0.03), 0.105), (em(0.0, 1.975, 0.03), 0.088), (em(0.0, 1.985, 0.03), 0.0)], 10, pano).cano(&[(em(0.0, 1.890, 0.03), 0.110), (em(0.0, 1.918, 0.03), 0.105)], 10, barra),
        Cabeca::Gorro => v.cano(&[(em(0.0, 1.80, 0.025), 0.118), (em(0.0, 1.845, 0.022), 0.120)], 9, barra).cano(&[(em(0.0, 1.84, 0.022), 0.114), (em(0.0, 1.91, 0.01), 0.092), (em(0.0, 1.955, -0.02), 0.045), (em(0.0, 1.965, -0.05), 0.0)], 9, pano),
        Cabeca::Faixa => v.cano(&(0..=8).map(|k| k as f32 / 8.0 * TAU).map(|g| (em(g.sin() * 0.108, 1.822, g.cos() * 0.118 + 0.030), 0.015)).collect::<Vec<_>>(), 4, pano).cano(&[(em(0.0, 1.822, -0.09), 0.018), (em(0.04, 1.76, -0.13), 0.018), (em(0.06, 1.67, -0.13), 0.003)], 4, pano),
        Cabeca::Oculos => {
            // empurrados para a testa
            let mut v = v.cano(&(0..=8).map(|k| k as f32 / 8.0 * TAU).map(|g| (em(g.sin() * 0.110, 1.835, g.cos() * 0.116 + 0.028), 0.011)).collect::<Vec<_>>(), 4, "3a2a30");
            for x in [-0.044, 0.044] {
                v = v.bola(em(x, 1.840, 0.142), em(0.036, 0.032, 0.020), "a8794a").bola(em(x, 1.842, 0.154), em(0.025, 0.022, 0.014), "8fb4c4");
            }
            v
        }
        Cabeca::Capuz => {
            let v = v.cano(&[(em(0.0, 1.56, -0.03), 0.150), (em(0.0, 1.70, -0.025), 0.148), (em(0.0, 1.84, -0.02), 0.138), (em(0.0, 1.93, -0.04), 0.085), (em(0.0, 1.965, -0.08), 0.0)], 9, pano);
            let aba: Vec<(Vec3, f32)> = (0..=8).map(|k| (k as f32 / 8.0 - 0.5) * 4.3).map(|g| (em(g.sin() * 0.128, 1.755 + g.cos() * 0.140, 0.085 - 0.02 * g.cos()), 0.021)).collect();
            v.cano(&aba, 5, barra)
        }
        Cabeca::Flor => {
            let c = em(0.098, 1.835, 0.075);
            let mut v = v.bola(c, Vec3::splat(0.018), "f7bd6a");
            for k in 0..5 {
                let (s, co) = (k as f32 / 5.0 * TAU).sin_cos();
                v = v.bola(c + em(0.008, co * 0.030, s * 0.030), em(0.012, 0.020, 0.020), barra);
            }
            v
        }
    };
    m.poe(v, |_| so(0));
}

fn roupa(m: &mut Montagem, t: &Traje, d: &mut Dado) {
    let (pano, barra) = t.pano;
    let escuro = mescla(pano, "120c18", 0.72);
    let cinto = |v: Verde, cor: &str| v.cano(&[(em(0.0, 1.115, 0.012), 0.186), (em(0.0, 1.045, 0.012), 0.200)], 12, cor).escala(em(1.0, 1.0, 0.92), em(0.0, 1.08, 0.012));
    // pano em volta da cintura, com pregas: abre de `r0` em cima até `r1` na barra
    let roda = |ate: f32, r0: f32, r1: f32, g0: f32, g1: f32, n: usize| move |u: f32, v: f32| {
        let g = g0 + (g1 - g0) * u;
        let prega = 1.0 + 0.05 * v * (u * n as f32 * PI).cos();
        volta(g, 1.10 + (ate - 1.10) * v, (r0 + (r1 - r0) * v.powf(0.7)) * prega)
    };
    match t.roupa {
        Roupa::Andarilho => {}
        Roupa::Saia | Roupa::Vestido | Roupa::Saiote => {
            let (ate, r1) = match t.roupa { Roupa::Saia => (0.20, 0.335), Roupa::Vestido => (0.42, 0.330), _ => (0.62, 0.300) };
            let fio = 1.0 - 0.07 / (1.10 - ate);
            let faixa = t.roupa == Roupa::Saiote && d.chance(0.5);
            let v = Verde::default().lencol(16, 8, roda(ate, 0.196, r1, 0.0, TAU, 16), |u, v| if v > fio { barra } else if faixa && (u * 16.0) as i32 % 4 == 0 { &escuro } else { pano });
            m.poe(v, na_perna);
            m.poe(cinto(Verde::default(), if t.roupa == Roupa::Vestido { barra } else { &escuro }), no_tronco);
        }
        Roupa::Avental => {
            // peito, barriga e pernas: uma folha só, presa no pescoço e amarrada atrás
            let v = Verde::default().lencol(6, 10, |u, v| {
                let y = 1.42 - 0.86 * v;
                let larga = if y > 1.12 { 0.105 + 0.05 * v } else { 0.185 + 0.03 * v };
                let x = (u - 0.5) * 2.0 * larga;
                em(x, y, 0.196 + 0.03 * v - x * x * 1.9)
            }, |_, v| if v > 0.93 { barra } else { pano });
            m.poe(v, na_perna);
            m.poe(Verde::default().bola(em(0.09, 0.92, 0.205), em(0.055, 0.050, 0.014), &escuro), na_perna);
            let alca = |x: f32| [(em(x * 0.10, 1.42, 0.185), 0.013), (em(x * 0.105, 1.55, 0.09), 0.014), (em(x * 0.06, 1.60, -0.05), 0.013)];
            m.poe(cinto(Verde::default(), &escuro).cano(&alca(1.0), 4, &escuro).cano(&alca(-1.0), 4, &escuro).cano(&[(em(0.0, 1.08, -0.17), 0.030), (em(0.05, 0.98, -0.20), 0.022), (em(0.06, 0.86, -0.21), 0.004)], 5, pano), no_tronco);
        }
        Roupa::Casaco => {
            let ate = d.de(0.30, 0.52);
            let v = Verde::default().lencol(15, 8, roda(ate, 0.200, 0.325, 0.42, TAU - 0.42, 7), |u, v| if v > 0.92 || !(0.05..0.95).contains(&u) { barra } else { pano });
            m.poe(v, na_perna);
            // gola em pé e a fileira de botões
            let mut g = cinto(Verde::default(), &escuro).cano(&[(em(0.0, 1.52, 0.005), 0.150), (em(0.0, 1.60, 0.0), 0.118), (em(0.0, 1.655, -0.005), 0.128)], 9, pano);
            for k in 0..4 {
                g = g.bola(em(0.045, 1.42 - 0.085 * k as f32, 0.180), em(0.013, 0.013, 0.010), "f7bd6a");
            }
            m.poe(g, no_tronco);
        }
        Roupa::Poncho => {
            let bico = d.chance(0.5);
            let v = Verde::default().lencol(18, 7, |u, v| {
                let g = u * TAU;
                let r = 0.105 + 0.235 * (v * 1.35).min(1.0).powf(0.6);
                // na frente e atrás ele desce em bico
                let desce = if bico { 0.16 * g.cos().abs() } else { 0.03 };
                em(g.sin() * r, 1.585 - (0.40 + desce) * v * v.max(0.35), g.cos() * r * 0.80 + 0.01)
            }, |_, v| if v > 0.86 || (0.58..0.72).contains(&v) { barra } else { pano });
            m.poe(v.cano(&[(em(0.0, 1.55, 0.01), 0.128), (em(0.0, 1.60, 0.005), 0.112)], 9, barra), |_| so(1));
        }
        Roupa::Capa => {
            let ate = d.de(0.42, 0.70);
            let v = Verde::default().lencol(11, 9, |u, v| {
                let g = PI + (u - 0.5) * (2.7 + 0.2 * v);
                let y = 1.55 + (ate - 1.55) * v;
                let r = 0.15 + 0.10 * (v * 5.0).min(1.0) + 0.09 * v;
                volta(g, y, r * (1.0 + 0.05 * v * (u * 6.0 * PI).cos()))
            }, |_, v| if v > 0.92 { barra } else { pano });
            m.poe(v, |p| {
                // o alto é das costas; a barra vai só um pouco com as pernas
                let k = suave(1.25, 0.75, p.y);
                let coxa = k * 0.35 * suave(1.0, 0.5, p.y);
                let lado = suave(-0.13, 0.13, p.x);
                [(1, 1.0 - k), (3, k - coxa), (4, coxa * lado), (5, coxa * (1.0 - lado))]
            });
            m.poe(Verde::default().cano(&[(em(0.0, 1.50, 0.005), 0.175), (em(0.0, 1.575, 0.0), 0.125)], 10, pano).bola(em(0.0, 1.50, 0.155), em(0.026, 0.026, 0.014), "f7bd6a"), |_| so(1));
        }
    }
    if t.bolsa {
        // a alça cruza o peito e a bolsa bate no quadril
        let x = if d.chance(0.5) { 1.0 } else { -1.0 };
        let alca = [(em(x * 0.15, 1.555, 0.03), 0.014), (em(x * 0.06, 1.40, 0.185), 0.014), (em(-x * 0.12, 1.18, 0.175), 0.014), (em(-x * 0.215, 1.02, 0.06), 0.014)];
        let tras = [(em(x * 0.15, 1.555, 0.03), 0.014), (em(x * 0.05, 1.42, -0.135), 0.014), (em(-x * 0.12, 1.18, -0.125), 0.014), (em(-x * 0.215, 1.02, 0.0), 0.014)];
        m.poe(Verde::default().cano(&alca, 4, "5a3a2a").cano(&tras, 4, "5a3a2a"), no_tronco);
        m.poe(Verde::default().bola(em(-x * 0.245, 0.93, 0.02), em(0.050, 0.085, 0.080), "7e5638").bola(em(-x * 0.262, 0.965, 0.02), em(0.042, 0.050, 0.074), "5a3a2a"), |_| so(3));
    }
}

/// Tudo o que esta pessoa tem por cima do modelo, já no corpo dela.
fn monta(n: u32, vazio: bool) -> (Mesh, Vec<Presa>) {
    let (p, t) = (Pessoa::de(n), Traje::de(n));
    let mut d = Dado::novo(n as f32 + 0.5, 84);
    let cabelo = if t.grisalho { mescla(p.cor_cabelo(), "d6d0d4", 0.25) } else { p.cor_cabelo().into() };
    let mut m = Montagem::default();
    if !vazio {
        penteado(&mut m, &t, &cabelo, p.cor_pele(), &mut d);
        barba(&mut m, &t, &cabelo);
        chapeu(&mut m, &t);
    }
    roupa(&mut m, &t, &mut d);
    m.v.move_pontos(|q| molda(q, t.mulher, t.porte));
    (m.v.malha(), m.presas)
}

/// Só a roupa: ninguém dentro (`mudados.rs`).
#[derive(Component)]
pub struct Vazio;

/// A peça de cabelo e roupa de alguém.
#[derive(Component)]
struct Peca(Entity);

/// A malha que esta parte tinha no `.glb`, antes de ganhar o corpo de alguém.
#[derive(Component)]
struct Crua(Handle<Mesh>);

pub fn plugin(app: &mut App) {
    app.add_systems(Update, (veste, cintura).chain().after(crate::pano::roupa_do_heroi));
}

/// Chegou um corpo, ou outra pessoa no mesmo corpo: aperta a malha, troca a peça de cima e esconde o que ela não usa.
#[allow(clippy::type_complexity, clippy::too_many_arguments)]
fn veste(
    mut cmd: Commands,
    donos: Query<(Entity, &Veste, &Animador, &Corpo, Has<Heroi>, Has<Vazio>), Or<(Added<Animador>, Changed<Veste>)>>,
    partes: Query<(Entity, &GltfMaterialName, &Mesh3d, &SkinnedMesh, &ChildOf, Option<&Crua>)>,
    velhas: Query<(Entity, &Peca)>,
    pais: Query<&ChildOf>,
    mut onde: Query<&mut Transform>,
    mut malhas: ResMut<Assets<Mesh>>,
    mut mats: ResMut<Assets<Ser>>,
    mut feitas: Local<HashMap<(AssetId<Mesh>, bool, Porte), Handle<Mesh>>>,
    mut tecido: Local<[Option<Handle<Ser>>; 2]>,
) {
    for (dono, v, a, corpo, eu, vazio) in &donos {
        if v.0 >= crate::elfo::ELFO || corpo.arquivo != "heroi.glb" {
            continue;
        }
        velhas.iter().filter(|x| x.1.0 == dono).for_each(|x| cmd.entity(x.0).despawn());
        let t = Traje::de(v.0);
        if let Ok(mut r) = onde.get_mut(a.raiz) {
            r.scale = Vec3::splat(corpo.escala * t.alto);
        }
        let mut pele = None;
        for (e, nome, m, s, pai, crua) in partes.iter().filter(|x| pais.iter_ancestors(x.0).any(|p| p == dono)) {
            let nome = nome.0.as_str();
            let some = match nome {
                "cabelo" => true,
                "cabeca" | "maos" | "olho" | "pelo" => vazio,
                "casco" => !t.ombreira,
                "lenco" => !t.lenco,
                _ => false,
            };
            cmd.entity(e).insert(if some { Visibility::Hidden } else { Visibility::Inherited });
            if nome == "sarja" {
                pele = Some((s.clone(), pai.parent()));
            }
            if nome == "cabelo" {
                continue;
            }
            let original = crua.map_or(&m.0, |c| &c.0).clone();
            let h = feitas.entry((original.id(), t.mulher, t.porte)).or_insert_with(|| aperta(&original, &t, &mut malhas)).clone();
            cmd.entity(e).insert((Mesh3d(h), Crua(original)));
        }
        let Some((s, pai)) = pele else { continue };
        let (malha, presas) = monta(v.0, vazio);
        // o número de cada osso é o da lista do próprio modelo
        let osso = OSSOS.map(|n| a.osso(n).and_then(|o| s.joints.iter().position(|j| *j == o)).unwrap_or(0) as u16);
        let malha = malha
            .with_inserted_attribute(Mesh::ATTRIBUTE_JOINT_INDEX, VertexAttributeValues::Uint16x4(presas.iter().map(|p| p.map(|x| osso[x.0])).collect()))
            .with_inserted_attribute(Mesh::ATTRIBUTE_JOINT_WEIGHT, presas.iter().map(|p| p.map(|x| x.1)).collect::<Vec<_>>());
        let mat = tecido[eu as usize].get_or_insert_with(|| mats.add(crate::ser::veste(StandardMaterial { perceptual_roughness: 0.95, reflectance: 0.05, ..default() }, eu))).clone();
        cmd.spawn((Peca(dono), Mesh3d(malhas.add(malha)), MeshMaterial3d(mat), s, ChildOf(pai)));
    }
}

fn aperta(h: &Handle<Mesh>, t: &Traje, malhas: &mut Assets<Mesh>) -> Handle<Mesh> {
    if !t.mulher && t.porte == Porte::Medio {
        return h.clone();
    }
    let Some(mut m) = malhas.get(h).cloned() else { return h.clone() };
    if let Some(VertexAttributeValues::Float32x3(v)) = m.attribute_mut(Mesh::ATTRIBUTE_POSITION) {
        v.iter_mut().for_each(|p| *p = molda(Vec3::from(*p), t.mulher, t.porte).into());
    }
    malhas.add(m)
}

/// O pano solto da cintura é de quem usa: por baixo de saia ou casaco ele não aparece.
fn cintura(heroi: Query<&Veste, With<Heroi>>, mut panos: Query<(&Pano, &mut Visibility)>, mut de: Local<Option<(u32, bool)>>) {
    let Ok(v) = heroi.single() else { return };
    if de.is_none_or(|x| x.0 != v.0) {
        *de = Some((v.0, Traje::de(v.0).roupa == Roupa::Andarilho));
    }
    let usa = de.is_some_and(|x| x.1);
    for (_, mut o) in panos.iter_mut().filter(|x| x.0.vestido()) {
        o.set_if_neq(if usa { Visibility::Inherited } else { Visibility::Hidden });
    }
}

#[cfg(test)]
mod testes {
    use super::*;
    use std::collections::HashSet;

    #[test]
    fn tem_gente_de_todo_jeito() {
        let v: Vec<Traje> = (0..2000).map(Traje::de).collect();
        let mulheres = v.iter().filter(|t| t.mulher).count();
        assert!((800..1300).contains(&mulheres), "{mulheres} em 2000");
        assert_eq!(v.iter().map(|t| t.roupa).collect::<HashSet<_>>().len(), ROUPAS.len());
        assert_eq!(v.iter().map(|t| t.corte).collect::<HashSet<_>>().len(), 14);
        assert_eq!(v.iter().map(|t| t.cabeca).collect::<HashSet<_>>().len(), 8);
        // duas pessoas seguidas quase nunca têm a mesma silhueta
        let iguais = v.windows(2).filter(|p| (p[0].mulher, p[0].corte, p[0].roupa, p[0].cabeca) == (p[1].mulher, p[1].corte, p[1].roupa, p[1].cabeca)).count();
        assert!(iguais < 40, "{iguais}");
        assert!(v.iter().all(|t| !t.mulher || t.barba == Barba::Nenhuma));
    }

    #[test]
    fn todo_ponto_tem_dono() {
        for n in 0..300 {
            let (m, presas) = monta(n, false);
            assert_eq!(m.count_vertices(), presas.len());
            for p in presas {
                let soma: f32 = p.iter().map(|x| x.1).sum();
                assert!((soma - 1.0).abs() < 1e-4 && p.iter().all(|x| x.1 >= -1e-5 && x.0 < OSSOS.len()), "{p:?}");
            }
        }
    }

    #[test]
    fn o_corpo_muda_sem_rasgar() {
        for mulher in [false, true] {
            for porte in [Porte::Magro, Porte::Medio, Porte::Forte, Porte::Cheio] {
                for i in 0..4000 {
                    let p = em((i % 40) as f32 * 0.025 - 0.5, (i / 40) as f32 * 0.019, 0.08);
                    for q in [p + Vec3::X * 0.004, p + Vec3::Y * 0.004] {
                        let d = molda(p, mulher, porte).distance(molda(q, mulher, porte));
                        // no meio das pernas e no pescoço o modelo não tem malha: ali pode saltar
                        assert!(d < 0.02 || p.x.abs() < 0.03 || p.y > 1.60, "{p} {mulher} {porte:?} {d}");
                    }
                }
            }
        }
    }
}
