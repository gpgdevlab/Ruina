//! Personagens com esqueleto: carrega o `.glb`, monta o grafo de animação e oferece um `toca("nome")` simples.
use std::collections::HashMap;
use std::f32::consts::PI;
use std::sync::Arc;

use bevy::animation::RepeatAnimation;
use bevy::prelude::*;
use bevy::world_serialization::WorldInstanceReady;

use crate::comando::Fase;

/// Pede um corpo: coloque isto numa entidade e o modelo nasce dentro dela.
#[derive(Component)]
pub struct Corpo {
    pub arquivo: &'static str,
    pub escala: f32,
}

/// Um movimento no ar agora: quanto pesa, para quanto vai, e em que ponto está.
struct Camada {
    no: AnimationNodeIndex,
    peso: f32,
    alvo: f32,
    /// ponto exato do clipe, em segundos; sem isso ele corre sozinho em `vel`
    ponto: Option<f32>,
    vel: f32,
    repete: bool,
    novo: bool,
}

/// Fica na mesma entidade do `Corpo` quando o modelo termina de carregar.
#[derive(Component)]
pub struct Animador {
    player: Entity,
    /// a cena inteira, filha do dono: inclinar isto inclina o corpo em volta dos pés
    pub raiz: Entity,
    clipes: Arc<HashMap<String, (AnimationNodeIndex, f32)>>,
    ossos: HashMap<String, Entity>,
    /// onde cada osso está na pose de descanso, visto do corpo
    repouso: HashMap<Entity, Mat4>,
    pub atual: String,
    camadas: Vec<Camada>,
    /// segundos que a troca atual leva, e quantos já foram
    troca: (f32, f32),
    /// ciclo da passada: 0 = pé esquerdo toca o chão, 0,5 = o direito
    pub fase: f32,
    /// pés que já tocaram o chão: som e poeira contam por aqui
    pub passos: u32,
    /// está andando de costas?
    tras: bool,
    /// quanto o quadril vira para o lado em que ele anda, enquanto o peito continua de frente
    pub torce: f32,
    /// no espaço do osso da cabeça: para onde o rosto aponta
    pub rosto: Vec3,
}

/// Os ciclos de passada e a velocidade em que o pé de cada um não escorrega. Todos têm a mesma fase (`ferramentas/movimentos.py`),
/// então entre um e outro dá para misturar à vontade: é isso que tira o tranco de "andar" virar "correr".
const PASSADA: [(&str, f32); 3] = [("andar", 0.86), ("correr", 5.2), ("disparar", 7.4)];

/// Quanto de cada ciclo entra em uma velocidade.
fn passada(v: f32) -> [f32; 3] {
    let [a, b, c] = PASSADA.map(|p| p.1);
    match v {
        v if v < b => {
            let k = ((v - a) / (b - a)).clamp(0.0, 1.0);
            [1.0 - k, k, 0.0]
        }
        _ => {
            let k = ((v - b) / (c - b)).clamp(0.0, 1.0);
            [0.0, 1.0 - k, k]
        }
    }
}

#[derive(Component)]
struct Carregando(Handle<Gltf>);
/// Guarda o que vai ser ligado ao AnimationPlayer quando a cena nascer.
#[derive(Component)]
struct Pronto(Handle<AnimationGraph>, Arc<HashMap<String, (AnimationNodeIndex, f32)>>, Entity);

pub fn plugin(app: &mut App) {
    app.add_systems(Update, (pede, nasce)).add_systems(Update, mistura.in_set(Fase::Mostrar));
}

/// Os modelos ficam carregados até o jogo fechar. Sem isto o Bevy larga o arquivo assim que o corpo nasce, lê tudo de novo no
/// próximo que pedir, e refaz também os corpos que já estavam de pé: um tranco a cada andar, e a roupa antiga largada no chão.
fn pede(mut cmd: Commands, novos: Query<(Entity, &Corpo), Added<Corpo>>, arquivos: Res<AssetServer>, mut guarda: Local<HashMap<&'static str, Handle<Gltf>>>) {
    for (e, c) in &novos {
        cmd.entity(e).insert(Carregando(guarda.entry(c.arquivo).or_insert_with(|| arquivos.load(c.arquivo)).clone()));
    }
}

