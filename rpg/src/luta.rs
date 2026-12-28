//! As regras da luta, em conta pura: o que cada golpe faz, quando a guarda apara, o que é postura e o que é ímpeto.
//!
//! Nada aqui conhece o herói, o ídolo ou o brasenho. Os números ficam em `assets/regras/armas.json`: arma nova é tabela nova.
use bevy::prelude::*;
use serde::Deserialize;

fn um() -> f32 {
    1.0
}
fn cone() -> f32 {
    0.25
}
fn fica() -> f32 {
    0.6
}
fn empurra() -> f32 {
    1.6
}

/// Tudo que define um golpe. Mexer no "peso" da luta é mexer aqui. Tempos em segundos, já contando a velocidade.
#[derive(Deserialize, Debug, Clone)]
#[serde(deny_unknown_fields)]
pub struct Golpe {
    pub anim: String,
    pub vel: f32,
    /// janelas em que machuca: (começo, fim, mão). Mão 0 = direita, 1 = esquerda, 2 = as duas, 9 = o pé
    pub bate: Vec<(f32, f32, u8)>,
    /// a partir daqui dá para emendar o próximo golpe, defender ou esquivar
    pub solta: f32,
    pub fim: f32,
    pub avanco: f32,
    pub alcance: f32,
    /// abertura: 1 = só na frente, 0 = meia-lua, abaixo de -1 = em volta toda
    #[serde(default = "cone")]
    pub cone: f32,
    pub dano: f32,
    pub postura: f32,
    pub tremor: f32,
    /// interrompe quem apanha
    #[serde(default)]
    pub forte: bool,
    /// não é interrompido por golpe fraco
    #[serde(default)]
    pub firme: bool,
    #[serde(default = "empurra")]
    pub empurra: f32,
    /// para onde o corte passa na tela: a câmera vai junto
    #[serde(default)]
    pub lado: (f32, f32),
    pub chao: Option<NoChao>,
    /// quantas vezes mais dano em quem está com a postura quebrada
    #[serde(default = "um")]
    pub aberto: f32,
    /// quanto da matéria da lâmina passa para o alvo
    #[serde(default = "um")]
    pub passa: f32,
    /// sacode para a volta o que estiver cobrindo o alvo
    #[serde(default)]
    pub espirra: bool,
    /// agarra e atira: velocidade com que o inimigo sai voando
    #[serde(default)]
    pub joga: f32,
}

/// Direções vistas do corpo: x = para fora, y = para cima, z = para a frente.
#[derive(Deserialize, Debug, Clone, Copy)]
pub struct Porte {
    pub braco: Vec3,
    pub antebraco: Vec3,
    pub lamina: Vec3,
    /// quanto disso vence o balanço da corrida
    pub quanto: f32,
}

/// Tempo de clipe para um tempo de jogo. O golpe arma rápido, segura um instante no alto, desce acelerando e assenta devagar; os
/// momentos que o jogo conhece (`a` = começa a cortar, `b` = para, `fim`) caem exatamente onde cairiam sem isso.
pub fn curva(t: f32, a: f32, b: f32, fim: f32) -> f32 {
    match t {
        t if t < a => {
            let (u, k) = (t / a, 0.75 * (a / 0.30).min(1.0));
            a * (u + k * (u * std::f32::consts::TAU).sin() / std::f32::consts::TAU)
        }
        t if t < b => t,
        _ => b + (fim - b) * (1.0 - (1.0 - ((t - b) / (fim - b).max(0.01)).clamp(0.0, 1.0)).powf(1.5)),
    }
}

impl Golpe {
    /// Em que ponto do clipe este golpe está.
    pub fn quadro(&self, t: f32) -> f32 {
        let (a, b) = self.bate.iter().fold((self.fim, 0.0f32), |x, j| (x.0.min(j.0), x.1.max(j.1)));
        self.vel * if b > 0.0 { curva(t, a.max(0.01), b, self.fim) } else { t }
    }
}

/// O golpe termina no chão: quem está em volta sente, e a faísca pode acender o que estiver derramado.
#[derive(Deserialize, Debug, Clone, Copy)]
#[serde(deny_unknown_fields)]
pub struct NoChao {
    pub raio: f32,
    pub faiscas: u32,
    /// segundos que a faísca continua acesa no chão. Aguardente pega na hora; óleo precisa de uns 0,35
    pub brasa: f32,
}

