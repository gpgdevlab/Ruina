// Os dois estilos de arte. A cena é a mesma: o que muda é como cada material reage à luz e o tratamento final da imagem.
import * as T from '../lib/three.module.js';

export const U = {                       // valores que todos os materiais enxergam
  aq: { value: 1 },                      // 1 = aquarela, 0 = cartoon
  tempo: { value: 0 },
  nevoa: { value: new T.Color() },
  pes: { value: new T.Vector3() },       // onde o herói pisa: a grama se afasta
};

const RUIDO = /* glsl */`
float h31(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float rd(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fbm(vec3 p){return rd(p)*.5+rd(p*2.03+7.)*.27+rd(p*4.1+3.)*.15+rd(p*8.3)*.08;}`;

/** Troca o miolo do material padrão pelo nosso sombreado.
 *  preso: a mancha de tinta anda junto com o objeto (personagem) em vez de ficar parada no mundo.
 *  musgo: verde nas faces viradas para cima. vento: grama e folhas. nBolha: normal da copa inteira, não da folha. */
export function pinta(mat, { preso = false, musgo = 0, vento = 0, nBolha = false, freq = 1, id = .5, folha = false } = {}) {
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, { aq: U.aq, tempo: U.tempo, nevoa: U.nevoa, pes: U.pes });
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>
varying vec3 vPm; varying vec3 vNw; uniform float tempo; uniform vec3 pes;${nBolha ? 'attribute vec3 nb;' : ''}`)
      .replace('#include <defaultnormal_vertex>', `#include <defaultnormal_vertex>
${nBolha ? 'transformedNormal=normalMatrix*nb;' : ''}`)
      .replace('#include <project_vertex>', `
vec4 pw=vec4(transformed,1.);
#ifdef USE_INSTANCING
pw=instanceMatrix*pw;
#endif
pw=modelMatrix*pw;
${vento ? `float bal=${folha ? '1.' : 'position.y*position.y*6.'};
float ond=sin(tempo*1.7+pw.x*.35+pw.z*.22)+.5*sin(tempo*3.1+pw.x*1.3);
pw.x+=ond*bal*${vento.toFixed(3)};pw.z+=ond*bal*${(vento * .5).toFixed(3)};
${folha ? '' : 'vec2 af=pw.xz-pes.xz;float da=length(af);pw.xz+=normalize(af+.001)*smoothstep(.9,.1,da)*min(position.y*2.,1.)*.32;pw.y-=smoothstep(.8,.1,da)*position.y*.5;'}` : ''}
vec4 mvPosition=viewMatrix*pw;gl_Position=projectionMatrix*mvPosition;
vPm=${preso ? 'position*2.' : 'pw.xyz'};vNw=normalize((vec4(transformedNormal,0.)*viewMatrix).xyz);`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
layout(location=1) out highp vec4 gN; varying vec3 vPm; varying vec3 vNw; uniform float aq; uniform vec3 nevoa; uniform float tempo;${RUIDO}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
float n1=rd(vPm*${(1.3 * freq).toFixed(2)}),n2=rd(vPm*${(6.1 * freq).toFixed(2)}+4.);
${musgo ? `float mg=smoothstep(.35,.75,vNw.y*.8+(n1-.5)*.9+(n2-.5)*.35+${(musgo - 1).toFixed(2)});
diffuseColor.rgb=mix(diffuseColor.rgb*(.82+.36*n2),mix(vec3(.10,.17,.05),vec3(.24,.30,.08),n2),mg);` : ''}`)
      .replace('#include <opaque_fragment>', `
{ vec3 base=diffuseColor.rgb; float claro=dot(base,vec3(.3333));
  float luz=dot(reflectedLight.directDiffuse,vec3(.3333))/max(claro,.002);
  vec3 vis=normalize(vViewPosition); float borda=pow(1.-max(dot(normal,vis),0.),3.);
  vec3 cor;
  if(aq>.5){
    // aquarela: duas lavadas transparentes sobre papel branco, com a beira da mancha irregular
    float t=smoothstep(.10,.30,luz+(n1-.5)*.34)*.6+smoothstep(.45,.70,luz+(n2-.5)*.40)*.4;
    vec3 a=pow(max(base,vec3(0.)),vec3(1./2.2)); float cz=dot(a,vec3(.3,.59,.11));
    a=clamp(mix(vec3(cz),a,1.28),0.,1.);
    vec3 lav=1.-(1.-a)*.66, som=a*vec3(.77,.745,.86)+vec3(.05,.05,.08);
    vec3 c=mix(som,lav,t); c=clamp(c-(c-c*c)*((n1-.5)*1.1+(n2-.5)*.6),0.,1.);
    c=mix(c,c*vec3(1.05,.97,.90),n1*.6);                       // o pigmento esquenta em alguns pontos
    cor=pow(c,vec3(2.2));
  }else{
    // cartoon: sombra azulada, sol quente, passagem macia e um contraluz
    float t=smoothstep(.02,.42,luz);
    vec3 b=base*(.90+.20*n1);
    cor=b*mix(vec3(.34,.40,.66),vec3(1.42,1.24,.98),t)+b*max(vNw.y,0.)*vec3(.05,.09,.16);
    cor+=reflectedLight.directSpecular*.8+borda*(.25+.75*t)*(b*.9+.05)*vec3(.75,.85,1.1);
  }
  cor+=totalEmissiveRadiance*(aq>.5?.55:1.);
  float dist=length(vViewPosition); float f=1.-exp(-pow(dist*.0072,1.55));
  outgoingLight=mix(cor,nevoa,f); gN=vec4(normal*.5+.5,${id.toFixed(2)});
}
#include <opaque_fragment>`);
  };
  mat.customProgramCacheKey = () => [preso, musgo, vento, nBolha, freq, id, folha].join();
  return mat;
}

