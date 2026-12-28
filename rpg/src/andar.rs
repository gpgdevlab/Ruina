//! Inventa um andar: salas, corredores, quem mora em cada uma e o que há para achar. A mesma semente dá sempre o mesmo andar, então
//! a partida guardada só precisa lembrar da semente e do que mudou.
//!
//! O último andar não é sorteado: é a nave, com as duas imagens grandes e o altar das velas. É para lá que todo mundo desce.
use std::collections::HashSet;

use bevy::prelude::*;

use crate::fauna::Especie;
use crate::mudados::Tipo as Mudado;
use crate::coisa::Catalogo;
use crate::mapa::{Mapa, Piso};
use crate::mobilia::{remedio, Enfeite};

/// Andares sorteados antes da nave.
pub const SORTEADOS: usize = 6;
/// lado da grade, em quadrados: é o teto do tamanho de um andar
const LADO: i32 = 62;
/// e até onde vai um andar comum. Só a rua comprida de uma vila passa daqui
const CABE: i32 = 52;

pub const LUGARES: [&str; 9] = ["Os Dormitórios", "As Cisternas", "As Fornalhas", "A Nave", "O Viveiro", "As Salinas", "A Vigília", "O Vão", "O Cais"];
pub const NAVE: usize = 3;
/// onde ficou a gente de Selvara
pub const VIVEIRO: usize = 4;
/// onde ficou a gente de Ossara
pub const SALINAS: usize = 5;
/// onde ficou a gente de Nocthera
pub const VIGILIA: usize = 6;
/// onde ficou a gente da Ruína
pub const VAO: usize = 7;
/// onde ficou a gente de Aureon
pub const CAIS: usize = 8;

/// De quem é um lugar: 0 Karvan, 1 Selvara, 2 Ossara, 3 Nocthera, 4 a Ruína, 5 Aureon.
pub fn casa(lugar: usize) -> usize {
    match lugar {
        VIVEIRO => 1,
        SALINAS => 2,
        VIGILIA => 3,
        VAO => 4,
        CAIS => 5,
        _ => 0,
    }
}

/// Os povos que uma vela abre: (velas acesas que é preciso haver, lugar deles, de onde são). Karvan está aberto desde o começo.
pub const POVOS: [(u32, usize, &str); 5] = [(1, VIVEIRO, "gente de Selvara"), (2, SALINAS, "gente de Ossara"), (3, VIGILIA, "gente de Nocthera"), (4, VAO, "gente da Ruína"), (5, CAIS, "gente de Aureon")];

/// Por onde passa uma descida: um lugar a cada dois andares. O primeiro é sempre de Karvan; os outros dois são sorteados entre os
/// povos abertos, e Karvan ocupa o que sobrar. Fica guardada na partida: povo novo só aparece na descida seguinte.
#[derive(serde::Serialize, serde::Deserialize, Clone, Copy, PartialEq, Debug)]
pub struct Rota(pub [usize; 3]);

impl Default for Rota {
    fn default() -> Self {
        Self([0, 1, 2])
    }
}

impl Rota {
    pub fn nova(semente: f32, acesas: u32) -> Self {
        let mut d = Dado::novo(semente, 991);
        let mut abertos: Vec<usize> = POVOS.iter().filter(|p| acesas >= p.0).map(|p| p.1).collect();
        let mut r = Self::default();
        // com dois povos ou mais, os dois lugares de baixo são deles; com um só, ele fica em um dos dois
        let mut vagas = vec![1, 2];
        while !abertos.is_empty() && !vagas.is_empty() {
            let v = vagas.swap_remove(d.entre(0, vagas.len() as i32 - 1) as usize);
            r.0[v] = abertos.swap_remove(d.entre(0, abertos.len() as i32 - 1) as usize);
        }
        r
    }
    /// A mesma descida, com o povo `k` (a contar de 1) no terceiro andar.
    pub fn com(mut self, k: usize) -> Self {
        if let Some(p) = POVOS.get(k.wrapping_sub(1)) {
            let onde = self.0.iter().position(|l| *l == p.1);
            let antes = std::mem::replace(&mut self.0[1], p.1);
            // um povo não mora em dois lugares
            onde.filter(|i| *i != 1).into_iter().for_each(|i| self.0[i] = antes);
        }
        self
    }
    /// Que lugar é o andar `n`.
    pub fn lugar(&self, n: usize) -> usize {
        if n >= SORTEADOS { NAVE } else { self.0[n * 3 / SORTEADOS].min(LUGARES.len() - 1) }
    }
}

/// Dado viciado de propósito: a mesma semente rola sempre os mesmos números.
pub struct Dado(u64);

impl Dado {
    pub fn novo(semente: f32, mais: u64) -> Self {
        let mut d = Self((semente.to_bits() as u64) << 20 ^ mais.wrapping_mul(0x9E37_79B9_7F4A_7C15));
        d.rola();
        d
    }
    fn rola(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let z = (self.0 ^ (self.0 >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        let z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }
    /// de 0 a 1
    pub fn f(&mut self) -> f32 {
        (self.rola() >> 40) as f32 / (1u64 << 24) as f32
    }
    pub fn de(&mut self, a: f32, b: f32) -> f32 {
        a + (b - a) * self.f()
    }
    /// de `a` até `b`, com os dois valendo
    pub fn entre(&mut self, a: i32, b: i32) -> i32 {
        a + (self.rola() % (b - a + 1) as u64) as i32
    }
    pub fn chance(&mut self, p: f32) -> bool {
        self.f() < p
    }
    pub fn um<'a, T>(&mut self, v: &'a [T]) -> &'a T {
        &v[self.rola() as usize % v.len()]
    }
}

/// Onde uma matilha dorme.
#[derive(Clone, Copy, PartialEq, Debug)]
pub struct Toca {
    pub onde: Vec3,
    pub quantos: usize,
}

/// Uma imagem de pé, à espera. `lugar.povo` diz de quem.
#[derive(Clone, Copy, PartialEq, Debug)]
pub struct Imagem {
    pub onde: Vec3,
    pub rosto: usize,
    /// 1 = a da nave
    pub tamanho: f32,
    /// é ela que guarda a descida
    pub guarda: bool,
    /// 0: de Vulkar; 1: de Elyndra; 2: de Aureth (os velhos dizem Duram)
    pub deusa: usize,
}

/// O que um morador faz da vida. Só o vigia e o jardineiro brigam, e só com motivo.
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Papel {
    Vigia,
    Jardineiro,
    Reza,
    Crianca,
}

#[derive(Clone, Copy, PartialEq, Debug)]
pub struct Morador {
    pub onde: Vec3,
    pub papel: Papel,
}

/// Um lugar para onde se olha: o que cada pessoa vê ali depende dela.
#[derive(Clone, Copy, PartialEq, Debug)]
pub struct Olhar {
    pub tema: usize,
    pub onde: Vec2,
    pub raio: f32,
}

/// Quem e o que está no andar quando se chega pela primeira vez.
#[derive(Resource, Clone, Default, Debug)]
pub struct Povo {
    /// de quem é a casa, como em `casa`
    pub casa: usize,
    pub coisas: Vec<(String, Vec2)>,
    pub felugens: Vec<Vec2>,
    pub tocas: Vec<Toca>,
    pub imagens: Vec<Imagem>,
    pub moradores: Vec<Morador>,
    /// onde há um Enraizado plantado
    pub raizes: Vec<Vec3>,
    /// onde há um Guardião de Sal de pé
    pub guardioes: Vec<Vec3>,
    /// onde há um Repetido
    pub repetidos: Vec<Vec3>,
    /// onde um Forjado guarda uma imagem de Vulkar
    pub forjados: Vec<Vec3>,
    /// onde há um Deslembrado
    pub deslembrados: Vec<Vec3>,
    /// onde há um Desviante, e se ele é dos que guardam a descida
    pub desviantes: Vec<(Vec3, bool)>,
    /// seres antigos que viraram outra coisa (`mudados.rs`)
    pub mudados: Vec<(Vec3, Mudado)>,
    /// bichos que não são de ninguém (`fauna.rs`)
    pub fauna: Vec<(Vec3, Especie)>,
    /// arcos que não fecham: quem entra por um sai pelo outro
    pub passagens: Vec<[Vec3; 2]>,
    /// o pedestal sem nada em cima
    pub vazio: Option<Vec3>,
    /// as luzes que alguém acende e apaga
    pub lamparinas: Vec<Vec2>,
    pub olhares: Vec<Olhar>,
    /// poças que já estavam lá: (substância, litros, onde, raio)
    pub pocas: Vec<(&'static str, f32, Vec2, f32)>,
    /// onde pode estar quem veio antes
    pub rastros: Vec<Vec3>,
    /// três coisas aos pés da imagem que guarda a descida: quem leva, leva uma
    pub oferendas: Vec<(String, Vec3)>,
    /// móveis: (id, onde, giro)
    pub mobilia: Vec<(String, Vec2, f32)>,
    /// o que não sai do lugar: (qual, onde, giro)
    pub enfeites: Vec<(Enfeite, Vec3, f32)>,
}

impl Povo {
    /// Onde ficam os pedestais e o raio de cada um.
    pub fn pedestais(&self) -> impl Iterator<Item = [f32; 3]> + '_ {
        self.oferendas.iter().map(|(_, p)| [p.x, p.z, 0.44]).chain(self.vazio.iter().map(|p| [p.x, p.z, 0.50]))
    }
}

