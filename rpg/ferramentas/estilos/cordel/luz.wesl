// A luz em degraus, dividida por tudo que aparece no jogo: ser, chão, parede e coisa.
const CLARO: vec3<f32> = vec3<f32>(0.2126, 0.7152, 0.0722);

fn acaso2(p: vec2<f32>) -> f32 {
    return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.547);
}

// 1 onde a goiva passou: riscos na diagonal, de comprimento quebrado
fn risco(p: vec2<i32>) -> f32 {
    let linha = p.x + p.y;
    let falha = acaso2(vec2(f32(linha / 4), f32((p.x - p.y + 4000) / 13)));
    return select(0.0, 1.0, linha % 4 < 2 && falha > 0.16);
}

// recebe a cor já iluminada e a cor da coisa; devolve a cor com a luz arredondada para um dos degraus
fn degraus(iluminada: vec3<f32>, base: vec3<f32>, onde: vec2<f32>, minimo: f32) -> vec3<f32> {
    let k = dot(base, CLARO) + 0.004;
    // gente e bicho nunca somem no escuro: têm um mínimo de luz que o chão não tem
    let luz = max(dot(iluminada, CLARO) / k, minimo);
    let nivel = array(0.10, 0.26, 0.52, 0.95, 1.7, 3.2);
    // em escala de olho: dobrar a luz é um degrau
    let x = clamp(log2(max(luz, 0.01) / 0.10) / log2(1.95), 0.0, 4.999);
    let i = i32(x);
    let resto = x - f32(i);
    var usa = i;
    if resto > 0.86 {
        usa = i + 1;
    } else if resto > 0.60 && i < 3 {
        usa = i + i32(risco(vec2<i32>(onde)));
    }
    // o tom da luz continua: quente perto do fogo, frio longe dele
    let tom = iluminada / max(dot(iluminada, CLARO), 1e-4);
    return tom * nivel[usa] * k;
}

fn vnoise(p: vec2<f32>) -> f32 {
    let i = floor(p); let f = fract(p); let u = f * f * (3.0 - 2.0 * f);
    return mix(mix(acaso2(i), acaso2(i + vec2(1.0, 0.0)), u.x), mix(acaso2(i + vec2(0.0, 1.0)), acaso2(i + vec2(1.0, 1.0)), u.x), u.y);
}
fn fbm(p: vec2<f32>) -> f32 { return vnoise(p) * 0.5 + vnoise(p * 2.1 + 7.3) * 0.3 + vnoise(p * 4.3 + 1.7) * 0.2; }