export function ceu(dirSol) {
  const m = new T.ShaderMaterial({
    side: T.BackSide, depthWrite: false, glslVersion: T.GLSL3, uniforms: { aq: U.aq, tempo: U.tempo, sol: { value: dirSol }, nevoa: U.nevoa },
    vertexShader: 'out vec3 d;void main(){d=position;vec4 p=projectionMatrix*mat4(mat3(modelViewMatrix))*vec4(position,1.);gl_Position=p.xyww;}',
    fragmentShader: `precision highp float;in vec3 d;layout(location=0) out vec4 o;layout(location=1) out vec4 n;uniform float aq,tempo;uniform vec3 sol,nevoa;${RUIDO}
void main(){vec3 r=normalize(d);float y=max(r.y,0.);vec2 p=r.xz/(y+.22);float s=max(dot(r,sol),0.);vec3 c;
 if(aq>.5){ // céu lavado: azul que escorre, nuvem é papel sem tinta
  float a=fbm(vec3(p*1.1+tempo*.006,1.)),b=fbm(vec3(p*3.1,5.));float nv=smoothstep(.40,.56,a+(b-.5)*.25);
  vec3 az=mix(vec3(.80,.88,.92),vec3(.34,.58,.80),smoothstep(.02,.62,y+(a-.5)*.3));az=mix(az,vec3(.62,.60,.82),smoothstep(.55,.9,b)*.35);
  c=mix(az,vec3(.985,.97,.94),nv*.92);c=mix(c,vec3(.99,.86,.68),smoothstep(.16,.0,y)*.75);c=mix(c,vec3(1.,.93,.78),pow(s,18.)*.8);
  float beira=smoothstep(.38,.44,a+(b-.5)*.25)*(1.-smoothstep(.44,.52,a+(b-.5)*.25));c-=(c-c*c)*beira*.55;c=pow(c,vec3(2.2));
 }else{
  c=mix(vec3(.62,.80,.92),vec3(.07,.27,.66),pow(y,.55));vec2 q=p*.75+tempo*.004;float a=fbm(vec3(q,1.)),l=fbm(vec3(q+sol.xz*.16,1.));
  float nv=smoothstep(.47,.60,a);c=mix(c,mix(vec3(.50,.58,.80),vec3(1.25,1.18,1.06),smoothstep(-.06,.12,a-l+.03)),nv*smoothstep(.02,.18,y));
  c+=vec3(1.,.72,.42)*pow(s,9.)*.38+vec3(1.,.9,.7)*pow(s,300.)*5.;c=mix(c,nevoa,smoothstep(.17,.0,y));
 }
 c=mix(c,nevoa,smoothstep(.07,-.02,r.y));o=vec4(c,1.);n=vec4(.5,.5,1.,0.);}`,
  });
  const e = new T.Mesh(new T.SphereGeometry(500, 32, 20), m); e.frustumCulled = false; e.renderOrder = -1; return e;
}

