//! Versões reduzidas de cada textura (mipmaps), feitas ao carregar. O `.glb` só traz a imagem grande, e sem as pequenas a placa lê
//! um milhão de pontos para pintar um pilar lá no fundo: gasta a memória que a placa integrada divide com o processador, e o
//! desenho ainda fica formigando ao andar. Depois a pirâmide é comprimida num formato que a placa lê direto, 4 a 8 vezes menor.
use std::collections::HashSet;

use bevy::asset::RenderAssetUsages;
use bevy::image::{ImageFilterMode, ImageSampler};
use bevy::prelude::*;
use bevy::render::render_resource::{TextureDimension, TextureFormat};
use bevy::render::renderer::{RenderAdapterInfo, RenderDevice};
use bevy::render::settings::WgpuFeatures;
use bevy::tasks::ComputeTaskPool;

pub fn plugin(app: &mut App) {
    app.add_systems(Update, reduz);
}

/// Roda antes de a imagem ir para a placa: ela chega no começo do quadro e só atravessa no fim.
fn reduz(arquivos: Res<AssetServer>, mut imagens: ResMut<Assets<Image>>, (info, placa): (Option<Res<RenderAdapterInfo>>, Option<Res<RenderDevice>>), mut vistas: Local<HashSet<AssetId<Image>>>, mut leram: MessageReader<AssetEvent<Image>>) {
    // sem novidade nenhuma, nem percorre
    let Some(info) = info else { return };
    let quantas = imagens.len();
    if leram.read().count() == 0 && quantas == vistas.len() {
        return;
    }
    let novas: Vec<AssetId<Image>> = imagens.iter().map(|x| x.0).filter(|id| !vistas.contains(id)).collect();
    vistas.extend(&novas);
    // a compressão tira um tico de cor: só na placa que divide a memória com o resto do computador
    let aperta = info.device_type != wgpu_types::DeviceType::DiscreteGpu && placa.is_some_and(|p| p.features().contains(WgpuFeatures::TEXTURE_COMPRESSION_BC));
    let antes = std::time::Instant::now();
    let mut fila: Vec<(AssetId<Image>, Image)> = novas.into_iter().filter(|id| arquivos.get_path(*id).is_some_and(|p| p.path().extension().is_some_and(|x| x == "glb"))).filter_map(|id| Some((id, std::mem::take(&mut *imagens.get_mut(id)?)))).collect();
    ComputeTaskPool::get().scope(|s| {
        for (_, img) in &mut fila {
            s.spawn(async move { prepara(img, aperta) });
        }
    });
    if !fila.is_empty() {
        info!("{} texturas prontas em {:.0} ms, {:.0} MB", fila.len(), antes.elapsed().as_secs_f32() * 1e3, fila.iter().map(|x| x.1.data.as_ref().map_or(0, |d| d.len())).sum::<usize>() as f32 / 1e6);
    }
    for (id, img) in fila {
        let _ = imagens.insert(id, img);
    }
}

fn prepara(img: &mut Image, aperta: bool) {
    let d = &img.texture_descriptor;
    let srgb = match d.format {
        TextureFormat::Rgba8UnormSrgb => true,
        TextureFormat::Rgba8Unorm => false,
        _ => return,
    };
    let (l, a) = (d.size.width as usize, d.size.height as usize);
    if d.dimension != TextureDimension::D2 || d.mip_level_count != 1 || d.size.depth_or_array_layers != 1 || l.min(a) < 4 || !l.is_power_of_two() && l % 4 != 0 {
        return;
    }
    let Some(mut dados) = img.data.take() else { return };
    let mut nivel = metade_de(&dados, l, a, srgb);
    // folha e cabelo recortados pelo alfa: a média come os fios finos, então o alfa sobe até sobrar a mesma área
    let cobre = dados.chunks_exact(4).any(|p| p[3] < 250).then(|| cobertura(&dados, 1.0));
    let (mut n, mut lx, mut ax) = (1, l / 2, a / 2);
    while lx > 0 && ax > 0 {
        let antes = dados.len();
        dados.extend_from_slice(&nivel);
        if let Some(c) = cobre {
            engrossa(&mut dados[antes..], c);
        }
        n += 1;
        if lx == 1 && ax == 1 {
            break;
        }
        nivel = metade_de(&nivel, lx, ax, srgb);
        (lx, ax) = ((lx / 2).max(1), (ax / 2).max(1));
    }
    img.texture_descriptor.mip_level_count = n;
    if aperta && l % 4 == 0 && a % 4 == 0 {
        (dados, img.texture_descriptor.format) = comprime(&dados, l, a, n, srgb, cobre.is_some());
    }
    img.data = Some(dados);
    // na memória comum ela não serve para mais nada
    img.asset_usage = RenderAssetUsages::RENDER_WORLD;
    if let ImageSampler::Descriptor(s) = &mut img.sampler {
        (s.mag_filter, s.min_filter, s.mipmap_filter) = (ImageFilterMode::Linear, ImageFilterMode::Linear, ImageFilterMode::Linear);
        // o chão visto de lado ficaria borrado sem isto
        s.anisotropy_clamp = if aperta { 2 } else { 8 };
    }
}

