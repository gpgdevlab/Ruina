//! Quem o jogador está fazendo dele. São quatro fontes, cada uma com um papel, e todas viram multiplicador num lugar só:
//!
//! - prática: melhora sozinha o que ele mais usa (os números);
//! - ramos: pontos que compram golpes e jeitos novos. Ponto não vem de matar muito, vem de fazer algo pela primeira vez;
//! - promessa: uma regra que ele se impõe diante da imagem, com ganho e preço. As três oferecidas saem do que ele mais fez;
//! - amuletos: achados no mundo, troca-se quando quiser.
//!
//! A imagem nunca responde a uma promessa. Quem muda é ele.
use std::collections::BTreeMap;

use bevy::prelude::*;
use serde::Deserialize;

use crate::comando::Fase;
use crate::fatos::{Fato, Fatos};
use crate::memoria::Fala;

/// O que pode mudar. Todos são multiplicadores e começam em 1.
#[derive(Deserialize, Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
#[serde(rename_all = "snake_case")]
pub enum G {
    Dano,
    Postura,
    Impeto,
    Contra,
    Aberto,
    /// quanto a arma passa do que carrega
    Passa,
    /// dano que ele leva
    Recebe,
    /// dano que passa pela guarda
    Defesa,
    /// dano de calor
    Calor,
    Vida,
    Passo,
    /// janelas de aparar e de esquivar em cima da hora
    Aparo,
    Triz,
    /// velocidade dos golpes
    Rapido,
    Alcance,
    /// quanto o golpe empurra e arremessa
    Empurra,
}
const QUANTOS: usize = G::Empurra as usize + 1;

#[derive(Deserialize, Debug, Clone, Copy, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Quando {
    /// a arma está quente
    Quente,
    /// há fogo por perto
    Fogo,
    PoucaVida,
    /// um felugem que gosta dele está por perto
    Bando,
}

#[derive(Deserialize, Debug, Clone)]
#[serde(deny_unknown_fields)]
pub struct Ganho {
    se: Option<Quando>,
    x: BTreeMap<G, f32>,
}

#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Pratica {
    pub id: String,
    pub nome: String,
    /// só vale com esta arma na mão
    pub arma: Option<String>,
    /// o que cada nível multiplica
    ganho: Vec<Ganho>,
}

#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Feito {
    pede: BTreeMap<String, u32>,
    pub nome: String,
}

#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct No {
    pub id: String,
    pub ramo: usize,
    pub nome: String,
    pub diz: String,
    pub custo: u32,
    /// precisa de pelo menos um destes
    #[serde(default)]
    pede_um: Vec<String>,
    pub habilidade: Option<String>,
    #[serde(default)]
    ganho: Vec<Ganho>,
}

fn um() -> f32 {
    1.0
}

#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Promessa {
    pub id: String,
    gosto: String,
    #[serde(default = "um")]
    peso: f32,
    pub diz: String,
    pub da: String,
    pub cobra: String,
    ganho: Vec<Ganho>,
    /// qualquer um destes fatos acaba com ela
    #[serde(default)]
    quebra: Vec<String>,
}

#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Amuleto {
    pub id: String,
    pub diz: String,
    ganho: Vec<Ganho>,
}

/// O que uma melhoria faz e número nenhum faz.
#[derive(Deserialize, Debug, Clone, Copy, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Dom {
    Brasa,
    Bebe,
    Espinho,
    Badalo,
    Broto,
}

/// O que se põe numa arma na brasa de um fogareiro. Vale para aquela arma e só naquela descida: vai embora com quem a fez.
#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Melhoria {
    pub id: String,
    pub nome: String,
    pub da: String,
    #[serde(default)]
    pub cobra: String,
    /// a cor do anel que aparece na arma
    pub cor: String,
    #[serde(default)]
    ganho: Vec<Ganho>,
    pub dom: Option<Dom>,
    /// só em arma que corta
    #[serde(default)]
    fio: bool,
}

/// quantas cabem em cada arma
pub const CABEM: usize = 3;

/// Tudo que existe para escolher.
#[derive(Resource, Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Livro {
    pub praticas: Vec<Pratica>,
    pub niveis: Vec<f32>,
    pub feitos: Vec<Feito>,
    pub ramos: Vec<String>,
    pub nos: Vec<No>,
    gostos: BTreeMap<String, Vec<String>>,
    pub promessas: Vec<Promessa>,
    pub espacos: usize,
    pub amuletos: Vec<Amuleto>,
    pub melhorias: Vec<Melhoria>,
}