fn nasce(
    mut cmd: Commands,
    q: Query<(Entity, &Corpo, &Carregando)>,
    arquivos: Res<AssetServer>,
    gltfs: Res<Assets<Gltf>>,
    clipes: Res<Assets<AnimationClip>>,
    mut grafos: ResMut<Assets<AnimationGraph>>,
) {
    for (e, corpo, c) in &q {
        if !arquivos.is_loaded_with_dependencies(&c.0) {
            continue;
        }
        let Some(g) = gltfs.get(&c.0) else { continue };
        let mut grafo = AnimationGraph::new();
        let mapa = g
            .named_animations
            .iter()
            .map(|(n, h)| (n.to_string(), (grafo.add_clip(h.clone(), 1.0, grafo.root), clipes.get(h).map_or(1.0, |k| k.duration()))))
            .collect();
        let raiz = cmd
            .spawn((WorldAssetRoot(g.default_scene.clone().expect("o modelo não tem cena")), Transform::from_scale(Vec3::splat(corpo.escala)), Pronto(grafos.add(grafo), Arc::new(mapa), e), ChildOf(e)))
            .observe(liga)
            .id();
        cmd.entity(e).remove::<Carregando>();
        debug!("modelo {} nasceu em {raiz}", corpo.arquivo);
    }
}

/// A cena nasceu: acha o AnimationPlayer dentro dela e entrega ao dono.
fn liga(ev: On<WorldInstanceReady>, mut cmd: Commands, prontos: Query<&Pronto>, filhos: Query<&Children>, players: Query<(), With<AnimationPlayer>>, nomes: Query<&Name>, pais: Query<&ChildOf>, onde: Query<&Transform>) {
    let Ok(p) = prontos.get(ev.entity) else { return };
    let ossos: HashMap<String, Entity> = filhos.iter_descendants(ev.entity).filter_map(|f| Some((nomes.get(f).ok()?.to_string(), f))).collect();
    let Some(player) = filhos.iter_descendants(ev.entity).find(|f| players.contains(*f)) else { return };
    cmd.entity(player).insert(AnimationGraphHandle(p.0.clone()));
    // a cena acabou de nascer, na pose de descanso: nela o rosto aponta para a frente do corpo
    let giro = ossos.get("head").map_or(Quat::IDENTITY, |h| std::iter::once(*h).chain(pais.iter_ancestors(*h).take_while(|e| *e != ev.entity)).filter_map(|e| onde.get(e).ok()).fold(Quat::IDENTITY, |q, t| t.rotation * q));
    let repouso = ossos.values().map(|o| (*o, std::iter::once(*o).chain(pais.iter_ancestors(*o).take_while(|e| *e != ev.entity)).filter_map(|e| onde.get(e).ok()).fold(Mat4::IDENTITY, |m, t| t.to_matrix() * m))).collect();
    let mut a = Animador { repouso, rosto: giro.inverse() * Vec3::Z, player, raiz: ev.entity, clipes: p.1.clone(), ossos, atual: String::new(), camadas: vec![], troca: (0.0, 0.0), fase: 0.2, passos: 0, tras: false, torce: 0.0 };
    // cabeça e mãos maiores que as de verdade: vistas de cima e pequenas, são elas que dizem quem é e o que está fazendo
    for (n, k) in [("head", 1.38), ("hand_l", 1.25), ("hand_r", 1.25)] {
        if let Some(e) = a.ossos.get(n) {
            cmd.entity(*e).entry::<Transform>().and_modify(move |mut t| t.scale *= k);
        }
    }
    a.toca("parado", 0.0, 1.0, true);
    cmd.entity(p.2).insert(a);
}

impl Animador {
    pub fn duracao(&self, nome: &str) -> f32 {
        self.clipes.get(nome).map_or(1.0, |c| c.1)
    }

    pub fn osso(&self, nome: &str) -> Option<Entity> {
        self.ossos.get(nome).copied()
    }

    /// Para prender uma peça num osso: `onde` é o lugar dela no corpo em descanso (de pé, braços abertos, olhando para +Z), em
    /// metros do modelo. Devolve o osso e o `Transform` que ela precisa ter dentro dele.
    pub fn prende(&self, osso: &str, onde: Transform) -> Option<(Entity, Transform)> {
        let o = self.osso(osso)?;
        Some((o, Transform::from_matrix(self.repouso.get(&o)?.inverse() * onde.to_matrix())))
    }

    /// Tudo que estava tocando passa a sumir.
    fn solta(&mut self, nome: &str, mistura: f32) {
        self.atual = nome.into();
        self.troca = (mistura, 0.0);
        self.camadas.iter_mut().for_each(|c| c.alvo = 0.0);
    }

