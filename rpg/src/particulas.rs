//! Fogo, fumaça, vapor, respingo e caco. Só escuta o que aconteceu no mundo e desenha: apagar este arquivo não muda regra nenhuma.
//!
//! Em vez de uma entidade por partícula, são duas malhas grandes refeitas a cada quadro (uma que soma luz, outra que cobre).
//! Assim mil partículas custam duas chamadas de desenho.
use bevy::asset::RenderAssetUsages;
use bevy::camera::visibility::NoFrustumCulling;
use bevy::light::NotShadowCaster;
use bevy::mesh::{Indices, PrimitiveTopology};
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureDimension, TextureFormat};

use crate::camera::CameraJogo;
use crate::cena::{acaso, FOGO};
use crate::coisa::{Catalogo, Quebrou};
use crate::comando::Fase;
use crate::materia::{Acontece, Regras};
use crate::mundo::{Aconteceu, Fornos};

#[derive(Clone, Copy)]
enum Forma {
    Nuvem,
    Lingua,
    Gota,
    Ponto,
}

#[derive(Clone)]
struct P {
    pos: Vec3,
    vel: Vec3,
    idade: f32,
    vida: f32,
    /// tamanho no começo e no fim
    tam: (f32, f32),
    cor: Vec4,
    /// cor no fim da vida
    fim: Vec4,
    /// aceleração para baixo; negativo sobe
    peso: f32,
    giro: f32,
    forma: Forma,
}

#[derive(Resource, Default)]
pub struct Particulas {
    /// soma luz: fogo e brasa
    luz: Vec<P>,
    /// cobre o que está atrás: fumaça, vapor, água
    massa: Vec<P>,
    semente: f32,
}

const MAX_LUZ: usize = 1100;
const MAX_MASSA: usize = 800;

/// Um fogo de verdade, já somado aos vizinhos.
#[derive(Clone, Copy)]
struct Foco {
    onde: Vec3,
    pot: f32,
}

#[derive(Resource, Default)]
struct Focos(Vec<Foco>);

#[derive(Component)]
struct LuzDeFogo {
    fase: f32,
}

#[derive(Component)]
struct Malhao {
    luz: bool,
}

#[derive(Component)]
struct Caco {
    vel: Vec3,
    gira: Vec3,
    vida: f32,
}

/// Nuvem de fuligem: alguém nasceu, sumiu ou se sacudiu aqui.
#[derive(Message, Clone, Copy)]
pub struct Puf {
    pub onde: Vec3,
    pub tam: f32,
    pub quantos: usize,
}

/// Alguém se sacudiu e espirrou isto em volta.
#[derive(Message, Clone, Copy)]
pub struct Respinga {
    pub onde: Vec3,
    /// qual substância, na ordem da tabela
    pub qual: usize,
    pub quantas: usize,
}

#[derive(Resource)]
struct Cacos {
    malha: Handle<Mesh>,
    mats: Vec<Handle<StandardMaterial>>,
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Particulas>()
        .init_resource::<Focos>()
        .add_message::<Puf>()
        .add_message::<Respinga>()
        .add_systems(Startup, prepara)
        .add_systems(Update, (escuta, pufs, despedaca, fornos, voa, acende, cacos).chain().in_set(Fase::Mostrar))
        .add_systems(PostUpdate, desenha);
}

/// Quatro desenhos numa imagem só: nuvem, língua de fogo, gota e ponto. Borda firme, de pincel, em vez de borrão.
fn desenhos() -> Image {
    const L: usize = 128;
    let mut d = vec![255u8; L * 2 * L * 2 * 4];
    let macio = |a: f32, b: f32, x: f32| {
        let k = ((x - a) / (b - a)).clamp(0.0, 1.0);
        k * k * (3.0 - 2.0 * k)
    };
    for y in 0..L * 2 {
        for x in 0..L * 2 {
            let (qx, qy) = (x / L, y / L);
            let (u, v) = (((x % L) as f32 + 0.5) / L as f32 * 2.0 - 1.0, ((y % L) as f32 + 0.5) / L as f32 * 2.0 - 1.0);
            let (r, a) = ((u * u + v * v).sqrt(), v.atan2(u));
            let onda = (a * 5.0 + 1.0).sin() * 0.06 + (a * 9.0 + 2.6).sin() * 0.04 + (a * 3.0).sin() * 0.05;
            let k = match (qx, qy) {
                (0, 0) => macio(0.88, 0.45, r + onda) * (0.72 + 0.28 * macio(0.6, 0.1, r + (a * 4.0).sin() * 0.12)),
                (1, 0) => {
                    // gota em pé: larga embaixo, fina e torta em cima (v cresce para baixo)
                    let h = (1.0 - v) * 0.5;
                    let meio = (h * 4.2 + 0.4).sin() * 0.20 * h * h;
                    let larg = 0.80 * (std::f32::consts::PI * h.powf(0.62)).sin().max(0.0).powf(0.8) * (1.0 - 0.35 * h);
                    macio(larg + 0.02, larg * 0.25, (u - meio).abs()) * macio(0.98, 0.55, h) * macio(0.0, 0.14, h)
                }
                (0, _) => macio(0.7, 0.55, r) * (0.55 + 0.45 * macio(0.5, 0.0, (u + 0.2).hypot(v + 0.25))),
                _ => macio(0.9, 0.0, r).powi(2),
            };
            d[(y * L * 2 + x) * 4 + 3] = (k.clamp(0.0, 1.0) * 255.0) as u8;
        }
    }
    let t = Extent3d { width: L as u32 * 2, height: L as u32 * 2, depth_or_array_layers: 1 };
    Image::new(t, TextureDimension::D2, d, TextureFormat::Rgba8UnormSrgb, RenderAssetUsages::RENDER_WORLD)
}

