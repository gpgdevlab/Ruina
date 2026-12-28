//! Pano com física: pontos ligados por fios, puxados pelo vento, empurrados por quem passa.
//!
//! Serve para bandeira presa no teto e para roupa presa num osso. E pano também é matéria: a bandeira é dividida em
//! retalhos que molham e queimam sozinhos pelas regras de sempre; quando um retalho vira cinza, os fios dele arrebentam
//! e o que estava pendurado embaixo cai. Ninguém programou "bandeira cai queimando".
use bevy::asset::RenderAssetUsages;
use bevy::camera::visibility::NoFrustumCulling;
use bevy::gltf::GltfMaterialName;
use bevy::mesh::{Indices, PrimitiveTopology};
use bevy::prelude::*;
use bevy::transform::TransformSystems;

use crate::camera::CameraJogo;
use crate::cena::acaso;
use crate::coisa::Pancada;
use crate::comando::Fase;
use crate::fatos::Fato;
use crate::fisica::Andador;
use crate::heroi::Heroi;
use crate::mapa::Mapa;
use crate::materia::{Materia, Regras};
use crate::mundo::Presenca;
use crate::partida::Bandeira;

struct Fio {
    a: usize,
    b: usize,
    comp: f32,
    inteiro: bool,
}

#[derive(Component)]
pub struct Pano {
    nx: usize,
    ny: usize,
    p: Vec<Vec3>,
    antes: Vec<Vec3>,
    /// ponto preso e onde ele fica: no mundo ou visto do osso
    presos: Vec<(usize, Vec3)>,
    osso: Option<Entity>,
    fios: Vec<Fio>,
    /// pedaços de matéria: colunas, linhas e as entidades
    retalhos: (usize, usize, Vec<Entity>),
    cinza: Vec<bool>,
    /// cápsulas do próprio corpo que o pano não atravessa: dois ossos e um raio
    corpo: Vec<(Entity, Entity, f32)>,
    /// corte de baixo até esta linha, entre esta coluna e a seguinte
    fenda: Option<(usize, usize)>,
    vento: f32,
    mudou: bool,
    /// tempo que passou sem ele se mexer
    deve: f32,
    /// onde a bandeira está pendurada: é o nome dela
    pub lugar: [f32; 2],
}

#[derive(Component)]
struct Retalho;

impl Pano {
    /// Roupa de alguém, e não bandeira.
    pub fn vestido(&self) -> bool {
        self.osso.is_some()
    }
    /// `onde(u, v)`: posição de descanso, u da esquerda para a direita e v de cima para baixo, de 0 a 1.
    fn novo(nx: usize, ny: usize, onde: impl Fn(f32, f32) -> Vec3) -> Self {
        let p: Vec<Vec3> = (0..nx * ny).map(|i| onde((i % nx) as f32 / (nx - 1) as f32, (i / nx) as f32 / (ny - 1) as f32)).collect();
        let mut fios = vec![];
        let mut liga = |a: usize, b: usize| fios.push(Fio { a, b, comp: p[a].distance(p[b]), inteiro: true });
        for y in 0..ny {
            for x in 0..nx {
                let i = y * nx + x;
                if x + 1 < nx {
                    liga(i, i + 1);
                }
                if y + 1 < ny {
                    liga(i, i + nx);
                }
                // diagonais e fios longos: sem eles o pano dobra como papel molhado
                if x + 1 < nx && y + 1 < ny {
                    liga(i, i + nx + 1);
                    liga(i + 1, i + nx);
                }
                if y + 2 < ny {
                    liga(i, i + 2 * nx);
                }
            }
        }
        Self { nx, ny, antes: p.clone(), presos: vec![], osso: None, fios, retalhos: (0, 0, vec![]), cinza: vec![false; p.len()], corpo: vec![], fenda: None, vento: 1.0, mudou: true, deve: 0.0, lugar: [0.0; 2], p }
    }

    /// Os retalhos de matéria dela.
    pub fn partes(&self) -> &[Entity] {
        &self.retalhos.2
    }

    /// Já estava queimada quando a partida abriu: tira o que virou cinza e deixa o resto cair antes de alguém olhar.
    fn assenta(&mut self, resta: &[f32]) {
        self.queima(resta);
        for k in 0..240 {
            self.passo(1.0 / 90.0, k as f32 / 90.0, &[], &[]);
            for (i, v) in &self.presos {
                (self.p[*i], self.antes[*i]) = (*v, *v);
            }
        }
    }

