//! Liga o núcleo de matéria ao jogo: junta tudo que existe, roda um tique dez vezes por segundo e conta o que aconteceu.
//! Quem desenha fogo, toca som ou escreve roteiro escuta `Aconteceu`; ninguém precisa mexer aqui para isso.
use bevy::prelude::*;

use crate::cena::acaso;
use crate::comando::Fase;
use crate::andar::Povo;
use crate::mapa::{Mapa, Piso};
use crate::rastro::Faiscas;
use crate::materia::{tique, Acontece, Chao, Fonte, Materia, Presente, Quem, Regras, Vivo};

/// Quanto espaço uma coisa ocupa para as regras de matéria.
#[derive(Component, Clone, Copy)]
pub struct Presenca {
    pub raio: f32,
    /// altura do meio do corpo acima da origem
    pub meio: f32,
    pub no_chao: bool,
}

/// Preso a alguém: a arma na mão. O `Transform` dela é o do osso, então o lugar no mundo vem daqui.
#[derive(Component, Clone, Copy)]
pub struct Preso {
    pub onde: Vec3,
    pub dono: Entity,
}

#[derive(Resource, Default)]
pub struct Fornos(pub Vec<Fonte>);

impl Fornos {
    /// Litros de fuligem por segundo de cada fogareiro.
    pub const FUMA: f32 = 0.0007;

    /// As luzes mais fortes do andar são os fogareiros.
    pub fn do_mapa(mapa: &Mapa) -> Self {
        Self(mapa.luzes.iter().filter(|l| l[3] > 0.9).map(|l| Fonte { pos: Vec3::new(l[0], 0.75, l[2]), raio: 0.45, potencia: 25.0 }).collect())
    }

    /// Fogareiro fuma, e a fuligem cai sempre do mesmo lado, para onde vai a corrente de ar.
    fn fuma(&self, regras: &Regras, chao: &mut Chao, n: f32, dt: f32) {
        let m = regras.mistura("fuligem", Self::FUMA * dt);
        for (i, f) in self.0.iter().enumerate() {
            let k = n * 1.37 + i as f32 * 5.1;
            let espalha = Vec3::new(acaso(k) + acaso(k + 0.4) - 1.0, 0.0, acaso(k + 0.7) + acaso(k + 0.9) - 1.0) * 0.42;
            let lado = Vec3::new(f.pos.x.signum() * 0.62, 0.0, if i % 4 < 2 { 0.86 } else { -0.86 });
            chao.derrama(f.pos + lado + espalha, 0.05, &m);
        }
    }
}

#[derive(Message, Clone, Copy, Debug)]
pub struct Aconteceu {
    pub onde: Vec3,
    pub raio: f32,
    pub quem: Option<Entity>,
    pub o: Acontece,
}

/// Líquido voando para todo lado a partir de um ponto. `de`: quem não se molha.
#[derive(Message, Clone, Copy)]
pub struct Espirro {
    pub onde: Vec3,
    pub raio: f32,
    pub mistura: crate::materia::Mistura,
    pub de: Option<Entity>,
}

fn espirros(mut v: MessageReader<Espirro>, mut chao: ResMut<Chao>, mut q: Tudo) {
    for e in v.read() {
        com_presentes(&mut q, e.de, |v, _| crate::materia::espirra(&mut chao, v, e.onde, e.raio, &e.mistura));
    }
}

pub const TIQUE: f32 = 0.1;
/// lado de cada quadrado de chão
pub const LADO: f32 = 0.2;

pub fn plugin(app: &mut App) {
    let regras = Regras::carrega();
    let mapa = app.world().resource::<Mapa>();
    let fornos = Fornos::do_mapa(mapa);
    let chao = chao_novo(&regras, mapa, app.world().resource::<Povo>(), &fornos);
    app.insert_resource(regras).insert_resource(chao).insert_resource(fornos).add_message::<Aconteceu>().init_resource::<Fagulhas>().add_message::<Espirro>().add_systems(Update, (espirros, fagulhas, passa_o_tempo).chain().in_set(Fase::Mostrar));
}

