//! O coração do jogo: tudo é matéria.
//!
//! Chão, garrafa, bandeira, ídolo e gente têm um material, uma temperatura e o que está grudado em cima. As regras
//! só conhecem isso; nunca perguntam "é o ídolo?". É o que deixa acontecer coisa que ninguém programou: ninguém
//! escreveu "bicho bêbado", mas aguardente derramada gruda em quem pisa, bicho se lambe, e o que é lambido é engolido.
//!
//! Este arquivo não usa quase nada do Bevy de propósito: é conta pura, e por isso dá para testar em milissegundos.
//! Os números de cada material e substância ficam em `assets/regras/materia.json`.
//! Unidades: litro, quilo, metro, segundo, grau Celsius, quilowatt.
use bevy::prelude::*;
use serde::Deserialize;

/// Quantas substâncias cabem. Fixo para a mistura ser um vetor simples, sem alocar memória a cada poça.
pub const N: usize = 8;
pub type Mistura = [f32; N];

const AMBIENTE: f32 = 18.0;
/// litros que ficam grudados por metro quadrado de corpo
const PELICULA_CORPO: f32 = 0.25;
/// litros por metro quadrado que o chão segura antes de a poça se espalhar
const PELICULA_CHAO: f32 = 0.8;
/// parte coberta de água (ou parecido) que já basta para não deixar queimar
const AFOGA: f32 = 0.4;
/// quilowatts que cada metro quadrado perde por grau acima do ambiente
const PERDA: f32 = 0.05;

fn infinito() -> f32 {
    f32::INFINITY
}

fn um() -> f32 {
    1.0
}

#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Material {
    pub nome: String,
    /// quanta energia para esquentar um quilo em um grau
    cp: f32,
    /// segundos de chama encostada até pegar fogo
    #[serde(default = "infinito")]
    inflama: f32,
    /// temperatura em que pega fogo sozinho
    #[serde(default = "infinito")]
    pub arde_em: f32,
    /// segundos queimando até virar cinza
    #[serde(default = "infinito")]
    dura: f32,
    #[serde(default)]
    potencia: f32,
    /// litros de fuligem por segundo que cada metro quadrado solta queimando
    #[serde(default)]
    fuma: f32,
    /// quantas vezes mais rápido que o comum volta à temperatura de repouso (corpo vivo tem sangue para isso)
    #[serde(default = "um")]
    esfria: f32,
    /// aguenta até esta temperatura sem se machucar
    #[serde(default = "infinito")]
    resiste: f32,
    #[serde(default)]
    sofre: f32,
    /// quanto se machuca ao esfriar de repente
    #[serde(default)]
    choque: f32,
    /// quanto se machuca por litro de água que o desfaz
    #[serde(default)]
    dissolve: f32,
    /// temperatura que nunca muda (metal derretido do canal)
    fixo: Option<f32>,
}

#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Substancia {
    pub nome: String,
    /// vermelho, verde, azul e quanto cobre
    pub cor: [f32; 4],
    /// a cor que deixa em pelo encharcado
    #[serde(default)]
    pub tinge: [f32; 3],
    #[serde(default = "infinito")]
    inflama: f32,
    #[serde(default = "infinito")]
    pub arde_em: f32,
    /// litros por segundo que queimam em cada metro quadrado
    #[serde(default)]
    queima: f32,
    /// quilojoules por litro
    #[serde(default)]
    energia: f32,
    #[serde(default = "infinito")]
    ferve_em: f32,
    #[serde(default)]
    latente: f32,
    /// litros por segundo que somem de cada metro quadrado mesmo sem calor
    #[serde(default)]
    seca: f32,
    #[serde(default)]
    escorre: f32,
    #[serde(default)]
    gruda: f32,
    /// 0 = firme, 1 = sabão
    #[serde(default)]
    liso: f32,
    /// apaga fogo enquanto cobre
    #[serde(default)]
    abafa: bool,
    residuo: Option<String>,
    #[serde(default)]
    embriaga: f32,
    #[serde(default)]
    cura: f32,
    /// pontos de vida por litro, para quem passa na pele em vez de engolir
    #[serde(default)]
    pub pele: f32,
    /// quanto segura o pé de quem pisa: 1 = não sai do lugar
    #[serde(default)]
    visgo: f32,
}

#[derive(Resource, Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Regras {
    pub materiais: Vec<Material>,
    pub substancias: Vec<Substancia>,
}

impl Regras {
    pub fn carrega() -> Self {
        let r: Self = serde_json::from_str(include_str!("../assets/regras/materia.json")).expect("assets/regras/materia.json");
        assert!(r.substancias.len() <= N, "aumente N em materia.rs");
        r
    }
    pub fn material(&self, nome: &str) -> usize {
        self.materiais.iter().position(|m| m.nome == nome).unwrap_or_else(|| panic!("não existe o material {nome}"))
    }
    pub fn sub(&self, nome: &str) -> usize {
        self.substancias.iter().position(|s| s.nome == nome).unwrap_or_else(|| panic!("não existe a substância {nome}"))
    }
    /// Uma tabela "substância: número" do JSON na ordem que a mistura usa.
    pub fn vetor(&self, t: &std::collections::BTreeMap<String, f32>) -> Mistura {
        let mut m = [0.0; N];
        t.iter().for_each(|(n, k)| m[self.sub(n)] = *k);
        m
    }
    pub fn mistura(&self, nome: &str, litros: f32) -> Mistura {
        let mut m = [0.0; N];
        m[self.sub(nome)] = litros;
        m
    }
}

/// Um pedaço de mundo: um corpo, um objeto ou um quadrado de chão.
#[derive(Component, Clone, Debug)]
pub struct Materia {
    pub material: usize,
    /// quilos que de fato esquentam (a casca, não o corpo inteiro)
    pub massa: f32,
    /// metros quadrados
    pub area: f32,
    /// para onde a temperatura volta sozinha: 18 para coisas, 34 para gente
    pub repouso: f32,
    pub temp: f32,
    /// 1 = inteiro, 0 = virou cinza
    pub resta: f32,
    pub cobre: Mistura,
    pub arde: bool,
    exposto: f32,
    /// dano que o calor e o choque causaram; quem cuida da vida lê e zera
    pub dano: f32,
}

/// O que sai de um pedaço de matéria num passo.
#[derive(Default, Debug)]
pub struct Saida {
    pub vapor: f32,
    pub potencia: f32,
    pub pegou: bool,
    pub apagou: bool,
    pub choque: f32,
}

