//! Cinco níveis de qualidade, feitos para que placa de vídeo integrada também rode bem. A tecla G troca; se o jogo ficar lento, ele
//! mesmo desce. O 3D é desenhado numa imagem que pode ter menos pontos que a janela, e os textos vão por cima, sempre nítidos:
//! desenhar menos pontos é o que mais alivia uma placa fraca, porque barateia luz, sombra e brilho de uma vez.
use bevy::anti_alias::fxaa::Fxaa;
use bevy::anti_alias::taa::TemporalAntiAliasing;
use bevy::camera::{ImageRenderTarget, RenderTarget};
use bevy::render::camera::{MipBias, TemporalJitter};
use bevy::core_pipeline::prepass::{DepthPrepass, MotionVectorPrepass, NormalPrepass};
use bevy::light::{ShadowFilteringMethod, CascadeShadowConfig, CascadeShadowConfigBuilder, DirectionalLightShadowMap, VolumetricFog};
use bevy::pbr::ScreenSpaceAmbientOcclusion;
use bevy::post_process::bloom::Bloom;
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureFormat};
use bevy::render::renderer::RenderAdapterInfo;
use bevy::window::PrimaryWindow;
use serde::{Deserialize, Serialize};

use crate::camera::CameraJogo;
use crate::carga::Carga;

#[derive(Resource, Clone, Copy, PartialEq, Debug, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Qualidade {
    Alta,
    Media,
    Baixa,
    Leve,
    Minima,
}

/// O que cada nível liga e quanto gasta.
pub struct Nivel {
    /// fração da altura da janela em que o 3D é desenhado, e o máximo de linhas: numa janela grande a fração sozinha não alivia
    escala: f32,
    linhas: f32,
    oclusao: bool,
    /// passos da névoa com feixes de luz; 0 desliga
    nevoa: u32,
    /// suavização que junta quadros (bonita e cara) ou a de um quadro só
    junta: bool,
    /// sombra da lua: pontos do mapa e quantas faixas de distância
    sombra: usize,
    faixas: usize,
    sombra_da_fornalha: bool,
    /// barbante, vela e martelinho também fazem sombra
    pub sombra_dos_miudos: bool,
    /// beira de sombra macia (9 leituras por ponto da tela) ou simples (1)
    filtro: ShadowFilteringMethod,
    /// tamanho da imagem do brilho: tem que acompanhar as linhas, porque pequena demais ela deixa a cena leitosa
    brilho: u32,
}

impl Qualidade {
    pub const TODAS: [Self; 5] = [Self::Alta, Self::Media, Self::Baixa, Self::Leve, Self::Minima];

    pub fn acha(nome: &str) -> Self {
        Self::TODAS.into_iter().find(|q| q.nome() == nome).unwrap_or_else(|| panic!("não existe a qualidade {nome}"))
    }

    pub fn nome(self) -> &'static str {
        ["alta", "media", "baixa", "leve", "minima"][self as usize]
    }

    fn desce(self, quanto: usize) -> Self {
        Self::TODAS[(self as usize + quanto).min(Self::TODAS.len() - 1)]
    }

    pub fn nivel(self) -> Nivel {
        let alta = Nivel { escala: 1.0, linhas: 4320.0, oclusao: true, nevoa: 44, junta: true, sombra: 2048, faixas: 3, sombra_da_fornalha: true, sombra_dos_miudos: true, filtro: ShadowFilteringMethod::Gaussian, brilho: 512 };
        let baixa = Nivel { escala: 0.85, linhas: 800.0, oclusao: false, nevoa: 0, junta: false, sombra: 1024, faixas: 2, sombra_da_fornalha: false, sombra_dos_miudos: false, filtro: ShadowFilteringMethod::Hardware2x2, ..alta };
        match self {
            Self::Alta => alta,
            Self::Media => Nivel { oclusao: false, nevoa: 20, linhas: 1440.0, ..alta },
            Self::Baixa => baixa,
            Self::Leve => Nivel { escala: 0.7, linhas: 620.0, ..baixa },
            Self::Minima => Nivel { escala: 0.55, linhas: 480.0, brilho: 256, ..baixa },
        }
    }

    /// De onde começar numa placa que ainda não conhecemos.
    fn da_placa(info: &RenderAdapterInfo) -> Self {
        use wgpu_types::DeviceType::*;
        match info.device_type {
            DiscreteGpu => Self::Alta,
            IntegratedGpu => Self::Leve,
            _ => Self::Media,
        }
    }
}

