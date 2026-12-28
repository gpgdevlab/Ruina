//! Ser arremessado. Quem é agarrado sai voando, e o que ele encontra no caminho é que decide o estrago: parede, móvel, outro
//! inimigo, uma poça em chamas. Nada aqui sabe o que é fogo ou óleo: ele só passa por cima.
use bevy::prelude::*;

use crate::coisa::Pancada;
use crate::comando::Fase;
use crate::fatos::Fato;
use crate::fisica::{Andador, Movimento};
use crate::impacto::{Impacto, Tipo};
use crate::inimigo::{Especies, Inimigo, Levou};
use crate::rastro::Faiscas;
use crate::vida::{Causa, Vida};

#[derive(Clone, Debug)]
pub struct Voa {
    pub vel: Vec3,
    t: f32,
    /// quem já levou com ele em cima
    pegou: Vec<Entity>,
}

/// quanto tempo no ar
const DURA: f32 = 0.55;
/// quem é maior que isto não sai do chão, a não ser de postura quebrada
const LEVE: f32 = 0.47;
/// estes não saem nunca
const PREGADO: [&str; 3] = ["idolo", "serpe", "raiz"];
const PAREDE: (f32, f32) = (14.0, 34.0);
const CORPO: (f32, f32) = (12.0, 26.0);

impl Voa {
    pub fn nova(vel: Vec3) -> Self {
        Self { vel: vel.with_y(0.0), t: 0.0, pegou: vec![] }
    }
}

/// Dá para levantar este?
pub fn agarra(i: &Inimigo) -> bool {
    i.vivo() && !i.fundo && !PREGADO.contains(&i.id) && (i.raio <= LEVE || i.aberto())
}

pub fn plugin(app: &mut App) {
    app.add_systems(Update, voa.in_set(Fase::Agir).after(Especies).after(crate::manha::leva).before(Movimento));
}

#[allow(clippy::type_complexity)]
fn voa(
    tempo: Res<Time>,
    mut q: Query<(Entity, &Transform, &mut Inimigo, &mut Andador, &mut Vida)>,
    (mut impactos, mut pancadas, mut faiscas, mut fato): (MessageWriter<Impacto>, MessageWriter<Pancada>, MessageWriter<Faiscas>, MessageWriter<Fato>),
) {
    let dt = tempo.delta_secs();
    if dt == 0.0 {
        return;
    }
    let mut leva: Vec<(Entity, Vec3, (f32, f32))> = vec![];
    let onde: Vec<(Entity, Vec3, f32)> = q.iter().filter(|x| x.2.vivo() && !x.2.fundo).map(|x| (x.0, x.1.translation, x.2.raio)).collect();
    for (e, t, mut i, mut a, _) in &mut q {
        let Some(mut v) = i.voa.take() else { continue };
        if v.t == 0.0 {
            fato.write(Fato("arremessou".into()));
        }
        let (p, dir) = (t.translation, v.vel.normalize_or(Vec3::Z));
        // o quadro anterior andou muito menos do que devia? havia alguma coisa na frente
        let parou = v.t > 0.05 && a.real.with_y(0.0).dot(dir) < v.vel.length() * 0.45;
        for (o, op, r) in &onde {
            let d = (*op - p).with_y(0.0);
            if *o != e && !v.pegou.contains(o) && d.length() < r + i.raio + 0.30 && d.dot(dir) > -0.1 {
                v.pegou.push(*o);
                leva.push((*o, (dir + d.normalize_or(dir)).normalize_or(dir), CORPO));
                leva.push((e, -dir * 0.2, (CORPO.0 * 0.6, CORPO.1 * 0.6)));
            }
        }
        // o que estiver solto vai junto
        pancadas.write(Pancada { onde: p + dir * 0.3 + Vec3::Y * 0.4, raio: 0.55 + i.raio, impulso: dir * v.vel.length() * 0.8 + Vec3::Y, de: e });
        v.t += dt;
        v.vel *= 1.0 - 0.9 * dt;
        i.sacode = Vec3::Y * 0.55 * (v.t / DURA * std::f32::consts::PI).sin().max(0.0);
        a.quer = v.vel;
        if parou && v.pegou.is_empty() {
            leva.push((e, -dir * 0.6, PAREDE));
            faiscas.write(Faiscas { onde: p + dir * i.raio + Vec3::Y * 0.7, dir: -dir, quantas: 16, forca: 4.0, brasa: 0.0 });
            i.empurra = Vec3::ZERO;
        } else if v.t < DURA && !parou {
            i.voa = Some(v);
        }
    }
    for (e, dir, (dano, postura)) in leva {
        let Ok((_, t, mut i, _, mut v)) = q.get_mut(e) else { continue };
        if !i.vivo() || !v.viva() {
            continue;
        }
        v.tira(dano, Causa::Golpe);
        let quebrou = i.postura.bate(postura);
        i.levou = Some(Levou { forte: true, quebrou, travou: false, empurra: 3.0 });
        i.empurra = dir * 5.0;
        let onde = t.translation + Vec3::Y * i.alto * 0.6;
        let base = Impacto { tipo: Tipo::Acerta, onde, dir, forca: 0.8, dano, quem: Some(e), id: i.id, arma: None };
        impactos.write(base);
        if !v.viva() {
            impactos.write(Impacto { tipo: Tipo::Mata, ..base });
        } else if quebrou {
            impactos.write(Impacto { tipo: Tipo::Quebra, ..base });
        }
    }
}

#[cfg(test)]
mod testes {
    use super::*;
    use crate::luta::Postura;

    #[test]
    fn o_grande_so_sai_do_chao_de_postura_quebrada() {
        let mut i = Inimigo::novo("forjado", "x", 0.48, 2.0, Postura::nova(50.0, 3.0));
        assert!(!agarra(&i));
        i.postura.bate(60.0);
        assert!(agarra(&i));
        assert!(agarra(&Inimigo::novo("brasenho", "x", 0.42, 1.0, Postura::nova(50.0, 3.0))));
        assert!(!agarra(&Inimigo::novo("idolo", "x", 0.40, 1.0, Postura::nova(50.0, 3.0))));
    }
}