impl Materia {
    pub fn nova(material: usize, massa: f32, area: f32) -> Self {
        Self { material, massa, area, repouso: AMBIENTE, temp: AMBIENTE, resta: 1.0, cobre: [0.0; N], arde: false, exposto: 0.0, dano: 0.0 }
    }
    /// Corpo que se aquece sozinho.
    pub fn viva(material: usize, massa: f32, area: f32) -> Self {
        Self { repouso: 34.0, temp: 34.0, ..Self::nova(material, massa, area) }
    }
    /// Crina em brasa: pouca massa, muito quente, e se mantém assim sozinha.
    pub fn crina(r: &Regras, temp: f32) -> Self {
        Self { repouso: temp, temp, ..Self::nova(r.material("brasa_viva"), 0.25, 1.2) }
    }
    /// Chapa fina com uma brasa que nunca apaga por dentro: já nasce morno.
    pub fn idolo(r: &Regras) -> Self {
        Self { repouso: 120.0, temp: 120.0, ..Self::nova(r.material("ferro"), 12.0, 2.5) }
    }
    /// Uma fornalha que anda (`forjado.rs`), a tantos graus.
    pub fn caldeira(r: &Regras, repouso: f32, temp: f32) -> Self {
        Self { repouso, temp, ..Self::nova(r.material("caldeira"), 14.0, 2.0) }
    }
    pub fn gente(r: &Regras) -> Self {
        Self::viva(r.material("carne"), 4.0, 1.8)
    }
    pub fn total(&self) -> f32 {
        self.cobre.iter().sum()
    }
    pub fn cabe(&self) -> f32 {
        self.area * PELICULA_CORPO
    }
    /// Quanto da superfície está debaixo de algo que apaga fogo, de 0 a 1.
    pub fn afogado(&self, r: &Regras) -> f32 {
        let agua: f32 = r.substancias.iter().zip(self.cobre).filter(|(s, _)| s.abafa).map(|(_, q)| q).sum();
        // conta pela mistura (água sobre muito óleo não segura) e pela área (uma gota não protege)
        (agua / self.total().max(1e-6)).min(agua / (self.cabe() * 0.35))
    }
    /// Joga líquido em cima. O que não cabe escorre levando um pouco de tudo: é assim que água lava óleo.
    pub fn molha(&mut self, m: &Mistura) -> Mistura {
        let mut sobra = [0.0; N];
        self.cobre.iter_mut().zip(m).for_each(|(a, b)| *a += b);
        let total = self.total();
        if total > self.cabe() {
            let fica = self.cabe() / total;
            for (a, s) in self.cobre.iter_mut().zip(&mut sobra) {
                *s = *a * (1.0 - fica);
                *a *= fica;
            }
        }
        sobra
    }

    /// O que há para queimar aqui: (segundos de chama até pegar, temperatura em que pega sozinho).
    fn combustivel(&self, r: &Regras) -> (f32, f32) {
        let mat = &r.materiais[self.material];
        let liquidos = r.substancias.iter().zip(self.cobre).filter(|(_, q)| *q > 0.004 * self.area).map(|(s, _)| (s.inflama, s.arde_em));
        liquidos.chain((self.resta > 0.0).then_some((mat.inflama, mat.arde_em))).fold((f32::INFINITY, f32::INFINITY), |a, b| (a.0.min(b.0), a.1.min(b.1)))
    }
    /// Enfiado na brasa: recebe tantos quilojoules, até a cor da forja. Coisa pesada precisa de mais tempo e guarda por mais tempo.
    pub fn forja(&mut self, r: &Regras, quilojoules: f32) {
        const FORJA: f32 = 680.0;
        let cap = self.massa * r.materiais[self.material].cp + self.total() * 3.0;
        self.temp = self.temp.max((self.temp + quilojoules / cap).min(FORJA));
    }

    /// Avança o tempo. `calor`: quilowatts que chegam de fora. `chama`: há fogo encostando?
    pub fn passo(&mut self, r: &Regras, calor: f32, chama: bool, dt: f32) -> Saida {
        let mat = &r.materiais[self.material];
        let mut s = Saida::default();
        let antes = self.temp;
        let molhado = self.afogado(r).clamp(0.0, 1.0);
        let seco = molhado < AFOGA;
        let consome = self.resta > 0.0;

        if self.arde && !seco {
            self.arde = false;
            s.apagou = true;
        }
        if !self.arde && seco {
            let (inflama, sozinho) = self.combustivel(r);
            self.exposto = if chama { self.exposto + dt } else { (self.exposto - dt).max(0.0) };
            if self.exposto >= inflama || self.temp >= sozinho {
                self.arde = true;
                self.exposto = 0.0;
                s.pegou = true;
            }
        }
        if self.arde {
            for i in 0..r.substancias.len() {
                let q = &r.substancias[i];
                let usa = (q.queima * self.area * dt).min(self.cobre[i]);
                self.cobre[i] -= usa;
                s.potencia += usa * q.energia / dt;
                if let Some(res) = &q.residuo {
                    self.cobre[r.sub(res)] += usa * 0.06;
                }
            }
            if consome && mat.potencia > 0.0 {
                self.resta = (self.resta - dt / mat.dura).max(0.0);
                s.potencia += mat.potencia * self.area;
            }
            // acabou o que queimar? um restinho não segura chama
            let resto: f32 = r.substancias.iter().zip(self.cobre).filter(|(s, _)| s.queima > 0.0).map(|(_, q)| q).sum();
            if resto < 0.0015 * self.area && !(consome && mat.potencia > 0.0 && self.resta > 0.0) {
                r.substancias.iter().zip(&mut self.cobre).filter(|(s, _)| s.queima > 0.0).for_each(|(_, q)| *q = 0.0);
                self.arde = false;
                s.apagou = true;
            }
        }

        let cap = self.massa * mat.cp + self.total() * 3.0;
        // três décimos do fogo esquentam a própria coisa; o resto vai para a volta
        self.temp += (s.potencia * 0.3 + calor) * dt / cap;
        self.temp = self.repouso + (self.temp - self.repouso) * (-PERDA * mat.esfria * (1.0 + 3.0 * molhado) * self.area / cap * dt).exp();
        for (q, sub) in self.cobre.iter_mut().zip(&r.substancias) {
            if self.temp > sub.ferve_em && *q > 0.0 {
                // ferver custa energia, então enquanto houver água a coisa não passa muito de 100 graus
                let sai = ((self.temp - sub.ferve_em) * cap / sub.latente).min(*q);
                *q -= sai;
                self.temp -= sai * sub.latente / cap;
                s.vapor += sai;
            }
            *q = (*q - sub.seca * self.area * dt).max(0.0);
        }
        if let Some(t) = mat.fixo {
            self.temp = t;
        }
        // têmpera: ferro em brasa que esfria de uma vez trinca
        let queda = antes - self.temp;
        if queda > 60.0 && antes > 250.0 {
            s.choque = queda * mat.choque;
            self.dano += s.choque;
        }
        self.dano += (self.temp - mat.resiste).max(0.0) * mat.sofre * dt;
        // sal se desfaz na água, e a água vai embora salgada: uma moringa tira um pedaço, não a estátua inteira
        if mat.dissolve > 0.0 {
            for (q, _) in self.cobre.iter_mut().zip(&r.substancias).filter(|(_, s)| s.abafa) {
                let gasta = (0.05 * self.area * dt).min(*q);
                *q -= gasta;
                self.dano += gasta * mat.dissolve;
            }
        }
        s
    }
}

