//! Objetos soltos: têm peso, rolam, quebram, pegam fogo e guardam líquido. O que cada um é está em `assets/regras/coisas.json`.
use avian3d::prelude::*;
use bevy::gltf::GltfMesh;
use bevy::prelude::*;
use serde::Deserialize;

use crate::andar::Povo;
use crate::comando::Fase;
use crate::fisica::Camada;
use crate::materia::{espirra, Chao, Materia, Mistura, Regras, N};
use crate::mundo::{com_presentes, Presenca, Tudo};

#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
pub struct Tipo {
    pub id: String,
    pub nome: String,
    pub material: String,
    pub massa: f32,
    area: f32,
    cilindro: Option<[f32; 2]>,
    caixa: Option<[f32; 3]>,
    /// quanto do chão ela toma, para quem desvia. Sem isso, metade do maior lado
    raio: Option<f32>,
    /// batida, em metros por segundo, que a faz em pedaços
    quebra: Option<f32>,
    pub conteudo: Option<(String, f32)>,
    /// litros que se bebe de uma vez (0 = ninguém bebe isso)
    #[serde(default)]
    pub gole: f32,
    /// grande demais para guardar
    #[serde(default)]
    pub fixo_no_mundo: bool,
    /// não ocupa espaço na bolsa: só conta
    #[serde(default)]
    pub coleciona: bool,
    /// é uma arma, com este id em `armas.json`
    pub arma: Option<String>,
    /// é um amuleto, com o mesmo id em `build.json`
    #[serde(default)]
    pub amuleto: bool,
    /// serve para melhorar uma arma num fogareiro
    #[serde(default)]
    pub melhora: bool,
}

#[derive(Resource, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Catalogo {
    pub tipos: Vec<Tipo>,
    /// o que há na nave
    pub no_templo: Vec<(String, f32, f32)>,
}

impl Tipo {
    /// Raio que ela ocupa no chão.
    #[cfg(test)]
    pub fn ocupa(&self) -> f32 {
        let [x, y, z] = self.tamanho();
        self.raio.unwrap_or(x.max(y).max(z) * 0.5)
    }
    /// Largura, altura e fundura.
    pub fn tamanho(&self) -> [f32; 3] {
        self.caixa.unwrap_or_else(|| self.cilindro.map_or([0.0; 3], |[r, h]| [r * 2.0, h, r * 2.0]))
    }
}

impl Catalogo {
    pub fn carrega() -> Self {
        serde_json::from_str(include_str!("../assets/regras/coisas.json")).expect("assets/regras/coisas.json")
    }
    pub fn acha(&self, id: &str) -> usize {
        self.tipos.iter().position(|t| t.id == id).unwrap_or_else(|| panic!("não existe a coisa {id}"))
    }
    pub fn cheio(&self, r: &Regras, tipo: usize) -> Mistura {
        self.tipos[tipo].conteudo.as_ref().map_or([0.0; N], |(s, q)| r.mistura(s, *q))
    }
}

#[derive(Component)]
pub struct Coisa {
    pub tipo: usize,
    pub conteudo: Mistura,
    antes: Vec3,
    /// recém-criada: ainda se acomodando, não quebra à toa
    idade: f32,
}

/// Está aos pés de uma imagem, com outras duas. Quem leva, leva uma.
#[derive(Component)]
pub struct Oferenda;

/// altura do bloco onde fica cada oferenda
pub const PEDESTAL: f32 = 0.5;
/// Daqui para cima, em quilos, a coisa barra o caminho em vez de sair rolando.
const PESADA: f32 = 5.0;

/// Põe uma coisa no mundo.
#[derive(Message, Clone)]
pub struct Poe {
    pub tipo: usize,
    pub conteudo: Mistura,
    pub onde: Vec3,
    pub vel: Vec3,
}