pub struct Andar {
    pub mapa: Mapa,
    pub povo: Povo,
}

#[derive(Clone, Copy, PartialEq, Debug)]
enum Uso {
    Entrada,
    Matilha,
    Bando,
    /// casa de Karvan: os móveis ficaram, e quem morava não
    Morada,
    /// o meio de uma vila: todas as casas dão para ela
    Rua,
    Imagens,
    Deposito,
    /// a imagem que guarda a descida
    Guarda,
}

#[derive(Clone, Debug)]
struct Sala {
    canto: IVec2,
    tam: IVec2,
    liga: Vec<usize>,
    uso: Uso,
}

impl Sala {
    fn nova(canto: IVec2, tam: IVec2) -> Self {
        Self { canto, tam, liga: vec![], uso: Uso::Deposito }
    }
    fn fim(&self) -> IVec2 {
        self.canto + self.tam
    }
    /// Sobra espaço para parede entre as duas? Uma embaixo da outra precisam de mais: a parede da frente não pode tapar a de trás.
    fn cabe_com(&self, o: &Self) -> bool {
        let folga = IVec2::new(2, 4);
        self.canto.x >= o.fim().x + folga.x || o.canto.x >= self.fim().x + folga.x || self.canto.y >= o.fim().y + folga.y || o.canto.y >= self.fim().y + folga.y
    }
}

impl Andar {
    pub fn de(semente: f32, n: usize, rota: Rota, cat: &Catalogo) -> Self {
        if n >= SORTEADOS {
            return Self::nave(cat);
        }
        // de vez em quando a planta sai apertada demais: tenta de novo com o dado seguinte
        (0..64).find_map(|k| Self::sorteia(&mut Dado::novo(semente, n as u64 * 64 + k), n, rota.lugar(n))).unwrap_or_else(|| Self::nave(cat))
    }

    fn sorteia(d: &mut Dado, n: usize, lugar: usize) -> Option<Self> {
        let quantas = 6 + n.min(4) / 2;
        // onde todo mundo dorme é onde mais se acha uma rua de casas
        let em_vila = d.chance(if lugar == 0 { 0.55 } else { 0.30 });
        let mut salas = if em_vila { vila(d) } else { planta(d, quantas)? };
        let mut m = Mapa { nx: LADO as usize, nz: LADO as usize, cel: vec![Piso::Vazio; (LADO * LADO) as usize], lugar, ..default() };
        cava(d, &mut m, &salas, lugar);
        if em_vila {
            usos_da_vila(d, &mut salas, n, casa(lugar));
        } else {
            usos(d, &mut salas, n, casa(lugar));
        }
        corta(&mut m, &mut salas);
        cerca(&mut m);
        m.salas = salas.iter().map(|s| (s.canto, s.tam)).collect();
        m.entrada = m.meio(0) + Vec3::Z * 0.5;
        let povo = povoa(d, &mut m, &salas, n);
        Some(Self { mapa: m, povo })
    }

    /// A nave: a única que alguém desenhou à mão.
    pub fn nave(cat: &Catalogo) -> Self {
        #[derive(serde::Deserialize)]
        struct Templo {
            z0: f32,
            z1: f32,
            obstaculos: Vec<[f32; 3]>,
            luzes: Vec<[f32; 4]>,
        }
        let t: Templo = serde_json::from_str(include_str!("../assets/templo.json")).expect("templo.json inválido");
        let (nx, nz) = (18, (t.z1.round() - t.z0.round()) as i32 + 8);
        let origem = Vec2::new(-9.0, t.z0.round() - 4.0);
        let piso = |x: i32, z: i32| match (x, z) {
            _ if !(3..15).contains(&x) || !(4..nz - 4).contains(&z) => Piso::Vazio,
            (7..=10, _) => Piso::Canal,
            _ => Piso::Chao,
        };
        let cel = (0..nz).flat_map(|z| (0..nx).map(move |x| piso(x, z))).collect();
        let mut m = Mapa { nx: nx as usize, nz: nz as usize, origem, cel, luzes: t.luzes.into_iter().filter(|l| l[3] > 0.9).collect(), lugar: 3, ..default() };
        m.obstaculos = t.obstaculos.into_iter().filter(|o| o[1] > t.z0).collect();
        cerca(&mut m);
        m.salas = vec![(IVec2::new(3, 4), IVec2::new(12, nz - 8))];
        m.entrada = Vec3::new(0.0, 0.0, t.z1 - 3.0);
        m.bandeiras = [-4.0, 4.0].map(|x| [x, 2.0, t.z0.round() + 0.02, 0.9, 1.5]).to_vec();
        let olhar = |tema, x, z, raio| Olhar { tema, onde: Vec2::new(x, z), raio };
        let povo = Povo {
            coisas: cat.no_templo.iter().map(|(id, x, z)| (id.clone(), Vec2::new(*x, *z))).collect(),
            felugens: [(3.0, 11.6), (3.7, 11.0), (2.3, 10.9), (-3.4, 1.9), (-2.9, 1.2), (3.3, -10.9), (3.9, -11.7)].map(Vec2::from).to_vec(),
            tocas: vec![Toca { onde: Vec3::new(-3.5, 0.0, -9.0), quantos: 3 }],
            imagens: [(1.4, -3.0), (-1.6, -14.5)].into_iter().enumerate().map(|(rosto, (x, z))| Imagem { onde: Vec3::new(x, 0.0, z), rosto, tamanho: 1.0, guarda: false, deusa: 0 }).collect(),
            olhares: vec![olhar(0, -4.0, -22.6, 1.6), olhar(1, -5.6, 6.4, 2.4), olhar(2, -2.75, -4.5, 1.7), olhar(3, 0.0, -10.0, 2.0), olhar(4, 3.6, -22.0, 1.7), olhar(5, 0.0, -21.6, 2.0)],
            rastros: vec![Vec3::new(-4.6, 0.0, -13.2), Vec3::new(4.8, 0.0, 9.6), Vec3::new(-4.4, 0.0, 4.4)],
            ..default()
        };
        Self { mapa: m, povo }
    }
}

/// Espalha as salas e liga cada uma numa que já existe. `None` se não couberam todas.
fn planta(d: &mut Dado, quantas: usize) -> Option<Vec<Sala>> {
    let tam = IVec2::new(d.entre(7, 9), d.entre(6, 7));
    let mut salas = vec![Sala::nova(IVec2::new(d.entre(12, CABE - 22), d.entre(16, CABE - 14)), tam)];
    for _ in 0..500 {
        if salas.len() == quantas - 1 {
            break;
        }
        // quase sempre a partir da mais nova: dá um caminho comprido com uns galhos, em vez de um monte de portas numa sala só
        let de = if d.chance(0.6) { salas.len() - 1 } else { d.entre(0, salas.len() as i32 - 1) as usize };
        let tam = IVec2::new(d.entre(8, 13), d.entre(7, 10));
        encaixa(d, &mut salas, de, tam);
    }
    if salas.len() < quantas - 1 {
        return None;
    }
    // a sala da imagem é a última, presa à que ficou mais longe da entrada
    let mut longe: Vec<(usize, usize)> = distancias(&salas).into_iter().enumerate().map(|(i, x)| (x, i)).collect();
    longe.sort_by(|a, b| b.cmp(a));
    let guarda = IVec2::new(13, 11);
    longe.iter().take(3).filter(|x| x.0 >= 2).find(|x| (0..24).any(|_| encaixa(d, &mut salas, x.1, guarda)))?;
    // uma volta ou duas: sem isso, toda sala sem saída é um caminho que se anda duas vezes
    let fim = salas.len() - 1;
    let mut voltas = 0;
    for a in 0..fim {
        for b in a + 1..fim {
            if voltas < 2 && !salas[a].liga.contains(&b) && corredor(&salas, a, b).is_some_and(|c| c.1.max_element() <= 7) && d.chance(0.7) {
                salas[a].liga.push(b);
                salas[b].liga.push(a);
                voltas += 1;
            }
        }
    }
    Some(salas)
}