impl Livro {
    pub fn carrega() -> Self {
        serde_json::from_str(include_str!("../assets/regras/build.json")).expect("assets/regras/build.json")
    }
    pub fn nivel(&self, xp: f32) -> usize {
        self.niveis.iter().filter(|n| xp >= **n).count()
    }
    /// Quanto falta para o próximo nível, de 0 a 1.
    pub fn parte(&self, xp: f32) -> f32 {
        let n = self.nivel(xp);
        let Some(&teto) = self.niveis.get(n) else { return 1.0 };
        let base = if n == 0 { 0.0 } else { self.niveis[n - 1] };
        (xp - base) / (teto - base)
    }
    fn gosto(&self, qual: &str, f: &Fatos) -> f32 {
        self.gostos[qual].iter().map(|x| f.quantos(x) as f32).sum()
    }
}

/// O que ele já escolheu e já fez.
#[derive(Resource, Debug, Clone, Default)]
pub struct Build {
    pub xp: Vec<f32>,
    /// posições em `Livro::nos`
    pub sabe: Vec<usize>,
    pub feitos: Vec<usize>,
    pub promessa: Option<usize>,
    pub quebradas: Vec<usize>,
    pub achados: Vec<usize>,
    pub usa: Vec<usize>,
    /// as armas que ele carrega, em `Armas::armas`
    pub armas: Vec<usize>,
    /// peças que ele achou e ainda não usou
    pub pecas: u32,
    /// o que cada arma já ganhou: id da arma, posições em `Livro::melhorias`
    pub melhorias: BTreeMap<String, Vec<usize>>,
}

/// Como as coisas estão agora, para os ganhos que dependem disso.
#[derive(Resource, Debug, Clone, Default, PartialEq)]
pub struct Agora {
    pub quente: bool,
    pub fogo: bool,
    pub pouca_vida: bool,
    pub bando: bool,
    pub arma: String,
}

/// O resultado de tudo, pronto para usar.
#[derive(Resource, Debug, Clone, Copy, PartialEq)]
pub struct Ganhos([f32; QUANTOS]);

impl Default for Ganhos {
    fn default() -> Self {
        Self([1.0; QUANTOS])
    }
}

impl Ganhos {
    pub fn de(&self, g: G) -> f32 {
        self.0[g as usize]
    }
    fn soma(&mut self, v: &[Ganho], a: &Agora, vezes: i32) {
        for g in v {
            let vale = match g.se {
                None => true,
                Some(Quando::Quente) => a.quente,
                Some(Quando::Fogo) => a.fogo,
                Some(Quando::PoucaVida) => a.pouca_vida,
                Some(Quando::Bando) => a.bando,
            };
            if vale {
                g.x.iter().for_each(|(k, x)| self.0[*k as usize] *= x.powi(vezes));
            }
        }
    }
}

