//! O que a animação gravada não sabe: para onde ele olha, para que lado se inclina, se está sem fôlego, como carrega a arma.
//! Roda depois da animação e corrige os ossos por cima; no quadro seguinte a animação escreve tudo de novo.
use std::collections::HashMap;

use bevy::mesh::morph::MorphWeights;
use bevy::prelude::*;
use bevy::transform::TransformSystems;

use crate::bicho::Bicho;
use crate::boneco::Animador;
use crate::camera::{suave, CameraJogo};
use crate::cena::acaso;
use crate::fisica::Andador;
use crate::heroi::{Estado, Gesto, Heroi};
use crate::idolo::Idolo;
use crate::inimigo::Inimigo;
use crate::luta::Armas;
use crate::molde::Mola;

type Ossos<'w, 's> = Query<'w, 's, (&'static mut Transform, &'static ChildOf)>;

/// Mexe em ossos falando no espaço do dono: y para cima, z para a frente dele.
struct Mexe<'a, 'w, 's> {
    q: &'a mut Ossos<'w, 's>,
    dono: Entity,
    a: &'a Animador,
}

impl Mexe<'_, '_, '_> {
    fn giro(&self, mut e: Entity) -> Quat {
        let mut r = Quat::IDENTITY;
        while e != self.dono {
            let Ok((t, p)) = self.q.get(e) else { break };
            r = t.rotation * r;
            e = p.parent();
        }
        r
    }
    fn gira(&mut self, osso: &str, r: Quat) {
        let Some(e) = self.a.osso(osso) else { return };
        let Ok(pai) = self.q.get(e).map(|x| x.1.parent()) else { return };
        let p = self.giro(pai);
        if let Ok((mut t, _)) = self.q.get_mut(e) {
            t.rotation = (p.inverse() * r * p * t.rotation).normalize();
        }
    }
    /// Vira o osso até o `eixo` dele (no espaço do próprio osso) apontar para `para`.
    fn eixo(&mut self, osso: &str, eixo: Vec3, para: Vec3, k: f32) {
        let Some(e) = self.a.osso(osso) else { return };
        let agora = self.giro(e) * eixo.normalize_or(Vec3::Y);
        self.gira(osso, Quat::IDENTITY.slerp(Quat::from_rotation_arc(agora, para.normalize_or(agora)), k));
    }
    /// O mesmo, com o eixo que vai deste osso ao seguinte.
    fn aponta(&mut self, osso: &str, filho: &str, para: Vec3, k: f32) {
        let Some(d) = self.a.osso(filho).and_then(|f| self.q.get(f).ok()).map(|x| x.0.translation) else { return };
        self.eixo(osso, d, para, k);
    }
}

pub fn plugin(app: &mut App) {
    app.add_systems(PostUpdate, (do_heroi, do_idolo, tiras, careta).after(bevy::app::AnimationSystems).before(TransformSystems::Propagate));
}

#[derive(Default)]
struct Corpo {
    /// inclina para a frente, tomba para o lado
    pende: (Mola, Mola),
    olha: (Mola, Mola),
    torce: Mola,
    tranco: Mola,
    vel: Vec3,
    /// 0 = descansado, 1 = botando os bofes para fora
    folego: f32,
    /// ritmo da respiração, acumulado: mudar a frequência não pode dar salto
    ar: f32,
    rosto: f32,
    porte: f32,
    luta: f32,
    ombro: f32,
    antes: Option<Estado>,
}

/// Quanto cada estado deixa a cabeça procurar por conta própria.
fn atencao(e: Estado) -> f32 {
    match e {
        Estado::Livre | Estado::Defende { .. } => 1.0,
        Estado::Golpe { .. } => 0.45,
        Estado::Gesto { qual: Gesto::Bebe, .. } => 0.4,
        _ => 0.0,
    }
}