/// Uma arma encostou em alguém por um instante. Passa um pouco do que está grudado nela, um pouco do calor, e fogo se houver
/// o que queimar. Vale para os dois lados: bater em quem está quente esquenta a lâmina. Devolve o que escorreu.
pub fn encosta(r: &Regras, de: &mut Materia, em: &mut Materia, passa: f32) -> Mistura {
    let quanto = de.total() * (0.30 * passa).min(0.9);
    let sai = tira(&mut de.cobre, quanto);
    let sobra = em.molha(&sai);
    let calor = (de.temp - em.temp) * 0.02 * passa.min(2.0);
    let cap = |m: &Materia| m.massa * r.materiais[m.material].cp + m.total() * 3.0;
    let (a, b) = (cap(de), cap(em));
    de.temp -= calor / a;
    em.temp += calor / b;
    // um toque vale meio segundo de chama: o bastante para óleo e aguardente, pouco para pano
    if de.arde || de.temp >= em.combustivel(r).1 {
        em.exposto += 0.5;
    }
    if em.arde || em.temp >= de.combustivel(r).1 {
        de.exposto += 0.5;
    }
    sobra
}

/// Quem engole coisas.
#[derive(Component, Clone, Debug)]
pub struct Vivo {
    pub massa: f32,
    pub sangue: Mistura,
    /// tudo que passou pela garganta desde a última vez que alguém leu; quem cuida da fome lê e zera
    pub engoliu: Mistura,
    /// litros por segundo que tira do próprio corpo com a língua (0 para quem não se lambe)
    pub lambe: f32,
}

#[derive(Default, Debug, Clone, Copy)]
pub struct Efeitos {
    /// 0 sóbrio, 1 bêbado, 2 caindo
    pub embriaguez: f32,
    /// pontos de vida por segundo
    pub cura: f32,
}

impl Vivo {
    pub fn novo(massa: f32, lambe: f32) -> Self {
        Self { massa, sangue: [0.0; N], engoliu: [0.0; N], lambe }
    }
    pub fn engole(&mut self, m: &Mistura) {
        self.sangue.iter_mut().zip(m).for_each(|(a, b)| *a += b);
        self.engoliu.iter_mut().zip(m).for_each(|(a, b)| *a += b);
    }
    /// Engole o que lambeu de outra coisa. Um pouco sempre fica no focinho: é assim que uma sujeira passa de um para o outro.
    pub fn lambeu(&mut self, pelo: &mut Materia, m: &Mistura) {
        const FOCINHO: f32 = 0.15;
        let sobra = pelo.molha(&m.map(|q| q * FOCINHO));
        self.engole(&std::array::from_fn(|i| m[i] * (1.0 - FOCINHO) + sobra[i]));
    }
    /// A pele chupa o que cura, um tanto por segundo. Devolve quanta vida deu.
    pub fn absorve(r: &Regras, m: &mut Materia, dt: f32) -> f32 {
        let k = 1.0 - (-dt / 3.0).exp();
        r.substancias.iter().zip(&mut m.cobre).filter(|(s, _)| s.pele > 0.0).map(|(s, q)| {
            let sai = *q * k;
            *q -= sai;
            sai * s.pele
        }).sum()
    }
    /// O efeito depende do tamanho de quem bebe: um gole que não faz nada em gente derruba um bicho pequeno.
    pub fn efeitos(&self, r: &Regras) -> Efeitos {
        let soma = |f: fn(&Substancia) -> f32| r.substancias.iter().zip(self.sangue).map(|(s, q)| f(s) * q / self.massa).sum::<f32>();
        Efeitos { embriaguez: soma(|s| s.embriaga).max(0.0), cura: soma(|s| s.cura) }
    }
    fn passo(&mut self, m: &mut Materia, dt: f32) {
        // o corpo gasta metade do que engoliu a cada 35 segundos
        self.sangue.iter_mut().for_each(|q| *q *= 0.5f32.powf(dt / 35.0));
        let total = m.total();
        if self.lambe > 0.0 && total > 0.02 * m.cabe() {
            let sai = tira(&mut m.cobre, self.lambe * dt);
            self.engole(&sai);
        }
    }
}

/// Quanto de cada coisa um corpo joga longe ao se sacudir por `dt` segundos. Fuligem é pó grudado e fica.
pub fn sacode(r: &Regras, de: &mut Mistura, dt: f32) -> Mistura {
    let k = 1.0 - (-6.0 * dt).exp();
    let po = r.sub("fuligem");
    let sai: Mistura = std::array::from_fn(|i| if i == po { 0.0 } else { de[i] * k });
    de.iter_mut().zip(&sai).for_each(|(a, b)| *a -= b);
    sai
}

/// Tira um tanto de uma mistura, um pouco de cada coisa.
pub fn tira(de: &mut Mistura, litros: f32) -> Mistura {
    let k = (litros / de.iter().sum::<f32>().max(1e-9)).min(1.0);
    let sai = de.map(|q| q * k);
    de.iter_mut().zip(&sai).for_each(|(a, b)| *a -= b);
    sai
}

/// O chão em quadrados. Cada um é um pedaço de matéria como outro qualquer.
#[derive(Resource)]
pub struct Chao {
    pub nx: usize,
    pub nz: usize,
    pub lado: f32,
    pub origem: Vec2,
    pub cel: Vec<Materia>,
    /// parede: nada escorre para cá
    pub solido: Vec<bool>,
    /// onde brota líquido sem parar, e quanto cada um segura
    pub nascentes: Vec<(usize, Mistura)>,
}

