//! O arquivo de uma partida: o que se guarda, onde, e como não perder nada se algo der errado no meio. Aqui não há jogo
//! nenhum, só dados e disco; quem tira a foto do mundo e quem o refaz é `salva.rs`.
//!
//! Três regras seguram o formato:
//!
//! - **tudo por nome** ("oleo", "arteiro"), nunca por posição na tabela: quem mexer na ordem de um JSON de regras não
//!   transforma óleo em água nas partidas antigas. Nome que sumiu é pulado;
//! - **parte que falta vale "como numa partida nova"**. Por isso começar do zero é abrir uma partida vazia, e um arquivo antigo
//!   abre num jogo que ganhou coisas novas;
//! - **grava do lado e só então troca**. Faltou luz no meio? O arquivo de antes continua inteiro. E o penúltimo fica de reserva.
use std::collections::BTreeMap;
use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};

use bevy::prelude::Vec3;
use serde::{Deserialize, Serialize};
use serde_json::Value;

use crate::jornada::{Jornada, Rastro};
use crate::materia::{Materia, Mistura, Regras, Vivo};
use crate::natureza::Jeito;

pub const VERSAO: u64 = 3;
pub const ESPACOS: usize = 3;

/// litros de cada coisa
pub type Cobre = BTreeMap<String, f32>;

#[derive(Serialize, Deserialize, Clone, Debug, Default, PartialEq)]
#[serde(default)]
pub struct Partida {
    pub versao: u64,
    /// segundos jogados
    pub tempo: f64,
    /// quando foi gravada, em segundos desde 1970
    pub quando: u64,
    pub semente: f32,
    pub fatos: BTreeMap<String, u32>,
    /// reações do roteiro que já aconteceram
    pub ditas: Vec<String>,
    pub lembrancas: BTreeMap<String, Lembranca>,
    pub build: Option<Build>,
    pub bolsa: Bolsa,
    pub ajustes: Option<Ajustes>,
    pub heroi: Option<Heroi>,
    pub fios: Vec<Fio>,
    pub bichos: Option<Vec<Bicho>>,
    pub matilhas: Option<Vec<Matilha>>,
    pub idolos: Vec<Idolo>,
    pub moradores: Vec<Morador>,
    pub raizes: Vec<Raiz>,
    /// Guardiões de Sal, pela posição em `Povo::guardioes`
    pub guardioes: Vec<Raiz>,
    /// Repetidos, pela posição em `Povo::repetidos`
    pub repetidos: Vec<Raiz>,
    /// Deslembrados, pela posição em `Povo::deslembrados`
    pub deslembrados: Vec<Raiz>,
    /// Desviantes, pela posição em `Povo::desviantes`
    pub desviantes: Vec<Raiz>,
    /// os de `mudados.rs`, pela posição em `Povo::mudados`
    pub mudados: Vec<Raiz>,
    /// os de `fauna.rs`, pela posição em `Povo::fauna`
    pub fauna: Vec<Raiz>,
    /// Forjados, pela posição em `Povo::forjados`
    pub forjados: Vec<Raiz>,
    /// as lamparinas que alguém deixou apagadas, pela posição em `Povo::lamparinas`
    pub apagadas: Vec<usize>,
    pub coisas: Option<Vec<Coisa>>,
    pub chao: Option<Chao>,
    /// só as que queimaram ou se molharam
    pub bandeiras: Vec<Bandeira>,
    /// `None`: ninguém desceu ainda
    pub jornada: Option<Jornada>,
    /// o felugem que vem junto de um andar para o outro
    pub companheiro: Option<Bicho>,
}

#[derive(Serialize, Deserialize, Clone, Debug, Default, PartialEq)]
#[serde(default)]
pub struct Lembranca {
    pub gasto: usize,
    pub ouvida: bool,
}

#[derive(Serialize, Deserialize, Clone, Debug, Default, PartialEq)]
#[serde(default)]
pub struct Build {
    pub pratica: BTreeMap<String, f32>,
    pub sabe: Vec<String>,
    pub feitos: Vec<String>,
    pub promessa: Option<String>,
    pub quebradas: Vec<String>,
    pub achados: Vec<String>,
    pub usa: Vec<String>,
    pub armas: Vec<String>,
    pub pecas: u32,
    pub melhorias: BTreeMap<String, Vec<String>>,
}