// papel: 4 ruídos que se repetem sem emenda. R e G empurram a borda, B é a densidade da tinta, A é o grão
function texPapel() {
  const N = 512, dados = new Uint8Array(N * N * 4); let s = 91;
  const al = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const camada = (cel) => { const g = new Float32Array(cel * cel).map(al), k = N / cel;
    return (x, y) => { const a = x / k, b = y / k, i = a | 0, j = b | 0; let u = a - i, v = b - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); const q = (p, r) => g[(r % cel) * cel + p % cel];
      return (q(i, j) * (1 - u) + q(i + 1, j) * u) * (1 - v) + (q(i, j + 1) * (1 - u) + q(i + 1, j + 1) * u) * v; }; };
  const c = [[camada(16), camada(48)], [camada(18), camada(44)], [camada(6), camada(22)], [camada(170), camada(256)]];
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) for (let k = 0; k < 4; k++) dados[(y * N + x) * 4 + k] = 255 * (c[k][0](x, y) * .62 + c[k][1](x, y) * .38);
  const t = new T.DataTexture(dados, N, N); t.wrapS = t.wrapT = T.RepeatWrapping; t.minFilter = t.magFilter = T.LinearFilter; t.needsUpdate = true; return t;
}

const VS = 'out vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}';
const COMUM = `precision highp float;in vec2 v;out vec4 o;uniform sampler2D c,n,d,papel,brilho;uniform vec2 res;uniform float dano;
const float PERTO=.1,LONGE=700.;
float fundo(vec2 p){float z=texture(d,p).r;return PERTO*LONGE/(LONGE-z*(LONGE-PERTO));}
/* x: contorno por profundidade, y: dobra por normal, z: distância, w: personagem */
vec4 traco(vec2 p,float g){vec2 e=g/res;float z=fundo(p),a=fundo(p+vec2(e.x,0.)),b=fundo(p-vec2(e.x,0.)),h=fundo(p+vec2(0.,e.y)),k=fundo(p-vec2(0.,e.y));
 vec4 q=texture(n,p);float s=abs(a+b-2.*z)+abs(h+k-2.*z);float r=length(texture(n,p+vec2(e.x,0.)).rgb-q.rgb)+length(texture(n,p+vec2(0.,e.y)).rgb-q.rgb);
 float viz=max(q.a,max(texture(n,p+e).a,texture(n,p-e).a));float risca=smoothstep(.2,.4,q.a);
 return vec4(smoothstep(.04,.16,s/z)*risca,smoothstep(.45,1.,r)*risca,z,smoothstep(.7,1.,viz));}`;

const AQUARELA = COMUM + `
void main(){ vec2 px=1./res; vec2 pp=v*res;
 vec4 p1=texture(papel,pp/900.),p2=texture(papel,pp/330.+.37); float grao=texture(papel,pp/512.).a;
 vec2 uv=v+((p1.rg-.5)*5.+(p2.rg-.5)*3.)*px*res.y/720.;
 float gente=smoothstep(.7,1.,texture(n,uv).a); float passo=mix(1.9,.62,gente)*res.y/720.;
 // filtro de Kuwahara: fica com o quadrante mais liso em volta, e a imagem vira manchas chapadas
 vec3 m[4],q[4];for(int k=0;k<4;k++){m[k]=vec3(0.);q[k]=vec3(0.);}
 for(int j=0;j<4;j++)for(int i=0;i<4;i++){vec2 w=vec2(i,j)*passo*px;
  vec3 a=sqrt(texture(c,uv+w*vec2(-1.,-1.)).rgb),b=sqrt(texture(c,uv+w*vec2(1.,-1.)).rgb),e=sqrt(texture(c,uv+w*vec2(1.,1.)).rgb),f=sqrt(texture(c,uv+w*vec2(-1.,1.)).rgb);
  m[0]+=a;q[0]+=a*a;m[1]+=b;q[1]+=b*b;m[2]+=e;q[2]+=e*e;m[3]+=f;q[3]+=f*f;}
 float menor=1e9;vec3 cor,med=vec3(0.);for(int k=0;k<4;k++){m[k]/=16.;med+=m[k]*.25;q[k]=abs(q[k]/16.-m[k]*m[k]);float s=q[k].r+q[k].g+q[k].b;if(s<menor){menor=s;cor=m[k];}}
 cor=pow(cor,vec3(2./2.2));med=pow(med,vec3(2./2.2));
 // a tinta acumula na beira da mancha e escurece ali
 float beira=clamp(length(cor-med)*3.4,0.,1.2); float baixa=texture(papel,pp/1400.+.6).b;
 float dens=beira*.9+(baixa-.5)*.9+(p2.b-.5)*.35+(grao-.5)*.42-.12; cor=clamp(cor-(cor-cor*cor)*dens,0.,1.);
 vec4 t=traco(uv,1.1*res.y/720.); float falha=smoothstep(.22,.55,p2.g*.6+grao*.4);
 float l=max(t.x,t.y*.55)*falha*mix(.62,.0,smoothstep(18.,75.,t.z)); cor=mix(cor,cor*vec3(.34,.26,.38),l);
 // papel aparece na moldura, sem tinta
 vec2 b=min(v,1.-v)*res/res.y; float m0=min(b.x,b.y)+(p1.r-.5)*.030+(p2.r-.5)*.020; float tinta=smoothstep(.010,.017,m0);
 cor-=(cor-cor*cor)*smoothstep(.030,.012,m0)*tinta*.7; vec3 pap=vec3(.975,.955,.915)*(.955+.09*grao);
 cor=mix(pap,cor*mix(vec3(1.),pap,.55),tinta); cor=mix(cor,cor*vec3(.93,.42,.40),dano*.8*smoothstep(.17,.0,min(b.x,b.y)+(p1.g-.5)*.12));
 o=vec4(cor,1.);}`;