impl Chao {
    pub fn novo(r: &Regras, min: Vec2, max: Vec2, lado: f32) -> Self {
        let n = ((max - min) / lado).ceil();
        let (nx, nz) = (n.x as usize, n.y as usize);
        let area = lado * lado;
        Self { nx, nz, lado, origem: min, cel: vec![Materia::nova(r.material("chapa"), 18.0 * area, area); nx * nz], solido: vec![false; nx * nz], nascentes: vec![] }
    }
    pub fn em(&self, p: Vec3) -> Option<usize> {
        let c = ((p.xz() - self.origem) / self.lado).floor();
        (c.x >= 0.0 && c.y >= 0.0 && (c.x as usize) < self.nx && (c.y as usize) < self.nz).then(|| c.y as usize * self.nx + c.x as usize)
    }
    pub fn centro(&self, i: usize) -> Vec3 {
        let p = self.origem + (Vec2::new((i % self.nx) as f32, (i / self.nx) as f32) + 0.5) * self.lado;
        Vec3::new(p.x, 0.0, p.y)
    }
    /// Quadrados livres cujo centro está a menos de `raio` do ponto; se nenhum estiver, o que fica embaixo dele.
    pub fn perto(&self, p: Vec3, raio: f32) -> Vec<usize> {
        let mut v = vec![];
        let alcance = (raio / self.lado).ceil() as i32;
        let c = ((p.xz() - self.origem) / self.lado).floor().as_ivec2();
        for z in (c.y - alcance).max(0)..=(c.y + alcance).min(self.nz as i32 - 1) {
            for x in (c.x - alcance).max(0)..=(c.x + alcance).min(self.nx as i32 - 1) {
                let i = z as usize * self.nx + x as usize;
                if !self.solido[i] && self.centro(i).xz().distance(p.xz()) <= raio {
                    v.push(i);
                }
            }
        }
        if v.is_empty() {
            v.extend(self.em(p).filter(|&i| !self.solido[i]));
        }
        v
    }
    /// Quanto o pé escorrega aqui, de 0 a 1.
    pub fn liso(&self, r: &Regras, p: Vec3) -> f32 {
        let Some(c) = self.em(p).map(|i| &self.cel[i]) else { return 0.0 };
        let total = c.total();
        if total < 1e-4 || c.arde {
            return 0.0;
        }
        let media = r.substancias.iter().zip(c.cobre).map(|(s, q)| s.liso * q).sum::<f32>() / total;
        media * (total / (self.lado * self.lado * 0.25)).min(1.0)
    }

    /// Quanto o chão prende quem pisa ali.
    pub fn visgo(&self, r: &Regras, p: Vec3) -> f32 {
        let Some(c) = self.em(p).map(|i| &self.cel[i]) else { return 0.0 };
        let total = c.total();
        if total < 1e-4 || c.arde {
            return 0.0;
        }
        let media = r.substancias.iter().zip(c.cobre).map(|(s, q)| s.visgo * q).sum::<f32>() / total;
        media * (total / (self.lado * self.lado * 0.25)).min(1.0)
    }
    pub fn derrama(&mut self, p: Vec3, raio: f32, m: &Mistura) {
        let v = self.perto(p, raio);
        for &i in &v {
            self.cel[i].cobre.iter_mut().zip(m).for_each(|(a, b)| *a += b / v.len() as f32);
        }
    }
    fn vizinhos(&self, i: usize) -> impl Iterator<Item = usize> + '_ {
        let (x, z) = (i % self.nx, i / self.nx);
        [(x > 0).then(|| i - 1), (x + 1 < self.nx).then(|| i + 1), (z > 0).then(|| i - self.nx), (z + 1 < self.nz).then(|| i + self.nx)].into_iter().flatten().filter(|&j| !self.solido[j])
    }

    /// Poça funda empurra líquido para o vizinho mais raso. O total não muda.
    fn escorre(&mut self, r: &Regras) {
        let fica = PELICULA_CHAO * self.lado * self.lado;
        let mut passa: Vec<(usize, usize, f32)> = vec![];
        for i in 0..self.cel.len() {
            let t = self.cel[i].total();
            if t > fica {
                passa.extend(self.vizinhos(i).filter_map(|j| {
                    let desnivel = t - self.cel[j].total().max(fica);
                    (desnivel > 0.0).then_some((i, j, 0.2 * desnivel / t))
                }));
            }
        }
        // a conta usa o estado de antes de qualquer mudança, para nenhum lado ser favorecido
        let antes: Vec<(usize, usize, Mistura)> = passa.iter().map(|&(i, j, k)| (i, j, std::array::from_fn(|s| r.substancias.get(s).map_or(0.0, |q| self.cel[i].cobre[s] * k * q.escorre)))).collect();
        for (i, j, m) in antes {
            for s in 0..N {
                self.cel[i].cobre[s] -= m[s];
                self.cel[j].cobre[s] += m[s];
            }
        }
    }
}

/// Fogo que nunca apaga e não é de ninguém: fogareiro, fornalha.
#[derive(Clone, Copy, Debug)]
pub struct Fonte {
    pub pos: Vec3,
    pub raio: f32,
    pub potencia: f32,
}

/// Uma coisa do mundo durante um tique.
pub struct Presente<'a> {
    /// quem é do mesmo grupo não se esquenta nem se queima: a arma e a mão que a segura
    pub grupo: u32,
    pub pos: Vec3,
    pub raio: f32,
    pub no_chao: bool,
    pub m: &'a mut Materia,
    pub vivo: Option<&'a mut Vivo>,
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Quem {
    /// posição na lista de presentes
    Coisa(usize),
    Chao(usize),
}

/// O que aconteceu e o resto do jogo pode querer mostrar, tocar ou contar.
#[derive(Debug, Clone, Copy)]
pub enum Acontece {
    Pegou(Quem),
    Apagou(Quem),
    Vapor(Quem, f32),
    /// está queimando agora, com tantos quilowatts
    Arde(Quem, f32),
    Trincou(Quem, f32),
}