/// Alguma coisa bateu com força aqui: lâmina, martelo, o que for.
#[derive(Message, Clone, Copy)]
pub struct Pancada {
    pub onde: Vec3,
    pub raio: f32,
    pub impulso: Vec3,
    pub de: Entity,
}

/// Uma coisa se desfez.
#[derive(Message, Clone)]
pub struct Quebrou {
    pub onde: Vec3,
    pub tipo: usize,
    pub por_fogo: bool,
}

#[derive(Resource)]
struct Modelos {
    coisas: Handle<Gltf>,
    armas: Handle<Gltf>,
}

/// Pede um modelo pronto: (é arma?, nome do objeto no arquivo). Serve para o que está solto e para o que está na mão.
#[derive(Component)]
pub struct SemCorpo(bool, String);

impl SemCorpo {
    pub fn coisa(cat: &Catalogo, tipo: usize) -> Self {
        Self(false, cat.tipos[tipo].id.clone())
    }
    pub fn arma(no: &str) -> Self {
        Self(true, no.into())
    }
}

pub fn plugin(app: &mut App) {
    app.insert_resource(Catalogo::carrega())
        .add_message::<Poe>()
        .add_message::<Pancada>()
        .add_message::<Quebrou>()
        .add_systems(Startup, (modelos, arruma))
        .add_systems(Update, (nasce, veste, apanha, quebra).chain().in_set(Fase::Mostrar))
        .add_systems(Update, estorva.in_set(Fase::Ler));
}

/// Conta para a rota onde estão as coisas pesadas. Elas são empurradas e quebram, então a lista se refaz de meio em meio segundo.
fn estorva(tempo: Res<Time>, mut falta: Local<f32>, cat: Res<Catalogo>, povo: Res<Povo>, mut mapa: ResMut<crate::mapa::Mapa>, q: Query<(&Coisa, &Presenca, &Transform)>) {
    *falta -= tempo.delta_secs();
    if *falta > 0.0 {
        return;
    }
    *falta = 0.5;
    mapa.moveis = povo.pedestais().collect();
    mapa.moveis.extend(q.iter().filter(|x| cat.tipos[x.0.tipo].massa > PESADA).map(|(_, p, t)| [t.translation.x, t.translation.z, p.raio]));
}

fn modelos(mut cmd: Commands, arquivos: Res<AssetServer>) {
    cmd.insert_resource(Modelos { coisas: arquivos.load("coisas.glb"), armas: arquivos.load("armas.glb") });
}

/// O que há no andar quando se chega pela primeira vez.
pub fn arruma(mut cmd: Commands, cat: Res<Catalogo>, regras: Res<Regras>, povo: Res<Povo>) {
    let mut ja: Vec<Vec2> = vec![];
    for (id, Vec2 { x, y: z }) in &povo.coisas {
        let tipo = cat.acha(id);
        // no mesmo lugar? empilha
        let andar = ja.iter().filter(|p| p.distance(Vec2::new(*x, *z)) < 0.05).count() as f32;
        ja.push(Vec2::new(*x, *z));
        cria(&mut cmd, &cat, &regras, &Poe { tipo, conteudo: cat.cheio(&regras, tipo), onde: Vec3::new(*x, 0.2 + andar * 0.29, *z), vel: Vec3::ZERO });
    }
    for (id, onde, giro) in &povo.mobilia {
        let tipo = cat.acha(id);
        let alto = cat.tipos[tipo].tamanho()[1];
        let e = cria(&mut cmd, &cat, &regras, &Poe { tipo, conteudo: cat.cheio(&regras, tipo), onde: Vec3::new(onde.x, alto * 0.5 + 0.01, onde.y), vel: Vec3::ZERO });
        cmd.entity(e).insert(Transform::from_xyz(onde.x, alto * 0.5 + 0.01, onde.y).with_rotation(Quat::from_rotation_y(*giro)));
    }
    for (id, onde) in &povo.oferendas {
        let tipo = cat.acha(id);
        let e = cria(&mut cmd, &cat, &regras, &Poe { tipo, conteudo: cat.cheio(&regras, tipo), onde: *onde + Vec3::Y * (PEDESTAL + 0.2), vel: Vec3::ZERO });
        cmd.entity(e).insert(Oferenda);
    }
}