#[allow(clippy::too_many_arguments)]
fn do_heroi(tempo: Res<Time>, armas: Res<Armas>, cam: Single<(&CameraJogo, &GlobalTransform)>, heroi: Single<(Entity, &Heroi, &Animador, &Andador, &GlobalTransform)>, inimigos: Query<(Entity, &Inimigo, &GlobalTransform)>, bichos: Query<&GlobalTransform, With<Bicho>>, mut ossos: Ossos, mut c: Local<Corpo>) {
    let dt = tempo.delta_secs().max(1e-5);
    let (eu, h, a, anda, g) = *heroi;
    let (aqui, meu) = (g.translation(), g.rotation());
    let livre = h.estado == Estado::Livre;
    let local = meu.inverse() * anda.real;
    let rapidez = local.length();

    // ---- corpo inteiro: pende para onde acelera, como quem corre de verdade
    let forca = if tempo.delta_secs() > 0.0 { (anda.real - c.vel) / dt } else { Vec3::ZERO };
    c.vel = anda.real;
    let forca = meu.inverse() * forca.clamp_length_max(40.0);
    let k = livre as i32 as f32;
    let frente = c.pende.0.vai((forca.z * 0.010 + local.z * 0.005).clamp(-0.16, 0.16) * k, 90.0, 15.0, dt);
    let lado = c.pende.1.vai((forca.x * 0.012).clamp(-0.20, 0.20) * k, 80.0, 14.0, dt);
    if let Ok((mut t, _)) = ossos.get_mut(a.raiz) {
        t.rotation = Quat::from_rotation_x(frente * 0.55) * Quat::from_rotation_z(-lado);
    }
    let mut m = Mexe { q: &mut ossos, dono: eu, a };

    // ---- de lado: o quadril vai com os pés, o peito fica com quem ele encara
    let torce = c.torce.vai(if livre { a.torce.clamp(-1.25, 1.25) * (rapidez / 1.0).min(1.0) } else { 0.0 }, 190.0, 22.0, dt);
    m.gira("pelvis", Quat::from_rotation_y(torce));
    for o in ["spine_01", "spine_02", "spine_03"] {
        m.gira(o, Quat::from_rotation_y(-torce / 3.0));
    }

    // ---- pancada: o tronco dobra na hora, antes de o clipe reagir, e volta
    let apanhou = matches!(h.estado, Estado::Apanha { t } if t < 0.05) && !matches!(c.antes, Some(Estado::Apanha { t }) if t < 0.05);
    c.antes = Some(h.estado);
    if apanhou {
        c.tranco.v += if local.z > 0.0 { 6.0 } else { -6.0 };
    }
    let tranco = c.tranco.vai(0.0, 140.0, 11.0, dt);
    // o ciclo de corrida é bem curvado: abre o peito
    let corre = ((rapidez - 2.0) / 3.0).clamp(0.0, 1.0) * k;
    m.gira("spine_01", Quat::from_rotation_x(-0.10 * corre));
    m.gira("spine_02", Quat::from_rotation_x(frente * 0.45 + tranco - 0.12 * corre));
    m.gira("neck_01", Quat::from_rotation_x(-tranco * 1.3));

    // ---- respiração: correr cansa, e parado ela aparece nos ombros
    c.folego = (c.folego + dt * if rapidez > 5.8 || matches!(h.estado, Estado::Golpe { .. }) { 0.13 } else { -0.16 }).clamp(0.0, 1.0);
    c.ar += dt * (1.6 + 2.6 * c.folego);
    let ar = c.ar.sin() * (0.010 + 0.040 * c.folego) * (1.0 - 0.6 * (rapidez / 5.0).min(1.0));
    m.gira("spine_03", Quat::from_rotation_x(-ar + 0.09 * c.folego * k * (1.0 - (rapidez / 3.0).min(1.0))));
    for (o, l) in [("clavicle_l", 1.0), ("clavicle_r", -1.0)] {
        m.gira(o, Quat::from_rotation_z(l * ar * 0.9));
    }

    // ---- cabeça: quem ele encara, senão o bicho por perto, senão o que o jogador está vendo
    let inimigo = cam.0.alvo.and_then(|e| inimigos.get(e).ok()).or_else(|| inimigos.iter().filter(|x| x.1.cacando()).min_by(|x, y| x.2.translation().distance_squared(aqui).total_cmp(&y.2.translation().distance_squared(aqui))));
    let olhos = aqui + Vec3::Y * 1.62;
    let alvo = inimigo.filter(|x| x.2.translation().distance(aqui) < 11.0).map(|x| x.2.translation() + Vec3::Y * x.1.alto * 0.9).or_else(|| {
        let b = bichos.iter().map(|b| b.translation() + Vec3::Y * 0.25).min_by(|x, y| x.distance_squared(aqui).total_cmp(&y.distance_squared(aqui)))?;
        (b.distance(aqui) < 3.2).then_some(b)
    });
    let vista = meu.inverse() * alvo.map_or(cam.1.forward().as_vec3() * Vec3::new(1.0, 0.6, 1.0), |p| p - olhos);
    let (gira, baixa) = (vista.x.atan2(vista.z), (-vista.y).atan2(vista.xz().length()));
    // atrás dele não dá para olhar: em vez de torcer o pescoço até o fim, desiste
    let da = 1.0 - ((gira.abs() - 1.5) / 0.6).clamp(0.0, 1.0);
    let quer = atencao(h.estado) * da * if alvo.is_some() { 1.0 } else { 0.7 };
    let olha = (c.olha.0.vai(gira.clamp(-1.25, 1.25) * quer, 70.0, 14.0, dt), c.olha.1.vai(baixa.clamp(-0.45, 0.60) * quer, 70.0, 14.0, dt));
    m.gira("spine_03", Quat::from_rotation_y(olha.0 * 0.12));
    m.gira("neck_01", Quat::from_rotation_y(olha.0 * 0.32) * Quat::from_rotation_x(olha.1 * 0.3 - 0.22 * corre));
    // o rosto vai para o alvo de verdade, não importa o quanto o corpo esteja curvado
    c.rosto += (atencao(h.estado) - c.rosto) * suave(10.0, dt);
    m.eixo("head", a.rosto, Quat::from_rotation_y(olha.0) * Quat::from_rotation_x(olha.1) * Vec3::Z, c.rosto * 0.85);

    // ---- braços: cada arma tem o seu jeito de ser carregada
    let arma = &armas.armas[h.arma];
    c.porte += (k * (rapidez / 1.2).min(1.0) - c.porte) * suave(if livre { 9.0 } else { 30.0 }, dt);
    c.luta += (h.em_luta as i32 as f32 - c.luta) * suave(6.0, dt);
    let [paz, luta] = arma.porte;
    let em_luta = c.luta;
    let entre = |x: Vec3, y: Vec3| x.lerp(y, em_luta);
    // o braço ainda acompanha a passada, só que pouco
    let balanco = (a.fase * std::f32::consts::TAU).cos() * 0.10 * (rapidez / 4.0).min(1.0);
    let quanto = c.porte * (paz.quanto + (luta.quanto - paz.quanto) * c.luta);
    for (i, mao) in arma.maos.iter().enumerate() {
        let (l, s) = if i == 0 { ("_r", -1.0) } else { ("_l", 1.0) };
        let fora = |v: Vec3| Vec3::new(v.x * s, v.y, v.z + balanco * s);
        let [braco, ante, pulso] = ["upperarm", "lowerarm", "hand"].map(|o| format!("{o}{l}"));
        m.aponta(&braco, &ante, fora(entre(paz.braco, luta.braco)), quanto);
        m.aponta(&ante, &pulso, fora(entre(paz.antebraco, luta.antebraco)), quanto);
        // para onde a lâmina aponta: longe do bicho no carinho, no ombro quando é grande demais, e o porte no resto
        let eixo = (mao.ponta - mao.pe).with_x(0.0).with_y(0.0);
        let carinho = matches!(h.estado, Estado::Gesto { qual: Gesto::Carinho, .. });
        let solto = livre || matches!(h.estado, Estado::Gesto { .. });
        if i == 0 {
            let quer = (carinho || arma.ombro.is_some() && solto) as i32 as f32;
            c.ombro += (quer - c.ombro) * suave(if quer > 0.0 { 8.0 } else { 26.0 }, dt);
            let para = if carinho { Vec3::new(-0.25, 0.14, -1.0) } else { arma.ombro.unwrap_or(Vec3::Y) };
            m.eixo(&pulso, eixo, fora(para), c.ombro);
        }
        if arma.ombro.is_none() {
            m.eixo(&pulso, eixo, fora(entre(paz.lamina, luta.lamina)), c.porte);
        }
    }
}