    fn malha(&self) -> Mesh {
        let uv: Vec<[f32; 2]> = (0..self.p.len()).map(|i| [(i % self.nx) as f32 / (self.nx - 1) as f32, (i / self.nx) as f32 / (self.ny - 1) as f32]).collect();
        let n = self.p.len();
        Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::default())
            .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, self.p.clone())
            .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, vec![[0.0f32, 0.0, 1.0]; n])
            .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, uv)
            .with_inserted_attribute(Mesh::ATTRIBUTE_COLOR, vec![[1.0f32; 4]; n])
            .with_inserted_indices(self.faces())
    }

    fn corta(&mut self, coluna: usize, linha: usize) {
        self.fenda = Some((coluna, linha));
        let nx = self.nx;
        let lado = |i: usize| (i % nx > coluna, i / nx);
        self.fios.retain(|f| lado(f.a).0 == lado(f.b).0 || lado(f.a).1.max(lado(f.b).1) <= linha);
    }

    fn faces(&self) -> Indices {
        let mut f = vec![];
        for y in 0..self.ny - 1 {
            for x in 0..self.nx - 1 {
                let i = (y * self.nx + x) as u32;
                let n = self.nx as u32;
                if self.fenda.is_some_and(|(c, l)| x == c && y >= l) {
                    continue;
                }
                if [i, i + 1, i + n, i + n + 1].iter().all(|&k| !self.cinza[k as usize]) {
                    f.extend([i, i + n, i + 1, i + 1, i + n, i + n + 1]);
                }
            }
        }
        if f.is_empty() {
            f = vec![0, 0, 0];
        }
        Indices::U32(f)
    }

    /// Um pedacinho de tempo. `capsulas`: (ponta, ponta, raio) do que o pano não pode atravessar.
    fn passo(&mut self, dt: f32, t: f32, capsulas: &[(Vec3, Vec3, f32)], quente: &[f32]) {
        let (rx, ry, _) = &self.retalhos;
        for i in 0..self.p.len() {
            let v = (self.p[i] - self.antes[i]) * 0.985;
            self.antes[i] = self.p[i];
            let q = self.p[i];
            // rajadas que passam pelo templo, não um balanço igual para todos
            let onda = (t * 0.9 + q.z * 0.35).sin() * (t * 0.37 + q.x).cos();
            let mut a = Vec3::new(onda * 1.1, -9.0, (t * 1.3 + q.x * 0.8 + q.y * 0.6).sin() * 0.9 + onda * 1.4) * Vec3::new(self.vento, 1.0, self.vento);
            if !quente.is_empty() {
                let r = ((i / self.nx) * ry / self.ny) * rx + (i % self.nx) * rx / self.nx;
                // fogo puxa ar para cima
                a.y += quente[r] * (11.0 + 5.0 * (t * 9.0 + i as f32).sin());
                a.z += quente[r] * (t * 13.0 + i as f32 * 0.7).sin() * 4.0;
            }
            self.p[i] = q + v + a * dt * dt;
        }
        for _ in 0..6 {
            for f in self.fios.iter().filter(|f| f.inteiro) {
                let d = self.p[f.b] - self.p[f.a];
                let c = d.length().max(1e-5);
                let k = d * (0.5 * (c - f.comp) / c);
                self.p[f.a] += k;
                self.p[f.b] -= k;
            }
        }
        for q in &mut self.p {
            for (a, b, r) in capsulas {
                let ab = *b - *a;
                let k = ((*q - *a).dot(ab) / ab.length_squared().max(1e-6)).clamp(0.0, 1.0);
                let perto = *a + ab * k;
                let d = *q - perto;
                if d.length_squared() < r * r {
                    *q = perto + d.normalize_or(Vec3::Z) * *r;
                }
            }
            q.y = q.y.max(0.03);
        }
    }

    /// Queimou demais? O ponto some e os fios dele arrebentam. O ruído faz a borda ficar roída, não reta.
    fn queima(&mut self, resta: &[f32]) {
        let (rx, ry, _) = self.retalhos;
        for i in 0..self.p.len() {
            let r = ((i / self.nx) * ry / self.ny) * rx + (i % self.nx) * rx / self.nx;
            if !self.cinza[i] && resta[r] < acaso(i as f32 * 0.77 + self.p.len() as f32) * 0.7 + 0.01 {
                self.cinza[i] = true;
                self.mudou = true;
                self.fios.iter_mut().filter(|f| f.a == i || f.b == i).for_each(|f| f.inteiro = false);
                self.presos.retain(|x| x.0 != i);
            }
        }
    }
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, bandeiras)
        .add_systems(Update, (roupa_do_heroi, sopra).in_set(Fase::Mostrar))
        .add_systems(PostUpdate, balanca.after(TransformSystems::Propagate));
}