/// Uma rua comprida, com casas dos dois lados. Entra-se por baixo, e quem guarda a descida mora no fim dela.
fn vila(d: &mut Dado) -> Vec<Sala> {
    let por_lado = if d.chance(0.5) { [3, 2] } else { [2, 3] };
    let (larga, comp) = (d.entre(6, 8), 27);
    let rua = Sala::nova(IVec2::new(LADO / 2 - larga / 2, 3 + 11 + 4), IVec2::new(larga, comp));
    let t = IVec2::new(d.entre(7, 9), 6);
    let mut salas = vec![Sala::nova(IVec2::new(LADO / 2 - t.x / 2 + d.entre(-1, 1), rua.fim().y + 4), t), rua.clone()];
    for (lado, quantas) in por_lado.into_iter().enumerate() {
        // com duas de um lado só, sobra um vão entre elas: é onde a rua respira
        let passo = comp / quantas;
        for k in 0..quantas {
            let t = IVec2::new(d.entre(8, 10), d.entre(5, 7).min(passo - 4));
            let y = rua.canto.y + k * passo + d.entre(0, passo - 4 - t.y);
            let x = if lado == 0 { rua.canto.x - 3 - t.x } else { rua.fim().x + 3 };
            salas.push(Sala::nova(IVec2::new(x, y), t));
        }
    }
    let guarda = IVec2::new(13, 11);
    salas.push(Sala::nova(IVec2::new(LADO / 2 - 7 + d.entre(-1, 1), rua.canto.y - 4 - guarda.y), guarda));
    for i in (0..salas.len()).filter(|i| *i != 1) {
        salas[i].liga.push(1);
        salas[1].liga.push(i);
    }
    salas
}

/// Tenta pôr uma sala nova encostada (com corredor) na sala `de`.
fn encaixa(d: &mut Dado, salas: &mut Vec<Sala>, de: usize, tam: IVec2) -> bool {
    let o = salas[de].clone();
    let lado = d.entre(0, 3);
    // o quanto as duas se cruzam: o corredor precisa de três quadrados em comum
    let solto = |d: &mut Dado, a: i32, b: i32, t: i32| d.entre(a - t + 4, b - 4);
    let canto = match lado {
        0 | 1 => {
            let y = solto(d, o.canto.y, o.fim().y, tam.y);
            IVec2::new(if lado == 0 { o.fim().x + d.entre(3, 4) } else { o.canto.x - tam.x - d.entre(3, 4) }, y)
        }
        _ => {
            let x = solto(d, o.canto.x, o.fim().x, tam.x);
            IVec2::new(x, if lado == 2 { o.fim().y + d.entre(4, 5) } else { o.canto.y - tam.y - d.entre(4, 5) })
        }
    };
    let nova = Sala::nova(canto, tam);
    let i = salas.len();
    if canto.min_element() < 3 || nova.fim().max_element() > CABE - 3 || !salas.iter().all(|s| s.cabe_com(&nova)) {
        return false;
    }
    salas.push(nova);
    if corredor(salas, de, i).is_none() {
        salas.pop();
        return false;
    }
    salas[de].liga.push(i);
    salas[i].liga.push(de);
    true
}

/// O corredor reto entre duas salas, se nenhuma outra estiver no caminho: (canto, tamanho).
fn corredor(salas: &[Sala], a: usize, b: usize) -> Option<(IVec2, IVec2)> {
    let (p, q) = (&salas[a], &salas[b]);
    let comum = |e: usize| (p.canto[e].max(q.canto[e]), p.fim()[e].min(q.fim()[e]));
    let vao = |e: usize| (p.fim()[e].min(q.fim()[e]), p.canto[e].max(q.canto[e]));
    let mut c = None;
    for (e, o) in [(0, 1), (1, 0)] {
        let ((i, f), (v0, v1)) = (comum(e), vao(o));
        // três de largura, longe das quinas
        if f - i >= 4 && v1 > v0 {
            let mut canto = IVec2::ZERO;
            let mut tam = IVec2::ZERO;
            (canto[e], canto[o]) = ((i + f) / 2 - 1, v0);
            (tam[e], tam[o]) = (if f - i >= 6 { 3 } else { 2 }, v1 - v0);
            c = Some((canto, tam));
        }
    }
    let c = c?;
    let eu = Sala::nova(c.0, c.1);
    let livre = salas.iter().enumerate().all(|(i, s)| i == a || i == b || eu.cabe_com(s));
    livre.then_some(c)
}

/// Quantas portas da entrada até cada sala.
fn distancias(salas: &[Sala]) -> Vec<usize> {
    let mut v = vec![usize::MAX; salas.len()];
    let mut fila = std::collections::VecDeque::from([0]);
    v[0] = 0;
    while let Some(i) = fila.pop_front() {
        for &j in &salas[i].liga {
            if v[j] == usize::MAX {
                v[j] = v[i] + 1;
                fila.push_back(j);
            }
        }
    }
    v
}

/// Abre o chão das salas e dos corredores.
fn cava(d: &mut Dado, m: &mut Mapa, salas: &[Sala], lugar: usize) {
    let mut poe = |c: IVec2, p: Piso| m.cel[(c.y * LADO + c.x) as usize] = p;
    for (i, s) in salas.iter().enumerate() {
        // quinas cortadas em algumas: sala toda quadrada cansa
        let corte = if s.tam.min_element() >= 8 && d.chance(0.45) { d.entre(1, 2) } else { 0 };
        // o canal nunca passa na sala da entrada, e nas fornalhas passa em quase toda
        let canal = i > 0 && d.chance([0.30, 0.0, 0.75, 0.0, 0.80, 0.0, 0.0, 0.0, 0.0][lugar]);
        let vala = if lugar == VIVEIRO { Piso::Rego } else { Piso::Canal };
        let deitado = d.chance(0.5);
        let meio = s.tam / 2 + IVec2::new(d.entre(-1, 0), d.entre(-1, 0));
        for z in 0..s.tam.y {
            for x in 0..s.tam.x {
                let quina = x.min(s.tam.x - 1 - x) + z.min(s.tam.y - 1 - z);
                if quina < corte {
                    continue;
                }
                let no_canal = canal && if deitado { (0..2).contains(&(z - meio.y)) } else { (0..2).contains(&(x - meio.x)) };
                poe(s.canto + IVec2::new(x, z), if no_canal { vala } else { Piso::Chao });
            }
        }
    }
    for a in 0..salas.len() {
        for &b in salas[a].liga.iter().filter(|b| **b > a) {
            let Some((c, t)) = corredor(salas, a, b) else { continue };
            // entra um quadrado em cada sala, para a quina cortada não fechar a porta
            let deitado = salas[a].canto.x >= salas[b].fim().x || salas[b].canto.x >= salas[a].fim().x;
            let mais = if deitado { IVec2::X } else { IVec2::Y } * 2;
            for z in -mais.y..t.y + mais.y {
                for x in -mais.x..t.x + mais.x {
                    let q = c + IVec2::new(x, z);
                    if m.piso(q) == Piso::Vazio {
                        m.cel[(q.y * LADO + q.x) as usize] = Piso::Chao;
                    }
                }
            }
        }
    }
}

/// Decide para que serve cada sala. Quanto mais fundo, mais gente ruim.
fn usos(d: &mut Dado, salas: &mut [Sala], n: usize, casa: usize) {
    let fim = salas.len() - 1;
    let longe = distancias(salas);
    salas[0].uso = Uso::Entrada;
    salas[fim].uso = Uso::Guarda;
    let mut resto: Vec<usize> = (1..fim).collect();
    // sala sem saída é onde se guardam coisas: ir até lá tem que valer a pena
    resto.sort_by_key(|i| (salas[*i].liga.len() > 1, std::cmp::Reverse(longe[*i])));
    let deposito = resto.remove(0);
    salas[deposito].uso = Uso::Deposito;
    let mut pilha = vec![Uso::Matilha, Uso::Bando];
    if casa == 0 {
        pilha.push(Uso::Morada);
    }
    if n >= 1 {
        pilha.push(Uso::Imagens);
    }
    if n >= 2 {
        pilha.push(Uso::Matilha);
    }
    while pilha.len() < resto.len() {
        pilha.push(*d.um(&[Uso::Bando, Uso::Matilha, Uso::Imagens, Uso::Deposito]));
    }
    for (k, i) in resto.into_iter().enumerate() {
        // na primeira porta do primeiro andar, ninguém ataca
        let manso = n == 0 && longe[i] == 1;
        let uso = pilha.swap_remove(d.entre(0, pilha.len() as i32 - 1) as usize);
        salas[i].uso = if manso && matches!(uso, Uso::Matilha | Uso::Imagens) && k > 0 { Uso::Bando } else { uso };
    }
    // em algum lugar as pessoas dormiam
    if casa == 0 && !salas.iter().any(|s| s.uso == Uso::Morada) {
        let troca = [Uso::Bando, Uso::Imagens, Uso::Matilha].into_iter().find_map(|u| {
            let v: Vec<usize> = (1..fim).filter(|i| *i != deposito && salas[*i].uso == u).collect();
            // a única matilha do andar não sai
            (u != Uso::Matilha || v.len() > 1).then(|| v.first().copied()).flatten()
        });
        troca.into_iter().for_each(|i| salas[i].uso = Uso::Morada);
    }
    // se o sossego do começo tirou a única matilha, ela vai para a sala mais funda
    if !salas.iter().any(|s| s.uso == Uso::Matilha) {
        let i = (1..fim).filter(|i| *i != deposito).max_by_key(|i| longe[*i]).unwrap_or(deposito);
        salas[i].uso = Uso::Matilha;
    }
}