/// Um passo do mundo inteiro. Quem chama não precisa saber de regra nenhuma, e nenhuma regra sabe quem é quem.
pub fn tique(r: &Regras, chao: &mut Chao, coisas: &mut [Presente], fixas: &[Fonte], dt: f32) -> Vec<Acontece> {
    let mut out = vec![];
    // 1. quem está soltando fogo agora
    let grupos: Vec<u32> = coisas.iter().map(|c| c.grupo).collect();
    let mut fontes: Vec<(Fonte, Quem)> = fixas.iter().map(|f| (*f, Quem::Chao(usize::MAX))).collect();
    let metade = chao.lado * 0.5;
    for (i, c) in chao.cel.iter().enumerate().filter(|(_, c)| c.arde) {
        fontes.push((Fonte { pos: chao.centro(i), raio: metade, potencia: fogo(r, c) }, Quem::Chao(i)));
    }
    for (i, c) in coisas.iter().enumerate().filter(|(_, c)| c.m.arde) {
        fontes.push((Fonte { pos: c.pos, raio: c.raio, potencia: fogo(r, c.m) }, Quem::Coisa(i)));
    }

    // 2. cada coisa recebe calor do fogo e de quem encosta nela
    let quentes: Vec<(Vec3, f32, f32, f32)> = coisas.iter().map(|c| (c.pos, c.raio, c.m.temp, c.m.area)).collect();
    for (i, c) in coisas.iter_mut().enumerate() {
        let (mut calor, mut chama) = (0.0, false);
        for (f, dono) in &fontes {
            let d = f.pos.distance(c.pos);
            if d > 6.0 || matches!(dono, Quem::Coisa(j) if grupos[*j] == c.grupo) {
                continue;
            }
            // a chama sobe: alcança bem mais alto do que alcança para os lados
            let alcance = f.raio + c.raio + 0.12;
            let sobe = c.pos.y - f.pos.y;
            chama |= f.pos.xz().distance(c.pos.xz()) < alcance && sobe > -alcance && sobe < alcance + 0.5 * f.potencia.powf(0.4);
            calor += f.potencia * 0.7 / (12.57 * d.max(0.35).powi(2)) * c.m.area * 0.5;
        }
        for (j, &(p, raio, temp, area)) in quentes.iter().enumerate() {
            if grupos[j] != c.grupo && p.distance(c.pos) < raio + c.raio + 0.08 {
                // encostam pela área do menor dos dois
                calor += (temp - c.m.temp) * 0.15 * c.m.area.min(area).min(0.5);
            }
        }
        let quem = Quem::Coisa(i);
        let s = c.m.passo(r, calor, chama, dt);
        conta(&mut out, quem, &s);
        if let Some(v) = &mut c.vivo {
            v.passo(c.m, dt);
        }
        // o que queima de sólido vira fuligem, e a fuligem cai embaixo
        let fuma = r.materiais[c.m.material].fuma;
        if c.m.arde && c.m.resta > 0.0 && fuma > 0.0 {
            chao.derrama(c.pos, c.raio, &r.mistura("fuligem", fuma * c.m.area * dt));
        }
        if !c.no_chao {
            continue;
        }
        // 3. o pé pega o que está no chão, e o corpo pinga de volta
        for k in chao.perto(c.pos, c.raio * 0.6) {
            let cel = &mut chao.cel[k];
            let espaco = (c.m.cabe() - c.m.total()).max(0.0);
            let pega: Mistura = std::array::from_fn(|s| r.substancias.get(s).map_or(0.0, |q| cel.cobre[s] * q.gruda * 0.5 * dt));
            let limite = (espaco / pega.iter().sum::<f32>().max(1e-9)).min(1.0);
            for s in 0..N {
                let pinga = c.m.cobre[s] * 0.02 * dt;
                c.m.cobre[s] += pega[s] * limite - pinga;
                cel.cobre[s] += pinga - pega[s] * limite;
            }
            // chapa quente cozinha o que está em cima dela
            c.m.temp += (cel.temp - c.m.temp).max(0.0).min(300.0) * 0.002 * dt * if cel.arde { 1.0 } else { 0.4 };
        }
    }

    // 4. o chão: recebe fogo de cima e dos quadrados do lado, depois escorre
    let aceso: Vec<bool> = chao.cel.iter().map(|c| c.arde).collect();
    let mut de_fora = vec![false; chao.cel.len()];
    for (f, dono) in &fontes {
        if !matches!(dono, Quem::Chao(i) if *i != usize::MAX) && f.pos.y - f.raio < 0.35 {
            chao.perto(f.pos, f.raio + 0.1).into_iter().for_each(|k| de_fora[k] = true);
        }
    }
    let brasa: Vec<(usize, f32)> = quentes.iter().filter(|q| q.2 > 150.0 && q.0.y - q.1 < 0.35).flat_map(|q| chao.perto(q.0, q.1 * 0.5).into_iter().map(|k| (k, q.2))).collect();
    for (k, t) in brasa {
        chao.cel[k].temp += (t - chao.cel[k].temp).max(0.0) * 0.35 * dt;
    }
    for i in 0..chao.cel.len() {
        let c = &chao.cel[i];
        // quase todo o chão está seco e frio: pula
        if chao.solido[i] || c.total() < 1e-5 && c.temp < AMBIENTE + 1.0 && !c.arde {
            continue;
        }
        let chama = de_fora[i] || chao.vizinhos(i).any(|j| aceso[j]);
        let fundido = r.materiais[c.material].fixo.is_some();
        let s = chao.cel[i].passo(r, 0.0, chama, dt);
        if fundido {
            // o que cai na grade afunda no metal
            chao.cel[i].cobre.iter_mut().for_each(|q| *q *= 0.75f32.powf(dt * 10.0));
        }
        conta(&mut out, Quem::Chao(i), &s);
    }
    chao.escorre(r);
    // a vala volta a encher, e leva embora o que não é dela
    for (i, m) in std::mem::take(&mut chao.nascentes) {
        for (a, b) in chao.cel[i].cobre.iter_mut().zip(m) {
            *a += (b - *a) * (0.8 * dt).min(1.0);
        }
        chao.nascentes.push((i, m));
    }
    out
}

fn fogo(r: &Regras, m: &Materia) -> f32 {
    let liquido: f32 = r.substancias.iter().zip(m.cobre).filter(|(_, q)| *q > 0.0).map(|(s, _)| s.queima * s.energia).sum();
    let solido = if m.resta > 0.0 { r.materiais[m.material].potencia } else { 0.0 };
    (liquido + solido) * m.area
}

fn conta(out: &mut Vec<Acontece>, quem: Quem, s: &Saida) {
    if s.pegou {
        out.push(Acontece::Pegou(quem));
    }
    if s.apagou {
        out.push(Acontece::Apagou(quem));
    }
    if s.vapor > 1e-5 {
        out.push(Acontece::Vapor(quem, s.vapor));
    }
    if s.potencia > 0.0 {
        out.push(Acontece::Arde(quem, s.potencia));
    }
    if s.choque > 0.0 {
        out.push(Acontece::Trincou(quem, s.choque));
    }
}

/// Uma garrafa quebrou aqui: metade espirra em quem está perto, o resto vai para o chão.
pub fn espirra(chao: &mut Chao, coisas: &mut [Presente], p: Vec3, raio: f32, m: &Mistura) {
    let mut chega = *m;
    let area: f32 = coisas.iter().filter(|c| c.pos.distance(p) < raio + c.raio).map(|c| c.m.area).sum();
    for c in coisas.iter_mut().filter(|c| c.pos.distance(p) < raio + c.raio) {
        let k = 0.5 * c.m.area / area;
        let sobra = c.m.molha(&m.map(|q| q * k));
        for s in 0..N {
            chega[s] += sobra[s] - m[s] * k;
        }
    }
    chao.derrama(p, raio * 0.6, &chega);
}