#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Mao {
    pub no: String,
    /// onde a parte que corta começa e termina, visto do osso da mão (medido por `ferramentas/armas.py`)
    pub pe: Vec3,
    pub ponta: Vec3,
}

/// O estilo de luta que a arma pede. Não é postura que se troca num botão: vem com ela.
#[derive(Deserialize, Debug, Clone, Copy, PartialEq, Eq, Default)]
#[serde(rename_all = "snake_case")]
pub enum Jeito {
    #[default]
    Nenhum,
    /// vale na ponta: longe dói mais, colado quase não dói
    Ponta,
    /// aparou, o golpe seguinte é uma resposta
    Resposta,
    /// o golpe pesado agarra e arremessa
    Agarra,
}

impl Jeito {
    /// Quanto vale um golpe em quem está a esta distância (já sem o raio dele), para uma arma deste alcance.
    pub fn vale(self, dist: f32, alcance: f32) -> f32 {
        match self {
            Jeito::Ponta if dist > alcance * 0.50 => 1.35,
            Jeito::Ponta if dist < alcance * 0.30 => 0.55,
            _ => 1.0,
        }
    }
}

#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Arma {
    pub id: String,
    pub nome: String,
    pub material: String,
    pub massa: f32,
    pub area: f32,
    /// barras de ímpeto por 100 de dano
    pub impeto: f32,
    pub maos: Vec<Mao>,
    /// tem fio: corta pano. Martelo só empurra
    #[serde(default)]
    pub fio: bool,
    pub guarda: String,
    /// arma grande vai no ombro quando ele não está lutando: para onde ela aponta, visto do corpo
    pub ombro: Option<Vec3>,
    /// como os braços levam a arma andando: em paz e em luta
    pub porte: [Porte; 2],
    pub combo: Vec<Golpe>,
    pub pesado: Golpe,
    pub habilidades: Vec<String>,
    #[serde(default)]
    pub jeito: Jeito,
    /// o golpe que vem depois de aparar, para quem responde
    pub resposta: Option<Golpe>,
    /// a que distância do inimigo a ajuda do jogo para de andar
    #[serde(default = "fica")]
    pub fica: f32,
    /// quanto ela facilita aparar
    #[serde(default = "um")]
    pub aparo: f32,
    /// o jeito dela, dito em uma linha
    pub diz: String,
}

#[derive(Deserialize, Debug, Clone, Copy, PartialEq, Eq, Default)]
#[serde(rename_all = "snake_case")]
pub enum Efeito {
    #[default]
    Nada,
    Banha,
    Sopro,
}

#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Habilidade {
    pub id: String,
    pub nome: String,
    pub diz: String,
    pub custo: u8,
    pub golpes: Vec<Golpe>,
    /// precisa ser aprendida num ramo
    #[serde(default)]
    pub ramo: bool,
    /// vale com qualquer arma
    #[serde(default)]
    pub sempre: bool,
    #[serde(default)]
    pub efeito: Efeito,
}

/// Quanto o jogo ajuda.
#[derive(Deserialize, Debug, Clone)]
#[serde(deny_unknown_fields)]
pub struct Modo {
    pub nome: String,
    pub recebe: f32,
    /// tamanho das janelas de aparar e de esquivar em cima da hora
    pub janela: f32,
    /// quantos inimigos podem atacar ao mesmo tempo
    pub fichas: usize,
}

#[derive(Resource, Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Armas {
    pub armas: Vec<Arma>,
    pub chute: Golpe,
    pub habilidades: Vec<Habilidade>,
    modos: Vec<Modo>,
    #[serde(skip)]
    pub modo: usize,
}

/// De onde saiu um golpe.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum De {
    Combo,
    Pesado,
    Chute,
    Resposta,
    /// posição em `Armas::habilidades`
    Habilidade(u8),
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Qual {
    pub arma: u8,
    pub de: De,
    pub n: u8,
}