/// O chão do andar como quem chega o encontra.
pub fn chao_novo(regras: &Regras, mapa: &Mapa, povo: &Povo, fornos: &Fornos) -> Chao {
    let mut chao = Chao::novo(regras, mapa.origem, mapa.origem + Vec2::new(mapa.nx as f32, mapa.nz as f32), LADO);
    let fundido = regras.material("fundido");
    for i in 0..chao.cel.len() {
        let p = chao.centro(i);
        match mapa.piso(mapa.quadrado(p)) {
            Piso::Canal => chao.cel[i].material = fundido,
            // na conta certa para encher a vala sem transbordar
            Piso::Rego => chao.nascentes.push((i, regras.mistura("agua", 0.78 * LADO * LADO))),
            Piso::Chao => {}
            _ => chao.solido[i] = true,
        }
        chao.solido[i] |= mapa.obstaculos.iter().any(|o| Vec2::new(o[0], o[1]).distance(p.xz()) < o[2]);
    }
    for (i, m) in chao.nascentes.clone() {
        chao.cel[i].cobre = m;
    }
    for (o, quanto, q, raio) in &povo.pocas {
        chao.derrama(Vec3::new(q.x, 0.0, q.y), *raio, &regras.mistura(o, *quanto));
    }
    // o templo já estava aceso quando a partida começou
    for n in 0..60 {
        fornos.fuma(regras, &mut chao, n as f32, 0.8);
    }
    chao
}

/// Faísca de lâmina ou martelo é fogo por um instante: não queima pano, mas acende aguardente.
#[derive(Resource, Default)]
struct Fagulhas(Vec<(Fonte, f32)>);

fn fagulhas(tempo: Res<Time>, mut novas: MessageReader<Faiscas>, mut f: ResMut<Fagulhas>) {
    f.0.iter_mut().for_each(|x| x.1 -= tempo.delta_secs());
    f.0.retain(|x| x.1 > 0.0);
    // caem no chão embaixo de onde saíram
    f.0.extend(novas.read().map(|n| (Fonte { pos: n.onde.with_y(n.onde.y.min(0.5)), raio: 0.45 + 0.3 * n.brasa, potencia: 0.3 }, n.brasa.max(0.16))));
}

pub type Tudo<'w, 's> = Query<'w, 's, (Entity, &'static Transform, &'static Presenca, &'static mut Materia, Option<&'static mut Vivo>, Option<&'static Preso>)>;

/// Junta todas as coisas do mundo na forma que o núcleo entende.
pub fn com_presentes<R>(q: &mut Tudo, menos: Option<Entity>, f: impl FnOnce(&mut [Presente], &[Entity]) -> R) -> R {
    let mut quem = vec![];
    let mut guarda: Vec<_> = q.iter_mut().filter(|x| Some(x.0) != menos).collect();
    let mut v: Vec<Presente> = guarda
        .iter_mut()
        .map(|(e, t, p, m, vivo, preso)| {
            quem.push(*e);
            let pos = preso.map_or(t.translation, |x| x.onde) + Vec3::Y * p.meio;
            let grupo = preso.map_or(*e, |x| x.dono).index_u32() + 1;
            // só pisa no chão quem está encostado nele
            let no_chao = p.no_chao && pos.y - p.meio.max(p.raio) < 0.15;
            Presente { grupo, pos, raio: p.raio, no_chao, m: &mut **m, vivo: vivo.as_mut().map(|x| &mut **x) }
        })
        .collect();
    f(&mut v, &quem)
}

fn passa_o_tempo(tempo: Res<Time>, soltas: Res<Fagulhas>, regras: Res<Regras>, fornos: Res<Fornos>, mut chao: ResMut<Chao>, mut q: Tudo, mut avisa: MessageWriter<Aconteceu>, mut resto: Local<f32>, mut conta: Local<u32>) {
    *resto = (*resto + tempo.delta_secs()).min(TIQUE * 3.0);
    while *resto >= TIQUE {
        *resto -= TIQUE;
        let chao = &mut *chao;
        *conta = conta.wrapping_add(1) % 100_000;
        fornos.fuma(&regras, chao, 60.0 + *conta as f32, TIQUE);
        let fogos: Vec<Fonte> = fornos.0.iter().copied().chain(soltas.0.iter().map(|x| x.0)).collect();
        com_presentes(&mut q, None, |v, ids| {
            for a in tique(&regras, chao, v, &fogos, TIQUE) {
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