fn nasce(mut cmd: Commands, mut pedidos: MessageReader<Poe>, cat: Res<Catalogo>, regras: Res<Regras>) {
    for p in pedidos.read() {
        cria(&mut cmd, &cat, &regras, p);
    }
}

pub fn cria(cmd: &mut Commands, cat: &Catalogo, regras: &Regras, p: &Poe) -> Entity {
    let t = &cat.tipos[p.tipo];
    let (forma, raio) = match (t.cilindro, t.caixa) {
        (Some([r, h]), _) => (Collider::cylinder(r, h), r.max(h * 0.5)),
        (_, Some([x, y, z])) => (Collider::cuboid(x, y, z), x.max(y).max(z) * 0.5),
        _ => panic!("{} precisa de \"cilindro\" ou \"caixa\"", t.id),
    };
    let raio = t.raio.unwrap_or(raio);
    let camada = if t.massa > PESADA { Camada::Pesada } else { Camada::Coisa };
    // o que foi arremessado já pode quebrar; o que nasceu parado ainda está se acomodando
    let idade = if p.vel == Vec3::ZERO { 0.0 } else { 1.0 };
    cmd.spawn((
        Coisa { tipo: p.tipo, conteudo: p.conteudo, antes: p.vel, idade },
        Materia::nova(regras.material(&t.material), t.massa.min(3.0), t.area),
        Presenca { raio, meio: 0.0, no_chao: true },
        Transform::from_translation(p.onde),
        Visibility::default(),
        (RigidBody::Dynamic, forma, Mass(t.massa + p.conteudo.iter().sum::<f32>()), CollisionLayers::new(camada, [Camada::Cenario, Camada::Corpo, Camada::Coisa, Camada::Pesada])),
        (LinearVelocity(p.vel), AngularVelocity(Vec3::new(p.vel.z, 0.0, -p.vel.x) * 0.7), Friction::new(0.75), Restitution::new(0.08), LinearDamping(0.25), AngularDamping(1.6), TransformInterpolation),
        SemCorpo::coisa(cat, p.tipo),
    ))
    .id()
}