fn prepara(mut cmd: Commands, regras: Res<Regras>, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>, mut imagens: ResMut<Assets<Image>>) {
    let tex = imagens.add(desenhos());
    for luz in [true, false] {
        let mat = mats.add(StandardMaterial { base_color_texture: Some(tex.clone()), unlit: true, alpha_mode: if luz { AlphaMode::Add } else { AlphaMode::Blend }, cull_mode: None, fog_enabled: true, ..default() });
        cmd.spawn((Mesh3d(malhas.add(vazia())), MeshMaterial3d(mat), NotShadowCaster, NoFrustumCulling, Malhao { luz }));
    }
    for i in 0..8 {
        cmd.spawn((PointLight { color: FOGO, intensity: 0.0, range: 9.0, radius: 0.15, ..default() }, Transform::default(), Visibility::Hidden, LuzDeFogo { fase: i as f32 * 2.1 }));
    }
    let cor = |n: &str| match n {
        "vidro" => (Color::srgb(0.30, 0.55, 0.38), 0.1),
        "barro" => (Color::srgb(0.66, 0.38, 0.24), 0.8),
        "madeira" => (Color::srgb(0.34, 0.26, 0.15), 0.9),
        _ => (Color::srgb(0.4, 0.4, 0.42), 0.5),
    };
    let mats = regras.materiais.iter().map(|m| cor(&m.nome)).map(|(c, r)| mats.add(StandardMaterial { base_color: c, perceptual_roughness: r, ..default() })).collect();
    cmd.insert_resource(Cacos { malha: malhas.add(Cuboid::new(1.0, 0.16, 0.6)), mats });
}

fn vazia() -> Mesh {
    Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::default())
        .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, vec![[0.0f32; 3]; 3])
        .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, vec![[0.0f32, 1.0, 0.0]; 3])
        .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, vec![[0.0f32; 2]; 3])
        .with_inserted_attribute(Mesh::ATTRIBUTE_COLOR, vec![[0.0f32; 4]; 3])
        .with_inserted_indices(Indices::U32(vec![0, 1, 2]))
}