/// Numa vila, quase toda porta é de casa. O bicho entrou por uma delas.
fn usos_da_vila(d: &mut Dado, salas: &mut [Sala], n: usize, casa: usize) {
    let fim = salas.len() - 1;
    (salas[0].uso, salas[1].uso, salas[fim].uso) = (Uso::Entrada, Uso::Rua, Uso::Guarda);
    let lar = if casa == 0 { Uso::Morada } else { Uso::Bando };
    let mut pilha = vec![Uso::Matilha, lar, lar, Uso::Deposito, if n >= 1 { Uso::Imagens } else { lar }];
    // a matilha fica numa das casas do fundo, longe de quem acabou de chegar
    let fundo: Vec<usize> = (2..fim).filter(|i| salas[*i].fim().y < salas[1].fim().y - 9).collect();
    let bicho = *d.um(&fundo);
    salas[bicho].uso = pilha.swap_remove(0);
    for i in (2..fim).filter(|i| *i != bicho) {
        salas[i].uso = pilha.swap_remove(d.entre(0, pilha.len() as i32 - 1) as usize);
    }
}

/// Tira o que sobra em volta: grade menor, conta menor.
fn corta(m: &mut Mapa, salas: &mut [Sala]) {
    let (mut a, mut b) = (IVec2::MAX, IVec2::MIN);
    for (i, _) in m.cel.iter().enumerate().filter(|c| *c.1 != Piso::Vazio) {
        let c = IVec2::new(i as i32 % LADO, i as i32 / LADO);
        (a, b) = (a.min(c), b.max(c));
    }
    (a, b) = (a - 2, b + 3);
    let t = b - a;
    m.cel = (0..t.y).flat_map(|z| (0..t.x).map(move |x| a + IVec2::new(x, z))).map(|c| m.piso(c)).collect();
    (m.nx, m.nz) = (t.x as usize, t.y as usize);
    m.origem = -(t.as_vec2() / 2.0).floor();
    salas.iter_mut().for_each(|s| s.canto -= a);
}

/// Põe parede em volta de tudo que se pisa.
fn cerca(m: &mut Mapa) {
    let antes = m.clone();
    for z in 0..m.nz as i32 {
        for x in 0..m.nx as i32 {
            let c = IVec2::new(x, z);
            let perto = (-1..=1).any(|a| (-1..=1).any(|b| antes.anda(c + IVec2::new(a, b))));
            if antes.piso(c) == Piso::Vazio && perto {
                m.cel[(z * m.nx as i32 + x) as usize] = Piso::Parede;
            }
        }
    }
}

/// Escolhe lugares numa sala sem pôr duas coisas no mesmo canto nem tapar uma porta.
struct Lugares<'a> {
    m: &'a Mapa,
    s: &'a Sala,
    ja: &'a mut HashSet<IVec2>,
    /// nada nasce encostado em fogareiro: caixote pegaria fogo antes de alguém chegar
    fogo: Vec<IVec2>,
}

impl Lugares<'_> {
    fn livre(&self, c: IVec2) -> bool {
        // porta: quadrado de fora da sala onde se anda
        let porta = (-2..=2).any(|a| (-2..=2).any(|b| {
            let q = c + IVec2::new(a, b);
            let fora = q.x < self.s.canto.x || q.y < self.s.canto.y || q.x >= self.s.fim().x || q.y >= self.s.fim().y;
            fora && self.m.anda(q)
        }));
        self.m.piso(c) == Piso::Chao && !self.ja.contains(&c) && !porta && !self.fogo.iter().any(|f| (*f - c).abs().max_element() < 2)
    }
    /// `canto`: encostado na parede. Senão, longe dela.
    fn acha(&mut self, d: &mut Dado, canto: bool) -> Option<Vec2> {
        for _ in 0..60 {
            let c = self.s.canto + IVec2::new(d.entre(0, self.s.tam.x - 1), d.entre(0, self.s.tam.y - 1));
            let na_beira = [IVec2::X, IVec2::NEG_X, IVec2::Y, IVec2::NEG_Y].iter().any(|v| !self.m.anda(c + *v));
            if na_beira == canto && self.livre(c) {
                self.ja.insert(c);
                let p = self.m.centro(c);
                return Some(p.xz() + Vec2::new(d.f() - 0.5, d.f() - 0.5) * 0.3);
            }
        }
        None
    }
}

/// Os móveis de uma casa. Cama, estante e fogão ficam com as costas na parede do fundo, que é a que se vê; a mesa, onde der.
fn mobilia(l: &mut Lugares, d: &mut Dado, casa: usize, camas: usize, p: (&mut Vec<(String, Vec2, f32)>, &mut Vec<(Enfeite, Vec3, f32)>)) {
    let (moveis, enfeites) = p;
    let norte = l.s.canto.y;
    // sem cama e sem fogão não é casa: esses escolhem primeiro
    let mut fila = if d.chance(0.5) { vec!["cama", "fogao"] } else { vec!["fogao", "cama"] };
    fila.extend(if d.chance(0.5) { ["estante", "bau"] } else { ["bau", "estante"] });
    fila.extend((1..camas).map(|_| "cama"));
    let mut xs: Vec<i32> = (l.s.canto.x..l.s.fim().x).collect();
    if d.chance(0.5) {
        xs.reverse();
    }
    let mut parede_livre = vec![];
    for x in xs {
        let c = IVec2::new(x, norte);
        if !l.livre(c) || l.m.piso(c - IVec2::Y) != Piso::Parede {
            continue;
        }
        // nem sempre um colado no outro
        let vaga = fila.iter().position(|f| *f != "cama" || l.livre(c + IVec2::Y));
        let Some(i) = vaga.filter(|_| d.chance(0.82)) else {
            parede_livre.push(c);
            continue;
        };
        let id = fila.remove(i);
        let fundo = match id { "cama" => 0.97, "fogao" => 0.36, "bau" => 0.27, _ => 0.20 };
        l.ja.insert(c);
        if id == "cama" {
            l.ja.insert(c + IVec2::Y);
        }
        let q = l.m.centro(c).xz() + Vec2::new(0.0, fundo - 0.5);
        moveis.push((id.into(), q, 0.0));
        if matches!(id, "cama" | "bau") {
            parede_livre.push(c);
        }
    }
    // o que não coube no fundo vai para outra beira; o resto fica sem
    for id in ["bau", "fogao"].into_iter().filter(|id| fila.contains(id)) {
        moveis.extend(l.acha(d, true).map(|q| (id.into(), q.floor() + 0.5, 0.0)));
    }
    for c in parede_livre {
        let e = match d.entre(0, 3) { 0 | 1 => Enfeite::Quadro, 2 => Enfeite::Janela(d.chance(0.7)), _ => continue };
        enfeites.push((e, l.m.centro(c) - Vec3::Z * 0.5, 0.0));
    }
    // a mesa precisa de lugar em volta
    for _ in 0..12 {
        let Some(q) = l.acha(d, false) else { break };
        let c = l.m.quadrado(Vec3::new(q.x, 0.0, q.y));
        let volta = || (-1..=1).flat_map(|x| (-1..=1).map(move |z| IVec2::new(x, z)));
        if volta().any(|v| v != IVec2::ZERO && !l.livre(c + v)) {
            continue;
        }
        let q = l.m.centro(c).xz();
        moveis.push(("mesa".into(), q, 0.0));
        for (x, z) in [(-0.30, 0.68), (0.34, -0.68), (0.32, 0.72)] {
            if d.chance(0.7) {
                moveis.push(("banco".into(), q + Vec2::new(x, z), d.de(0.0, 3.0)));
            }
        }
        enfeites.push((Enfeite::Tapete(1.35, 0.95), Vec3::new(q.x, 0.0, q.y), 0.0));
        volta().for_each(|v| _ = l.ja.insert(c + v));
        break;
    }
    if casa != 4 {
        moveis.extend(l.acha(d, true).map(|q| ("jarro".into(), q, 0.0)));
    }
}