impl Build {
    pub fn nova(l: &Livro, arma: usize) -> Self {
        Self { xp: vec![0.0; l.praticas.len()], armas: vec![arma], ..default() }
    }
    pub fn pontos(&self, l: &Livro) -> u32 {
        self.feitos.len() as u32 - self.sabe.iter().map(|i| l.nos[*i].custo).sum::<u32>()
    }
    pub fn abre(&self, l: &Livro, no: usize) -> bool {
        let n = &l.nos[no];
        n.pede_um.is_empty() || self.sabe.iter().any(|i| n.pede_um.contains(&l.nos[*i].id))
    }
    pub fn aprende(&mut self, l: &Livro, no: usize) -> bool {
        let pode = !self.sabe.contains(&no) && self.abre(l, no) && self.pontos(l) >= l.nos[no].custo;
        if pode {
            self.sabe.push(no);
        }
        pode
    }
    pub fn sabe_golpe(&self, l: &Livro, habilidade: &str) -> bool {
        self.sabe.iter().any(|i| l.nos[*i].habilidade.as_deref() == Some(habilidade))
    }
    /// Põe ou tira. Com os espaços cheios, sai o mais antigo.
    pub fn amuleto(&mut self, l: &Livro, qual: usize) {
        if let Some(i) = self.usa.iter().position(|x| *x == qual) {
            self.usa.remove(i);
        } else if self.achados.contains(&qual) {
            if self.usa.len() >= l.espacos {
                self.usa.remove(0);
            }
            self.usa.push(qual);
        }
    }
    /// As três promessas que esta partida pede: a que mais combina com o que ele fez vem primeiro, e nunca duas do mesmo gosto
    /// enquanto houver outra. A que ele já quebrou não volta.
    pub fn ofertas(&self, l: &Livro, f: &Fatos) -> Vec<usize> {
        let mut v: Vec<(usize, f32)> = l.promessas.iter().enumerate().filter(|(i, _)| !self.quebradas.contains(i)).map(|(i, p)| (i, p.peso * (l.gosto(&p.gosto, f) + 0.01))).collect();
        v.sort_by(|a, b| b.1.total_cmp(&a.1));
        let mut sai: Vec<usize> = vec![];
        for repete in [false, true] {
            for (i, _) in &v {
                let mesmo = sai.iter().any(|j| l.promessas[*j].gosto == l.promessas[*i].gosto);
                if sai.len() < 3 && !sai.contains(i) && (repete || !mesmo) {
                    sai.push(*i);
                }
            }
        }
        sai
    }
    pub fn melhorias(&self, arma: &str) -> &[usize] {
        self.melhorias.get(arma).map_or(&[], |v| v)
    }
    pub fn tem(&self, l: &Livro, arma: &str, dom: Dom) -> bool {
        self.melhorias(arma).iter().any(|i| l.melhorias[*i].dom == Some(dom))
    }
    /// Há peça, e a arma ainda aceita?
    pub fn pode_melhorar(&self, arma: &str) -> bool {
        self.pecas > 0 && self.melhorias(arma).len() < CABEM
    }
    /// As três que a peça permite nesta arma. Sai da semente e do que ela já tem: fechar e abrir de novo não sorteia outra vez.
    pub fn pecas_para(&self, l: &Livro, arma: &crate::luta::Arma, semente: f32) -> [usize; 3] {
        let tem = self.melhorias(&arma.id);
        let mut v: Vec<usize> = (0..l.melhorias.len()).filter(|i| !tem.contains(i) && (arma.fio || !l.melhorias[*i].fio)).collect();
        let mut d = crate::andar::Dado::novo(semente + tem.len() as f32 * 3.7, 131 + arma.id.len() as u64);
        std::array::from_fn(|_| v.swap_remove(d.entre(0, v.len() as i32 - 1) as usize))
    }
    pub fn melhora(&mut self, arma: &str, qual: usize) {
        self.pecas -= 1;
        self.melhorias.entry(arma.into()).or_default().push(qual);
    }
    pub fn ganhos(&self, l: &Livro, a: &Agora) -> Ganhos {
        let mut g = Ganhos::default();
        for (p, xp) in l.praticas.iter().zip(&self.xp) {
            if p.arma.as_ref().is_none_or(|x| *x == a.arma) {
                g.soma(&p.ganho, a, l.nivel(*xp) as i32);
            }
        }
        self.sabe.iter().for_each(|i| g.soma(&l.nos[*i].ganho, a, 1));
        self.usa.iter().for_each(|i| g.soma(&l.amuletos[*i].ganho, a, 1));
        self.melhorias(&a.arma).iter().for_each(|i| g.soma(&l.melhorias[*i].ganho, a, 1));
        if let Some(p) = self.promessa {
            g.soma(&l.promessas[p].ganho, a, 1);
        }
        g
    }
}

/// Ele praticou alguma coisa. `que` é o id de uma prática.
#[derive(Message, Clone)]
pub struct Treino {
    pub que: String,
    pub quanto: f32,
}

/// Aviso curto no canto da tela.
#[derive(Message, Clone)]
pub struct Aviso(pub String);

pub fn plugin(app: &mut App) {
    let livro = Livro::carrega();
    app.insert_resource(Build::nova(&livro, 0))
        .insert_resource(livro)
        .init_resource::<Agora>()
        .init_resource::<Ganhos>()
        .add_message::<Treino>()
        .add_message::<Aviso>()
        .add_systems(Update, (junta.in_set(Fase::Ler), (treina, conta_feitos, cobra).chain().in_set(Fase::Mostrar)));
}

fn junta(b: Res<Build>, l: Res<Livro>, a: Res<Agora>, mut g: ResMut<Ganhos>) {
    g.set_if_neq(b.ganhos(&l, &a));
}

fn treina(mut b: ResMut<Build>, l: Res<Livro>, mut v: MessageReader<Treino>, mut avisa: MessageWriter<Aviso>) {
    for t in v.read() {
        let Some(i) = l.praticas.iter().position(|p| p.id == t.que) else { continue };
        let antes = l.nivel(b.xp[i]);
        b.xp[i] += t.quanto;
        let agora = l.nivel(b.xp[i]);
        if agora > antes {
            avisa.write(Aviso(format!("{} {agora}", l.praticas[i].nome)));
        }
    }
}