impl Armas {
    pub fn carrega() -> Self {
        let mut a: Self = serde_json::from_str(include_str!("../assets/regras/armas.json")).expect("assets/regras/armas.json");
        a.modo = 1;
        a
    }
    pub fn golpe(&self, q: Qual) -> &Golpe {
        let a = &self.armas[q.arma as usize];
        match q.de {
            De::Combo => &a.combo[q.n as usize % a.combo.len()],
            De::Pesado => &a.pesado,
            De::Chute => &self.chute,
            De::Resposta => a.resposta.as_ref().unwrap_or(&a.pesado),
            De::Habilidade(h) => &self.habilidades[h as usize].golpes[q.n as usize],
        }
    }
    /// O golpe que vem sozinho depois deste (habilidade de mais de um tempo).
    pub fn seguinte(&self, q: Qual) -> Option<Qual> {
        let De::Habilidade(h) = q.de else { return None };
        ((q.n as usize) + 1 < self.habilidades[h as usize].golpes.len()).then_some(Qual { n: q.n + 1, ..q })
    }
    pub fn acha(&self, id: &str) -> usize {
        self.armas.iter().position(|a| a.id == id).unwrap_or_else(|| panic!("não existe a arma {id}"))
    }
    pub fn habilidade(&self, id: &str) -> usize {
        self.habilidades.iter().position(|a| a.id == id).unwrap_or_else(|| panic!("não existe a habilidade {id}"))
    }
    pub fn modo(&self) -> &Modo {
        &self.modos[self.modo]
    }
    pub fn poe_modo(&mut self, nome: &str) {
        self.modo = self.modos.iter().position(|m| m.nome == nome).unwrap_or(self.modo);
    }
    pub fn troca_modo(&mut self) {
        self.modo = (self.modo + 1) % self.modos.len();
    }
}

/// A barra que bater enche. Cada parte cheia vale uma habilidade.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Impeto(pub f32);

impl Impeto {
    pub const CHEIO: f32 = 2.0;
    pub fn ganha(&mut self, q: f32) {
        self.0 = (self.0 + q).clamp(0.0, Self::CHEIO);
    }
    pub fn tem(&self, custo: u8) -> bool {
        self.0 + 1e-4 >= custo as f32
    }
    pub fn gasta(&mut self, custo: u8) -> bool {
        let pode = self.tem(custo);
        if pode {
            self.0 = (self.0 - custo as f32).max(0.0);
        }
        pode
    }
}

/// O equilíbrio de um inimigo. Enche apanhando; cheia, ele fica aberto por um tempo e tudo dói mais.
#[derive(Clone, Copy, Debug)]
pub struct Postura {
    pub atual: f32,
    pub cheia: f32,
    /// segundos que ainda fica aberto
    pub aberto: f32,
    /// quanto dura cada abertura
    pub dura: f32,
    folga: f32,
}

impl Postura {
    /// sem apanhar por este tempo, começa a se recompor
    const RESPIRO: f32 = 2.5;
    /// parte da barra que volta por segundo
    const VOLTA: f32 = 0.12;
    pub const DANO_ABERTO: f32 = 1.6;

    pub fn nova(cheia: f32, dura: f32) -> Self {
        Self { atual: 0.0, cheia, aberto: 0.0, dura, folga: 0.0 }
    }
    /// Devolve true no instante em que quebra.
    pub fn bate(&mut self, q: f32) -> bool {
        // quem já está aberto não enche de novo: senão dava para prender para sempre
        if self.aberto > 0.0 || q <= 0.0 {
            return false;
        }
        self.atual += q;
        self.folga = Self::RESPIRO;
        if self.atual < self.cheia {
            return false;
        }
        self.atual = self.cheia;
        self.aberto = self.dura;
        true
    }
    pub fn passa(&mut self, dt: f32) {
        if self.aberto > 0.0 {
            self.aberto = (self.aberto - dt).max(0.0);
            if self.aberto == 0.0 {
                self.atual = 0.0;
            }
        } else if self.folga > 0.0 {
            self.folga -= dt;
        } else {
            self.atual = (self.atual - self.cheia * Self::VOLTA * dt).max(0.0);
        }
    }
    pub fn fracao(&self) -> f32 {
        if self.aberto > 0.0 { self.aberto / self.dura } else { self.atual / self.cheia }
    }
}

/// O que a build do jogador muda num golpe. Tudo é multiplicador.
#[derive(Clone, Copy, Debug)]
pub struct Forca {
    pub dano: f32,
    pub postura: f32,
    pub contra: f32,
    pub aberto: f32,
}

impl Default for Forca {
    fn default() -> Self {
        Self { dano: 1.0, postura: 1.0, contra: 1.0, aberto: 1.0 }
    }
}