/// Um poço, roupa no varal, e banco para ver quem passa. As casas têm capacho.
fn rua(l: &mut Lugares, d: &mut Dado, salas: &[Sala], obstaculos: &mut Vec<[f32; 3]>, p: (&mut Vec<(String, Vec2, f32)>, &mut Vec<(Enfeite, Vec3, f32)>)) {
    let (moveis, enfeites) = p;
    let meio = l.s.canto + l.s.tam / 2;
    for _ in 0..20 {
        let c = IVec2::new(meio.x, meio.y + d.entre(-6, 6));
        // dá para passar dos dois lados, e ninguém dá de cara com ele saindo de casa
        if l.livre(c) && (-1..=1).all(|x| (-1..=1).all(|z| l.m.piso(c + IVec2::new(x, z)) == Piso::Chao)) {
            let q = l.m.centro(c);
            obstaculos.push([q.x, q.z, POCO]);
            enfeites.push((Enfeite::Poco(POCO), q, 0.0));
            (-1..=1).for_each(|x| (-1..=1).for_each(|z| _ = l.ja.insert(c + IVec2::new(x, z))));
            break;
        }
    }
    for i in l.s.liga.iter().filter(|i| **i > 1 && **i < salas.len() - 1) {
        let casa = &salas[*i];
        let Some((c, t)) = corredor(salas, 1, *i) else { continue };
        let oeste = casa.canto.x < l.s.canto.x;
        let porta = l.m.origem + c.as_vec2() + Vec2::new(if oeste { t.x as f32 + 0.35 } else { -0.35 }, t.y as f32 * 0.5);
        enfeites.push((Enfeite::Batente, Vec3::new(porta.x, 0.0, porta.y), std::f32::consts::FRAC_PI_2));
    }
    // varal encostado de um lado, com uma ponta na parede
    for _ in 0..3 {
        for _ in 0..20 {
            let oeste = d.chance(0.5);
            let c = IVec2::new(if oeste { l.s.canto.x } else { l.s.fim().x - 3 }, l.s.canto.y + d.entre(2, l.s.tam.y - 3));
            let todos = [0, 1, 2].map(|x| c + IVec2::X * x);
            if todos.iter().all(|c| l.livre(*c)) {
                let q = l.m.centro(todos[1]);
                enfeites.push((Enfeite::Varal(2.5), q, 0.0));
                obstaculos.extend([-1.25, 1.25].map(|x| [q.x + x, q.z, 0.08]));
                todos.iter().for_each(|c| _ = l.ja.insert(*c));
                break;
            }
        }
    }
    for id in ["banco", "banco", "jarro", "banco"] {
        moveis.extend(l.acha(d, true).map(|q| (id.into(), q, 0.0)));
    }
}

/// Comida para dividir e água para o que é verde.
fn coisas_da_casa(l: &mut Lugares, d: &mut Dado, deixa: &mut impl FnMut(&mut Lugares, &mut Dado, &str, bool)) {
    for id in ["marmita", "moringa", "moringa"] {
        deixa(l, d, id, true);
    }
}

/// raio do pé de uma lamparina: é por ele que `cena.rs` sabe que não é coluna
pub const LAMPARINA: f32 = 0.22;

/// raio do poço: também é por ele que se sabe que não é coluna
pub const POCO: f32 = 0.78;

const OUTROS: [&str; 5] = ["garrafa", "moringa", "botija", "caixote", "caixote"];