const CARTOON = COMUM + `
vec3 filme(vec3 x){return clamp(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){ vec3 cor=texture(c,v).rgb; vec4 t=traco(v,1.*res.y/720.);
 cor*=1.-(t.w*.62+.20)*max(t.x,t.y*.4*t.w)*(1.-smoothstep(12.,60.,t.z));
 cor+=texture(brilho,v).rgb*.55; cor=filme(cor*.82); cor=pow(cor,vec3(1./2.2)); float cz=dot(cor,vec3(.3,.59,.11)); cor=mix(vec3(cz),cor,1.16);
 vec2 b=v-.5; cor*=1.-dot(b,b)*.42; cor=mix(cor,vec3(.85,.12,.10),dano*smoothstep(.12,.5,dot(b,b)*1.4)); o=vec4(cor,1.);}`;

export class Revelador {
  constructor(r) {
    this.r = r; this.cam = new T.Camera(); this.cena = new T.Scene(); this.papel = texPapel();
    const mrt = { count: 2, type: T.HalfFloatType, samples: 4 };
    this.alvo = new T.WebGLRenderTarget(8, 8, mrt); this.alvo.depthTexture = new T.DepthTexture(8, 8, T.UnsignedIntType);
    this.b1 = new T.WebGLRenderTarget(8, 8, { type: T.HalfFloatType, depthBuffer: false }); this.b2 = this.b1.clone();
    const u = { c: { value: this.alvo.textures[0] }, n: { value: this.alvo.textures[1] }, d: { value: this.alvo.depthTexture }, papel: { value: this.papel }, brilho: { value: this.b1.texture }, res: { value: new T.Vector2() }, dano: { value: 0 } };
    this.u = u; const f = (fragmentShader, uniforms = u) => new T.ShaderMaterial({ glslVersion: T.GLSL3, vertexShader: VS, fragmentShader, uniforms, depthTest: false, depthWrite: false });
    this.aquarela = f(AQUARELA); this.cartoon = f(CARTOON);
    this.borra = f(`precision highp float;in vec2 v;out vec4 o;uniform sampler2D c;uniform vec2 dir;uniform float corte;void main(){vec3 s=vec3(0.);float t=0.;
for(int i=-6;i<=6;i++){float w=exp(-float(i*i)/14.);vec3 a=texture(c,v+dir*float(i)).rgb;s+=min(max(a-corte,0.),vec3(3.))*w;t+=w;}o=vec4(s/t,1.);}`, { c: { value: null }, dir: { value: new T.Vector2() }, corte: { value: 0 } });
    this.quad = new T.Mesh(new T.PlaneGeometry(2, 2), this.aquarela); this.quad.frustumCulled = false; this.cena.add(this.quad);
  }
  tamanho(w, h) { this.r.setSize(w, h, false); this.alvo.setSize(w, h); this.b1.setSize(w >> 2, h >> 2); this.b2.setSize(w >> 2, h >> 2); this.u.res.value.set(w, h); this.w = w; this.h = h; }
  passa(m, alvo) { this.quad.material = m; this.r.setRenderTarget(alvo); this.r.render(this.cena, this.cam); }
  revela(cena, cam) {
    this.r.setRenderTarget(this.alvo); this.r.render(cena, cam);
    if (U.aq.value > .5) return this.passa(this.aquarela, null);
    const b = this.borra.uniforms; b.c.value = this.alvo.textures[0]; b.corte.value = .95; b.dir.value.set(4 / this.w, 0); this.passa(this.borra, this.b2);
    b.c.value = this.b2.texture; b.corte.value = 0; b.dir.value.set(0, 4 / this.h); this.passa(this.borra, this.b1);
    this.passa(this.cartoon, null);
  }
}