/// O ídolo é uma estátua que se mexe: nele tudo vai em cliques de engrenagem. A cabeça procura o herói um dente de cada vez.
#[derive(Default)]
struct Catraca {
    /// (dente em que está, giro mostrado)
    vira: (f32, Mola),
    baixa: Mola,
    espera: f32,
    tranco: Mola,
    passos: u32,
}

fn do_idolo(tempo: Res<Time>, heroi: Single<&GlobalTransform, With<Heroi>>, q: Query<(Entity, &Idolo, &Inimigo, &Animador, &GlobalTransform)>, mut ossos: Ossos, mut todos: Local<HashMap<Entity, Catraca>>) {
    const DENTE: f32 = 0.21;
    let dt = tempo.delta_secs();
    for (e, i, ini, a, g) in &q {
        let c = todos.entry(e).or_default();
        let d = g.rotation().inverse() * (heroi.translation() + Vec3::Y * 1.5 - g.translation() - Vec3::Y * ini.alto * 0.9);
        let olha = if ini.vivo() && !ini.aberto() && d.length() < 14.0 && d.z > -1.0 { d.x.atan2(d.z).clamp(-1.1, 1.1) } else { 0.0 };
        c.espera -= dt;
        // só vira quando já passou mais de meio dente, e um dente por vez: dá para ouvir o clique com os olhos
        if (olha - c.vira.0).abs() > DENTE * 0.6 && c.espera <= 0.0 {
            c.vira.0 += DENTE * (olha - c.vira.0).signum();
            c.espera = 0.13;
        }
        let vira = c.vira.1.vai(c.vira.0, 900.0, 26.0, dt);
        let baixa = c.baixa.vai(if ini.vivo() { (-d.y).atan2(d.xz().length()).clamp(-0.2, 0.5) } else { 0.0 }, 60.0, 12.0, dt);
        // cada pé que cai sacode a sucata inteira
        if a.passos != c.passos {
            c.passos = a.passos;
            c.tranco.v += 1.5;
        }
        let tranco = c.tranco.vai(0.0, 420.0, 13.0, dt);
        let k = i.atento();
        let mut m = Mexe { q: &mut ossos, dono: e, a };
        m.gira("spine_02", Quat::from_rotation_x(tranco * 0.7) * Quat::from_rotation_y(vira * 0.18 * k));
        m.gira("neck_01", Quat::from_rotation_y(vira * 0.35 * k) * Quat::from_rotation_x(baixa * 0.4 * k - tranco * 0.6));
        m.gira("head", Quat::from_rotation_y(vira * 0.55 * k) * Quat::from_rotation_x(baixa * 0.5 * k - tranco * 0.8));
        for o in ["upperarm_l", "upperarm_r"] {
            m.gira(o, Quat::from_rotation_x(tranco * 0.9));
        }
    }
    todos.retain(|e, _| q.contains(*e));
}

