//! Física e movimentação. Qualquer personagem que tenha um `Andador` anda, cai, sobe degrau e respeita parede,
//! em qualquer cena que tenha colisores: nada aqui conhece o templo.
use avian3d::prelude::*;
use bevy::prelude::*;

use crate::camera::suave;
use crate::comando::Fase;
use crate::cena::DoAndar;
use crate::mapa::{Mapa, Piso};
use crate::materia::{Chao, Regras};

/// Quem é quem na hora de esbarrar.
#[derive(PhysicsLayer, Clone, Copy, Debug, Default)]
pub enum Camada {
    #[default]
    Cenario,
    Corpo,
    Heroi,
    Coisa,
    /// coisa pesada: empurra-se, mas não se atravessa
    Pesada,
    /// bicho pequeno: desvia de gente, mas não segura ninguém
    Bicho,
}

pub const GRAVIDADE: f32 = 13.0;
/// altura que se sobe sem pular
const DEGRAU: f32 = 0.32;

#[derive(Component)]
pub struct Andador {
    /// para onde quer ir, em metros por segundo (só x e z)
    pub quer: Vec3,
    /// o que conseguiu de fato no último quadro
    pub real: Vec3,
    pub raio: f32,
    pub altura: f32,
    camada: Camada,
    queda: f32,
    /// velocidade que o corpo leva: em chão firme é a que ele quer, em chão liso demora a mudar
    vel: Vec3,
    pub no_chao: bool,
    /// caído ou desligado: não ocupa espaço
    pub fantasma: bool,
    /// 1 = gente. Quanto empurra o que está solto no caminho
    pub forca: f32,
    colisor: Option<Entity>,
}

impl Andador {
    pub fn novo(raio: f32, altura: f32, camada: Camada) -> Self {
        Self { quer: Vec3::ZERO, real: Vec3::ZERO, raio, altura, camada, queda: 0.0, vel: Vec3::ZERO, no_chao: true, fantasma: false, forca: 1.0, colisor: None }
    }
    /// Foi parar em outro lugar: esquece o embalo e a queda.
    pub fn firma(&mut self) {
        (self.quer, self.real, self.vel, self.queda, self.no_chao, self.fantasma) = (Vec3::ZERO, Vec3::ZERO, Vec3::ZERO, 0.0, true, false);
    }
    /// Tira do chão com esta velocidade para cima.
    pub fn salta(&mut self, v: f32) {
        self.queda = -v;
        self.no_chao = false;
    }
}

pub fn plugin(app: &mut App) {
    app.add_plugins(PhysicsPlugins::default())
        .insert_resource(Gravity(Vec3::NEG_Y * GRAVIDADE))
        .add_systems(Startup, paredes)
        .add_systems(Update, (veste, anda, empurra).chain().in_set(Fase::Agir).in_set(Movimento));
}

/// Move todo mundo, depois que cada um decidiu para onde quer ir.
#[derive(SystemSet, Debug, Clone, PartialEq, Eq, Hash)]
pub struct Movimento;

/// O andar como a física vê: caixas e cilindros simples. Rápido, e ninguém prende o pé numa quina.
pub fn paredes(mut cmd: Commands, mapa: Res<Mapa>) {
    let mut bloco = |c: Vec3, t: Vec3| {
        cmd.spawn((RigidBody::Static, Collider::cuboid(t.x, t.y, t.z), CollisionLayers::new(Camada::Cenario, LayerMask::ALL), Friction::new(0.7), Transform::from_translation(c), DoAndar));
    };
    let tam = Vec2::new(mapa.nx as f32, mapa.nz as f32);
    let meio = mapa.origem + tam * 0.5;
    bloco(Vec3::new(meio.x, -0.5, meio.y), Vec3::new(tam.x, 1.0, tam.y));
    // quadrados de parede em fila viram uma caixa só
    for z in 0..mapa.nz as i32 {
        let mut x = 0;
        while x < mapa.nx as i32 {
            let de = x;
            while mapa.piso(IVec2::new(x, z)) == Piso::Parede {
                x += 1;
            }
            if x > de {
                let c = mapa.centro(IVec2::new(de, z));
                let l = (x - de) as f32;
                bloco(c + Vec3::new(l * 0.5 - 0.5, 4.0, 0.0), Vec3::new(l, 8.0, 1.0));
            }
            x += 1;
        }
    }
    for &[x, z, r] in &mapa.obstaculos {
        cmd.spawn((RigidBody::Static, Collider::cylinder(r, 1.1), CollisionLayers::new(Camada::Cenario, LayerMask::ALL), Transform::from_xyz(x, 0.55, z), DoAndar));
    }
}