/// Cada bloco de 4 por 4 pontos vira 8 ou 16 bytes. Relevo usa um formato só dele, que guarda melhor as duas direções.
fn comprime(d: &[u8], l: usize, a: usize, niveis: u32, srgb: bool, recorte: bool) -> (Vec<u8>, TextureFormat) {
    let media = |c: usize| d.chunks_exact(4 * 97).map(|p| p[c] as u32).sum::<u32>() / (d.len() / (4 * 97)).max(1) as u32;
    // relevo é quase todo azul-claro: "para cima" vira (128, 128, 255)
    let relevo = !srgb && media(0).abs_diff(128) < 14 && media(1).abs_diff(128) < 14 && media(2) > 200;
    let (f, formato) = match (relevo, recorte, srgb) {
        (true, ..) => (texpresso::Format::Bc5, TextureFormat::Bc5RgUnorm),
        (_, true, true) => (texpresso::Format::Bc3, TextureFormat::Bc3RgbaUnormSrgb),
        (_, true, false) => (texpresso::Format::Bc3, TextureFormat::Bc3RgbaUnorm),
        (.., true) => (texpresso::Format::Bc1, TextureFormat::Bc1RgbaUnormSrgb),
        _ => (texpresso::Format::Bc1, TextureFormat::Bc1RgbaUnorm),
    };
    let (mut s, mut de, mut l, mut a) = (vec![], 0, l, a);
    for _ in 0..niveis {
        let onde = s.len();
        s.resize(onde + f.compressed_size(l, a), 0);
        f.compress(&d[de..de + l * a * 4], l, a, texpresso::Params { algorithm: texpresso::Algorithm::RangeFit, ..default() }, &mut s[onde..]);
        de += l * a * 4;
        (l, a) = ((l / 2).max(1), (a / 2).max(1));
    }
    (s, formato)
}

fn metade_de(d: &[u8], l: usize, a: usize, srgb: bool) -> Vec<u8> {
    let abre: Vec<f32> = (0..256).map(|i| if srgb { Srgba::gamma_function(i as f32 / 255.0) } else { i as f32 / 255.0 }).collect();
    let fecha: Vec<u8> = (0..4096).map(|i| if srgb { (Srgba::gamma_function_inverse(i as f32 / 4095.0) * 255.0).round() as u8 } else { (i as f32 / 4095.0 * 255.0).round() as u8 }).collect();
    let (nl, na) = ((l / 2).max(1), (a / 2).max(1));
    let mut s = Vec::with_capacity(nl * na * 4);
    for y in 0..na {
        for x in 0..nl {
            let p = [(0, 0), (1, 0), (0, 1), (1, 1)].map(|(i, j)| ((y * 2 + j).min(a - 1) * l + (x * 2 + i).min(l - 1)) * 4);
            for c in 0..3 {
                let m: f32 = p.iter().map(|&o| abre[d[o + c] as usize]).sum::<f32>() * 0.25;
                s.push(fecha[(m * 4095.0).round() as usize]);
            }
            s.push((p.iter().map(|&o| d[o + 3] as u32).sum::<u32>() / 4) as u8);
        }
    }
    s
}