/// Uma tira de promessa na saia do ídolo: um pêndulo com a ponta solta no mundo.
struct Tira {
    osso: Entity,
    /// como ela nasceu, vista da bacia
    lugar: Vec3,
    giro: Quat,
    ponta: Vec3,
    antes: Vec3,
}

/// As tiras penduradas balançam, e as pernas dele empurram por dentro.
fn tiras(tempo: Res<Time>, q: Query<(Entity, &Animador), With<Idolo>>, onde: Query<&GlobalTransform>, mut ossos: Query<&mut Transform>, mut todas: Local<HashMap<Entity, Vec<Tira>>>) {
    const COMP: f32 = 0.50;
    let dt = tempo.delta_secs().min(1.0 / 30.0);
    if dt == 0.0 {
        return;
    }
    for (e, a) in &q {
        let lista = todas.entry(e).or_insert_with(|| {
            let nomes = (0..).map_while(|k| a.osso(&format!("tira_{k}")));
            nomes.filter_map(|o| ossos.get(o).ok().map(|t| Tira { osso: o, lugar: t.translation, giro: t.rotation, ponta: Vec3::splat(1e6), antes: Vec3::ZERO })).collect()
        });
        let lugar = |n: &str| a.osso(n).and_then(|o| onde.get(o).ok()).map(|g| g.translation());
        let Some(bacia) = a.osso("pelvis").and_then(|o| onde.get(o).ok()) else { continue };
        let pernas: Vec<(Vec3, Vec3, f32)> = ["_l", "_r"].iter().filter_map(|l| Some((lugar(&format!("thigh{l}"))?, lugar(&format!("calf{l}"))?, lugar(&format!("foot{l}"))?))).flat_map(|(q, j, p)| [(q, j, 0.155), (j, p, 0.135)]).collect();
        let (_, gb, _) = bacia.to_scale_rotation_translation();
        for t in lista {
            let raiz = bacia.transform_point(t.lugar);
            let fora = gb * t.giro * Vec3::Z;
            let reta = gb * t.giro * Vec3::NEG_Y;
            if t.ponta.distance(raiz) > 1.5 {
                (t.ponta, t.antes) = (raiz + reta * COMP, raiz + reta * COMP);
            }
            // pano velho e pesado: o ar segura bastante
            let v = (t.ponta - t.antes) * (-2.6 * dt).exp();
            t.antes = t.ponta;
            t.ponta += v + Vec3::NEG_Y * 9.0 * dt * dt;
            for (p, q, r) in &pernas {
                let d = *q - *p;
                let k = ((t.ponta - *p).dot(d) / d.length_squared().max(1e-6)).clamp(0.0, 1.0);
                let s = t.ponta - (*p + d * k);
                if s.length() < *r {
                    t.ponta += fora * (*r - s.length());
                }
            }
            // para dentro da bacia não vai
            let dentro = (t.ponta - raiz).dot(fora).min(0.02) - 0.02;
            t.ponta -= fora * dentro;
            t.ponta = raiz + (t.ponta - raiz).normalize_or(reta) * COMP;
            if let Ok(mut o) = ossos.get_mut(t.osso) {
                let arco = Quat::from_rotation_arc(reta, (t.ponta - raiz).normalize_or(reta));
                o.rotation = (gb.inverse() * arco * gb * t.giro).normalize();
            }
        }
    }
    todas.retain(|e, _| q.contains(*e));
}