/// Dá um colisor a quem acabou de ganhar um `Andador` e liga ou desliga o de quem caiu ou levantou.
fn veste(mut cmd: Commands, mut q: Query<(Entity, &mut Andador), Changed<Andador>>, desligados: Query<Has<ColliderDisabled>>) {
    for (e, mut a) in &mut q {
        let Some(c) = a.colisor else {
            let forma = Collider::capsule(a.raio, a.altura - 2.0 * a.raio);
            let camadas = CollisionLayers::new(a.camada, [Camada::Coisa, Camada::Pesada]);
            a.colisor = Some(cmd.spawn((forma, camadas, Transform::from_xyz(0.0, a.altura * 0.5, 0.0), ChildOf(e))).id());
            cmd.entity(e).insert(RigidBody::Kinematic);
            continue;
        };
        match (a.fantasma, desligados.get(c)) {
            (true, Ok(false)) => drop(cmd.entity(c).insert(ColliderDisabled)),
            (false, Ok(true)) => drop(cmd.entity(c).remove::<ColliderDisabled>()),
            _ => {}
        }
    }
}

fn anda(tempo: Res<Time>, regras: Res<Regras>, piso: Res<Chao>, fisica: MoveAndSlide, mut q: Query<(&mut Andador, &mut Transform)>) {
    let dt = tempo.delta_secs();
    if dt == 0.0 {
        return;
    }
    for (mut a, mut t) in &mut q {
        let antes = t.translation;
        // o corpo que varre o caminho começa acima do degrau; quem cuida do pé é o raio logo abaixo
        let alto = a.altura - DEGRAU;
        let forma = Collider::capsule(a.raio, (alto - 2.0 * a.raio).max(0.05));
        let meio = Vec3::Y * (DEGRAU + alto * 0.5);
        let filtro = SpatialQueryFilter::from_mask([Camada::Cenario, Camada::Corpo, Camada::Heroi, Camada::Pesada]).with_excluded_entities(a.colisor);
        let liso = if a.no_chao { piso.liso(&regras, antes) } else { 0.0 };
        let quer = a.quer * if a.no_chao { 1.0 - piso.visgo(&regras, antes) } else { 1.0 };
        a.vel = if liso > 0.0 { a.vel.lerp(quer, suave(1.2 + 40.0 * (1.0 - liso).powi(2), dt)) } else { quer }.with_y(0.0);
        let alvo = if a.fantasma { SpatialQueryFilter::from_mask(Camada::Cenario) } else { filtro };
        let saida = fisica.move_and_slide(&forma, antes + meio, Quat::IDENTITY, a.vel, tempo.delta(), &MoveAndSlideConfig::default(), &alvo, |_| MoveAndSlideHitResponse::Accept);
        let mut p = saida.position - meio;
        // deslizar numa cápsula pode levantar um pouquinho; a altura é decidida só aqui embaixo
        p.y = antes.y;
        a.queda += GRAVIDADE * dt;
        let desce = a.queda * dt;
        let chao = SpatialQueryFilter::from_mask(Camada::Cenario);
        match fisica.spatial_query.cast_ray(p + Vec3::Y * DEGRAU * 1.5, Dir3::NEG_Y, DEGRAU * 2.5 + desce, true, &chao) {
            Some(c) if a.queda >= 0.0 && (a.queda < 2.5 || c.distance <= DEGRAU * 1.5 + desce) => {
                p.y += DEGRAU * 1.5 - c.distance;
                a.queda = 0.0;
                a.no_chao = true;
            }
            _ => {
                p.y -= desce;
                a.no_chao = false;
            }
        }
        t.translation = p;
        a.real = (p - antes).with_y(0.0) / dt;
        // bateu de lado na parede? perde o embalo
        a.vel = a.vel.clamp_length_max(a.real.length() + 0.5);
    }
}

/// Até onde dá para ir em linha reta sem atravessar o cenário.
pub fn ate_onde(fisica: &MoveAndSlide, de: Vec3, delta: Vec3, raio: f32) -> Vec3 {
    let forma = Collider::capsule(raio, 0.8);
    let livre = fisica.cast_move(&forma, de + Vec3::Y * 1.1, Quat::IDENTITY, delta, 0.02, &SpatialQueryFilter::from_mask(Camada::Cenario)).map_or(1.0, |h| (h.distance / delta.length().max(1e-4)).min(1.0));
    de + delta * livre
}

/// Quem anda leva as coisas soltas pela frente, com jeito.
fn empurra(andadores: Query<(&Andador, &Transform)>, mut coisas: Query<(&Transform, &mut LinearVelocity, &Mass), With<crate::coisa::Coisa>>) {
    for (a, t) in andadores.iter().filter(|(a, _)| a.quer.length() > 0.3 && !a.fantasma) {
        for (ct, mut v, massa) in &mut coisas {
            let d = ct.translation - t.translation;
            let perto = d.xz().length();
            if perto < a.raio + 0.36 * a.forca.max(0.3) && d.y < a.altura && d.xz().dot(a.quer.xz()) > 0.0 {
                // o que é pesado vai mais devagar
                let quer = a.quer.normalize() * (a.quer.length() * 1.2 / (1.0 + massa.0 * 0.12 / a.forca)).min(4.0);
                if v.0.dot(quer.normalize()) < quer.length() {
                    v.0 = v.0.lerp(quer.with_y(v.0.y), 0.35);
                }
            }
        }
    }
}