fn bandeiras(cmd: Commands, mapa: Res<Mapa>, regras: Res<Regras>, arquivos: Res<AssetServer>, malhas: ResMut<Assets<Mesh>>, mats: ResMut<Assets<StandardMaterial>>) {
    pendura(In(vec![]), cmd, mapa, regras, arquivos, malhas, mats);
}

/// Pendura todas. As que estão em `salvas` voltam como estavam; as outras, inteiras.
pub fn pendura(In(salvas): In<Vec<Bandeira>>, mut cmd: Commands, mapa: Res<Mapa>, regras: Res<Regras>, arquivos: Res<AssetServer>, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>) {
    let mat = mats.add(StandardMaterial { base_color_texture: Some(arquivos.load("bandeira.jpg")), perceptual_roughness: 0.92, reflectance: 0.25, double_sided: true, cull_mode: None, ..default() });
    for &[x, y, z, larg, comp] in &mapa.bandeiras {
        let mut p = Pano::novo(9, 27, |u, v| Vec3::new(x + (u - 0.5) * larg, y - v * comp, z + 0.05 + (v * 9.0 + x).sin() * 0.04 * v));
        p.presos = (0..9).map(|i| (i, p.p[i])).collect();
        let (rx, ry) = (2, 9);
        let (l, h) = (larg / rx as f32, comp / ry as f32);
        p.lugar = [x, z];
        let nova = Materia::nova(regras.material("pano"), 0.14 * l * h * 4.0, l * h);
        let salva = salvas.iter().find(|b| b.lugar == p.lugar && b.retalhos.len() == rx * ry);
        let materia = |i: usize| salva.map_or(nova.clone(), |b| b.retalhos[i].em(&regras, nova.clone()));
        let ids = (0..rx * ry).map(|i| cmd.spawn((Retalho, materia(i), Presenca { raio: h * 0.5, meio: 0.0, no_chao: false }, Transform::from_xyz(x, y, z))).id()).collect();
        p.retalhos = (rx, ry, ids);
        if let Some(b) = salva {
            p.assenta(&b.retalhos.iter().map(|c| c.resta).collect::<Vec<_>>());
        }
        cmd.spawn((Mesh3d(malhas.add(p.malha())), MeshMaterial3d(mat.clone()), NoFrustumCulling, p, crate::foto::Cenario));
    }
}