#[allow(clippy::too_many_arguments)]
fn veste(mut cmd: Commands, (cat, povo): (Res<Catalogo>, Res<Povo>), arquivos: Res<AssetServer>, q: Query<(Entity, &SemCorpo)>, modelos: Res<Modelos>, gltfs: Res<Assets<Gltf>>, nos: Res<Assets<bevy::gltf::GltfNode>>, malhas: Res<Assets<GltfMesh>>, mut formas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>, mut verdes: Local<Option<Handle<StandardMaterial>>>) {
    for (e, SemCorpo(arma, id)) in &q {
        // a planta não vem de arquivo: cada uma cresceu de um jeito
        if id == "moita" {
            let mat = MeshMaterial3d(verdes.get_or_insert_with(|| mats.add(StandardMaterial { perceptual_roughness: 1.0, reflectance: 0.0, ..default() })).clone());
            for (malha, y) in [(crate::verde::vaso(), -0.13), (crate::verde::moita(e.index_u32() as f32), 0.10)] {
                cmd.spawn((Mesh3d(formas.add(malha)), mat.clone(), Transform::from_xyz(0.0, y, 0.0), ChildOf(e)));
            }
            cmd.entity(e).remove::<SemCorpo>();
            continue;
        }
        // as armas novas e a peça também são feitas aqui
        if let Some(v) = crate::ferro::forma(id, !arma) {
            let mat = verdes.get_or_insert_with(|| mats.add(StandardMaterial { perceptual_roughness: 1.0, reflectance: 0.0, ..default() })).clone();
            cmd.spawn((Mesh3d(formas.add(v.malha())), MeshMaterial3d(mat), ChildOf(e)));
            cmd.entity(e).remove::<SemCorpo>();
            continue;
        }
        // nem o móvel: cada povo faz o seu
        if let Some(v) = (!arma).then(|| crate::mobilia::movel(id, povo.casa, e.index_u32() as f32)).flatten() {
            let mat = verdes.get_or_insert_with(|| mats.add(StandardMaterial { perceptual_roughness: 1.0, reflectance: 0.0, ..default() })).clone();
            let pe = -cat.tipos[cat.acha(id)].tamanho()[1] * 0.5;
            cmd.spawn((Mesh3d(formas.add(v.malha())), MeshMaterial3d(mat), Transform::from_xyz(0.0, pe, 0.0), ChildOf(e)));
            cmd.entity(e).remove::<SemCorpo>();
            continue;
        }
        let Some(g) = gltfs.get(if *arma { &modelos.armas } else { &modelos.coisas }) else { continue };
        let Some(malha) = g.named_nodes.get(id.as_str()).and_then(|n| nos.get(n)).and_then(|n| n.mesh.as_ref()).and_then(|m| malhas.get(m)) else { continue };
        for p in &malha.primitives {
            // o Bevy guarda, ao lado de cada material do arquivo, a versão pronta para desenhar com o nome "/std"
            let Some(m) = p.material.as_ref().and_then(|m| m.path()) else { continue };
            cmd.spawn((Mesh3d(p.mesh.clone()), MeshMaterial3d(arquivos.load::<StandardMaterial>(format!("{m}/std"))), ChildOf(e)));
        }
        cmd.entity(e).remove::<SemCorpo>();
    }
}

fn apanha(cat: Res<Catalogo>, mut golpes: MessageReader<Pancada>, mut q: Query<(&Coisa, &Transform, &mut LinearVelocity)>) {
    for g in golpes.read() {
        for (c, t, mut v) in &mut q {
            let d = t.translation - g.onde;
            let tipo = &cat.tipos[c.tipo];
            if d.length() < g.raio.max(tipo.raio.unwrap_or(0.0) + 0.7) {
                // cama não voa como garrafa: o que pesa mais que um caixote anda menos
                let k = (9.0 / tipo.massa).min(1.0);
                v.0 += (g.impulso + d.normalize_or(Vec3::Y) * g.impulso.length() * 0.3) * k;
            }
        }
    }
}

/// Quem perdeu velocidade demais de uma vez levou uma batida. Não precisa saber em quê.
fn quebra(mut cmd: Commands, tempo: Res<Time>, cat: Res<Catalogo>, mut chao: ResMut<Chao>, mut coisas: Query<(Entity, &mut Coisa, &LinearVelocity)>, mut mundo: Tudo, mut avisa: MessageWriter<Quebrou>) {
    let mut cacos = vec![];
    for (e, mut c, v) in &mut coisas {
        c.idade += tempo.delta_secs();
        let batida = (v.0 - c.antes).length();
        c.antes = v.0;
        let Ok((_, t, _, m, ..)) = mundo.get(e) else { continue };
        let queimou = m.resta <= 0.0;
        let bateu = c.idade > 0.4 && cat.tipos[c.tipo].quebra.is_some_and(|q| batida > q || m.dano > 12.0);
        if queimou || bateu || t.translation.y < -5.0 {
            cacos.push((e, t.translation, c.conteudo));
            avisa.write(Quebrou { onde: t.translation, tipo: c.tipo, por_fogo: queimou });
            cmd.entity(e).despawn();
        }
    }
    for (e, onde, conteudo) in cacos {
        if conteudo.iter().sum::<f32>() > 0.0 {
            com_presentes(&mut mundo, Some(e), |v, _| espirra(&mut chao, v, onde, 0.9, &conteudo));
        }
    }
}