#[derive(Serialize, Deserialize, Clone, Debug, Default, PartialEq)]
#[serde(default)]
pub struct Guardado {
    pub id: String,
    pub conteudo: Cobre,
}

#[derive(Serialize, Deserialize, Clone, Debug, Default, PartialEq)]
#[serde(default)]
pub struct Bolsa {
    pub espacos: Vec<Option<Guardado>>,
    pub mao: usize,
    pub colecao: Vec<(String, u32)>,
}

#[derive(Serialize, Deserialize, Clone, Debug, Default, PartialEq)]
#[serde(default)]
pub struct Ajustes {
    pub luta: String,
    pub numeros: bool,
}

/// O estado de um pedaço de matéria. De que ele é feito quem sabe é o dono.
#[derive(Serialize, Deserialize, Clone, Debug, PartialEq)]
#[serde(default)]
pub struct Corpo {
    pub temp: f32,
    pub resta: f32,
    #[serde(skip_serializing_if = "std::ops::Not::not")]
    pub arde: bool,
    #[serde(skip_serializing_if = "BTreeMap::is_empty")]
    pub cobre: Cobre,
}

impl Default for Corpo {
    fn default() -> Self {
        Self { temp: 18.0, resta: 1.0, arde: false, cobre: Cobre::new() }
    }
}

#[derive(Serialize, Deserialize, Clone, Debug, Default, PartialEq)]
#[serde(default)]
pub struct Heroi {
    /// `None`: na entrada do andar
    pub onde: Option<[f32; 3]>,
    pub frente: [f32; 3],
    /// para onde a câmera olhava
    pub giro: f32,
    /// de 0 a 1
    pub vida: f32,
    pub impeto: f32,
    pub arma: String,
    pub corpo: Corpo,
    pub sangue: Cobre,
}

#[derive(Serialize, Deserialize, Clone, Debug, Default, PartialEq)]
#[serde(default)]
pub struct Fio {
    pub arma: String,
    pub mao: u8,
    pub corpo: Corpo,
}

#[derive(Serialize, Deserialize, Clone, Debug, PartialEq)]
#[serde(default)]
pub struct Bicho {
    pub especie: String,
    pub raca: String,
    pub natureza: String,
    pub jeito: Jeito,
    /// o número com que nasceu: dele saem a cor dos olhos e o resto do rosto
    pub nasceu: f32,
    pub onde: [f32; 3],
    pub frente: [f32; 3],
    pub vida: f32,
    pub barriga: f32,
    pub sono: f32,
    pub apego: f32,
    pub tamanho: f32,
    pub fartura: f32,
    pub vazio: f32,
    /// é o que segue o herói
    pub apegado: bool,
    pub licoes: BTreeMap<String, f32>,
    pub corpo: Corpo,
    pub sangue: Cobre,
}

impl Default for Bicho {
    fn default() -> Self {
        Self { especie: String::new(), raca: String::new(), natureza: String::new(), jeito: Jeito::COMUM, nasceu: 0.0, onde: [0.0; 3], frente: [0.0, 0.0, 1.0], vida: 1.0, barriga: 0.5, sono: 0.0, apego: 0.0, tamanho: 1.0, fartura: 0.0, vazio: 0.0, apegado: false, licoes: BTreeMap::new(), corpo: Corpo { temp: 34.0, ..Corpo::default() }, sangue: Cobre::new() }
    }
}

#[derive(Serialize, Deserialize, Clone, Debug, Default, PartialEq)]
#[serde(default)]
pub struct Matilha {
    pub lobos: Vec<Lobo>,
    pub deu_dente: bool,
}

#[derive(Serialize, Deserialize, Clone, Debug, PartialEq)]
#[serde(default)]
pub struct Lobo {
    pub raca: String,
    pub natureza: String,
    pub jeito: Jeito,
    pub onde: [f32; 3],
    pub frente: [f32; 3],
    /// 0 = caído
    pub vida: f32,
    pub aceso: bool,
    pub licoes: BTreeMap<String, f32>,
    pub corpo: Corpo,
}

impl Default for Lobo {
    fn default() -> Self {
        Self { raca: String::new(), natureza: String::new(), jeito: Jeito::COMUM, onde: [0.0; 3], frente: [0.0, 0.0, 1.0], vida: 1.0, aceso: true, licoes: BTreeMap::new(), corpo: Corpo::default() }
    }
}

