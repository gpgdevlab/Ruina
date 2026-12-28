//! Câmera por cima do ombro, com trava de mira e tremor.
use bevy::camera::Hdr;
use bevy::core_pipeline::tonemapping::Tonemapping;
use bevy::post_process::bloom::Bloom;
use bevy::post_process::effect_stack::Vignette;
use bevy::prelude::*;
use bevy::render::view::{ColorGrading, ColorGradingGlobal, ColorGradingSection, NoIndirectDrawing};

use crate::caminho::Ritmo;
use crate::comando::{Comando, Fase};
use crate::heroi::Heroi;
use crate::inimigo::Inimigo;
use crate::mapa::Mapa;

#[derive(Component)]
pub struct CameraJogo {
    pub giro: f32,
    pub altura: f32,
    pub dist: f32,
    pub alvo: Option<Entity>,
    /// 0..1, some sozinho
    pub tremor: f32,
    foco: Vec3,
    /// coice das pancadas: (deslocamento, velocidade) de uma mola
    empurrao: (Vec3, Vec3),
    /// metros para a direita do herói: abre com a mira travada, senão ele tampa o alvo
    ombro: f32,
    /// quanto da distância ela usa agora: encolhe quando um corpo grande entra na frente
    folga: f32,
    /// mouse acumulado para trocar de alvo com um puxão
    puxao: f32,
}

impl CameraJogo {
    /// Vai direto para trás de quem está neste lugar, sem atravessar o templo voando.
    pub fn pula(&mut self, onde: Vec3, giro: f32) {
        (self.giro, self.altura, self.alvo, self.tremor, self.foco, self.empurrao) = (giro, 0.12, None, 0.0, onde + Vec3::Y * 1.4, (Vec3::ZERO, Vec3::ZERO));
    }
    /// Empurra a câmera uns tantos metros; ela volta sozinha.
    pub fn coice(&mut self, d: Vec3) {
        self.empurrao.1 += d * 28.0;
    }
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, cria).add_systems(Update, (trava, segue).chain().in_set(Fase::Mostrar));
}

fn cria(mut cmd: Commands, imagens: ResMut<Assets<Image>>) {
    cmd.spawn((
        Camera3d::default(),
        CameraJogo { giro: 0.0, altura: 0.12, dist: 3.7, alvo: None, tremor: 0.0, foco: Vec3::new(0.0, 1.4, 11.0), empurrao: (Vec3::ZERO, Vec3::ZERO), ombro: 0.42, folga: 1.0, puxao: 0.0 },
        Projection::Perspective(PerspectiveProjection { fov: 0.86, near: 0.1, far: 120.0, ..default() }),
        Transform::from_xyz(0.0, 2.0, 16.0),
        Hdr,
        Msaa::Off,
        Tonemapping::TonyMcMapface,
        Bloom { intensity: 0.22, ..Bloom::NATURAL },
        // sombra puxando para o azul e luz para o laranja: o contraste frio/quente que dá o tom de cinema
        ColorGrading {
            global: ColorGradingGlobal { post_saturation: 0.98, exposure: 0.95, ..default() },
            shadows: ColorGradingSection { lift: 0.004, contrast: 1.04, ..default() },
            midtones: ColorGradingSection { contrast: 1.06, ..default() },
            highlights: ColorGradingSection { saturation: 1.05, ..default() },
        },
        Vignette { intensity: 0.32, ..default() },
        crate::cena::luz_ambiente(imagens),
        // desenho indireto pela placa falha em alguns drivers, e com ~500 objetos não faz diferença de velocidade
        NoIndirectDrawing,
    ))
    // luz de recorte presa na câmera: sem ela o herói vira silhueta quando está de costas para o fogo
    .with_child((PointLight { color: Color::srgb(0.86, 0.90, 1.0), intensity: 34_000.0, range: 7.5, radius: 0.5, ..default() }, Transform::from_xyz(-1.3, 1.1, -1.4)));
}