    fn camada(&mut self, no: AnimationNodeIndex) -> &mut Camada {
        let i = self.camadas.iter().position(|c| c.no == no).unwrap_or_else(|| {
            self.camadas.push(Camada { no, peso: 0.0, alvo: 0.0, ponto: None, vel: 1.0, repete: false, novo: true });
            self.camadas.len() - 1
        });
        &mut self.camadas[i]
    }

    /// Troca de movimento misturando com o anterior. Em repetição, chamar de novo não reinicia.
    pub fn toca(&mut self, nome: &str, mistura: f32, vel: f32, repete: bool) {
        let Some(&(no, _)) = self.clipes.get(nome) else {
            warn!("sem movimento {nome}");
            return;
        };
        let igual = repete && self.atual == nome;
        if !igual {
            self.solta(nome, mistura);
        }
        let c = self.camada(no);
        (c.alvo, c.vel, c.repete, c.ponto) = (1.0, vel, repete, None);
        c.novo |= !igual;
    }

    /// Prende o movimento atual num ponto exato, em segundos: quem manda no ritmo é o jogo.
    pub fn ponto(&mut self, t: f32) {
        let Some(&(no, dura)) = self.clipes.get(&self.atual) else { return };
        self.camada(no).ponto = Some(t.clamp(0.0, dura));
    }

    /// Anda a `v` metros por segundo para o lado `rumo` (radianos, 0 = para a frente). `tam` é a escala do corpo.
    /// De lado, quem vira é o quadril; de costas, o ciclo roda ao contrário. Assim o pé acompanha o chão em qualquer direção.
    pub fn anda(&mut self, v: f32, rumo: f32, tam: f32, mistura: f32, dt: f32) {
        self.tras = rumo.abs() > if self.tras { 1.2 } else { 1.9 };
        self.torce = if self.tras { rumo - rumo.signum() * PI } else { rumo };
        if self.atual != "anda" {
            self.solta("anda", mistura);
        }
        let mut pesos = passada(v / tam);
        // corpo sem corrida (o ídolo só sabe andar) usa o que tem
        for i in (1..3).rev() {
            if !self.clipes.contains_key(PASSADA[i].0) {
                pesos[i - 1] += pesos[i];
                pesos[i] = 0.0;
            }
        }
        let volta: f32 = PASSADA.iter().zip(pesos).map(|(p, k)| k * p.1 * tam * self.duracao(p.0)).sum();
        let antes = self.fase;
        self.fase += v * dt / volta.max(0.1) * if self.tras { -1.0 } else { 1.0 };
        if (antes * 2.0).floor() != (self.fase * 2.0).floor() {
            self.passos += 1;
        }
        self.fase = self.fase.rem_euclid(1.0);
        for (p, k) in PASSADA.iter().zip(pesos) {
            let Some(&(no, dura)) = self.clipes.get(p.0) else { continue };
            let ponto = Some(self.fase * dura);
            let c = self.camada(no);
            (c.alvo, c.ponto, c.repete) = (k, ponto, true);
        }
    }
}

fn mistura(tempo: Res<Time>, mut q: Query<&mut Animador>, mut players: Query<&mut AnimationPlayer>) {
    let dt = tempo.delta_secs();
    for mut a in &mut q {
        let Ok(mut player) = players.get_mut(a.player) else { continue };
        let falta = a.troca.0 - a.troca.1;
        // linear no total: cada quadro tira a mesma fatia do que falta
        let k = if falta <= dt { 1.0 } else { dt / falta };
        a.troca.1 += dt;
        for c in &mut a.camadas {
            c.peso += (c.alvo - c.peso) * k;
            let x = player.play(c.no);
            x.set_weight(c.peso);
            x.set_repeat(if c.repete { RepeatAnimation::Forever } else { RepeatAnimation::Never });
            if std::mem::take(&mut c.novo) {
                x.rewind();
            }
            match c.ponto {
                Some(p) => x.set_speed(0.0).seek_to(p),
                None => x.set_speed(c.vel),
            };
        }
        a.camadas.retain(|c| {
            let fica = c.peso > 1e-3 || c.alvo > 0.0;
            if !fica {
                player.stop(c.no);
            }
            fica
        });
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn a_passada_muda_sem_degrau() {
        let mut antes = passada(0.0);
        for i in 1..900 {
            let p = passada(i as f32 * 0.01);
            assert!((p.iter().sum::<f32>() - 1.0).abs() < 1e-4);
            assert!(p.iter().zip(antes).all(|(a, b)| (a - b).abs() < 0.01));
            antes = p;
        }
        assert_eq!(passada(5.2)[1], 1.0);
    }
}