fn povoa(d: &mut Dado, m: &mut Mapa, salas: &[Sala], n: usize) -> Povo {
    let mut p = Povo::default();
    let mut ja = HashSet::new();
    let lugar = m.lugar;
    let casa = casa(lugar);
    let verde = casa == 1;
    p.casa = casa;
    let (mut luzes, mut obstaculos, mut bandeiras) = (vec![], vec![], vec![]);
    let mapa = m.clone();
    for (i, s) in salas.iter().enumerate() {
        let meio = mapa.meio(i);
        let mut l = Lugares { m: &mapa, s, ja: &mut ja, fogo: vec![] };
        // pilares: quebram a linha de quem investe, e é neles que fica o fogo
        // no viveiro só há fogo na entrada, no depósito e um na sala da imagem: quem mora num lugar de madeira tem medo dele
        // na vigília também, mas por outro motivo: lá quem ilumina é lamparina, e lamparina se apaga
        // no vão, um fogo por sala: o resto da luz também foi embora
        let mut brasas = if casa == 4 && !matches!(s.uso, Uso::Entrada | Uso::Deposito) { 1 } else if !(verde || casa == 3) || matches!(s.uso, Uso::Entrada | Uso::Deposito) { 9 } else { (verde && s.uso == Uso::Guarda) as usize };
        let mut lamparinas = vec![];
        let mut fogo = |obstaculos: &mut Vec<[f32; 3]>, q: Vec2| {
            if casa == 3 && brasas == 0 {
                obstaculos.push([q.x, q.y, LAMPARINA]);
                lamparinas.push(q);
                return;
            }
            obstaculos.push([q.x, q.y, 0.42]);
            if casa == 4 && brasas == 0 {
                return;
            }
            luzes.push([q.x, 1.25, q.y, if brasas > 0 { 1.0 } else { 0.5 }]);
            brasas = brasas.saturating_sub(1);
        };
        let recuo = (s.tam - 1).as_vec2() * 0.5 - 1.5;
        let mut pilares: Vec<Vec2> = vec![];
        if s.tam.x >= 9 && s.tam.y >= 8 && !matches!(s.uso, Uso::Morada | Uso::Rua) && d.chance(0.65) || s.uso == Uso::Guarda {
            pilares = [(-1.0, -1.0), (1.0, -1.0), (-1.0, 1.0), (1.0, 1.0)].iter().map(|v| (meio.xz() + Vec2::from(*v) * recuo).floor() + 0.5).collect();
            pilares.retain(|q| l.livre(mapa.quadrado(Vec3::new(q.x, 0.0, q.y))));
        }
        let mut faltam = if matches!(s.uso, Uso::Guarda | Uso::Rua) { 4 } else { 2 };
        for (k, q) in pilares.iter().enumerate() {
            l.ja.insert(mapa.quadrado(Vec3::new(q.x, 0.0, q.y)));
            // um sim, um não, cruzado: a sala fica com um lado claro e outro escuro
            if s.uso == Uso::Guarda || k == 0 || k == 3 {
                fogo(&mut obstaculos, *q);
                faltam -= 1;
            } else {
                obstaculos.push([q.x, q.y, 0.42]);
            }
        }
        for _ in 0..faltam.max(if pilares.is_empty() { 1 } else { 0 }) {
            if let Some(q) = l.acha(d, true) {
                fogo(&mut obstaculos, q.floor() + 0.5);
            }
        }
        l.fogo = luzes.iter().map(|f: &[f32; 4]| Vec2::new(f[0], f[2])).chain(lamparinas.iter().copied()).map(|q| mapa.quadrado(Vec3::new(q.x, 0.0, q.y))).collect();
        p.lamparinas.extend(lamparinas);
        // bandeira na parede do fundo, longe das portas
        for x in (s.canto.x + 1..s.fim().x - 1).step_by(3) {
            let c = IVec2::new(x, s.canto.y);
            let longe_do_fogo = l.fogo.iter().all(|f| (*f - c).abs().max_element() > 2);
            if casa == 0 && d.chance(0.5) && longe_do_fogo && mapa.anda(c) && mapa.piso(c - IVec2::Y) == Piso::Parede && mapa.piso(c + IVec2::X - IVec2::Y) == Piso::Parede && mapa.piso(c - IVec2::X - IVec2::Y) == Piso::Parede {
                let q = mapa.centro(c);
                bandeiras.push([q.x, 2.0, q.z - 0.5 + 0.02, 0.9, 1.5]);
            }
        }
        // primeiro o que é grande: o resto se ajeita em volta
        match s.uso {
            Uso::Morada => {
                let camas = 1 + d.entre(0, 1) as usize;
                mobilia(&mut l, d, casa, camas, (&mut p.mobilia, &mut p.enfeites));
            }
            Uso::Bando if casa > 0 => mobilia(&mut l, d, casa, 2, (&mut p.mobilia, &mut p.enfeites)),
            Uso::Rua => rua(&mut l, d, salas, &mut obstaculos, (&mut p.mobilia, &mut p.enfeites)),
            _ => {}
        }
        let coisas = &mut p.coisas;
        let mut deixa = |l: &mut Lugares, d: &mut Dado, id: &str, canto: bool| {
            if let Some(q) = l.acha(d, canto) {
                coisas.push((id.into(), q));
                // às vezes, empilhados
                if id == "caixote" && d.chance(0.35) {
                    coisas.push((id.into(), q));
                }
            }
        };
        // em toda sala sobra alguma coisa
        for _ in 0..d.entre(1, 3) {
            let id = *d.um(&OUTROS);
            deixa(&mut l, d, id, true);
        }
        match s.uso {
            Uso::Entrada => {
                if n == 0 {
                    deixa(&mut l, d, "moringa", true);
                }
            }
            Uso::Deposito => {
                for _ in 0..d.entre(2, 4) {
                    deixa(&mut l, d, "caixote", true);
                }
                deixa(&mut l, d, ["garrafa", "moringa", "botija", "garrafa", "botija", "moringa", "botija", "moringa", "garrafa"][lugar], true);
                deixa(&mut l, d, "marmita", true);
                let premio = ["martelo", "arpao", "prego", "sabre", "guizo", "punhos", "fita", "laminas", "dente"];
                let qual = (n + d.entre(0, 4) as usize * 2) % premio.len();
                // e sempre uma peça: é a promessa de que valeu a pena passar aqui
                deixa(&mut l, d, "peca", false);
                deixa(&mut l, d, premio[qual], false);
            }
            Uso::Bando if casa > 0 => {
                // uma casa: gente, comida e água
                let quem = [Papel::Jardineiro, Papel::Crianca, Papel::Jardineiro, Papel::Reza, Papel::Vigia];
                for papel in &quem[..3 + (n >= 4) as usize + d.entre(0, 1) as usize] {
                    p.moradores.extend(l.acha(d, false).map(|q| Morador { onde: Vec3::new(q.x, 0.0, q.y), papel: *papel }));
                }
                coisas_da_casa(&mut l, d, &mut deixa);
                deixa(&mut l, d, remedio(casa), true);
                p.felugens.extend(l.acha(d, false));
            }
            Uso::Morada => {
                deixa(&mut l, d, "marmita", true);
                if d.chance(0.5) {
                    deixa(&mut l, d, remedio(casa), true);
                }
                // quem ainda cuida dela
                for _ in 0..1 + d.chance(0.4) as usize {
                    p.mudados.extend(l.acha(d, false).map(|q| (Vec3::new(q.x, 0.0, q.y), Mudado::Oco)));
                }
            }
            Uso::Rua => {
                // na rua sempre tem alguém, ou algum bicho
                if casa > 0 {
                    p.moradores.extend(l.acha(d, false).map(|q| Morador { onde: Vec3::new(q.x, 0.0, q.y), papel: Papel::Crianca }));
                    p.moradores.extend(l.acha(d, false).map(|q| Morador { onde: Vec3::new(q.x, 0.0, q.y), papel: Papel::Jardineiro }));
                }
                for _ in 0..2 {
                    p.felugens.extend(l.acha(d, false));
                }
            }
            Uso::Bando => {
                let centro = l.acha(d, false).unwrap_or(meio.xz());
                for k in 0..d.entre(3, 4 + n.min(3) as i32) {
                    let g = k as f32 * 2.4;
                    p.felugens.push(mapa.resolve(Vec3::new(centro.x, 0.0, centro.y) + Vec3::new(g.cos(), 0.0, g.sin()) * 0.7, 0.2).xz());
                }
                deixa(&mut l, d, "marmita", true);
            }
            Uso::Matilha if verde => {
                for _ in 0..(2 + n / 2).min(4) {
                    p.raizes.extend(l.acha(d, false).map(|q| Vec3::new(q.x, 0.0, q.y)));
                }
            }
            Uso::Matilha if casa == 2 => {
                // os avós: uma fila de estátuas de frente para a porta do sul
                let quantos = (2 + n / 3).min(3);
                for k in 0..quantos {
                    let q = meio + Vec3::new((k as f32 - (quantos - 1) as f32 * 0.5) * 2.2, 0.0, -0.8);
                    p.guardioes.push(mapa.resolve(q, 0.5));
                    l.ja.insert(mapa.quadrado(q));
                }
                deixa(&mut l, d, "moringa", true);
            }
            Uso::Matilha if casa == 3 => {
                for _ in 0..(2 + n / 3).min(3) {
                    p.repetidos.extend(l.acha(d, false).map(|q| Vec3::new(q.x, 0.0, q.y)));
                }
            }
            Uso::Matilha if casa == 4 => {
                for _ in 0..(2 + n / 3).min(3) {
                    p.deslembrados.extend(l.acha(d, false).map(|q| Vec3::new(q.x, 0.0, q.y)));
                }
                // com o que sujar um deles
                deixa(&mut l, d, "moringa", true);
            }
            Uso::Matilha if casa == 5 => {
                for _ in 0..(1 + n / 2).min(3) {
                    p.desviantes.extend(l.acha(d, false).map(|q| (Vec3::new(q.x, 0.0, q.y), false)));
                }
                // coisa para jogar neles, e para descobrir que volta
                deixa(&mut l, d, "garrafa", true);
            }
            Uso::Matilha => p.tocas.push(Toca { onde: meio, quantos: (2 + (n + 1) / 2).min(4) }),
            Uso::Imagens if casa == 5 => {
                // aqui não há altar: há quem reze virado para a parede, e um deles andando em volta
                p.moradores.push(Morador { onde: mapa.resolve(meio - Vec3::Z * 1.4, 0.4), papel: Papel::Reza });
                p.moradores.extend(l.acha(d, true).map(|q| Morador { onde: Vec3::new(q.x, 0.0, q.y), papel: Papel::Vigia }));
                p.desviantes.extend(l.acha(d, false).map(|q| (Vec3::new(q.x, 0.0, q.y), false)));
            }
            Uso::Imagens if casa > 0 => {
                // um altar de casa: a imagem miúda e quem reza para ela
                p.imagens.push(Imagem { onde: meio - Vec3::Z * 0.6, rosto: 0, tamanho: 0.62, guarda: false, deusa: casa });
                p.moradores.push(Morador { onde: mapa.resolve(meio + Vec3::new(0.4, 0.0, 1.6), 0.4), papel: Papel::Reza });
                p.moradores.extend(l.acha(d, true).map(|q| Morador { onde: Vec3::new(q.x, 0.0, q.y), papel: Papel::Vigia }));
            }
            Uso::Imagens => {
                // no primeiro andar, só a imagem. Dali para baixo, alguém ficou de guarda
                if n >= 1 {
                    p.forjados.extend(l.acha(d, false).map(|q| Vec3::new(q.x, 0.0, q.y)));
                }
                for k in 0..1 + (n >= 3) as usize {
                    if let Some(q) = l.acha(d, false) {
                        p.imagens.push(Imagem { onde: Vec3::new(q.x, 0.0, q.y), rosto: (n + k) % 2, tamanho: 0.62, guarda: false, deusa: 0 });
                    }
                }
            }
            Uso::Guarda => {
                if casa == 5 {
                    // um lugar pronto, e ninguém nele. Quem guarda, guarda assim mesmo
                    let c = meio - Vec3::Z * 1.0;
                    p.vazio = Some(c);
                    p.desviantes.extend([(-1.7, -0.4), (1.7, -0.4), (0.0, 1.7)].map(|(x, z)| (c + Vec3::new(x, 0.0, z), true)));
                    p.passagens.push([-1.0, 1.0].map(|x| meio + Vec3::new(x * 4.4, 0.0, 1.0)));
                } else {
                    p.imagens.push(Imagem { onde: meio - Vec3::Z * 1.0, rosto: n % 2, tamanho: 0.86 + 0.02 * n as f32, guarda: true, deusa: casa });
                }
                if casa == 0 && n >= 1 && (p.forjados.is_empty() || n >= 4) {
                    p.forjados.push(mapa.resolve(meio + Vec3::new(if n % 2 == 0 { 2.6 } else { -2.6 }, 0.0, 0.4), 0.5));
                }
                if casa == 2 {
                    // a água de beber de quem fica de pé ali: serve para outra coisa também
                    for _ in 0..2 {
                        deixa(&mut l, d, "moringa", true);
                    }
                }
                if casa == 5 {
                    // quem vigia e quem reza ficam mais longe: aqui se corre em linha reta
                    p.moradores.extend([(-3.4, Papel::Vigia), (3.4, Papel::Reza)].map(|(x, papel)| Morador { onde: meio + Vec3::new(x, 0.0, -2.4), papel }));
                } else if casa > 0 {
                    // os dois que juraram ficar de pé ao lado dela
                    p.moradores.extend([-1.0, 1.0].map(|x| Morador { onde: meio + Vec3::new(x * 2.6, 0.0, -0.4), papel: Papel::Vigia }));
                }
                m.boca = Some(meio - Vec3::Z * (s.tam.y as f32 * 0.5 - 2.6));
                let mut v = vec!["martelo", "laminas", "arpao", "sabre", "punhos", "peca", "peca", "prego", "guizo", "fita", "dente", "marmita", remedio(casa)];
                for k in 0..3 {
                    let id = v.swap_remove(d.entre(0, v.len() as i32 - 1) as usize);
                    p.oferendas.push((id.into(), meio + Vec3::new((k as f32 - 1.0) * 1.7, 0.0, s.tam.y as f32 * 0.5 - 2.4)));
                }
            }
        }
        if verde && s.uso != Uso::Guarda {
            for _ in 0..d.entre(2, 5) {
                let beira = d.chance(0.6);
                deixa(&mut l, d, "moita", beira);
            }
        }
        // o que já estava derramado
        if lugar == 1 && s.uso != Uso::Matilha && d.chance(0.8) {
            if let Some(q) = l.acha(d, false) {
                p.pocas.push(("agua", 9.0, q, 1.5));
            }
        }
        if lugar == 2 && d.chance(0.6) {
            if let Some(q) = l.acha(d, false) {
                p.pocas.push(("oleo", 1.8, q, 1.0));
            }
        }
        if i > 0 && s.uso != Uso::Guarda {
            p.rastros.extend(l.acha(d, true).map(|q| Vec3::new(q.x, 0.0, q.y)));
        }
    }
    if casa == 5 {
        // e um par que liga duas salas longe uma da outra. A da descida fica de fora: até lá, vai-se andando
        let mut arcos: Vec<(usize, Vec3)> = vec![];
        for (i, s) in salas.iter().enumerate().filter(|x| x.1.uso != Uso::Guarda) {
            let mut l = Lugares { m: &mapa, s, ja: &mut ja, fogo: vec![] };
            // precisa de chão dos dois lados, e de espaço para o arco
            let cabe = |c: IVec2| (-1..=1).all(|x| (-2..=2).all(|z| mapa.anda(c + IVec2::new(x, z)))) && !obstaculos.iter().any(|o: &[f32; 3]| (mapa.quadrado(Vec3::new(o[0], 0.0, o[1])) - c).abs().max_element() < 2);
            arcos.extend((0..12).filter_map(|_| l.acha(d, false)).map(|q| mapa.quadrado(Vec3::new(q.x, 0.0, q.y))).find(|c| cabe(*c)).map(|c| (i, mapa.centro(c))));
        }
        let passos = distancias(salas);
        let par = arcos.iter().flat_map(|a| arcos.iter().map(move |b| (a, b))).filter(|(a, b)| a.0 < b.0).max_by_key(|(a, b)| passos[a.0].abs_diff(passos[b.0]));
        p.passagens.extend(par.map(|(a, b)| [a.1, b.1]));
    }
    // quem chegou depois: no primeiro andar ainda não, e nunca onde já há briga certa
    if n >= 1 {
        let onde: Vec<&Sala> = salas.iter().filter(|s| matches!(s.uso, Uso::Deposito | Uso::Rua | Uso::Imagens | Uso::Morada)).collect();
        for _ in 0..1 + n / 3 {
            let Some(s) = (!onde.is_empty()).then(|| *d.um(&onde)) else { break };
            let q = (Lugares { m: &mapa, s, ja: &mut ja, fogo: vec![] }).acha(d, false);
            p.mudados.extend(q.map(|q| (Vec3::new(q.x, 0.0, q.y), Mudado::de_onde(lugar))));
        }
    }
    // os bichos do lugar: duas espécies por andar, três lá embaixo, cada uma na sua sala
    let mut moram = Especie::de_onde(lugar).to_vec();
    let onde: Vec<&Sala> = salas.iter().filter(|s| !matches!(s.uso, Uso::Entrada | Uso::Guarda)).collect();
    for _ in 0..(2 + n / 4).min(moram.len()) {
        let e = moram.swap_remove(d.entre(0, moram.len() as i32 - 1) as usize);
        let Some(s) = (!onde.is_empty()).then(|| *d.um(&onde)) else { break };
        let mut l = Lugares { m: &mapa, s, ja: &mut ja, fogo: vec![] };
        for _ in 0..e.quantos(d) {
            p.fauna.extend(l.acha(d, false).map(|q| (Vec3::new(q.x, 0.0, q.y), e)));
        }
    }
    // toda descida tem um prato de comida por andar, nem que o sorteio não tenha dado cozinha
    if !p.coisas.iter().any(|c| c.0 == "marmita") {
        let q = salas.iter().filter(|s| s.uso != Uso::Entrada).find_map(|s| (Lugares { m: &mapa, s, ja: &mut ja, fogo: vec![] }).acha(d, true));
        p.coisas.extend(q.map(|q| ("marmita".into(), q)));
    }
    // e um remédio, que é diferente em cada povo
    if !p.coisas.iter().any(|c| c.0 == remedio(casa)) {
        let v: Vec<&Sala> = salas.iter().filter(|s| !matches!(s.uso, Uso::Entrada | Uso::Guarda)).collect();
        let q = (0..8).find_map(|_| (Lugares { m: &mapa, s: *d.um(&v), ja: &mut ja, fogo: vec![] }).acha(d, true));
        p.coisas.extend(q.map(|q| (remedio(casa).into(), q)));
    }
    // os olhares: cada tema num lugar onde faz sentido
    let olhar = |tema, q: Vec2, raio| Olhar { tema, onde: q, raio };
    p.olhares.extend(bandeiras.iter().step_by(3).map(|b: &[f32; 5]| olhar(0, Vec2::new(b[0], b[2] + 0.7), 1.3)));
    p.olhares.extend(p.coisas.iter().find(|c| c.0 == "caixote").map(|c| olhar(1, c.1, 1.6)));
    p.olhares.extend(luzes.iter().skip(1).step_by(3).map(|l| olhar(2, Vec2::new(l[0], l[2]), 1.4)));
    for _ in 0..2 {
        let i = d.entre(1, salas.len() as i32 - 2) as usize;
        if let Some(q) = (Lugares { m: &mapa, s: &salas[i], ja: &mut ja, fogo: vec![] }).acha(d, true) {
            p.coisas.push(("martelinho".into(), q));
        }
    }
    if let Some(q) = p.coisas.iter().rev().find(|c| c.0 == "martelinho").map(|c| c.1) {
        p.olhares.push(olhar(3, q, 1.6));
    }
    if let Some(b) = m.boca {
        p.olhares.push(olhar(4, b.xz() + Vec2::new(3.2, 0.0), 1.6));
    }
    // quadro e janela não ficam por baixo de bandeira
    p.enfeites.retain(|(e, q, _)| !matches!(e, Enfeite::Quadro | Enfeite::Janela(_)) || bandeiras.iter().all(|b: &[f32; 5]| (b[0] - q.x).abs() > 1.0 || (b[2] - q.z).abs() > 1.0));
    m.moveis = p.pedestais().collect();
    (m.luzes, m.obstaculos, m.bandeiras) = (luzes, obstaculos, bandeiras);
    p
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn nenhuma_bandeira_nasce_ao_alcance_do_fogo() {
        for (n, a) in todos().into_iter().filter(|x| x.0 < SORTEADOS) {
            for b in &a.mapa.bandeiras {
                let perto = a.mapa.luzes.iter().map(|l| Vec2::new(l[0] - b[0], l[2] - b[2]).length()).fold(9.0, f32::min);
                assert!(perto > 1.9, "andar {n}: fogo a {perto:.1} m de uma bandeira");
            }
        }
    }

    fn todos() -> Vec<(usize, Andar)> {
        let cat = Catalogo::carrega();
        (0..60).flat_map(|s| (0..SORTEADOS).map(move |n| (s, n))).flat_map(|(s, n)| {
                let semente = s as f32 * 7.31 + 0.5;
                [0, 1, 2, 3, 4, 5].map(|velas| (n, Andar::de(semente, n, Rota::nova(semente, velas), &cat), Rota::nova(semente, velas)))
            })
            .map(|(n, a, r)| {
                assert_eq!(a.mapa.lugar, r.lugar(n), "caiu na nave por falta de espaço");
                (n, a)
            })
            .collect()
    }

    #[test]
    fn da_para_chegar_em_tudo() {
        for (n, a) in todos() {
            let m = &a.mapa;
            let _ = n;
            let mut visto = HashSet::from([m.quadrado(m.entrada)]);
            let mut fila = vec![m.quadrado(m.entrada)];
            while let Some(c) = fila.pop() {
                for v in [IVec2::X, IVec2::NEG_X, IVec2::Y, IVec2::NEG_Y] {
                    if m.anda(c + v) && visto.insert(c + v) {
                        fila.push(c + v);
                    }
                }
            }
            let total = [Piso::Chao, Piso::Canal, Piso::Rego].map(|p| m.todos(p).count()).iter().sum::<usize>();
            assert_eq!(visto.len(), total, "tem sala fechada");
            let p = &a.povo;
            let lugares = p.coisas.iter().map(|c| c.1).chain(p.felugens.iter().copied()).chain(p.tocas.iter().map(|t| t.onde.xz())).chain(p.imagens.iter().map(|i| i.onde.xz())).chain(p.rastros.iter().map(|r| r.xz())).chain(p.oferendas.iter().map(|o| o.1.xz())).chain(m.boca.map(|b| b.xz()));
            for q in lugares {
                assert!(visto.contains(&m.quadrado(Vec3::new(q.x, 0.0, q.y))), "{q} está dentro da parede");
            }
        }
    }

    /// A câmera olha de cima e do sul: parede alta em pé na frente de uma sala taparia o chão dela.
    #[test]
    fn sobra_parede_entre_uma_sala_e_a_de_baixo() {
        for (_, a) in todos() {
            for (i, s) in a.mapa.salas.iter().enumerate() {
                for t in &a.mapa.salas[i + 1..] {
                    let cruza = s.0.x < t.0.x + t.1.x && t.0.x < s.0.x + s.1.x;
                    let vao = (t.0.y - s.0.y - s.1.y).max(s.0.y - t.0.y - t.1.y);
                    assert!(!cruza || vao >= 4);
                }
            }
        }
    }

    /// De qualquer entrada dá para andar, só seguindo o rumo, até quem guarda a descida: coluna perto de quina não prende ninguém.
    #[test]
    fn quem_segue_o_rumo_chega_na_descida() {
        for (k, (n, a)) in todos().into_iter().enumerate().filter(|x| x.0 % 7 == 0) {
            // para o corpo, pedestal é tão duro quanto coluna
            let mut duro = a.mapa.clone();
            duro.obstaculos.extend(&a.mapa.moveis);
            let cat = Catalogo::carrega();
            let moveis: Vec<[f32; 3]> = a.povo.mobilia.iter().map(|(id, q, _)| [q.x, q.y, cat.tipos[cat.acha(id)].ocupa()]).collect();
            duro.obstaculos.extend(&moveis);
            duro.moveis.extend(&moveis);
            let mut p = a.mapa.entrada;
            // até a imagem, de volta para a frente dos pedestais, e de novo até a boca da descida
            let meio = a.povo.oferendas[1].1;
            for fim in [a.povo.imagens.iter().find(|i| i.guarda).map(|i| i.onde).or(a.povo.vazio).unwrap(), meio + Vec3::Z * 0.9, a.mapa.boca.unwrap()] {
                for _ in 0..1500 {
                    p = duro.resolve(p + duro.rumo(p, fim).clamp_length_max(1.0) * 0.12, 0.35);
                    if p.distance(fim) < 1.0 {
                        break;
                    }
                }
                assert!(p.distance(fim) < 1.0, "planta {k}, andar {n}: preso em {p}, a {:.1} m", p.distance(fim));
            }
        }
    }

    #[test]
    fn todo_andar_tem_o_que_precisa() {
        let mut formas = HashSet::new();
        for (n, a) in todos() {
            let p = &a.povo;
            assert_eq!(p.imagens.iter().filter(|i| i.guarda).count() + p.vazio.iter().count(), 1);
            assert!(a.mapa.boca.is_some() && p.oferendas.len() == 3 && !p.rastros.is_empty() && !(p.tocas.is_empty() && p.raizes.is_empty() && p.guardioes.is_empty() && p.repetidos.is_empty() && p.deslembrados.is_empty() && p.desviantes.is_empty()), "andar {n}: {} oferendas, {} rastros, {} tocas", p.oferendas.len(), p.rastros.len(), p.tocas.len());
            assert!(p.coisas.iter().any(|c| c.0 == "marmita"), "sem comida no andar {n}");
            let curas = p.coisas.iter().filter(|c| ["unguento", "favo", "cuia"].contains(&c.0.as_str())).count();
            assert!((1..=5).contains(&curas), "{curas} remédios no andar {n}");
            assert!(p.tocas.iter().all(|t| t.onde.distance(a.mapa.entrada) > 7.0), "matilha em cima de quem chega");
            formas.insert((a.mapa.nx, a.mapa.nz, a.mapa.todos(Piso::Chao).count()));
        }
        assert!(formas.len() > 200, "só {} plantas diferentes", formas.len());
    }

    /// A vela de alguém abre um povo, e a descida continua com o mesmo tamanho.
    #[test]
    fn cada_vela_abre_um_povo() {
        let mut onde = HashSet::new();
        for s in 0..40 {
            let [antes, depois] = [0, 1].map(|v| Rota::nova(s as f32 * 3.3, v));
            assert_eq!(antes, Rota::default());
            assert_eq!((depois.lugar(0), depois.0.iter().filter(|l| **l == VIVEIRO).count()), (0, 1));
            onde.insert(depois.0.iter().position(|l| *l == VIVEIRO));
        }
        assert_eq!(onde.len(), 2, "sempre no mesmo lugar da descida");
        for (_, a) in todos().iter().filter(|x| x.1.mapa.lugar == VIVEIRO) {
            assert!(a.povo.moradores.len() >= 3 && !a.povo.raizes.is_empty() && a.povo.imagens.iter().all(|i| i.deusa == 1));
            let fogos = a.mapa.luzes.iter().filter(|l| l[3] > 0.9).count();
            assert!((2..12).contains(&fogos), "{fogos} fogos num lugar de madeira");
        }
        // com duas velas, os dois povos aparecem na mesma descida, em qualquer ordem
        for s in 0..40 {
            let r = Rota::nova(s as f32 * 3.3, 2);
            assert!(r.0[0] == 0 && r.0.contains(&VIVEIRO) && r.0.contains(&SALINAS), "{r:?}");
        }
        for (_, a) in todos().iter().filter(|x| x.1.mapa.lugar == SALINAS) {
            assert!(a.povo.moradores.len() >= 3 && a.povo.guardioes.len() >= 2 && a.povo.casa == 2 && a.povo.imagens.iter().all(|i| i.deusa == 2));
        }
        // com três, cabem dois de cada vez, e nenhum fica sempre de fora
        let mut viu = std::collections::HashMap::new();
        for s in 0..60 {
            let r = Rota::nova(s as f32 * 3.3, 3);
            assert!(r.0[0] == 0 && r.0[1] != r.0[2] && r.0[1..].iter().all(|l| casa(*l) > 0), "{r:?}");
            r.0[1..].iter().for_each(|l| *viu.entry(*l).or_insert(0) += 1);
        }
        assert!(viu.len() == 3 && viu.values().all(|n| *n > 20), "{viu:?}");
        for (n, a) in todos().iter() {
            let karvan = casa(a.mapa.lugar) == 0;
            assert_eq!(!a.povo.forjados.is_empty(), karvan && *n >= 1, "andar {n}");
            assert!(a.povo.forjados.len() <= 3);
        }
        for (_, a) in todos().iter().filter(|x| x.1.mapa.lugar == CAIS) {
            let p = &a.povo;
            assert!(p.moradores.len() >= 3 && p.desviantes.iter().filter(|x| x.1).count() == 3 && p.desviantes.len() >= 4 && p.imagens.is_empty() && p.vazio.is_some());
            // dá para entrar e sair de todo arco, dos dois lados
            assert_eq!(p.passagens.len(), 2);
            for q in p.passagens.iter().flatten() {
                assert!([-1.0, 1.0].iter().all(|z| a.mapa.passa(*q, *q + Vec3::Z * z * 1.2, 0.35)), "{q}");
            }
        }
        for (_, a) in todos().iter().filter(|x| x.1.mapa.lugar == VAO) {
            let p = &a.povo;
            assert!(p.moradores.len() >= 3 && p.deslembrados.len() >= 2 && p.imagens.iter().all(|i| i.deusa == 4) && !a.mapa.luzes.is_empty());
        }
        for (_, a) in todos().iter().filter(|x| x.1.mapa.lugar == VIGILIA) {
            let p = &a.povo;
            assert!(p.moradores.len() >= 3 && p.repetidos.len() >= 2 && p.lamparinas.len() >= 6 && p.imagens.iter().all(|i| i.deusa == 3), "{} {}", p.repetidos.len(), p.lamparinas.len());
        }
    }

    /// Casa tem cama e fogão, e nenhum móvel nasce no caminho de uma porta nem dentro de outro.
    #[test]
    fn as_casas_sao_casas() {
        let cat = Catalogo::carrega();
        let (mut vilas, mut total) = (0, 0);
        for (n, a) in todos() {
            let p = &a.povo;
            total += 1;
            vilas += p.enfeites.iter().any(|e| matches!(e.0, Enfeite::Poco(_))) as usize;
            for (k, (id, q, _)) in p.mobilia.iter().enumerate() {
                let c = a.mapa.quadrado(Vec3::new(q.x, 0.0, q.y));
                assert!(a.mapa.anda(c), "andar {n}: {id} na parede");
                for (outro, o, _) in p.mobilia[k + 1..].iter().filter(|o| o.0 != "banco" && id != "banco") {
                    assert!(q.distance(*o) > 0.80, "andar {n}: {id} e {outro} a {}", q.distance(*o));
                }
                assert!(a.mapa.luzes.iter().all(|l| Vec2::new(l[0], l[2]).distance(*q) > 0.42 + cat.tipos[cat.acha(id)].ocupa().min(0.6)), "andar {n}: {id} no fogo");
            }
        }
        assert!(vilas * 5 > total && vilas * 2 < total, "{vilas} vilas em {total}");
        for lugar in 0..LUGARES.len() {
            let v: Vec<_> = todos().into_iter().filter(|x| x.1.mapa.lugar == lugar && lugar != NAVE).collect();
            let com = v.iter().filter(|x| ["cama", "fogao"].iter().all(|i| x.1.povo.mobilia.iter().any(|m| m.0 == *i))).count();
            assert!(com * 10 >= v.len() * 6, "{}: {com} de {} andares com casa", LUGARES[lugar], v.len());
        }
    }

    #[test]
    fn a_mesma_semente_da_o_mesmo_andar() {
        let cat = Catalogo::carrega();
        let [a, b] = [0, 1].map(|_| Andar::de(3.7, 2, Rota::default(), &cat));
        assert_eq!(format!("{:?}", a.povo), format!("{:?}", b.povo));
        assert!(a.mapa.cel == b.mapa.cel);
        assert!(a.mapa.cel != Andar::de(3.8, 2, Rota::default(), &cat).mapa.cel);
    }
}