/// O que um golpe tira de verdade, depois de olhar como o alvo estava.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Conta {
    pub dano: f32,
    pub postura: f32,
    /// pegou o alvo no meio do ataque dele
    pub contra: bool,
}

pub fn conta(g: &Golpe, f: &Forca, alvo: &Postura, atacando: bool) -> Conta {
    let aberto = alvo.aberto > 0.0;
    // contra-golpe: acertar quem está armando o bote tira mais e desequilibra muito mais
    let contra = atacando && !aberto;
    let dano = g.dano * f.dano * if aberto { Postura::DANO_ABERTO * g.aberto * f.aberto } else { 1.0 } * if contra { 1.25 * f.contra } else { 1.0 };
    Conta { dano, postura: g.postura * f.postura * if contra { 1.6 * f.contra } else { 1.0 }, contra }
}

/// Um golpe vindo para cima do herói.
#[derive(Clone, Copy, Debug)]
pub struct Ataque {
    pub dano: f32,
    /// de onde vem para onde vai
    pub dir: Vec3,
    /// onde está quem bateu
    pub de: Vec3,
    /// atravessa firmeza e empurra mesmo quem defende
    pub forte: bool,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Defesa {
    /// guarda erguida em cima da hora: não machuca e desequilibra quem bateu
    Apara,
    /// segurou: passa um resto
    Segura,
    /// de costas para o golpe, ou tarde demais
    Falha,
}

/// segundos depois de erguer a guarda em que ela apara
pub const JANELA_APARO: f32 = 0.20;

pub fn defende(ha: f32, frente: Vec3, vem: Vec3, janela: f32) -> Defesa {
    // a guarda cobre pouco mais que a frente toda
    if frente.dot(-vem) < -0.15 {
        Defesa::Falha
    } else if ha <= JANELA_APARO * janela {
        Defesa::Apara
    } else {
        Defesa::Segura
    }
}

/// Quem o golpe procura. `quer` é para onde o jogador empurra a alavanca (zero = nenhuma direção), `olha` é a câmera.
/// Perto conta, mas o lado para onde ele aponta conta mais: é o que deixa escolher um no meio da matilha.
pub fn mira(quer: Vec3, olha: Vec3, travado: Option<usize>, alvos: &[Vec3], alcance: f32) -> Option<usize> {
    if let Some(i) = travado.filter(|i| alvos[*i].length() < alcance + 2.5) {
        // com a mira travada só muda de alvo quem empurra a alavanca claramente para outro
        let foge = quer != Vec3::ZERO && alvos[i].normalize_or_zero().dot(quer.normalize()) < 0.2;
        if !foge {
            return Some(i);
        }
    }
    let (rumo, peso) = if quer != Vec3::ZERO { (quer.normalize(), 3.0) } else { (olha.normalize_or_zero(), 0.8) };
    alvos
        .iter()
        .enumerate()
        .filter(|(_, d)| d.length() < alcance)
        .map(|(i, d)| (i, d.length() + (1.0 - d.normalize_or_zero().dot(rumo)) * peso))
        .filter(|(i, _)| quer == Vec3::ZERO || alvos[*i].normalize_or_zero().dot(rumo) > -0.2)
        .min_by(|a, b| a.1.total_cmp(&b.1))
        .map(|x| x.0)
}

/// Quanto andar no golpe para chegar em quem está a `dist` (já sem os raios dos corpos): o jogo completa um pouco do que falta.
pub fn passada(avanco: f32, dist: Option<f32>) -> f32 {
    const AJUDA: f32 = 1.2;
    match dist {
        Some(d) if d <= avanco + AJUDA => d.max(0.0),
        _ => avanco,
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    fn golpe(id: &str, n: u8) -> (Armas, Qual) {
        let a = Armas::carrega();
        let q = Qual { arma: a.acha(id) as u8, de: De::Combo, n };
        (a, q)
    }

    #[test]
    fn a_curva_do_golpe_nao_mexe_na_hora_do_corte() {
        let a = Armas::carrega();
        let todos = a.armas.iter().flat_map(|x| x.combo.iter().chain([&x.pesado]).chain(&x.resposta)).chain([&a.chute]).chain(a.habilidades.iter().flat_map(|h| &h.golpes));
        for g in todos.filter(|g| !g.bate.is_empty()) {
            let (a, b) = (g.bate.iter().fold(9.0f32, |x, j| x.min(j.0)), g.bate.iter().fold(0.0f32, |x, j| x.max(j.1)));
            for t in [a, b, g.fim] {
                assert!((g.quadro(t) - g.vel * t).abs() < 1e-3, "{} em {t}", g.anim);
            }
            let mut antes = -1.0;
            for i in 0..200 {
                let c = g.quadro(g.fim * i as f32 / 199.0);
                assert!(c >= antes, "{} volta no tempo", g.anim);
                antes = c;
            }
        }
    }

    #[test]
    fn as_janelas_de_cada_golpe_fazem_sentido() {
        let a = Armas::carrega();
        let todos = a.armas.iter().flat_map(|x| x.combo.iter().chain([&x.pesado]).chain(&x.resposta)).chain(a.habilidades.iter().flat_map(|h| &h.golpes)).chain([&a.chute]);
        for g in todos {
            assert!(g.solta <= g.fim, "{}: solta depois do fim", g.anim);
            for (i, b) in g.bate.iter().enumerate() {
                assert!(b.0 < b.1 && b.0 <= g.solta, "{}: janela {i} torta", g.anim);
                assert!(i == 0 || b.0 >= g.bate[i - 1].1 - 1e-3, "{}: janelas se atropelam", g.anim);
            }
        }
        for x in &a.armas {
            x.habilidades.iter().for_each(|h| { a.habilidade(h); });
            assert!(x.habilidades.iter().any(|h| !a.habilidades[a.habilidade(h)].ramo), "{} começa sem habilidade nenhuma", x.id);
        }
    }

    /// O estilo é da arma: longe com o arpão, na hora certa com o sabre, de perto com os punhos.
    #[test]
    fn cada_estilo_paga_o_que_promete() {
        let a = Armas::carrega();
        let ar = &a.armas[a.acha("arpao")];
        for g in ar.combo.iter().chain([&ar.pesado]) {
            assert!(ar.jeito.vale(ar.fica, g.alcance) > 1.0, "{}: a ajuda do jogo para onde o arpão vale", g.anim);
            assert!(ar.jeito.vale(0.5, g.alcance) < 1.0 && ar.fica < g.alcance);
        }
        let sa = &a.armas[a.acha("sabre")];
        let r = sa.resposta.as_ref().unwrap();
        assert!(sa.combo.iter().all(|g| r.dano > g.dano * 2.0) && r.bate[0].0 < 0.2, "a resposta é forte e sai na hora");
        assert!(a.armas.iter().all(|x| (x.jeito == Jeito::Resposta) == x.resposta.is_some()));
        assert!(a.armas.iter().all(|x| (x.jeito == Jeito::Agarra) == (x.pesado.joga > 0.0)));
    }

    /// Cada arma tem que ser a melhor em alguma coisa; senão é a mesma arma com outro desenho.
    #[test]
    fn cada_arma_ganha_em_uma_coisa() {
        let a = Armas::carrega();
        let por_segundo = |id: &str, f: fn(&Golpe) -> f32| {
            let c = &a.armas[a.acha(id)].combo;
            c.iter().map(|g| f(g) * g.bate.len() as f32).sum::<f32>() / c.iter().map(|g| g.solta).sum::<f32>()
        };
        let batidas = |g: &Golpe| if g.dano > 0.0 { 1.0 } else { 0.0 };
        let (fa, ma, la) = ("facao", "martelo", "laminas");
        assert!(por_segundo(ma, |g| g.postura) > 1.3 * por_segundo(fa, |g| g.postura), "o martelo é o que quebra postura");
        assert!(por_segundo(la, batidas) > 1.5 * por_segundo(fa, batidas), "as lâminas são as que mais encostam");
        let alcance = |id: &str| a.armas[a.acha(id)].combo.iter().map(|g| g.alcance).fold(0.0, f32::max);
        assert!(alcance(fa) > alcance(ma) && alcance(ma) > alcance(la), "o facão é o que alcança mais");
        // e o dano por segundo de todas fica na mesma faixa
        let dps: Vec<f32> = [fa, ma, la].iter().map(|x| por_segundo(x, |g| g.dano)).collect();
        assert!(dps.iter().all(|d| *d > 20.0 && *d < 34.0), "dano por segundo fora da faixa: {dps:?}");
    }

    #[test]
    fn uma_sequencia_e_meia_enche_uma_barra() {
        for id in ["facao", "martelo", "laminas"] {
            let a = Armas::carrega();
            let x = &a.armas[a.acha(id)];
            let dano: f32 = x.combo.iter().map(|g| g.dano * g.bate.len() as f32).sum();
            let vezes = 100.0 / (dano * x.impeto);
            assert!((1.4..3.0).contains(&vezes), "{id} precisa de {vezes:.1} sequências");
        }
    }

    #[test]
    fn postura_quebra_abre_e_se_recompoe() {
        let mut p = Postura::nova(100.0, 4.0);
        assert!(!p.bate(60.0));
        assert!(p.bate(45.0), "passou de cem");
        assert!(!p.bate(500.0), "aberto não enche de novo");
        p.passa(4.1);
        assert_eq!((p.aberto, p.atual), (0.0, 0.0));
        p.bate(50.0);
        p.passa(1.0);
        assert_eq!(p.atual, 50.0, "ainda no respiro");
        for _ in 0..80 {
            p.passa(0.1);
        }
        assert_eq!(p.atual, 0.0, "sem apanhar, se recompõe");
    }

    #[test]
    fn contra_golpe_e_postura_aberta_valem_mais_mas_nao_somam() {
        let (a, q) = golpe("facao", 0);
        let (g, f) = (a.golpe(q), Forca::default());
        let mut p = Postura::nova(10.0, 3.0);
        let normal = conta(g, &f, &p, false);
        let contra = conta(g, &f, &p, true);
        assert!(contra.contra && contra.dano > normal.dano && contra.postura > normal.postura * 1.5);
        p.bate(99.0);
        let aberto = conta(g, &f, &p, true);
        assert!(!aberto.contra && aberto.dano > contra.dano);
    }

    #[test]
    fn a_guarda_apara_no_comeco_segura_depois_e_nao_cobre_as_costas() {
        let (f, vem) = (Vec3::NEG_Z, Vec3::Z);
        assert_eq!(defende(0.05, f, vem, 1.0), Defesa::Apara);
        assert_eq!(defende(0.30, f, vem, 1.0), Defesa::Segura);
        assert_eq!(defende(0.30, f, vem, 1.7), Defesa::Apara, "no modo história a janela é maior");
        assert_eq!(defende(0.05, f, -vem, 1.0), Defesa::Falha);
        assert_eq!(defende(0.05, f, Vec3::X, 1.0), Defesa::Apara, "de lado ainda cobre");
    }

    #[test]
    fn a_mira_segue_a_alavanca_e_nao_so_o_mais_perto() {
        // um colado atrás, um mais longe na frente
        let alvos = [Vec3::new(0.0, 0.0, 1.2), Vec3::new(0.0, 0.0, -3.0)];
        assert_eq!(mira(Vec3::NEG_Z, Vec3::NEG_Z, None, &alvos, 5.0), Some(1));
        assert_eq!(mira(Vec3::Z, Vec3::NEG_Z, None, &alvos, 5.0), Some(0));
        assert_eq!(mira(Vec3::ZERO, Vec3::NEG_Z, None, &alvos, 5.0), Some(0), "sem direção, o mais perto pesa mais");
        assert_eq!(mira(Vec3::ZERO, Vec3::NEG_Z, Some(1), &alvos, 5.0), Some(1), "a trava manda");
        assert_eq!(mira(Vec3::Z, Vec3::NEG_Z, Some(1), &alvos, 5.0), Some(0), "a não ser que ele aponte para outro");
        assert_eq!(mira(Vec3::ZERO, Vec3::NEG_Z, None, &[], 5.0), None);
    }

    #[test]
    fn o_golpe_completa_o_que_falta_mas_nao_teleporta() {
        assert_eq!(passada(1.0, Some(0.3)), 0.3, "não atravessa quem está perto");
        assert_eq!(passada(1.0, Some(2.0)), 2.0);
        assert_eq!(passada(1.0, Some(5.0)), 1.0);
        assert_eq!(passada(1.0, None), 1.0);
    }

    #[test]
    fn impeto_nao_passa_do_teto_nem_fica_devendo() {
        let mut i = Impeto::default();
        i.ganha(0.99);
        assert!(!i.gasta(1));
        i.ganha(5.0);
        assert_eq!(i.0, Impeto::CHEIO);
        assert!(i.gasta(2) && !i.gasta(1) && i.gasta(0));
    }
}
