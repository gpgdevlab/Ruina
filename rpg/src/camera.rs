//! Câmera de cima, inclinada, presa a pontos inteiros. E para onde o jogador aponta: com o mouse, com o analógico direito ou, sem
//! nenhum dos dois, para onde anda.
use bevy::camera::{Hdr, ScalingMode};
use bevy::core_pipeline::tonemapping::Tonemapping;
use bevy::prelude::*;
use bevy::render::view::NoIndirectDrawing;

use crate::caminho::Ritmo;
use crate::comando::{Comando, Fase, Mira};
use crate::heroi::Heroi;
use crate::inimigo::Inimigo;
use crate::pixel::{ALTO, FUNDO, PPM, TELA};

#[derive(Component, Default)]
pub struct CameraJogo {
    /// para onde ele mira, em radianos: 0 é o fundo da tela
    pub giro: f32,
    /// o lugar exato, quando é o mouse que aponta
    pub ponto: Option<Vec3>,
    /// a mira é de mouse ou de analógico: vale mais que a direção em que ele anda
    pub aponta: bool,
    pub alvo: Option<Entity>,
    /// 0..1, some sozinho
    pub tremor: f32,
    foco: Vec3,
    /// quanto ela se adianta para o lado da mira
    adianta: Vec3,
    /// coice das pancadas: (deslocamento, velocidade) de uma mola
    empurrao: (Vec3, Vec3),
    /// analógico acumulado para trocar de alvo com um puxão
    puxao: f32,
}

impl CameraJogo {
    /// Vai direto para quem está neste lugar, sem atravessar o templo voando.
    pub fn pula(&mut self, onde: Vec3, giro: f32) {
        *self = Self { giro, foco: onde, ..default() };
    }
    /// Quem ela segue foi parar em outro lugar: vai junto, no mesmo enquadramento.
    pub fn leva(&mut self, pulo: Vec3) {
        self.foco += pulo;
        self.ponto = self.ponto.map(|p| p + pulo);
    }
    /// Empurra a câmera uns tantos metros; ela volta sozinha.
    pub fn coice(&mut self, d: Vec3) {
        self.empurrao.1 += d * 28.0;
    }
    pub fn olha(&self) -> Vec3 {
        Quat::from_rotation_y(self.giro) * Vec3::NEG_Z
    }
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, cria).add_systems(Update, aponta.in_set(Fase::Agir).before(crate::heroi::AcaoHeroi)).add_systems(Update, (trava, segue).chain().in_set(Fase::Mostrar));
}

fn cria(mut cmd: Commands, mapa: Res<crate::mapa::Mapa>) {
    cmd.spawn((
        Camera3d::default(),
        CameraJogo { foco: mapa.entrada, ..default() },
        Projection::Orthographic(OrthographicProjection { near: 0.0, far: 60.0, scaling_mode: ScalingMode::Fixed { width: TELA.x as f32 / PPM, height: TELA.y as f32 / PPM }, ..OrthographicProjection::default_3d() }),
        Transform::default(),
        Hdr,
        Msaa::Off,
        Tonemapping::None,
        // desenho indireto pela placa falha em alguns drivers, e com ~500 objetos não faz diferença de velocidade
        NoIndirectDrawing,
        crate::cena::paleta(mapa.lugar),
    ));
}

fn aponta(comando: Res<Comando>, cam: Single<(&mut CameraJogo, &Camera, &GlobalTransform)>, heroi: Single<&Transform, With<Heroi>>, inimigos: Query<&Transform, With<Inimigo>>) {
    let (mut c, camera, onde) = cam.into_inner();
    let vira = |d: Vec3| (-d.x).atan2(-d.z);
    (c.ponto, c.aponta) = (None, comando.mira != Mira::Nenhuma);
    match comando.mira {
        Mira::Ponto(p) => {
            // onde o raio do mouse bate na altura do peito dele
            let chao = InfinitePlane3d::new(Vec3::Y);
            let bate = camera.logical_viewport_size().and_then(|t| camera.viewport_to_world(onde, p * t).ok()).and_then(|r| Some(r.get_point(r.intersect_plane(heroi.translation + Vec3::Y * 0.5, chao)?)));
            if let Some(x) = bate {
                let d = (x - heroi.translation).with_y(0.0);
                c.ponto = Some(heroi.translation + d);
                if d.length() > 0.25 {
                    c.giro = vira(d);
                }
            }
        }
        Mira::Lado(v) => c.giro = vira(Vec3::new(v.x, 0.0, -v.y)),
        Mira::Nenhuma if comando.mover.length() > 0.1 => c.giro = vira(Vec3::new(comando.mover.x, 0.0, -comando.mover.y)),
        Mira::Nenhuma => {}
    }
    // sem mouse, a trava segura a mira nele
    if let (true, Some(a)) = (c.ponto.is_none(), c.alvo.and_then(|e| inimigos.get(e).ok())) {
        c.giro = vira(a.translation - heroi.translation);
    }
}