/// O pano da cintura, do mesmo tecido do lenço, preso no osso da bacia.
#[allow(clippy::too_many_arguments)]
pub fn roupa_do_heroi(mut cmd: Commands, tecidos: Query<(Entity, &GltfMaterialName, &MeshMaterial3d<StandardMaterial>)>, novos: Query<(Entity, &Name, &GlobalTransform), Added<Name>>, nomes: Query<(Entity, &Name)>, pais: Query<&ChildOf>, heroi: Query<&GlobalTransform, With<Heroi>>, mut malhas: ResMut<Assets<Mesh>>) {
    for (e, n, _) in novos.iter().filter(|x| x.1.as_str() == "pelvis") {
        let Some(h) = pais.iter_ancestors(e).find(|p| heroi.contains(*p)) else { continue };
        let acha = |nome: &str| nomes.iter().find(|(x, n)| n.as_str() == nome && pais.iter_ancestors(*x).any(|p| p == h)).map(|x| x.0);
        let (Some(cl), Some(cr), Some(pl), Some(pr), Some(peito)) = (acha("thigh_l"), acha("thigh_r"), acha("calf_l"), acha("calf_r"), acha("spine_02")) else { continue };
        let (Some(fl), Some(fr)) = (acha("foot_l"), acha("foot_r")) else { continue };
        let mut p = Pano::novo(COLUNAS, 11, cintura);
        // o lugar de cada ponto preso só é acertado no primeiro quadro em que o osso já está na pose certa
        p.presos = (0..COLUNAS).map(|i| (i, Vec3::NAN)).collect();
        p.corta(5, 2);
        p.osso = Some(e);
        p.corpo = vec![(cl, pl, 0.098), (cr, pr, 0.098), (pl, fl, 0.070), (pr, fr, 0.070), (e, peito, 0.125)];
        p.vento = 0.6;
        // o mesmo tecido do lenço que ele já usa no pescoço
        let tecido = tecidos.iter().find(|x| x.1.0 == "lenco" && pais.iter_ancestors(x.0).any(|p| p == h)).map(|x| x.2.0.clone());
        cmd.spawn((Mesh3d(malhas.add(p.malha())), MeshMaterial3d(tecido.unwrap_or_default()), NoFrustumCulling, p));
        info!("{} ganhou o pano da cintura", n);
    }
}

const COLUNAS: usize = 9;

/// Forma de descanso do pano da cintura, vista do meio da bacia: uma faixa caída, puxada para um lado do quadril.
/// Se cobrir a bacia inteira, de costas parece bermuda.
fn cintura(u: f32, v: f32) -> Vec3 {
    let a = (u - 0.5) * 1.5 + 0.42;
    let abre = 1.0 + 0.45 * v;
    Vec3::new(a.sin() * 0.172 * abre, 0.055 - (0.66 - 0.16 * u) * v, -a.cos() * 0.150 * abre + 0.012)
}

/// Lâmina ou martelo passando perto empurra o pano.
fn sopra(tempo: Res<Time>, mut golpes: MessageReader<Pancada>, mut q: Query<&mut Pano>) {
    let dt = tempo.delta_secs().max(1.0 / 120.0);
    for g in golpes.read() {
        for mut p in q.iter_mut().filter(|p| p.osso.is_none()) {
            for i in 0..p.p.len() {
                let d = p.p[i].distance(g.onde + Vec3::Y * 0.8);
                if d < g.raio + 0.6 {
                    let k = 1.0 - d / (g.raio + 0.6);
                    p.antes[i] -= g.impulso * k * dt * 0.9;
                }
            }
        }
    }
}