#[cfg(test)]
mod testes {
    use super::*;

    struct Cena {
        r: Regras,
        chao: Chao,
        coisas: Vec<(Vec3, f32, Materia, Option<Vivo>)>,
        fixas: Vec<Fonte>,
    }

    impl Cena {
        fn nova() -> Self {
            let r = Regras::carrega();
            let chao = Chao::novo(&r, Vec2::splat(-5.0), Vec2::splat(5.0), 0.2);
            Self { r, chao, coisas: vec![], fixas: vec![] }
        }
        fn poe(&mut self, p: Vec3, raio: f32, m: Materia, v: Option<Vivo>) -> usize {
            self.coisas.push((p, raio, m, v));
            self.coisas.len() - 1
        }
        fn gente(&mut self, p: Vec3) -> usize {
            let m = Materia::gente(&self.r);
            self.poe(p, 0.35, m, Some(Vivo::novo(70.0, 0.0)))
        }
        fn idolo(&mut self, p: Vec3) -> usize {
            let m = Materia::idolo(&self.r);
            self.poe(p, 0.6, m, None)
        }
        fn roda(&mut self, segundos: f32) -> Vec<Acontece> {
            let mut tudo = vec![];
            for _ in 0..(segundos * 10.0) as usize {
                let mut v: Vec<Presente> = self.coisas.iter_mut().enumerate().map(|(i, (p, raio, m, v))| Presente { grupo: i as u32 + 1, pos: *p, raio: *raio, no_chao: true, m, vivo: v.as_mut() }).collect();
                tudo.extend(tique(&self.r, &mut self.chao, &mut v, &self.fixas, 0.1));
            }
            tudo
        }
        fn derrama(&mut self, p: Vec3, nome: &str, litros: f32) {
            let m = self.r.mistura(nome, litros);
            self.chao.derrama(p, 0.3, &m);
        }
        fn joga(&mut self, p: Vec3, nome: &str, litros: f32) {
            let m = self.r.mistura(nome, litros);
            let mut v: Vec<Presente> = self.coisas.iter_mut().enumerate().map(|(i, (p, raio, m, v))| Presente { grupo: i as u32 + 1, pos: *p, raio: *raio, no_chao: true, m, vivo: v.as_mut() }).collect();
            espirra(&mut self.chao, &mut v, p, 0.8, &m);
        }
    }

    /// O caso dos gatos. Repare que nenhuma regra fala de gato, de bebida ou de sujeira na pata.
    #[test]
    fn bicho_que_pisa_na_poca_fica_bebado_e_gente_nao() {
        let mut c = Cena::nova();
        c.derrama(Vec3::ZERO, "aguardente", 1.4);
        let pelo = Materia::viva(c.r.material("pelo"), 0.6, 0.28);
        let gato = c.poe(Vec3::ZERO, 0.16, pelo, Some(Vivo::novo(4.0, 0.003)));
        let pessoa = c.gente(Vec3::ZERO);
        c.roda(4.0);
        // os dois saem da poça e vão embora
        c.coisas[gato].0.x = 4.0;
        c.coisas[pessoa].0.x = -4.0;
        c.roda(8.0);
        let (g, p) = (c.coisas[gato].3.as_ref().unwrap().efeitos(&c.r), c.coisas[pessoa].3.as_ref().unwrap().efeitos(&c.r));
        assert!(g.embriaguez > 0.5, "gato: {g:?}");
        assert_eq!(p.embriaguez, 0.0);
        // mas a pessoa saiu ensopada de aguardente, e isso queima
        assert!(c.coisas[pessoa].2.cobre[c.r.sub("aguardente")] > 0.02);
    }

    #[test]
    fn fogo_corre_pelo_rastro_de_oleo_ate_a_bandeira() {
        for (com_oleo, esperado) in [(true, true), (false, false)] {
            let mut c = Cena::nova();
            c.fixas.push(Fonte { pos: Vec3::new(-3.0, 0.2, 0.0), raio: 0.25, potencia: 20.0 });
            if com_oleo {
                for i in 0..31 {
                    c.derrama(Vec3::new(-3.0 + i as f32 * 0.2, 0.0, 0.0), "oleo", 0.12);
                }
            }
            let pano = Materia::nova(c.r.material("pano"), 0.4, 0.6);
            let b = c.poe(Vec3::new(3.0, 0.3, 0.0), 0.3, pano, None);
            c.roda(20.0);
            assert_eq!(c.coisas[b].2.resta < 1.0, esperado, "com óleo: {com_oleo}");
        }
    }

    #[test]
    fn molhado_nao_pega_fogo_e_agua_apaga() {
        let mut c = Cena::nova();
        let pano = || Materia::nova(Regras::carrega().material("pano"), 0.4, 0.6);
        let (seco, molhado) = (c.poe(Vec3::new(-2.0, 0.3, 0.0), 0.3, pano(), None), c.poe(Vec3::new(2.0, 0.3, 0.0), 0.3, pano(), None));
        for x in [-2.0, 2.0] {
            c.fixas.push(Fonte { pos: Vec3::new(x, 0.2, 0.3), raio: 0.2, potencia: 8.0 });
        }
        c.joga(Vec3::new(2.0, 0.3, 0.0), "agua", 0.6);
        c.roda(1.5);
        assert!(c.coisas[seco].2.arde && !c.coisas[molhado].2.arde);
        c.fixas.clear();
        c.joga(Vec3::new(-2.0, 0.3, 0.0), "agua", 0.6);
        c.roda(0.2);
        assert!(!c.coisas[seco].2.arde);
    }

    /// A lamparina da Vigília: arde sozinha para sempre, a água apaga, e não põe fogo em quem passa do lado.
    #[test]
    fn lamparina_arde_ate_alguem_molhar() {
        let mut c = Cena::nova();
        let mut pavio = Materia::nova(c.r.material("pavio"), 0.3, 0.09);
        pavio.arde = true;
        let luz = c.poe(Vec3::new(0.0, 1.11, 0.0), 0.14, pavio, None);
        let gente = Materia::gente(&c.r);
        let perto = c.poe(Vec3::new(0.65, 0.9, 0.0), 0.35, gente, None);
        c.roda(60.0);
        assert!(c.coisas[luz].2.arde && c.coisas[luz].2.resta > 0.95, "apagou sozinha: resta {}", c.coisas[luz].2.resta);
        assert!(!c.coisas[perto].2.arde && c.coisas[perto].2.dano < 1.0, "queimou quem estava do lado: {}", c.coisas[perto].2.dano);
        c.joga(Vec3::new(0.0, 1.11, 0.0), "agua", 0.6);
        c.roda(0.5);
        assert!(!c.coisas[luz].2.arde);
    }