/// O rosto dele: pisca sozinho, franze quando a luta esquenta, se contorce quando apanha. A ordem é a do arquivo: pisca, franze, dor.
#[derive(Default)]
struct Cara {
    /// quanto falta para a próxima piscada; negativo é a piscada acontecendo
    pisca: f32,
    vez: u32,
    agora: [f32; 3],
}

fn careta(tempo: Res<Time>, heroi: Single<(Entity, &Heroi)>, filhos: Query<&Children>, mut rostos: Query<&mut MorphWeights>, mut c: Local<Cara>) {
    const PISCADA: f32 = 0.16;
    let dt = tempo.delta_secs();
    let (eu, h) = *heroi;
    c.pisca -= dt;
    if c.pisca < -PISCADA {
        c.vez += 1;
        // de vez em quando pisca duas vezes seguidas, como todo mundo
        c.pisca = if c.vez % 5 == 0 { 0.12 } else { 2.0 + 3.2 * acaso(c.vez as f32) };
    }
    let palpebra = if c.pisca < 0.0 { (-c.pisca / PISCADA * std::f32::consts::PI).sin().powf(0.6) } else { 0.0 };
    let (quer, pressa) = match h.estado {
        Estado::Apanha { .. } => ([0.0, 0.0, 1.0], 40.0),
        Estado::Caido { .. } => ([1.0, 0.0, 0.0], 3.0),
        Estado::Golpe { .. } => ([0.0, 1.0, 0.0], 22.0),
        Estado::Defende { .. } | Estado::Esquiva { .. } => ([0.0, 0.85, 0.0], 18.0),
        Estado::Gesto { qual: Gesto::Bebe, .. } => ([0.7, 0.0, 0.0], 8.0),
        _ => ([0.0, if h.em_luta { 0.65 } else { 0.0 }, 0.0], 5.0),
    };
    for (a, q) in c.agora.iter_mut().zip(quer) {
        *a += (q - *a) * suave(pressa, dt);
    }
    let [p, f, d] = c.agora;
    // de olho apertado de dor não sobra pálpebra para piscar: somar as duas atravessaria a bochecha
    let pesos = [p.max(palpebra) * (1.0 - 0.85 * d), f * (1.0 - d), d];
    for e in filhos.iter_descendants(eu) {
        if let Ok(mut m) = rostos.get_mut(e) {
            for (w, p) in m.weights_mut().iter_mut().zip(pesos) {
                *w = p;
            }
        }
    }
}
