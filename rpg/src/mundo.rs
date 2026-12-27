//! Liga o núcleo de matéria ao jogo: junta tudo que existe, roda um tique dez vezes por segundo e conta o que aconteceu.
//! Quem desenha fogo, toca som ou escreve roteiro escuta `Aconteceu`; ninguém precisa mexer aqui para isso.
use bevy::prelude::*;

use crate::comando::Fase;
use crate::mapa::Mapa;
use crate::materia::{tique, Acontece, Chao, Fonte, Materia, Presente, Quem, Regras, Vivo};

/// Quanto espaço uma coisa ocupa para as regras de matéria.
#[derive(Component, Clone, Copy)]
pub struct Presenca {
    pub raio: f32,
    /// altura do meio do corpo acima da origem
    pub meio: f32,
    pub no_chao: bool,
}

#[derive(Resource, Default)]
pub struct Fornos(pub Vec<Fonte>);

#[derive(Message, Clone, Copy, Debug)]
pub struct Aconteceu {
    pub onde: Vec3,
    pub raio: f32,
    pub quem: Option<Entity>,
    pub o: Acontece,
}

pub const TIQUE: f32 = 0.1;
/// lado de cada quadrado de chão
pub const LADO: f32 = 0.2;

pub fn plugin(app: &mut App) {
    let regras = Regras::carrega();
    let mapa = app.world().resource::<Mapa>();
    let mut chao = Chao::novo(&regras, Vec2::new(-mapa.larg - 0.2, mapa.z0 - 0.2), Vec2::new(mapa.larg + 0.2, mapa.z1 + 0.2), LADO);
    let [x0, x1, z0, z1] = mapa.canal;
    let fundido = regras.material("fundido");
    for i in 0..chao.cel.len() {
        let p = chao.centro(i);
        if p.x > x0 && p.x < x1 && p.z > z0 && p.z < z1 {
            chao.cel[i].material = fundido;
        }
        chao.solido[i] = mapa.obstaculos.iter().any(|o| Vec2::new(o[0], o[1]).distance(p.xz()) < o[2]);
    }
    // os dez primeiros pontos de luz do templo são os fogareiros
    let fornos = mapa.luzes.iter().filter(|l| l[3] > 0.9).map(|l| Fonte { pos: Vec3::new(l[0], 0.85, l[2]), raio: 0.3, potencia: 25.0 }).collect();
    app.insert_resource(regras).insert_resource(chao).insert_resource(Fornos(fornos)).add_message::<Aconteceu>().add_systems(Update, passa_o_tempo.in_set(Fase::Mostrar));
}

pub type Tudo<'w, 's> = Query<'w, 's, (Entity, &'static Transform, &'static Presenca, &'static mut Materia, Option<&'static mut Vivo>)>;

/// Junta todas as coisas do mundo na forma que o núcleo entende.
pub fn com_presentes<R>(q: &mut Tudo, menos: Option<Entity>, f: impl FnOnce(&mut [Presente], &[Entity]) -> R) -> R {
    let mut quem = vec![];
    let mut guarda: Vec<_> = q.iter_mut().filter(|x| Some(x.0) != menos).collect();
    let mut v: Vec<Presente> = guarda
        .iter_mut()
        .map(|(e, t, p, m, vivo)| {
            quem.push(*e);
            let pos = t.translation + Vec3::Y * p.meio;
            // só pisa no chão quem está encostado nele
            let no_chao = p.no_chao && pos.y - p.meio.max(p.raio) < 0.15;
            Presente { pos, raio: p.raio, no_chao, m: &mut **m, vivo: vivo.as_mut().map(|x| &mut **x) }
        })
        .collect();
    f(&mut v, &quem)
}

fn passa_o_tempo(tempo: Res<Time>, regras: Res<Regras>, fornos: Res<Fornos>, mut chao: ResMut<Chao>, mut q: Tudo, mut avisa: MessageWriter<Aconteceu>, mut resto: Local<f32>) {
    *resto = (*resto + tempo.delta_secs()).min(TIQUE * 3.0);
    while *resto >= TIQUE {
        *resto -= TIQUE;
        let chao = &mut *chao;
        com_presentes(&mut q, None, |v, ids| {
            for a in tique(&regras, chao, v, &fornos.0, TIQUE) {
                let quem = match a {
                    Acontece::Pegou(q) | Acontece::Apagou(q) | Acontece::Vapor(q, _) | Acontece::Arde(q, _) | Acontece::Trincou(q, _) => q,
                };
                avisa.write(match quem {
                    Quem::Coisa(i) => Aconteceu { onde: v[i].pos, raio: v[i].raio, quem: Some(ids[i]), o: a },
                    Quem::Chao(i) => Aconteceu { onde: chao.centro(i), raio: LADO * 0.5, quem: None, o: a },
                });
            }
        });
    }
}