    /// Um Repetido é vidro: esquentar e molhar tira muito mais que só esquentar.
    #[test]
    fn vidro_quente_molhado_trinca() {
        let mut c = Cena::nova();
        let mut m = Materia::nova(c.r.material("obsidiana"), 9.0, 1.5);
        m.temp = 450.0;
        let (seco, molhado) = (c.poe(Vec3::new(-4.0, 1.0, 0.0), 0.36, m.clone(), None), c.poe(Vec3::new(4.0, 1.0, 0.0), 0.36, m, None));
        c.joga(Vec3::new(4.0, 1.0, 0.0), "agua", 1.2);
        c.roda(2.0);
        let (a, b) = (c.coisas[seco].2.dano, c.coisas[molhado].2.dano);
        assert!(b > a + 15.0, "seco {a}, molhado {b}");
    }

    #[test]
    fn idolo_em_brasa_trinca_com_agua_e_frio_nao() {
        let mut c = Cena::nova();
        let (frio, quente) = (c.idolo(Vec3::new(-3.0, 0.9, 0.0)), c.idolo(Vec3::new(3.0, 0.9, 0.0)));
        c.joga(Vec3::new(3.0, 0.9, 0.0), "oleo", 1.2);
        c.fixas.push(Fonte { pos: Vec3::new(3.0, 0.9, 0.5), raio: 0.2, potencia: 8.0 });
        c.roda(9.0);
        let t = c.coisas[quente].2.temp;
        assert!(t > 250.0, "óleo em chamas devia deixar o ferro em brasa: {t}");
        c.fixas.clear();
        let antes = c.coisas[quente].2.dano;
        c.joga(Vec3::new(3.0, 0.9, 0.0), "agua", 1.5);
        c.joga(Vec3::new(-3.0, 0.9, 0.0), "agua", 1.5);
        let v = c.roda(0.5);
        assert!(c.coisas[quente].2.dano > antes + 5.0, "{antes} -> {}", c.coisas[quente].2.dano);
        assert_eq!(c.coisas[frio].2.dano, 0.0);
        assert!(v.iter().any(|a| matches!(a, Acontece::Vapor(..))));
    }

    #[test]
    fn quem_esta_coberto_de_oleo_vira_tocha_e_quem_nao_esta_so_se_esquenta() {
        let mut c = Cena::nova();
        let (limpo, sujo) = (c.gente(Vec3::new(-2.0, 0.9, 0.0)), c.gente(Vec3::new(2.0, 0.9, 0.0)));
        c.joga(Vec3::new(2.0, 0.9, 0.0), "oleo", 0.8);
        for x in [-2.0, 2.0] {
            c.fixas.push(Fonte { pos: Vec3::new(x, 0.9, 0.5), raio: 0.2, potencia: 8.0 });
        }
        c.roda(6.0);
        assert!(c.coisas[limpo].2.dano < 3.0, "{}", c.coisas[limpo].2.dano);
        assert!(c.coisas[sujo].2.dano > 15.0, "{}", c.coisas[sujo].2.dano);
    }

    #[test]
    fn agua_lava_oleo() {
        let mut c = Cena::nova();
        let p = c.gente(Vec3::new(0.0, 0.9, 0.0));
        c.joga(Vec3::new(0.0, 0.9, 0.0), "oleo", 0.6);
        let sujo = c.coisas[p].2.cobre[c.r.sub("oleo")];
        for _ in 0..3 {
            c.joga(Vec3::new(0.0, 0.9, 0.0), "agua", 1.5);
        }
        assert!(c.coisas[p].2.cobre[c.r.sub("oleo")] < sujo * 0.2);
    }

    #[test]
    fn agua_na_grade_vira_vapor() {
        let mut c = Cena::nova();
        let fundido = c.r.material("fundido");
        c.chao.cel.iter_mut().for_each(|m| m.material = fundido);
        c.derrama(Vec3::ZERO, "agua", 1.0);
        let v = c.roda(1.0);
        assert!(v.iter().map(|a| if let Acontece::Vapor(_, q) = a { *q } else { 0.0 }).sum::<f32>() > 0.3);
    }

    #[test]
    fn poca_se_espalha_sem_criar_nem_perder_liquido() {
        let mut c = Cena::nova();
        c.derrama(Vec3::ZERO, "oleo", 3.0);
        let area = |c: &Cena| c.chao.cel.iter().filter(|m| m.total() > 0.005).count();
        let antes = area(&c);
        c.roda(10.0);
        let total: f32 = c.chao.cel.iter().map(|m| m.total()).sum();
        assert!((total - 3.0).abs() < 0.01, "{total}");
        assert!(area(&c) > antes * 3, "{antes} -> {}", area(&c));
    }

    /// A epidemia: só o primeiro pisou na poça. O segundo limpou o primeiro.
    #[test]
    fn lamber_um_bebado_embebeda() {
        let r = Regras::carrega();
        let pelo = || Materia::viva(r.material("pelo"), 0.6, 0.28);
        let (mut sujo, mut limpo, mut quem) = (pelo(), pelo(), Vivo::novo(3.0, 0.0));
        sujo.molha(&r.mistura("aguardente", 0.05));
        let antes = sujo.total();
        for _ in 0..80 {
            let m = tira(&mut sujo.cobre, 0.004 * 0.1);
            quem.lambeu(&mut limpo, &m);
        }
        assert!(quem.efeitos(&r).embriaguez > 0.5, "{:?}", quem.efeitos(&r));
        // nada se perdeu no caminho, e o focinho dele agora também está sujo
        assert!((sujo.total() + limpo.total() + quem.engoliu.iter().sum::<f32>() - antes).abs() < 1e-5);
        assert!(limpo.cobre[r.sub("aguardente")] > 0.001);
    }

    #[test]
    fn o_que_queima_deixa_fuligem_no_chao() {
        let mut c = Cena::nova();
        let pano = Materia::nova(c.r.material("pano"), 0.4, 0.6);
        c.poe(Vec3::new(0.0, 0.3, 0.0), 0.3, pano, None);
        c.fixas.push(Fonte { pos: Vec3::new(0.0, 0.2, 0.3), raio: 0.2, potencia: 8.0 });
        c.roda(8.0);
        let f = c.r.sub("fuligem");
        assert!(c.chao.cel.iter().map(|m| m.cobre[f]).sum::<f32>() > 0.01);
    }

