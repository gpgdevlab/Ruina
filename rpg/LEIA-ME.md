# RPG no universo de Ruina: teste de estilo

Protótipo para escolher arte e câmera. Não faz parte do jogo de luta: o Godot ignora esta pasta (`.gdignore`).

## Abrir
```
cd rpg && python3 -m http.server 8000
```
Depois abra `http://localhost:8000`. Abrir o `index.html` direto não funciona: o navegador bloqueia módulos e modelos em `file://`.

`?estilo=cartoon` começa no outro estilo.

## O que tem em cada arquivo
| Arquivo | Conteúdo |
|---|---|
| `js/estilo.js` | Os dois estilos: como o material reage à luz e o tratamento final da imagem |
| `js/mundo.js` | A clareira, gerada por código |
| `js/gente.js` | Herói, inimigo e regras da luta |
| `js/main.js` | Entrada (teclado, mouse, toque, controle), câmera e laço do jogo |
| `modelos/` | `heroi` (corpo do Kobar com outras cores, provisório), `vigia` e `colosso`, saídos de `fonte-blender/modelos/` |
| `ferramentas/monta_glb.py` | Converte um `.blend` do Ruina em `.glb` e cria as ações `correr` e `andar` |
| `lib/` | [three.js](https://threejs.org) 0.188.0, licença MIT |

## Converter outro lutador
Precisa do Python com `bpy` 5.3 (`pip install bpy`). Argumentos: modelo, saída, triângulos, papel e ações.
```
python ferramentas/monta_glb.py ../fonte-blender/modelos/kessa.blend modelos/kessa.glb 30000 inimigo idle,walk_fwd,cross,hit_high,knockdown,getup
```
Os arquivos daqui ainda passaram por `npx @gltf-transform/cli quantize` e `resample`, para ficarem menores.