impl Particulas {
    /// Número entre -1 e 1, diferente a cada chamada.
    fn sorte(&mut self) -> f32 {
        self.semente = (self.semente + 1.0) % 9973.0;
        acaso(self.semente * 1.73 + 0.31) * 2.0 - 1.0
    }
    fn vetor(&mut self) -> Vec3 {
        Vec3::new(self.sorte(), self.sorte(), self.sorte())
    }
    fn chama(&mut self, onde: Vec3, tam: f32) {
        let v = self.vetor();
        let (a, b, c) = (self.sorte(), self.sorte(), self.sorte());
        self.luz.push(P {
            pos: onde,
            vel: Vec3::new(v.x * 0.18, 0.9 + 0.5 * a.abs(), v.z * 0.18) * (0.6 + tam),
            idade: 0.0,
            vida: 0.38 + 0.22 * b.abs(),
            tam: (tam * (1.0 + 0.45 * c), tam * 0.55),
            cor: Vec4::new(3.0, 0.95, 0.14, 0.8),
            fim: Vec4::new(1.3, 0.10, 0.01, 0.0),
            peso: -1.6,
            giro: v.x * 0.25,
            forma: Forma::Lingua,
        });
        if a > 0.75 {
            self.luz.push(P { pos: onde, vel: v * 0.6 + Vec3::Y * 1.8, idade: 0.0, vida: 0.9 + 0.6 * b.abs(), tam: (0.035, 0.008), cor: Vec4::new(14.0, 4.5, 0.8, 1.0), fim: Vec4::new(3.0, 0.3, 0.0, 0.6), peso: -0.8, giro: 0.0, forma: Forma::Ponto });
        }
    }
    fn nuvem(&mut self, onde: Vec3, tam: f32, cor: Vec4, sobe: f32, vida: f32) {
        let v = self.vetor();
        let a = self.sorte();
        self.massa.push(P { pos: onde + v * tam * 0.3, vel: Vec3::new(v.x * 0.3, sobe * (0.8 + 0.3 * a), v.z * 0.3), idade: 0.0, vida: vida * (0.8 + 0.3 * a.abs()), tam: (tam * 0.5, tam * 1.9), cor, fim: cor.truncate().extend(0.0), peso: -0.15, giro: v.y * 3.0, forma: Forma::Nuvem });
    }
    fn gotas(&mut self, onde: Vec3, cor: Vec4, quantas: usize) {
        for _ in 0..quantas {
            let v = self.vetor();
            let a = self.sorte().abs();
            self.massa.push(P { pos: onde + v * 0.08, vel: v * Vec3::new(3.0, 1.6, 3.0) + Vec3::Y * 2.0, idade: 0.0, vida: 0.45 + 0.4 * a, tam: (0.05 + 0.05 * a, 0.02), cor, fim: cor, peso: 12.0, giro: 0.0, forma: Forma::Gota });
        }
    }
}

fn escuta(regras: Res<Regras>, cat: Res<Catalogo>, mut oque: MessageReader<Aconteceu>, mut quebras: MessageReader<Quebrou>, mut respingos: MessageReader<Respinga>, mut p: ResMut<Particulas>, mut focos: ResMut<Focos>) {
    let mut novos: Vec<Foco> = vec![];
    let mut houve = false;
    for a in oque.read() {
        houve = true;
        let corpo = a.quem.is_some();
        match a.o {
            Acontece::Arde(_, pot) => {
                match novos.iter_mut().find(|f| f.onde.distance(a.onde) < 1.3) {
                    Some(f) => {
                        f.onde = f.onde.lerp(a.onde, pot / (f.pot + pot));
                        f.pot += pot;
                    }
                    None => novos.push(Foco { onde: a.onde, pot }),
                }
                let quantas = if corpo { 2 + (a.raio * 5.0) as usize } else { 1 };
                for _ in 0..quantas {
                    let v = p.vetor();
                    if corpo || v.y > -0.2 {
                        let alto = if corpo { a.raio * 1.7 } else { 0.02 };
                        let tam = if corpo { 0.30 + a.raio * 0.35 } else { 0.30 };
                        p.chama(a.onde + v * Vec3::new(a.raio * 0.8, alto, a.raio * 0.8), tam);
                    }
                }
                if p.sorte() > if corpo { 0.0 } else { 0.78 } {
                    p.nuvem(a.onde + Vec3::Y * (0.5 + a.raio), 0.45 + a.raio * 0.6, Vec4::new(0.05, 0.045, 0.05, 0.42), 1.3, 2.4);
                }
            }
            Acontece::Vapor(_, l) => {
                let n = (l * 300.0).clamp(0.0, 5.0);
                for i in 0..n as usize + (p.sorte().abs() < n.fract()) as usize {
                    p.nuvem(a.onde + Vec3::Y * 0.1 * i as f32, 0.38 + a.raio * 0.5, Vec4::new(0.62, 0.66, 0.74, 0.32), 1.7, 1.5);
                }
            }
            Acontece::Pegou(_) if corpo => (0..14).for_each(|_| {
                let v = p.vetor();
                p.chama(a.onde + v * a.raio, 0.5 + a.raio * 0.3);
            }),
            Acontece::Trincou(..) => (0..22).for_each(|_| {
                let v = p.vetor();
                p.luz.push(P { pos: a.onde + v * a.raio * 0.6, vel: v * 3.4 + Vec3::Y * 2.0, idade: 0.0, vida: 0.7, tam: (0.05, 0.01), cor: Vec4::new(18.0, 6.0, 1.2, 1.0), fim: Vec4::new(3.0, 0.3, 0.0, 0.5), peso: 10.0, giro: 0.0, forma: Forma::Ponto });
            }),
            _ => {}
        }
    }
    // o mundo só anda dez vezes por segundo; entre um passo e outro o fogo continua onde estava
    if houve || focos.0.iter().all(|f| f.pot < 1.0) {
        novos.sort_by(|a, b| b.pot.total_cmp(&a.pot));
        focos.0 = novos;
    } else {
        focos.0.iter_mut().for_each(|f| f.pot *= 0.97);
    }
    // gota no ar pega mais luz que poça no chão
    let cor = |i: usize| {
        let c = regras.substancias[i].cor;
        let claro = 1.0 - c[3];
        Vec4::new(c[0] + 0.45 * claro, c[1] + 0.55 * claro, c[2] + 0.62 * claro, (c[3] + 0.2).min(1.0))
    };
    for q in quebras.read() {
        if let Some((s, _)) = &cat.tipos[q.tipo].conteudo {
            p.gotas(q.onde, cor(regras.sub(s)), 34);
        }
    }
    for q in respingos.read() {
        p.gotas(q.onde, cor(q.qual), q.quantas);
    }
}