    /// A espada de quem luta: ferro, um quilo.
    fn lamina(r: &Regras) -> Materia {
        Materia::nova(r.material("ferro"), 1.0, 0.12)
    }

    #[test]
    fn a_lamina_passa_o_que_carrega() {
        let r = Regras::carrega();
        let (mut l, mut i) = (lamina(&r), Materia::idolo(&r));
        l.molha(&r.mistura("oleo", 0.5));
        let cheia = l.total();
        encosta(&r, &mut l, &mut i, 1.0);
        let uma = i.total();
        assert!(uma > 0.2 * cheia && (l.total() + uma - cheia).abs() < 1e-5, "nada some no caminho");
        encosta(&r, &mut l, &mut i, 2.0);
        assert!(i.total() - uma > uma, "golpe que passa em dobro");
    }

    #[test]
    fn lamina_em_brasa_acende_oleo_e_a_fria_nao() {
        let r = Regras::carrega();
        for (quente, pega) in [(false, false), (true, true)] {
            let (mut l, mut i) = (lamina(&r), Materia::idolo(&r));
            i.molha(&r.mistura("oleo", 0.4));
            if quente {
                l.forja(&r, 260.0);
                assert!(l.temp > 500.0, "{}", l.temp);
            }
            encosta(&r, &mut l, &mut i, 1.0);
            i.passo(&r, 0.0, false, 0.1);
            assert_eq!(i.arde, pega);
        }
    }

    #[test]
    fn martelo_demora_a_esquentar_e_guarda_o_calor() {
        let r = Regras::carrega();
        let (mut faca, mut martelo) = (Materia::nova(r.material("ferro"), 0.45, 0.11), Materia::nova(r.material("ferro"), 4.0, 0.12));
        for m in [&mut faca, &mut martelo] {
            m.forja(&r, 260.0);
        }
        assert!(faca.temp > 2.0 * martelo.temp);
        martelo.forja(&r, 1e5);
        for _ in 0..600 {
            faca.passo(&r, 0.0, false, 0.1);
            martelo.passo(&r, 0.0, false, 0.1);
        }
        assert!(faca.temp < 150.0 && martelo.temp > 500.0, "depois de um minuto: faca {:.0}, martelo {:.0}", faca.temp, martelo.temp);
    }

    #[test]
    fn a_arma_quente_nao_queima_a_mao_que_a_segura() {
        let r = Regras::carrega();
        for (mesmo, queima) in [(true, false), (false, true)] {
            let (mut mao, mut l) = (Materia::gente(&r), lamina(&r));
            l.forja(&r, 1e4);
            for _ in 0..30 {
                let mut chao = Chao::novo(&r, Vec2::splat(-1.0), Vec2::splat(1.0), 0.2);
                let mut v = [Presente { grupo: 1, pos: Vec3::Y, raio: 0.35, no_chao: false, m: &mut mao, vivo: None }, Presente { grupo: if mesmo { 1 } else { 2 }, pos: Vec3::Y, raio: 0.2, no_chao: false, m: &mut l, vivo: None }];
                tique(&r, &mut chao, &mut v, &[], 0.1);
            }
            assert_eq!(mao.temp > 35.0, queima, "{}", mao.temp);
        }
    }

    fn crina(r: &Regras) -> Materia {
        Materia::crina(r, 520.0)
    }

    #[test]
    fn agua_apaga_a_crina_e_machuca() {
        let r = Regras::carrega();
        let mut b = crina(&r);
        b.molha(&r.mistura("agua", 0.3));
        b.passo(&r, 0.0, false, 0.1);
        assert!(b.temp < 160.0 && b.dano > 30.0, "{:.0} graus, dano {:.0}", b.temp, b.dano);
    }

    /// Reacender molhado é têmpera: a água ferve de uma vez e a crina trinca. Por isso ele se sacode antes.
    #[test]
    fn reacender_molhado_machuca_e_seco_nao() {
        let r = Regras::carrega();
        let doi = |agua: f32| {
            let mut b = Materia::crina(&r, 90.0);
            b.molha(&r.mistura("agua", agua));
            b.forja(&r, 400.0);
            (0..10).for_each(|_| drop(b.passo(&r, 0.0, false, 0.1)));
            b.dano
        };
        // encharcado, uma sacudida inteira basta
        let mut pelo = r.mistura("agua", 0.12);
        (0..25).for_each(|_| { sacode(&r, &mut pelo, crate::matilha::SACODE / 25.0); });
        let sobra = pelo[r.sub("agua")];
        assert!(doi(0.09) > 15.0 && doi(sobra) == 0.0 && doi(0.0) == 0.0, "sobrou {sobra}");
    }

    #[test]
    fn laminas_molhadas_apagam_a_crina_aos_poucos() {
        let r = Regras::carrega();
        let mut b = crina(&r);
        let mut par = [0, 1].map(|_| Materia::nova(r.material("ferro"), 0.45, 0.11));
        par.iter_mut().for_each(|l| { l.molha(&r.mistura("agua", 0.1)); });
        let mut golpes = 0;
        while b.temp > 160.0 && golpes < 40 {
            encosta(&r, &mut par[golpes % 2], &mut b, 2.0);
            b.passo(&r, 0.0, false, 0.1);
            golpes += 1;
        }
        assert!((3..12).contains(&golpes), "{golpes} golpes");
    }

    #[test]
    fn bater_em_quem_esta_em_brasa_esquenta_a_lamina() {
        let r = Regras::carrega();
        let (mut l, mut b) = (lamina(&r), crina(&r));
        encosta(&r, &mut l, &mut b, 1.0);
        assert!(l.temp > 25.0 && b.temp < 520.0);
    }

    /// O unguento passa para a carne, o chá assenta a cabeça e o mel prende o pé.
    #[test]
    fn cada_remedio_cura_de_um_jeito() {
        let r = Regras::carrega();
        let mut corpo = Materia::gente(&r);
        corpo.molha(&r.mistura("unguento", 0.12));
        let dado: f32 = (0..600).map(|_| Vivo::absorve(&r, &mut corpo, 1.0 / 60.0)).sum();
        assert!((26.0..31.0).contains(&dado) && corpo.total() < 0.01, "{dado}");
        let mut v = Vivo::novo(70.0, 0.0);
        v.engole(&r.mistura("aguardente", 0.36));
        let antes = v.efeitos(&r).embriaguez;
        v.engole(&r.mistura("cha", 0.25));
        assert!(antes > 0.6 && v.efeitos(&r).embriaguez < antes * 0.5 && v.efeitos(&r).cura > 0.3);
        v.engole(&r.mistura("cha", 1.0));
        assert_eq!(v.efeitos(&r).embriaguez, 0.0);
    }
}