#[allow(clippy::too_many_arguments)]
fn balanca(
    tempo: Res<Time>,
    regras: Res<Regras>,
    mut q: Query<(&mut Pano, &Mesh3d)>,
    ossos: Query<&GlobalTransform>,
    andadores: Query<(&Andador, &GlobalTransform)>,
    cam: Single<&GlobalTransform, With<CameraJogo>>,
    heroi: Single<(&GlobalTransform, &Materia), With<Heroi>>,
    mut retalhos: Query<(&mut Transform, &Materia), (With<Retalho>, Without<Heroi>)>,
    mut malhas: ResMut<Assets<Mesh>>,
    mut fato: MessageWriter<Fato>,
    mut vez: Local<usize>,
) {
    let dt = tempo.delta_secs().min(1.0 / 30.0);
    if dt == 0.0 {
        return;
    }
    // a linha entre a câmera e o herói também afasta pano: bandeira nenhuma pode tapar a visão de quem joga
    let visao = (cam.translation(), heroi.0.translation() + Vec3::Y * 1.2, 0.42);
    let gente: Vec<(Vec3, Vec3, f32)> = andadores.iter().filter(|x| !x.0.fantasma).map(|(a, t)| (t.translation() + Vec3::Y * a.raio, t.translation() + Vec3::Y * (a.altura - a.raio), a.raio + 0.04)).collect();
    let t = tempo.elapsed_secs();
    *vez += 1;
    for (qual, (mut p, h)) in q.iter_mut().enumerate() {
        let p = &mut *p;
        // bandeira atrás da câmera ou lá no fundo se mexe um quadro sim, dois não: continua queimando e caindo, só que mais barato
        let ate = p.p[p.p.len() / 2] - visao.0;
        let dt = dt + p.deve;
        if p.osso.is_none() && !p.mudou && (ate.length() > 15.0 || ate.length() > 4.5 && ate.dot(cam.forward().as_vec3()) < 0.0) && (*vez + qual) % 3 != 0 && dt < 0.045 {
            p.deve = dt;
            continue;
        }
        p.deve = 0.0;
        // onde estão agora os pontos presos
        let mut capsulas = vec![];
        if let Some(o) = p.osso {
            let Ok(g) = ossos.get(o) else { continue };
            if p.presos[0].1.is_nan() {
                let volta = g.affine().inverse();
                let raiz = heroi.0.rotation();
                for i in 0..p.p.len() {
                    p.p[i] = g.translation() + raiz * p.p[i];
                    p.antes[i] = p.p[i];
                }
                let (presos, pontos) = (&mut p.presos, &p.p);
                presos.iter_mut().for_each(|x| x.1 = volta.transform_point3(pontos[x.0]));
            }
            // o Caminho teleporta o herói: a roupa vai junto em vez de esticar pela sala
            let pulo = g.transform_point(p.presos[0].1) - p.p[p.presos[0].0];
            if pulo.length() > 0.9 {
                p.p.iter_mut().chain(&mut p.antes).for_each(|x| *x += pulo);
            }
            capsulas.extend(p.corpo.iter().filter_map(|(a, b, r)| Some((ossos.get(*a).ok()?.translation(), ossos.get(*b).ok()?.translation(), *r))));
        } else {
            let (meio, raio) = (p.p[p.p.len() / 2], 4.5);
            capsulas.extend(gente.iter().filter(|c| c.0.distance(meio) < raio));
            if visao.0.distance(meio) < raio + 1.0 || visao.1.distance(meio) < raio {
                capsulas.push(visao);
            }
        }
        let alvos: Vec<(usize, Vec3)> = p.presos.iter().map(|(i, v)| (*i, p.osso.and_then(|o| ossos.get(o).ok()).map_or(*v, |g| g.transform_point(*v)))).collect();
        let de: Vec<Vec3> = alvos.iter().map(|a| p.p[a.0]).collect();

        let estado: Vec<(f32, f32, f32)> = p.retalhos.2.iter().map(|e| retalhos.get(*e).map_or((1.0, 0.0, 0.0), |(_, m)| (m.resta, m.arde as i32 as f32, m.total() / m.cabe()))).collect();
        let quente: Vec<f32> = estado.iter().map(|e| e.1).collect();
        // o passo do pano tem tamanho limite: com muito tempo acumulado, são mais passos, e não passos maiores
        let partes = if dt > 0.034 { 6 } else { 3 };
        for k in 1..=partes {
            p.passo(dt / partes as f32, t, &capsulas, &quente);
            for ((i, para), de) in alvos.iter().zip(&de) {
                // o ponto preso anda junto com o osso aos poucos, e não de uma vez, para não chicotear
                p.p[*i] = de.lerp(*para, k as f32 / partes as f32);
                p.antes[*i] = p.p[*i];
            }
        }
        if !estado.is_empty() {
            let resta: Vec<f32> = estado.iter().map(|e| e.0).collect();
            let antes = p.cinza.iter().filter(|c| **c).count() * 2 > p.cinza.len();
            p.queima(&resta);
            if !antes && p.cinza.iter().filter(|c| **c).count() * 2 > p.cinza.len() {
                fato.write(Fato("queimou:bandeira".into()));
            }
            // cada retalho de matéria vai para onde o pano dele está
            let (rx, ry, ids) = &p.retalhos;
            for (r, e) in ids.iter().enumerate() {
                let (cx, cy) = ((r % rx) as f32 + 0.5, (r / rx) as f32 + 0.5);
                let i = ((cy / *ry as f32 * p.ny as f32) as usize).min(p.ny - 1) * p.nx + ((cx / *rx as f32 * p.nx as f32) as usize).min(p.nx - 1);
                if let Ok((mut tr, _)) = retalhos.get_mut(*e) {
                    tr.translation = p.p[i];
                }
            }
        }
        // a malha: posição, inclinação e cor de cada ponto
        let Some(mut m) = malhas.get_mut(&h.0) else { continue };
        let (nx, ny) = (p.nx, p.ny);
        let normais: Vec<Vec3> = (0..p.p.len())
            .map(|i| {
                let (x, y) = (i % nx, i / nx);
                let dx = p.p[y * nx + (x + 1).min(nx - 1)] - p.p[y * nx + x.saturating_sub(1)];
                let dy = p.p[(y + 1).min(ny - 1) * nx + x] - p.p[y.saturating_sub(1) * nx + x];
                dy.cross(dx).normalize_or(Vec3::Z)
            })
            .collect();
        let do_heroi = { let c = heroi.1; let s: f32 = regras.substancias.iter().zip(c.cobre).filter(|x| x.0.nome == "oleo" || x.0.nome == "fuligem").map(|x| x.1).sum(); (1.0 - 0.4 * (c.total() / c.cabe())) * (1.0 - 0.5 * (s / c.cabe()).min(1.0)) };
        let cores: Vec<[f32; 4]> = (0..p.p.len())
            .map(|i| {
                if estado.is_empty() {
                    // barra gasta, mais escura embaixo
                    let k = do_heroi * (0.92 - 0.5 * ((i / nx) as f32 / (ny - 1) as f32).powi(2));
                    return [k, k, k, 1.0];
                }
                let r = ((i / nx) * p.retalhos.1 / ny) * p.retalhos.0 + (i % nx) * p.retalhos.0 / nx;
                let (resta, arde, molhado) = estado[r];
                let falta = resta - acaso(i as f32 * 0.77 + p.p.len() as f32) * 0.7;
                let carvao = (1.0 - falta / 0.35).clamp(0.0, 1.0);
                let k = (1.0 - 0.45 * molhado.min(1.0)) * (1.0 - 0.94 * carvao);
                // a beira que está queimando brilha
                let brasa = arde * (carvao * 2.0 - 0.8).clamp(0.0, 1.0) * 9.0;
                [k + brasa, k + brasa * 0.7, k + brasa * 0.2, 1.0]
            })
            .collect();
        m.insert_attribute(Mesh::ATTRIBUTE_POSITION, p.p.clone());
        m.insert_attribute(Mesh::ATTRIBUTE_NORMAL, normais);
        m.insert_attribute(Mesh::ATTRIBUTE_COLOR, cores);
        if p.mudou {
            p.mudou = false;
            m.insert_indices(p.faces());
        }
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    fn lencol() -> Pano {
        let mut p = Pano::novo(7, 13, |u, v| Vec3::new(u - 0.5, 4.0 - v * 2.0, 0.0));
        p.presos = (0..7).map(|i| (i, p.p[i])).collect();
        p.retalhos = (1, 4, vec![]);
        p
    }
    fn roda(p: &mut Pano, segundos: f32, capsulas: &[(Vec3, Vec3, f32)]) {
        for k in 0..(segundos * 90.0) as usize {
            p.passo(1.0 / 90.0, k as f32 / 90.0, capsulas, &[]);
            for (i, v) in p.presos.clone() {
                p.p[i] = v;
                p.antes[i] = v;
            }
        }
    }

    #[test]
    fn pendurado_nao_estica_nem_explode() {
        let mut p = lencol();
        roda(&mut p, 6.0, &[]);
        let ponta = p.p[12 * 7 + 3];
        assert!(ponta.is_finite() && (1.7..2.6).contains(&ponta.y), "{ponta}");
    }

    #[test]
    fn nao_atravessa_quem_passa() {
        let mut p = lencol();
        let corpo = (Vec3::new(0.0, 0.3, 0.1), Vec3::new(0.0, 2.8, 0.1), 0.35);
        roda(&mut p, 3.0, &[corpo]);
        let dentro = p.p.iter().filter(|q| q.y < 2.7 && Vec2::new(q.x, q.z - 0.1).length() < 0.33).count();
        assert_eq!(dentro, 0);
    }

    #[test]
    fn queimou_no_meio_a_parte_de_baixo_cai() {
        let mut p = lencol();
        p.queima(&[1.0, 0.0, 1.0, 1.0]);
        roda(&mut p, 3.0, &[]);
        assert!(p.p[0].y > 3.9, "o que está preso fica");
        assert!(p.p[12 * 7 + 3].y < 0.2, "o que ficou solto cai: {}", p.p[12 * 7 + 3]);
    }
}