/// Um Enraizado, pela posição em `Povo::raizes`. Serve também para o Guardião de Sal.
#[derive(Serialize, Deserialize, Clone, Debug, Default, PartialEq)]
#[serde(default)]
pub struct Raiz {
    pub qual: usize,
    pub onde: [f32; 3],
    pub vida: f32,
    #[serde(skip_serializing_if = "std::ops::Not::not")]
    pub caiu: bool,
    pub corpo: Corpo,
}

/// Quem mora no andar, pela posição em `Povo::moradores`.
#[derive(Serialize, Deserialize, Clone, Debug, Default, PartialEq)]
#[serde(default)]
pub struct Morador {
    pub qual: usize,
    pub onde: [f32; 3],
    pub animo: f32,
    pub vida: f32,
    #[serde(skip_serializing_if = "std::ops::Not::not")]
    pub caiu: bool,
    pub conta: usize,
    pub corpo: Corpo,
}

#[derive(Serialize, Deserialize, Clone, Debug, Default, PartialEq)]
#[serde(default)]
pub struct Idolo {
    /// qual das imagens do andar
    pub qual: usize,
    pub onde: [f32; 3],
    pub frente: [f32; 3],
    pub vida: f32,
    /// segundos desde que caiu
    pub caiu: Option<f32>,
    /// a de Aureth já gastou a vez dela de não cair
    #[serde(skip_serializing_if = "std::ops::Not::not")]
    pub segurou: bool,
    pub corpo: Corpo,
}

#[derive(Serialize, Deserialize, Clone, Debug, Default, PartialEq)]
#[serde(default)]
pub struct Coisa {
    pub id: String,
    pub onde: [f32; 3],
    pub giro: [f32; 4],
    /// está aos pés de uma imagem, à espera de quem escolha
    #[serde(skip_serializing_if = "std::ops::Not::not")]
    pub oferenda: bool,
    #[serde(skip_serializing_if = "BTreeMap::is_empty")]
    pub conteudo: Cobre,
    pub corpo: Corpo,
}

/// Quase todo quadrado de chão está limpo e frio: só entra o que não está. Cada par é (posição do quadrado, quanto).
#[derive(Serialize, Deserialize, Clone, Debug, Default, PartialEq)]
#[serde(default)]
pub struct Chao {
    /// largura em quadrados, tamanho do quadrado e canto: se o templo mudar de tamanho, dá para achar o lugar de cada um
    pub nx: usize,
    pub lado: f32,
    pub origem: [f32; 2],
    pub cobre: BTreeMap<String, Vec<(usize, f32)>>,
    pub temp: Vec<(usize, f32)>,
    pub arde: Vec<usize>,
}

#[derive(Serialize, Deserialize, Clone, Debug, Default, PartialEq)]
#[serde(default)]
pub struct Bandeira {
    pub lugar: [f32; 2],
    pub retalhos: Vec<Corpo>,
    /// por onde a lâmina passou
    pub cortes: Vec<[f32; 4]>,
}

/// Corta casas que ninguém vê: o arquivo cai pela metade. E número quebrado (infinito, NaN) não entra, porque o JSON não
/// sabe escrever nenhum dos dois e a partida não abriria mais.
pub fn curto(x: f32) -> f32 {
    if x.is_finite() { (x * 1e4).round() / 1e4 } else { 0.0 }
}

pub fn v3(v: Vec3) -> [f32; 3] {
    v.to_array().map(curto)
}

/// Mistura com nome em cada coisa.
pub fn rotula(r: &Regras, m: &Mistura) -> Cobre {
    r.substancias.iter().zip(m).filter(|(_, q)| **q > 5e-6).map(|(s, q)| (s.nome.clone(), (q * 1e6).round() / 1e6)).collect()
}

pub fn mistura(r: &Regras, c: &Cobre) -> Mistura {
    let mut m = Mistura::default();
    r.substancias.iter().zip(&mut m).for_each(|(s, q)| *q = c.get(&s.nome).copied().unwrap_or(0.0).max(0.0));
    m
}

impl Corpo {
    pub fn de(r: &Regras, m: &Materia) -> Self {
        Self { temp: curto(m.temp), resta: curto(m.resta), arde: m.arde, cobre: rotula(r, &m.cobre) }
    }
    /// A mesma matéria, como estava.
    pub fn em(&self, r: &Regras, mut m: Materia) -> Materia {
        (m.temp, m.resta, m.arde, m.cobre) = (self.temp, self.resta, self.arde, mistura(r, &self.cobre));
        m
    }
}