fn conta_feitos(mut b: ResMut<Build>, l: Res<Livro>, f: Res<Fatos>, mut avisa: MessageWriter<Aviso>) {
    if !f.is_changed() {
        return;
    }
    for (i, x) in l.feitos.iter().enumerate() {
        if !b.feitos.contains(&i) && x.pede.iter().all(|(n, q)| f.quantos(n) >= *q) {
            b.feitos.push(i);
            avisa.write(Aviso(format!("{} · +1 ponto", x.nome)));
        }
    }
}

/// Promessa quebrada acaba na hora, e o herói sabe.
fn cobra(mut b: ResMut<Build>, l: Res<Livro>, mut fatos: MessageReader<Fato>, mut fala: ResMut<Fala>, mut avisa: MessageWriter<Aviso>) {
    for f in fatos.read() {
        let Some(p) = b.promessa.filter(|p| l.promessas[*p].quebra.contains(&f.0)) else { continue };
        b.promessa = None;
        b.quebradas.push(p);
        avisa.write(Aviso("Promessa quebrada".into()));
        fala.diz("Prometi. Durou pouco.");
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    fn fatos(v: &[(&str, u32)]) -> Fatos {
        Fatos(v.iter().map(|(n, q)| (n.to_string(), *q)).collect())
    }
    fn acha(l: &Livro, id: &str) -> usize {
        l.nos.iter().position(|n| n.id == id).unwrap()
    }

    #[test]
    fn o_livro_nao_tem_nome_errado() {
        let (l, armas) = (Livro::carrega(), crate::luta::Armas::carrega());
        let existe = crate::fatos::conhecidos();
        let fatos = l.feitos.iter().flat_map(|f| f.pede.keys()).chain(l.gostos.values().flatten()).chain(l.promessas.iter().flat_map(|p| &p.quebra));
        for f in fatos {
            assert!(existe.contains(f), "a build pergunta por \"{f}\", que nunca acontece");
        }
        for n in &l.nos {
            assert!(n.ramo < l.ramos.len());
            n.pede_um.iter().for_each(|p| { acha(&l, p); });
            if let Some(h) = &n.habilidade {
                assert!(armas.habilidades[armas.habilidade(h)].ramo, "{h} já vem de graça");
            }
        }
        for h in armas.habilidades.iter().filter(|h| h.ramo) {
            assert!(l.nos.iter().any(|n| n.habilidade.as_deref() == Some(&h.id)), "ninguém ensina {}", h.id);
        }
        for p in l.praticas.iter().filter_map(|p| p.arma.as_ref()) {
            armas.acha(p);
        }
        let cat = crate::coisa::Catalogo::carrega();
        l.amuletos.iter().for_each(|a| { cat.acha(&a.id); });
        assert!(l.promessas.iter().all(|p| l.gostos.contains_key(&p.gosto)));
    }

    #[test]
    fn a_peca_oferece_tres_coisas_diferentes_e_nao_sorteia_de_novo() {
        let (l, armas) = (Livro::carrega(), crate::luta::Armas::carrega());
        for a in &armas.armas {
            let mut b = Build::nova(&l, 0);
            b.pecas = 9;
            for vez in 0..CABEM {
                assert!(b.pode_melhorar(&a.id));
                let v = b.pecas_para(&l, a, 7.0);
                assert_eq!(v, b.pecas_para(&l, a, 7.0), "abrir de novo é a mesma oferta");
                assert!(v[0] != v[1] && v[1] != v[2] && v[0] != v[2], "{v:?}");
                assert!(v.iter().all(|i| !b.melhorias(&a.id).contains(i) && (a.fio || !l.melhorias[*i].fio)));
                b.melhora(&a.id, v[vez]);
            }
            assert!(!b.pode_melhorar(&a.id), "cheia é cheia");
        }
    }

    #[test]
    fn melhoria_so_vale_na_arma_dela() {
        let l = Livro::carrega();
        let mut b = Build::nova(&l, 0);
        b.pecas = 1;
        let cabo = l.melhorias.iter().position(|m| m.id == "cabo").unwrap();
        b.melhora("arpao", cabo);
        let g = |arma: &str| b.ganhos(&l, &Agora { arma: arma.into(), ..default() }).de(G::Alcance);
        assert!(g("arpao") > 1.2 && g("facao") == 1.0);
    }

    /// Se desse para pegar tudo, não seria escolha.
    #[test]
    fn os_pontos_nao_dao_para_todos_os_nos() {
        let l = Livro::carrega();
        assert!((l.feitos.len() as u32) < l.nos.iter().map(|n| n.custo).sum());
    }

    #[test]
    fn no_fechado_e_no_caro_nao_se_aprendem() {
        let l = Livro::carrega();
        let mut b = Build::nova(&l, 0);
        let (couro, brasa) = (acha(&l, "couro"), acha(&l, "brasa"));
        assert!(!b.aprende(&l, couro), "sem ponto");
        b.feitos = vec![0, 1];
        assert!(!b.aprende(&l, brasa), "pede o couro antes");
        assert!(b.aprende(&l, couro) && !b.aprende(&l, couro));
        assert!(!b.aprende(&l, brasa), "custa dois e só sobrou um");
        b.feitos.push(2);
        assert!(b.aprende(&l, brasa));
        assert_eq!(b.pontos(&l), 0);
    }

    #[test]
    fn as_promessas_saem_do_que_ele_fez() {
        let l = Livro::carrega();
        let b = Build::nova(&l, 0);
        let ids = |f: &Fatos| b.ofertas(&l, f).iter().map(|i| l.promessas[*i].id.clone()).collect::<Vec<_>>();
        let bebum = ids(&fatos(&[("bebeu:aguardente", 6), ("esquivou", 2)]));
        assert_eq!((bebum[0].as_str(), bebum[1].as_str(), bebum.len()), ("sobrio", "parado", 3));
        let dono = ids(&fatos(&[("carinho:felugem", 5), ("incendiou:idolo", 3)]));
        assert_eq!(&dono[..2], ["bicho", "fogo"]);
        assert_ne!(bebum, dono, "duas partidas, duas ofertas");
        assert_eq!(ids(&fatos(&[])).len(), 3, "quem não fez nada também tem o que prometer");
    }

    #[test]
    fn promessa_quebrada_nao_volta() {
        let l = Livro::carrega();
        let mut b = Build::nova(&l, 0);
        let f = fatos(&[("bebeu:aguardente", 6)]);
        let i = b.ofertas(&l, &f)[0];
        b.quebradas.push(i);
        assert!(!b.ofertas(&l, &f).contains(&i));
    }

    /// Toda promessa tem preço: ou alguma coisa a quebra, ou ela piora algum número.
    #[test]
    fn nenhuma_promessa_e_de_graca() {
        let pior = |k: &G, x: f32| if matches!(k, G::Recebe | G::Defesa | G::Calor) { x > 1.0 } else { x < 1.0 };
        for p in Livro::carrega().promessas {
            assert!(!p.quebra.is_empty() || p.ganho.iter().any(|g| g.x.iter().any(|(k, x)| pior(k, *x))), "{} não cobra nada", p.id);
        }
    }

    #[test]
    fn as_quatro_fontes_se_multiplicam_e_as_condicoes_valem() {
        let l = Livro::carrega();
        let mut b = Build::nova(&l, 0);
        let frio = Agora { arma: "facao".into(), ..default() };
        let quente = Agora { quente: true, ..frio.clone() };
        assert_eq!(b.ganhos(&l, &frio), Ganhos::default());
        b.xp[0] = 1e6;
        let so_pratica = b.ganhos(&l, &frio).de(G::Dano);
        assert!((so_pratica - 1.05f32.powi(5)).abs() < 1e-3);
        assert_eq!(b.ganhos(&l, &Agora { arma: "martelo".into(), ..default() }).de(G::Dano), 1.0, "treino de uma arma não serve para outra");
        b.sabe.push(acha(&l, "brasa"));
        b.achados.push(2);
        b.amuleto(&l, 2);
        b.promessa = l.promessas.iter().position(|p| p.id == "quente");
        assert!(b.ganhos(&l, &frio).de(G::Dano) < so_pratica, "a promessa cobra de arma fria");
        // o máximo que dá para juntar numa arma quente: forte, mas não some com o inimigo num golpe
        let teto = b.ganhos(&l, &quente).de(G::Dano);
        assert!((3.0..5.0).contains(&teto), "{teto}");
    }

    #[test]
    fn amuleto_novo_empurra_o_mais_antigo() {
        let l = Livro::carrega();
        let mut b = Build { achados: vec![0, 1, 2], ..Build::nova(&l, 0) };
        b.amuleto(&l, 3);
        assert!(b.usa.is_empty(), "não achou, não usa");
        (0..3).for_each(|i| b.amuleto(&l, i));
        assert_eq!(b.usa, [1, 2]);
        b.amuleto(&l, 1);
        assert_eq!(b.usa, [2]);
    }
}