/// Trava, destrava e troca de alvo. Quando o alvo cai no meio da luta, a mira passa sozinha para o próximo.
fn trava(comando: Res<Comando>, real: Res<Time<Real>>, mut cam: Single<&mut CameraJogo>, heroi: Single<&Transform, With<Heroi>>, inimigos: Query<(Entity, &Transform, &Inimigo)>) {
    let olha = Quat::from_rotation_y(cam.giro) * Vec3::NEG_Z;
    let vivos: Vec<(Entity, Vec3, bool)> = inimigos.iter().filter(|x| x.2.vivo()).map(|(e, t, i)| (e, (t.translation - heroi.translation).with_y(0.0), i.cacando())).filter(|x| x.1.length() < 14.0).collect();
    // perto conta, e estar no meio da tela conta também
    let nota = |d: Vec3| d.length() + (1.0 - d.normalize_or_zero().dot(olha)) * 4.0;
    let melhor = |v: &[(Entity, Vec3, bool)]| v.iter().min_by(|a, b| nota(a.1).total_cmp(&nota(b.1))).map(|x| x.0);
    if comando.trava {
        cam.alvo = if cam.alvo.is_some() { None } else { melhor(&vivos) };
        cam.puxao = 0.0;
    }
    let Some(alvo) = cam.alvo else { return };
    let Some(i) = vivos.iter().position(|x| x.0 == alvo) else {
        let brigando: Vec<_> = vivos.iter().filter(|x| x.2 && x.1.length() < 9.0).copied().collect();
        cam.alvo = melhor(&brigando);
        return;
    };
    // um puxão do mouse (ou do analógico) passa para o próximo daquele lado
    cam.puxao = (cam.puxao + comando.olhar.x) * (1.0 - suave(7.0, real.delta_secs()));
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

/// Até onde a câmera pode recuar sem ter um corpo entre ela e o foco.
fn tampa(foco: Vec3, tras: Vec3, dist: f32, corpos: impl Iterator<Item = (Vec3, f32)>) -> f32 {
    let plano = tras.with_y(0.0);
    let larg = plano.length().max(0.2);
    let rumo = plano / larg;
    corpos
        .filter_map(|(p, raio)| {
            let d = (p - foco).with_y(0.0);
            let ao_longo = d.dot(rumo);
            let lado = (d - rumo * ao_longo).length();
            // quem está quase encostado no herói não conta: ali a câmera não teria para onde ir
            (ao_longo > raio + 0.5 && ao_longo - raio < dist * larg + 0.5 && lado < raio + 0.45).then(|| ((ao_longo - raio - 0.35) / larg).max(2.0))
        })
        .fold(dist, f32::min)
}

/// Aproximação suave que dá o mesmo resultado em 30 ou 144 quadros por segundo.
pub fn suave(rapidez: f32, dt: f32) -> f32 {
    1.0 - (-rapidez * dt).exp()
}

#[allow(clippy::too_many_arguments)]
fn segue(ritmo: Res<Ritmo>, comando: Res<Comando>, tempo: Res<Time>, real: Res<Time<Real>>, mapa: Res<Mapa>, cam: Single<(&mut CameraJogo, &mut Transform), Without<Heroi>>, heroi: Single<&Transform, With<Heroi>>, inimigos: Query<(&Transform, &Inimigo), (Without<CameraJogo>, Without<Heroi>)>) {
    let (mut c, mut t) = cam.into_inner();
    // escolhendo habilidade o jogo quase para, mas a câmera ainda precisa virar para o alvo novo
    let dt = if ritmo.tatico { real.delta_secs().min(0.05) } else { tempo.delta_secs() };
    let mut ombro = 0.42;
    if let Some((a, i)) = c.alvo.and_then(|e| inimigos.get(e).ok()) {
        let d = a.translation - heroi.translation;
        let quer = (-d.x).atan2(-d.z);
        let dif = (quer - c.giro + std::f32::consts::PI).rem_euclid(std::f32::consts::TAU) - std::f32::consts::PI;
        c.giro += dif * suave(6.0, dt);
        // bicho baixo some atrás das pernas dele: a câmera sobe e abre mais
        let baixo = (1.6 - i.alto).clamp(0.0, 0.7) / 0.7;
        c.altura += (0.20 + 0.24 * baixo - c.altura) * suave(4.0, dt);
        ombro = 0.60 + 0.25 * baixo;
    } else {
        c.giro -= comando.olhar.x;
        c.altura = (c.altura + comando.olhar.y).clamp(-0.35, 1.05);
    }
    let quer = heroi.translation + Vec3::Y * 1.38;
    c.foco = c.foco.lerp(quer, suave(14.0, dt));
    let giro = Quat::from_euler(EulerRot::YXZ, c.giro, -c.altura, 0.0);
    // olha um pouco por cima do ombro direito, para o herói não tapar o que está na frente
    c.ombro += (ombro - c.ombro) * suave(4.0, dt);
    let ombro = giro * Vec3::X * c.ombro;
    // ídolo entre a câmera e o herói tampa a luta: ela passa para a frente dele
    let tras = giro * Vec3::Z;
    let corpos = inimigos.iter().filter(|x| x.1.vivo() && x.1.alto > 1.4).map(|(t, i)| (t.translation, i.raio));
    let livre = tampa(c.foco + ombro, tras, c.dist, corpos) / c.dist;
    c.folga += (livre - c.folga) * suave(if livre < c.folga { 12.0 } else { 3.0 }, real.delta_secs().min(0.05));
    let mut p = c.foco + ombro + tras * c.dist * c.folga;
    p.x = p.x.clamp(-mapa.larg - 0.2, mapa.larg + 0.2);
    p.z = p.z.clamp(mapa.z0 - 0.4, mapa.z1 + 1.2);
    p.y = p.y.max(0.35);
    let s = real.elapsed_secs();
    let k = c.tremor * c.tremor * 0.10;
    let treme = Vec3::new((s * 61.0).sin(), (s * 73.0 + 1.0).sin(), (s * 53.0 + 2.0).sin()) * k;
    c.tremor = (c.tremor - real.delta_secs() * 2.6).max(0.0);
    // a mola corre no relógio de verdade: na parada do golpe é ela que mostra a força
    let passo = real.delta_secs().min(1.0 / 30.0);
    let (x, v) = c.empurrao;
    let v = v + (x * -180.0 - v * 18.0) * passo;
    c.empurrao = (x + v * passo, v);
    let treme = treme + c.empurrao.0;
    *t = Transform::from_translation(p + treme).looking_at(c.foco + ombro, Vec3::Y);
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn corpo_atras_do_heroi_nao_tampa_a_camera() {
        let ve = |p: Vec3| tampa(Vec3::Y * 1.4, Vec3::Z, 3.7, [(p, 0.6)].into_iter());
        assert_eq!(ve(Vec3::new(0.0, 0.0, -2.0)), 3.7);
        assert_eq!(ve(Vec3::new(2.5, 0.0, 2.0)), 3.7);
        assert!(ve(Vec3::new(0.2, 0.0, 3.4)) < 2.7);
        assert!(ve(Vec3::new(0.2, 0.0, 4.4)) < 3.7, "colado atrás da câmera também atrapalha");
    }

    #[test]
    fn o_puxao_vai_para_o_lado_certo() {
        // olhando para -Z: a direita da tela é +X
        let v = [Vec3::new(0.0, 0.0, -3.0), Vec3::new(2.0, 0.0, -3.0), Vec3::new(-2.0, 0.0, -3.0)];
        assert_eq!(vizinho(&v, 0, 1.0), Some(1));
        assert_eq!(vizinho(&v, 0, -1.0), Some(2));
        assert_eq!(vizinho(&v[..1], 0, 1.0), None);
    }
}