fn pufs(mut q: MessageReader<Puf>, mut p: ResMut<Particulas>) {
    for x in q.read() {
        for _ in 0..x.quantos {
            let v = p.vetor();
            p.nuvem(x.onde + v * x.tam * 0.4, x.tam * 0.6, Vec4::new(0.030, 0.026, 0.034, 0.62), 0.5, 1.5);
        }
    }
}

/// Fogareiro tem fogo sempre.
fn fornos(tempo: Res<Time>, f: Res<Fornos>, mut p: ResMut<Particulas>, cam: Single<&Transform, With<CameraJogo>>, mut resto: Local<f32>) {
    *resto += tempo.delta_secs() * 9.0;
    while *resto >= 1.0 {
        *resto -= 1.0;
        for x in f.0.iter().filter(|x| x.pos.distance(cam.translation) < 22.0) {
            let v = p.vetor();
            p.chama(x.pos + Vec3::new(v.x * 0.16, 0.22, v.z * 0.16), 0.32);
        }
    }
}

fn voa(tempo: Res<Time>, mut p: ResMut<Particulas>) {
    let dt = tempo.delta_secs();
    let p = &mut *p;
    for (v, max) in [(&mut p.luz, MAX_LUZ), (&mut p.massa, MAX_MASSA)] {
        // cheio: as mais velhas saem primeiro
        let sobra = v.len().saturating_sub(max);
        v.drain(..sobra);
        for x in v.iter_mut() {
            x.idade += dt;
            x.vel.y -= x.peso * dt;
            x.vel.x *= 1.0 - 0.6 * dt;
            x.vel.z *= 1.0 - 0.6 * dt;
            x.pos += x.vel * dt;
            if x.peso > 0.0 && x.pos.y < 0.02 {
                x.idade = x.vida;
            }
        }
        v.retain(|x| x.idade < x.vida);
    }
}

fn desenha(p: Res<Particulas>, cam: Single<&GlobalTransform, With<CameraJogo>>, q: Query<(&Malhao, &Mesh3d)>, mut malhas: ResMut<Assets<Mesh>>) {
    let (dir, cima) = (cam.right().as_vec3(), cam.up().as_vec3());
    for (m, h) in &q {
        let v = if m.luz { &p.luz } else { &p.massa };
        let Some(mut malha) = malhas.get_mut(&h.0) else { continue };
        let n = v.len().max(1);
        let (mut pos, mut uv, mut cor, mut idx) = (Vec::with_capacity(n * 4), Vec::with_capacity(n * 4), Vec::with_capacity(n * 4), Vec::with_capacity(n * 6));
        for x in v {
            let k = x.idade / x.vida;
            let t = (x.tam.0 + (x.tam.1 - x.tam.0) * k) * 0.5;
            // entra crescendo, para nada aparecer do nada
            let t = t * (k * 10.0 + 0.3).min(1.0);
            let c = x.cor.lerp(x.fim, k * k);
            let (s, co) = (x.giro + if matches!(x.forma, Forma::Nuvem) { k * 0.8 } else { 0.0 }).sin_cos();
            let (a, b) = if matches!(x.forma, Forma::Lingua) { (dir * co + Vec3::Y * s, (Vec3::Y * co - dir * s) * 1.55) } else { (dir * co + cima * s, cima * co - dir * s) };
            let (u0, v0) = match x.forma {
                Forma::Nuvem => (0.0, 0.0),
                Forma::Lingua => (0.5, 0.0),
                Forma::Gota => (0.0, 0.5),
                Forma::Ponto => (0.5, 0.5),
            };
            let i = pos.len() as u32;
            for (sx, sy) in [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0f32)] {
                pos.push((x.pos + (a * sx + b * sy) * t).to_array());
                uv.push([u0 + 0.004 + (sx * 0.5 + 0.5) * 0.492, v0 + 0.004 + (0.5 - sy * 0.5) * 0.492]);
                cor.push(c.to_array());
            }
            idx.extend([i, i + 1, i + 2, i, i + 2, i + 3]);
        }
        if idx.is_empty() {
            (pos, uv, cor, idx) = (vec![[0.0; 3]; 3], vec![[0.0; 2]; 3], vec![[0.0; 4]; 3], vec![0, 1, 2]);
        }
        malha.insert_attribute(Mesh::ATTRIBUTE_NORMAL, vec![[0.0f32, 1.0, 0.0]; pos.len()]);
        malha.insert_attribute(Mesh::ATTRIBUTE_POSITION, pos);
        malha.insert_attribute(Mesh::ATTRIBUTE_UV_0, uv);
        malha.insert_attribute(Mesh::ATTRIBUTE_COLOR, cor);
        malha.insert_indices(Indices::U32(idx));
    }
}