/// O que ele bebeu e ainda faz efeito.
pub fn sangue(r: &Regras, massa: f32, c: &Cobre) -> Vivo {
    Vivo { sangue: mistura(r, c), ..Vivo::novo(massa, 0.0) }
}

/// Por que uma partida não abriu.
#[derive(Clone, Debug, PartialEq)]
pub enum Falha {
    /// o jogo é que está velho: não se mexe no arquivo
    Nova,
    Ruim(String),
}

impl Partida {
    /// A versão 1 era um jogo de um lugar só, com um herói que não morria. Ele vira o primeiro a ter chegado até a nave: o corpo
    /// está lá, com a arma que usava, e o felugem que o seguia continua por perto.
    fn da_primeira(self) -> Self {
        let bicho = self.bichos.iter().flatten().find(|b| b.apegado).cloned();
        let antes = vec![Rastro { pessoa: 1, andar: crate::andar::SORTEADOS, arma: self.heroi.map_or(String::new(), |h| h.arma), bicho, achado: false }];
        let jornada = Jornada { semente: self.semente, pessoa: crate::pessoa::Pessoa::nova(|n| n == 1), antes, ..Jornada::default() };
        Self { versao: VERSAO, tempo: self.tempo, quando: self.quando, ajustes: self.ajustes, semente: jornada.semente_do_andar(), jornada: Some(jornada), ..Self::default() }
    }

    /// Na versão 2 os andares tinham outra planta. Quem parou no meio de um volta para a entrada dele, com tudo o que é seu.
    fn da_segunda(mut self) -> Self {
        crate::jornada::esvazia(&mut self);
        self.versao = VERSAO;
        self.fios = vec![];
        self.heroi.iter_mut().for_each(|h| h.onde = None);
        self
    }

    fn de_texto(t: &str) -> Result<Self, Falha> {
        let ruim = |e: serde_json::Error| Falha::Ruim(e.to_string());
        let v: Value = serde_json::from_str(t).map_err(ruim)?;
        match v.get("versao").and_then(Value::as_u64) {
            Some(n) if n > VERSAO => Err(Falha::Nova),
            // quando o formato mudar, é aqui que o arquivo antigo vira novo: um passo por versão, em ordem
            Some(1) => serde_json::from_value(v).map(Self::da_primeira).map_err(ruim),
            Some(2) => serde_json::from_value(v).map(Self::da_segunda).map_err(ruim),
            Some(n) if n >= 3 => serde_json::from_value(v).map_err(ruim),
            _ => Err(Falha::Ruim("não tem versão".into())),
        }
    }
}

/// O que há num espaço, para a tela.
#[derive(Clone, Debug, PartialEq)]
pub enum Espaco {
    Vazio,
    Cheio { tempo: f64, quando: u64, resumo: String },
    Falhou(Falha),
}

/// Onde as partidas moram.
#[derive(Clone, Debug)]
pub struct Pasta(pub PathBuf);

impl Pasta {
    /// O lugar que cada sistema reserva para isto. Na pasta do jogo não serve: a próxima versão do zip apagaria tudo.
    pub fn do_jogador() -> Self {
        let var = |n: &str| std::env::var_os(n).filter(|x| !x.is_empty()).map(PathBuf::from);
        let base = if cfg!(windows) {
            var("APPDATA")
        } else if cfg!(target_os = "macos") {
            var("HOME").map(|h| h.join("Library/Application Support"))
        } else {
            var("XDG_DATA_HOME").or_else(|| var("HOME").map(|h| h.join(".local/share")))
        };
        Self(base.unwrap_or_else(|| ".".into()).join("ruina-rpg").join("partidas"))
    }

    fn arquivo(&self, espaco: usize, qual: &str) -> PathBuf {
        self.0.join(format!("partida_{}{qual}.json", espaco + 1))
    }

    /// `None`: nunca houve partida ali. Se a última gravação não abre, vale a reserva.
    pub fn abre(&self, espaco: usize) -> Option<Result<Partida, Falha>> {
        let [certa, reserva] = ["", ".reserva"].map(|q| le(&self.arquivo(espaco, q)));
        match (certa, reserva) {
            (Some(Err(Falha::Ruim(e))), Some(Ok(p))) => {
                bevy::log::warn!("partida {} danificada ({e}); abri a reserva", espaco + 1);
                Some(Ok(p))
            }
            (None, r) => r,
            (c, _) => c,
        }
    }