/// Quantos pontos tem o 3D para uma janela deste tamanho.
fn tamanho(janela: UVec2, n: &Nivel) -> UVec2 {
    let k = n.escala.min(n.linhas / janela.y.max(1) as f32).min(1.0);
    // par, para a redução do brilho não sobrar meia coluna
    ((janela.as_vec2() * k / 2.0).round().as_uvec2() * 2).max(UVec2::splat(2))
}

/// A luz da lua, a única com sombra em todos os níveis.
#[derive(Component)]
pub struct Lua;

/// A luz da fornalha: a sombra dela só entra onde sobra placa.
#[derive(Component)]
pub struct Fornalha;

/// A imagem do 3D, esticada na janela inteira.
#[derive(Component)]
pub struct Quadro;

/// Em quantas linhas o 3D está sendo desenhado agora.
#[derive(Resource)]
pub struct Linhas(pub f32);

#[derive(Resource)]
struct Tela3d(Handle<Image>);

#[derive(Resource, Default)]
struct Ritmo {
    media: f32,
    ruim: f32,
    /// tempo desde a última troca: logo depois dela os materiais recompilam, e o engasgo não quer dizer nada
    desde: f32,
    manual: bool,
}

/// O nível que serviu da última vez, para não engasgar tudo de novo a cada partida. Vale só para a mesma placa.
#[derive(Serialize, Deserialize)]
struct Ajustes {
    placa: String,
    qualidade: Qualidade,
}

fn arquivo() -> Option<std::path::PathBuf> {
    crate::partida::Pasta::do_jogador().0.parent().map(|p| p.join("ajustes.json"))
}

pub fn plugin(app: &mut App) {
    app.insert_resource(Qualidade::Alta)
        .init_resource::<Ritmo>()
        .insert_resource(Linhas(720.0))
        .insert_resource(DirectionalLightShadowMap { size: 2048 })
        .add_systems(PreStartup, (tela, escolhe))
        .add_systems(Update, (mede, aplica.run_if(resource_changed::<Qualidade>), lembra.run_if(resource_changed::<Qualidade>)).chain())
        .add_systems(PostUpdate, ajusta.before(bevy::camera::CameraUpdateSystems));
}

fn tela(mut cmd: Commands, mut imagens: ResMut<Assets<Image>>) {
    let img = imagens.add(Image::new_target_texture(2, 2, TextureFormat::Rgba8UnormSrgb, None));
    cmd.spawn((Camera2d, Msaa::Off, IsDefaultUiCamera));
    cmd.spawn((ImageNode::new(img.clone()), Node { position_type: PositionType::Absolute, width: percent(100), height: percent(100), ..default() }, GlobalZIndex(-1000), Pickable::IGNORE, Quadro));
    cmd.insert_resource(Tela3d(img));
}

fn escolhe(info: Option<Res<RenderAdapterInfo>>, teste: Option<Res<crate::foto::Teste>>, mut q: ResMut<Qualidade>) {
    let (Some(info), None) = (info, teste) else { return };
    let antes = arquivo().and_then(|p| std::fs::read(p).ok()).and_then(|b| serde_json::from_slice::<Ajustes>(&b).ok()).filter(|a| a.placa == info.name);
    *q = antes.map_or_else(|| Qualidade::da_placa(&info), |a| a.qualidade);
    info!("placa {} ({:?}): qualidade {}", info.name, info.device_type, q.nome());
}