/// As luzes vão para os fogos mais fortes. Fogo pequeno não ganha luz própria: só a chama brilhante.
fn acende(tempo: Res<Time>, focos: Res<Focos>, mut q: Query<(&LuzDeFogo, &mut PointLight, &mut Transform, &mut Visibility)>) {
    let (t, dt) = (tempo.elapsed_secs(), tempo.delta_secs());
    let k = 1.0 - (-9.0 * dt).exp();
    for (i, (f, mut l, mut tr, mut v)) in q.iter_mut().enumerate() {
        let alvo = focos.0.get(i).map_or(0.0, |x| {
            tr.translation = if l.intensity < 1000.0 { x.onde + Vec3::Y * 0.6 } else { tr.translation.lerp(x.onde + Vec3::Y * 0.6, k) };
            (30_000.0 + x.pot * 1_100.0).min(300_000.0)
        });
        let treme = 1.0 + 0.16 * (t * 11.0 + f.fase).sin() + 0.10 * (t * 23.0 + f.fase * 3.0).sin();
        l.intensity += (alvo * treme - l.intensity) * k;
        // luz apagada ainda entra na conta de cada ponto da tela: some de vez
        v.set_if_neq(if l.intensity > 200.0 { Visibility::Inherited } else { Visibility::Hidden });
    }
}

fn despedaca(mut cmd: Commands, kit: Res<Cacos>, regras: Res<Regras>, cat: Res<Catalogo>, mut quebras: MessageReader<Quebrou>, mut p: ResMut<Particulas>) {
    for q in quebras.read() {
        let mat = kit.mats[regras.material(&cat.tipos[q.tipo].material)].clone();
        let grande = if cat.tipos[q.tipo].fixo_no_mundo { 2.4 } else { 1.0 };
        for _ in 0..if q.por_fogo { 4 } else { 12 } {
            let v = p.vetor();
            let a = p.sorte().abs();
            let tam = Vec3::new(0.05 + 0.05 * a, 0.06, 0.04 + 0.03 * a) * grande;
            cmd.spawn((
                Mesh3d(kit.malha.clone()),
                MeshMaterial3d(mat.clone()),
                Transform::from_translation(q.onde + v * 0.1 * grande).with_scale(tam),
                Caco { vel: v * Vec3::new(2.6, 1.5, 2.6) + Vec3::Y * 1.6, gira: v * 12.0, vida: 9.0 + a * 4.0 },
            ));
        }
    }
}

fn cacos(mut cmd: Commands, tempo: Res<Time>, mut q: Query<(Entity, &mut Caco, &mut Transform)>) {
    let dt = tempo.delta_secs();
    for (e, mut c, mut t) in &mut q {
        c.vida -= dt;
        if c.vida <= 0.0 {
            cmd.entity(e).despawn();
            continue;
        }
        if c.gira == Vec3::ZERO {
            // já parou: some afundando no fim
            if c.vida < 0.6 {
                t.translation.y -= dt * 0.05;
            }
            continue;
        }
        c.vel.y -= 13.0 * dt;
        t.translation += c.vel * dt;
        t.rotate(Quat::from_scaled_axis(c.gira * dt));
        if t.translation.y < 0.015 {
            t.translation.y = 0.015;
            c.vel *= Vec3::new(0.5, -0.3, 0.5);
            c.gira *= 0.5;
            if c.vel.length() < 0.4 {
                c.gira = Vec3::ZERO;
                let giro = t.rotation.to_euler(EulerRot::YXZ).0;
                t.rotation = Quat::from_rotation_y(giro);
            }
        }
    }
}