    pub fn grava(&self, espaco: usize, p: &Partida) -> Result<(), String> {
        let diz = |e: std::io::Error| e.to_string();
        let [certa, reserva, nova] = ["", ".reserva", ".gravando"].map(|q| self.arquivo(espaco, q));
        let texto = serde_json::to_string(p).map_err(|e| e.to_string())?;
        // uma partida que não abre não pode tomar o lugar de uma que abre
        Partida::de_texto(&texto).map_err(|e| format!("{e:?}"))?;
        fs::create_dir_all(&self.0).map_err(diz)?;
        let mut f = fs::File::create(&nova).map_err(diz)?;
        f.write_all(texto.as_bytes()).map_err(diz)?;
        // só depois disto o disco garante que está tudo lá
        f.sync_all().map_err(diz)?;
        drop(f);
        // e a reserva boa não pode ser trocada por um arquivo estragado
        if matches!(le(&certa), Some(Ok(_))) {
            troca(&certa, &reserva).map_err(diz)?;
        }
        troca(&nova, &certa).map_err(diz)
    }

    /// Tira a partida da lista. O arquivo ainda fica na pasta, com outro nome, até a próxima vez que este espaço recomeçar.
    pub fn aposenta(&self, espaco: usize) -> Result<(), String> {
        for (de, para) in [(".reserva", ".apagada"), ("", ".apagada")] {
            let de = self.arquivo(espaco, de);
            if de.exists() {
                troca(&de, &self.arquivo(espaco, para)).map_err(|e| e.to_string())?;
            }
        }
        Ok(())
    }

    pub fn lista(&self) -> Vec<Espaco> {
        (0..ESPACOS)
            .map(|i| match self.abre(i) {
                None => Espaco::Vazio,
                Some(Ok(p)) => Espaco::Cheio { tempo: p.tempo, quando: p.quando, resumo: resumo(&p) },
                Some(Err(e)) => Espaco::Falhou(e),
            })
            .collect()
    }
}

fn le(arq: &Path) -> Option<Result<Partida, Falha>> {
    match fs::read_to_string(arq) {
        Ok(t) => Some(Partida::de_texto(&t)),
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => None,
        Err(e) => Some(Err(Falha::Ruim(e.to_string()))),
    }
}

/// No Windows, um antivírus lendo o arquivo segura a troca por um instante.
fn troca(de: &Path, para: &Path) -> std::io::Result<()> {
    for _ in 0..5 {
        if fs::rename(de, para).is_ok() {
            return Ok(());
        }
        std::thread::sleep(std::time::Duration::from_millis(40));
    }
    fs::rename(de, para)
}

/// O bastante para reconhecer uma partida entre três.
pub fn resumo(p: &Partida) -> String {
    let Some(j) = &p.jornada else { return "ninguém desceu ainda".into() };
    let mut v = vec![j.quem().apresenta(), j.lugar().into()];
    if let Some(b) = p.bichos.iter().flatten().find(|b| b.apegado) {
        v.push(format!("com um felugem {}", b.natureza));
    }
    match j.antes.len() {
        0 => {}
        1 => v.push("1 ficou pelo caminho".into()),
        n => v.push(format!("{n} ficaram pelo caminho")),
    }
    v.join(" · ")
}

pub fn agora() -> u64 {
    std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(0, |d| d.as_secs())
}

/// "1 h 05 min"
pub fn duracao(s: f64) -> String {
    match (s / 60.0) as u64 {
        0 => "menos de 1 min".into(),
        m if m < 60 => format!("{m} min"),
        m => format!("{} h {:02} min", m / 60, m % 60),
    }
}