/// Que fração da imagem sobrevive ao recorte, com o alfa multiplicado por `k`.
fn cobertura(d: &[u8], k: f32) -> f32 {
    d.chunks_exact(4).filter(|p| p[3] as f32 * k > 107.0).count() as f32 / (d.len() / 4) as f32
}

fn engrossa(d: &mut [u8], alvo: f32) {
    let (mut a, mut b) = (0.5, 4.0);
    for _ in 0..8 {
        let m = (a + b) * 0.5;
        if cobertura(d, m) < alvo { a = m } else { b = m }
    }
    d.chunks_exact_mut(4).for_each(|p| p[3] = (p[3] as f32 * b).min(255.0) as u8);
}

#[cfg(test)]
mod testes {
    use super::*;
    use bevy::render::render_resource::Extent3d;

    fn imagem(l: u32, a: u32, f: impl Fn(u32, u32) -> [u8; 4]) -> Image {
        let d = (0..a).flat_map(|y| (0..l).map(move |x| (x, y))).flat_map(|(x, y)| f(x, y)).collect();
        Image::new(Extent3d { width: l, height: a, depth_or_array_layers: 1 }, TextureDimension::D2, d, TextureFormat::Rgba8UnormSrgb, RenderAssetUsages::default())
    }

    fn bytes(l: u32, a: u32) -> usize {
        let (mut l, mut a, mut s) = (l, a, 0);
        loop {
            s += (l * a * 4) as usize;
            if l == 1 && a == 1 {
                return s;
            }
            (l, a) = ((l / 2).max(1), (a / 2).max(1));
        }
    }

    #[test]
    fn a_piramide_vai_ate_um_ponto() {
        for (l, a) in [(64, 64), (1024, 512), (768, 768)] {
            let mut i = imagem(l, a, |_, _| [200, 100, 50, 255]);
            prepara(&mut i, false);
            assert_eq!(i.texture_descriptor.mip_level_count, l.max(a).ilog2() + 1);
            let d = i.data.unwrap();
            assert_eq!(d.len(), bytes(l, a));
            // cor lisa continua a mesma em todos os tamanhos
            assert!(d.chunks_exact(4).all(|p| p == [200, 100, 50, 255]));
        }
    }

    #[test]
    fn placa_integrada_recebe_comprimido() {
        let blocos = |l: u32, por: usize| (0..=l.ilog2()).map(|i| ((l >> i).div_ceil(4).pow(2) as usize) * por).sum::<usize>();
        for (cor, alfa, formato, por) in [([200, 90, 40], 255, TextureFormat::Bc1RgbaUnormSrgb, 8), ([200, 90, 40], 100, TextureFormat::Bc3RgbaUnormSrgb, 16)] {
            let mut i = imagem(256, 256, |_, _| [cor[0], cor[1], cor[2], alfa]);
            prepara(&mut i, true);
            assert_eq!((i.texture_descriptor.format, i.texture_descriptor.mip_level_count), (formato, 9));
            assert_eq!(i.data.unwrap().len(), blocos(256, por));
        }
        let mut i = imagem(256, 256, |x, _| [120 + (x % 16) as u8, 128, 250, 255]);
        i.texture_descriptor.format = TextureFormat::Rgba8Unorm;
        prepara(&mut i, true);
        assert_eq!(i.texture_descriptor.format, TextureFormat::Bc5RgUnorm);
    }

    #[test]
    fn a_media_e_de_luz_e_nao_de_numero() {
        let mut i = imagem(64, 64, |x, _| [if x % 2 == 0 { 255 } else { 0 }; 3].into_iter().chain([255]).collect::<Vec<_>>().try_into().unwrap());
        prepara(&mut i, false);
        // metade da luz do branco é 188 em sRGB, não 127
        assert_eq!(i.data.unwrap()[64 * 64 * 4], 188);
    }

    #[test]
    fn fio_fino_nao_some_de_longe() {
        // um fio opaco a cada quatro colunas
        let mut i = imagem(256, 256, |x, _| [90, 60, 40, if x % 4 == 0 { 255 } else { 0 }]);
        prepara(&mut i, false);
        let d = i.data.unwrap();
        let (n0, n1) = (256 * 256 * 4, 128 * 128 * 4);
        assert!(cobertura(&d[n0..n0 + n1], 1.0) >= 0.25);
    }
}