fn lembra(info: Option<Res<RenderAdapterInfo>>, teste: Option<Res<crate::foto::Teste>>, q: Res<Qualidade>) {
    let (Some(info), None, Some(p)) = (info, teste, arquivo()) else { return };
    // não conseguir gravar só faz o jogo escolher de novo na próxima vez
    let _ = std::fs::create_dir_all(p.parent().unwrap_or(&p)).and_then(|_| std::fs::write(&p, serde_json::to_vec(&Ajustes { placa: info.name.clone(), qualidade: *q }).unwrap_or_default()));
}

pub fn nevoa(passos: u32) -> VolumetricFog {
    VolumetricFog { ambient_intensity: 0.03, ambient_color: Color::srgb(0.55, 0.62, 0.85), step_count: passos, jitter: if passos > 32 { 0.4 } else { 0.0 }, ..default() }
}

fn mede(teclas: Res<ButtonInput<KeyCode>>, tempo: Res<Time<Real>>, carga: Res<Carga>, mut m: ResMut<Ritmo>, mut q: ResMut<Qualidade>, teste: Option<Res<crate::foto::Teste>>, janela: Query<&Window>) {
    if teclas.just_pressed(KeyCode::KeyG) {
        m.manual = true;
        *q = Qualidade::TODAS[(*q as usize + 1) % Qualidade::TODAS.len()];
    }
    // no modo de teste o render é por software: lento de propósito
    if !carga.pronto || m.manual || teste.is_some() {
        return;
    }
    // em segundo plano o sistema roda o jogo mais devagar, e isso não diz nada sobre a placa
    if !janela.iter().any(|j| j.focused) {
        (m.ruim, m.desde) = (0.0, 0.0);
        return;
    }
    let dt = tempo.delta_secs();
    m.desde += dt;
    if m.desde < 1.5 {
        m.media = 0.0;
        return;
    }
    m.media = if m.media == 0.0 { dt.min(0.1) } else { m.media + (dt - m.media) * (dt * 2.0).min(0.5) };
    m.ruim = if m.media > 1.0 / 48.0 { m.ruim + dt } else { 0.0 };
    // só desce depois de um tempo seguido devagar, para não reagir a um engasgo; muito devagar, pula um nível
    if m.ruim > 2.0 && *q != Qualidade::Minima {
        *q = q.desce(if m.media > 1.0 / 26.0 { 2 } else { 1 });
        (m.ruim, m.desde) = (0.0, 0.0);
        info!("qualidade desceu para {}", q.nome());
    }
}

#[allow(clippy::type_complexity)]
fn aplica(mut cmd: Commands, q: Res<Qualidade>, cam: Single<(Entity, &mut Bloom), With<CameraJogo>>, mut sombra: ResMut<DirectionalLightShadowMap>, mut lua: Query<&mut CascadeShadowConfig, With<Lua>>, mut fornalha: Query<&mut SpotLight, With<Fornalha>>) {
    let n = q.nivel();
    let (e, mut brilho) = cam.into_inner();
    let mut c = cmd.entity(e);
    // tirar um efeito não tira o que ele pediu para a câmera, e isso continuaria custando: limpa tudo antes de montar o nível
    c.remove::<(MotionVectorPrepass, NormalPrepass, TemporalJitter, MipBias)>();
    // primeiro só a profundidade, depois as cores: sem isto a placa ilumina quase dois pontos para cada um que aparece
    c.insert((DepthPrepass, n.filtro));
    if n.oclusao {
        c.insert(ScreenSpaceAmbientOcclusion::default());
    } else {
        c.remove::<ScreenSpaceAmbientOcclusion>();
    }
    if n.nevoa > 0 {
        c.insert(nevoa(n.nevoa));
    } else {
        c.remove::<VolumetricFog>();
    }
    if n.junta {
        c.remove::<Fxaa>().insert(TemporalAntiAliasing::default());
    } else {
        c.remove::<TemporalAntiAliasing>().insert(Fxaa::default());
    }
    brilho.max_mip_dimension = n.brilho;
    sombra.size = n.sombra;
    // vai sempre até o fundo do salão: além dela o casco não segura mais o luar, e a parede do altar acenderia de azul
    for mut s in &mut lua {
        *s = CascadeShadowConfigBuilder { num_cascades: n.faixas, first_cascade_far_bound: 7.0, maximum_distance: 48.0, ..default() }.build();
    }
    fornalha.iter_mut().for_each(|mut l| l.shadow_maps_enabled = n.sombra_da_fornalha);
}