/// "há 3 dias"
pub fn faz_tempo(quando: u64, agora: u64) -> String {
    let s = agora.saturating_sub(quando);
    let um_ou = |n: u64, um: &str, mais: &str| format!("há {n} {}", if n == 1 { um } else { mais });
    match s {
        0..60 => "agora há pouco".into(),
        60..3600 => format!("há {} min", s / 60),
        3600..86_400 => um_ou(s / 3600, "hora", "horas"),
        _ => um_ou(s / 86_400, "dia", "dias"),
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    /// Uma pasta só deste teste.
    fn pasta(nome: &str) -> Pasta {
        let p = std::env::temp_dir().join(format!("ruina-partidas-{}-{nome}", std::process::id()));
        let _ = fs::remove_dir_all(&p);
        Pasta(p)
    }

    fn partida(tempo: f64) -> Partida {
        let bicho = Bicho { especie: "felugem".into(), natureza: "arteiro".into(), apegado: true, corpo: Corpo { cobre: [("oleo".to_string(), 0.012)].into(), ..Corpo::default() }, ..Bicho::default() };
        Partida { versao: VERSAO, tempo, semente: 3.25, fatos: [("queimou:bandeira".to_string(), 2)].into(), bichos: Some(vec![bicho]), ..Partida::default() }
    }

    #[test]
    fn o_que_vai_volta_igual() {
        let d = pasta("volta");
        assert!(d.abre(0).is_none());
        d.grava(0, &partida(10.0)).unwrap();
        assert_eq!(d.abre(0).unwrap().unwrap(), partida(10.0));
        // os espaços não se misturam
        assert!(d.abre(1).is_none());
        assert_eq!(d.lista().iter().filter(|e| **e == Espaco::Vazio).count(), ESPACOS - 1);
        fs::remove_dir_all(d.0).unwrap();
    }

    /// Faltou luz no meio, ou o disco estragou o arquivo: a penúltima gravação salva o dia.
    #[test]
    fn arquivo_cortado_cai_na_reserva() {
        let d = pasta("cortado");
        d.grava(0, &partida(1.0)).unwrap();
        d.grava(0, &partida(2.0)).unwrap();
        let arq = d.arquivo(0, "");
        let t = fs::read_to_string(&arq).unwrap();
        fs::write(&arq, &t[..t.len() / 2]).unwrap();
        assert_eq!(d.abre(0).unwrap().unwrap().tempo, 1.0);
        // e gravar por cima não troca a reserva boa pelo arquivo estragado
        d.grava(0, &partida(3.0)).unwrap();
        assert_eq!(d.abre(0).unwrap().unwrap().tempo, 3.0);
        fs::write(&arq, "").unwrap();
        assert_eq!(d.abre(0).unwrap().unwrap().tempo, 1.0);
        // parou entre uma troca e outra: não existe o principal, só a reserva
        fs::remove_file(&arq).unwrap();
        assert_eq!(d.abre(0).unwrap().unwrap().tempo, 1.0);
        fs::remove_dir_all(d.0).unwrap();
    }

    #[test]
    fn partida_de_um_jogo_mais_novo_nao_e_tocada() {
        let d = pasta("nova");
        d.grava(0, &partida(1.0)).unwrap();
        d.grava(0, &partida(2.0)).unwrap();
        fs::write(d.arquivo(0, ""), format!("{{\"versao\":{}}}", VERSAO + 1)).unwrap();
        assert_eq!(d.abre(0), Some(Err(Falha::Nova)));
        fs::write(d.arquivo(1, ""), "não é json").unwrap();
        assert!(matches!(d.lista()[1], Espaco::Falhou(Falha::Ruim(_))));
        fs::remove_dir_all(d.0).unwrap();
    }

    /// Um jogo futuro acrescenta e tira partes: o que falta vira o padrão, o que sobra é ignorado.
    #[test]
    fn parte_que_falta_ou_sobra_nao_atrapalha() {
        let p = Partida::de_texto(r#"{"versao":3,"tempo":5,"peixes":[1,2],"bichos":[{"natureza":"brabo","asas":2}]}"#).unwrap();
        assert!(p.heroi.is_none() && p.chao.is_none() && p.fatos.is_empty());
        let b = &p.bichos.unwrap()[0];
        assert!(b.natureza == "brabo" && b.vida == 1.0 && b.jeito == Jeito::COMUM && b.corpo.resta == 1.0);
        assert!(Partida::de_texto("{}").is_err() && Partida::de_texto("[]").is_err());
    }

    /// Quem jogou a versão antiga não perde a partida: o herói dela vira a primeira pessoa que ficou.
    #[test]
    fn a_partida_antiga_vira_o_primeiro_rastro() {
        let t = r#"{"versao":1,"tempo":50,"semente":3,"ajustes":{"luta":"Facil","numeros":true},"heroi":{"onde":[1,0,2],"arma":"martelo"},"matilha":{"renasce":3},"bichos":[{"apegado":true,"nasceu":4,"licoes":{"fogo":0.8}}]}"#;
        let p = Partida::de_texto(t).unwrap();
        assert!(p.versao == VERSAO && p.tempo == 50.0 && p.heroi.is_none() && p.ajustes.unwrap().numeros);
        let j = p.jornada.unwrap();
        assert!(j.andar == 0 && j.pessoa != 1);
        assert!(j.antes[0].arma == "martelo" && j.antes[0].bicho.as_ref().unwrap().licoes["fogo"] == 0.8);
    }

    /// Os andares mudaram de planta: quem estava no meio de um volta para a entrada, com o que carregava.
    #[test]
    fn a_segunda_versao_volta_para_a_entrada() {
        let t = r#"{"versao":2,"tempo":9,"heroi":{"onde":[4,0,2],"arma":"martelo","vida":0.5},"raizes":[{"qual":1,"caiu":true}],"coisas":[],"jornada":{"semente":4,"andar":3,"pessoa":11,"vistas":[0,2],"acesas":2}}"#;
        let p = Partida::de_texto(t).unwrap();
        let h = p.heroi.unwrap();
        assert!(p.versao == VERSAO && h.onde.is_none() && h.arma == "martelo" && h.vida == 0.5 && p.raizes.is_empty() && p.coisas.is_none());
        let j = p.jornada.unwrap();
        assert!(j.andar == 3 && j.pessoa == 11 && j.acesas == 2 && j.vistas.is_empty());
    }

    #[test]
    fn recomecar_guarda_uma_copia_do_que_apagou() {
        let d = pasta("recomeca");
        d.aposenta(0).unwrap();
        d.grava(0, &partida(1.0)).unwrap();
        d.grava(0, &partida(2.0)).unwrap();
        d.aposenta(0).unwrap();
        assert!(d.abre(0).is_none(), "a reserva também sai, senão a partida apagada volta sozinha");
        assert_eq!(le(&d.arquivo(0, ".apagada")).unwrap().unwrap().tempo, 2.0);
        fs::remove_dir_all(d.0).unwrap();
    }

    /// Infinito e NaN viram `null` no JSON, e aí o arquivo não abre mais.
    #[test]
    fn numero_quebrado_nao_entra() {
        assert_eq!([curto(f32::NAN), curto(f32::INFINITY), curto(1.23456)], [0.0, 0.0, 1.2346]);
        let d = pasta("nan");
        d.grava(0, &partida(1.0)).unwrap();
        assert!(d.grava(0, &Partida { semente: f32::NAN, ..partida(2.0) }).is_err());
        assert_eq!(d.abre(0).unwrap().unwrap().tempo, 1.0, "a que não abre não toma o lugar da boa");
        fs::remove_dir_all(d.0).unwrap();
    }

    /// Mudar a ordem da tabela de substâncias não pode trocar óleo por água.
    #[test]
    fn mistura_vai_por_nome() {
        let mut r = Regras::carrega();
        let m = r.mistura("oleo", 0.5);
        let c = rotula(&r, &m);
        r.substancias.reverse();
        assert_eq!(mistura(&r, &c)[r.sub("oleo")], 0.5);
        assert_eq!(mistura(&r, &[("ouro liquido".to_string(), 1.0)].into()), Mistura::default());
    }

    /// Sem achar a pasta do sistema ele salvaria ao lado do jogo, e atualizar o jogo apagaria as partidas.
    #[test]
    fn a_pasta_do_jogador_e_a_do_sistema() {
        let p = Pasta::do_jogador().0;
        assert!(p.is_absolute() && p.ends_with("ruina-rpg/partidas"), "{p:?}");
        assert_eq!(cfg!(windows), p.to_string_lossy().contains("AppData"), "{p:?}");
    }

    #[test]
    fn tempo_em_portugues() {
        assert_eq!([duracao(20.0), duracao(700.0), duracao(3900.0)], ["menos de 1 min", "11 min", "1 h 05 min"]);
        assert_eq!([faz_tempo(100, 90), faz_tempo(0, 300), faz_tempo(0, 3700), faz_tempo(0, 200_000)], ["agora há pouco", "há 5 min", "há 1 hora", "há 2 dias"]);
    }
}