/// Trava, destrava e troca de alvo. Quando o alvo cai no meio da luta, a mira passa sozinha para o próximo.
fn trava(comando: Res<Comando>, real: Res<Time<Real>>, mut cam: Single<&mut CameraJogo>, heroi: Single<&Transform, With<Heroi>>, inimigos: Query<(Entity, &Transform, &Inimigo)>) {
    let olha = cam.olha();
    let vivos: Vec<(Entity, Vec3, bool)> = inimigos.iter().filter(|x| x.2.alvo()).map(|(e, t, i)| (e, (t.translation - heroi.translation).with_y(0.0), i.cacando())).filter(|x| x.1.length() < 14.0).collect();
    // perto conta, e estar no meio da tela conta também
    let nota = |d: Vec3| d.length() + (1.0 - d.normalize_or_zero().dot(olha)) * 4.0;
    let melhor = |v: &[(Entity, Vec3, bool)]| v.iter().min_by(|a, b| nota(a.1).total_cmp(&nota(b.1))).map(|x| x.0);
    if comando.trava {
        // com o mouse em cima de outro, trava nele; no mesmo, solta
        let novo = match cam.ponto {
            Some(p) => vivos.iter().min_by(|a, b| [a, b].map(|x| x.1.distance(p - heroi.translation)).iter().copied().reduce(|x, y| x - y).unwrap().total_cmp(&0.0)).map(|x| x.0),
            None => melhor(&vivos),
        };
        cam.alvo = if cam.alvo.is_some() && (cam.ponto.is_none() || cam.alvo == novo) { None } else { novo };
        cam.puxao = 0.0;
    }
    let Some(alvo) = cam.alvo else { return };
    let Some(i) = vivos.iter().position(|x| x.0 == alvo) else {
        let brigando: Vec<_> = vivos.iter().filter(|x| x.2 && x.1.length() < 9.0).copied().collect();
        cam.alvo = melhor(&brigando);
        return;
    };
    // um puxão do analógico passa para o próximo daquele lado
    let lado = if let Mira::Lado(v) = comando.mira { v.x } else { 0.0 };
    cam.puxao = (cam.puxao + lado * 3.0 * real.delta_secs()) * (1.0 - suave(7.0, real.delta_secs()));
    if cam.puxao.abs() > 0.22 {
        if let Some(e) = vizinho(&vivos.iter().map(|x| x.1).collect::<Vec<_>>(), i, cam.puxao.signum()) {
            cam.alvo = Some(vivos[e].0);
        }
        cam.puxao = -cam.puxao.signum() * 0.10;
    }
}

/// O próximo alvo para a direita (1) ou para a esquerda (-1) de quem está na mira.
pub fn vizinho(alvos: &[Vec3], atual: usize, lado: f32) -> Option<usize> {
    let base = alvos[atual];
    // ângulo para a direita, de 0 a uma volta
    let giro = |d: Vec3| (base.z.atan2(base.x) - d.z.atan2(d.x)) * -lado;
    alvos.iter().enumerate().filter(|(i, _)| *i != atual).map(|(i, d)| (i, giro(*d).rem_euclid(std::f32::consts::TAU))).min_by(|a, b| a.1.total_cmp(&b.1)).map(|x| x.0)
}

/// Aproximação suave que dá o mesmo resultado em 30 ou 144 quadros por segundo.
pub fn suave(rapidez: f32, dt: f32) -> f32 {
    1.0 - (-rapidez * dt).exp()
}

/// A câmera que põe este ponto no meio da tela. Só para em ponto inteiro: senão o desenho do chão treme quando ela anda.
pub fn de_cima(foco: Vec3) -> Transform {
    let tras = Vec3::new(0.0, FUNDO, ALTO);
    let cima = Vec3::new(0.0, ALTO, -FUNDO);
    let inteiro = |v: f32| (v * PPM).round() / PPM;
    Transform::from_translation(Vec3::X * inteiro(foco.x) + cima * inteiro(foco.dot(cima)) + tras * (foco.dot(tras) + 30.0)).looking_to(-tras, Vec3::Y)
}

fn segue(ritmo: Res<Ritmo>, tempo: Res<Time>, real: Res<Time<Real>>, cam: Single<(&mut CameraJogo, &mut Transform), Without<Heroi>>, heroi: Single<&Transform, With<Heroi>>, inimigos: Query<&Transform, (With<Inimigo>, Without<Heroi>, Without<CameraJogo>)>) {
    let (mut c, mut t) = cam.into_inner();
    // escolhendo habilidade o jogo quase para, mas a câmera ainda precisa ir para o alvo novo
    let dt = if ritmo.tatico { real.delta_secs().min(0.05) } else { tempo.delta_secs() };
    // mostra mais do lado para onde ele aponta, e quem está travado entra no quadro
    let quer = match (c.alvo.and_then(|e| inimigos.get(e).ok()), c.ponto) {
        (Some(a), _) => (a.translation - heroi.translation).with_y(0.0) * 0.35,
        (_, Some(p)) => (p - heroi.translation) * 0.16,
        _ if c.aponta => c.olha() * 1.2,
        _ => Vec3::ZERO,
    };
    c.adianta = c.adianta.lerp(quer.clamp_length_max(1.8), suave(4.0, dt));
    c.foco = c.foco.lerp(heroi.translation, suave(9.0, dt));
    let s = real.elapsed_secs();
    let k = c.tremor * c.tremor * 0.16;
    c.tremor = (c.tremor - real.delta_secs() * 2.6).max(0.0);
    let passo = real.delta_secs().min(1.0 / 30.0);
    let (x, v) = c.empurrao;
    let v = v + (x * -180.0 - v * 18.0) * passo;
    c.empurrao = (x + v * passo, v);
    *t = de_cima(c.foco + c.adianta + Vec3::Y * 0.6 + Vec3::new((s * 61.0).sin(), (s * 73.0 + 1.0).sin(), (s * 53.0 + 2.0).sin()) * k + c.empurrao.0);
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn o_puxao_vai_para_o_lado_certo() {
        // olhando para -Z: a direita da tela é +X
        let v = [Vec3::new(0.0, 0.0, -3.0), Vec3::new(2.0, 0.0, -3.0), Vec3::new(-2.0, 0.0, -3.0)];
        assert_eq!(vizinho(&v, 0, 1.0), Some(1));
        assert_eq!(vizinho(&v, 0, -1.0), Some(2));
        assert_eq!(vizinho(&v[..1], 0, 1.0), None);
    }
}