/// Deixa a imagem do 3D do tamanho certo para a janela e para o nível.
fn ajusta(q: Res<Qualidade>, t: Res<Tela3d>, janela: Option<Single<&Window, With<PrimaryWindow>>>, mut imagens: ResMut<Assets<Image>>, cam: Single<(Entity, Option<&RenderTarget>), With<CameraJogo>>, mut cmd: Commands, mut linhas: ResMut<Linhas>, mut feito: Local<(UVec2, UVec2)>) {
    let Some(j) = janela else { return };
    let j_tam = j.physical_size();
    let tam = tamanho(j_tam, &q.nivel());
    // janela minimizada tem tamanho zero: fica como estava
    if j_tam.min_element() == 0 || *feito == (j_tam, tam) {
        return;
    }
    *feito = (j_tam, tam);
    linhas.0 = tam.y as f32;
    if let Some(mut img) = imagens.get_mut(&t.0) {
        img.resize(Extent3d { width: tam.x, height: tam.y, depth_or_array_layers: 1 });
    }
    // com esta escala, a câmera continua respondendo em pontos da janela a quem pergunta onde algo aparece na tela
    let scale_factor = tam.y as f32 / j_tam.y as f32 * j.scale_factor();
    cmd.entity(cam.0).insert(RenderTarget::Image(ImageRenderTarget { handle: t.0.clone(), scale_factor }));
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn cada_nivel_gasta_menos_que_o_anterior() {
        for janela in [UVec2::new(1280, 720), UVec2::new(1366, 768), UVec2::new(1920, 1080), UVec2::new(2560, 1440)] {
            let pontos = Qualidade::TODAS.map(|q| tamanho(janela, &q.nivel()).element_product());
            assert!(pontos.windows(2).all(|p| p[0] >= p[1]), "{janela}: {pontos:?}");
            assert_eq!(pontos[0], janela.element_product());
            assert!(pontos[3] * 2 < janela.element_product() + janela.element_product() / 50, "{janela}: a leve tem que cair pela metade");
        }
        for p in Qualidade::TODAS.windows(2) {
            let (a, b) = (p[0].nivel(), p[1].nivel());
            assert!(a.sombra * a.faixas >= b.sombra * b.faixas && a.nevoa >= b.nevoa && a.brilho >= b.brilho);
        }
    }

    #[test]
    fn descer_para_na_ultima() {
        assert_eq!(Qualidade::Alta.desce(2), Qualidade::Baixa);
        assert_eq!(Qualidade::Leve.desce(2), Qualidade::Minima);
        assert_eq!(Qualidade::Minima.desce(1), Qualidade::Minima);
        Qualidade::TODAS.iter().for_each(|q| assert_eq!(Qualidade::acha(q.nome()), *q));
    }

    #[test]
    fn a_imagem_nunca_some() {
        for t in [UVec2::new(1, 1), UVec2::new(3, 900), UVec2::new(7000, 5)] {
            assert!(Qualidade::TODAS.iter().all(|q| tamanho(t, &q.nivel()).min_element() >= 2));
        }
    }
}
