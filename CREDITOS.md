# RUINA — créditos
- Personagens: corpos a partir do MakeHuman (dados CC0); armadura, casca e adereços modelados no Blender para este jogo
  e renderizados direto em pixel art (sombreado de desenho calculado por script).
- Movimentos: CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu), uso livre, mais poses-chave feitas à mão.
- Fontes (SIL Open Font License, licenças em assets/fontes): Jersey 10, 15 e 25 (Sarah Cadigan-Fried) e Tiny5 (Stefan Schmidt), com a
  Jersey 10 ajustada para cair certinho nos pixels; letras dos avisos derivadas da Russo One (Jovanny Lemonad).
- Cenário "O Santuário Partido", efeitos, HUD e telas: pixel art gerada por script para este jogo.
- Sons e músicas: compostos e montados por script para este jogo (`tools/sons`), com síntese e material livre:
  - SFX Kit, da Wyzowl (domínio público, CC0): wyzowl.com/sfx-kit
  - Gravações do Sonic Pi (domínio público, CC0), de autores do freesound.org: ani_music, davidworksonline, dio_333, EcoDTR,
    hullum, maqsim, menegass, SoundCollectah e Zajo
  - Instrumentos do MuseScore General, de S. Christian Collins, feito a partir do Fluid (R3), de Frank Wen, e do FluidR3Mono, de
    Michael Cowgill (licença MIT, texto em `assets/som/LICENCA-musescore-general-MIT.txt`)
- Vozes: gravações livres de gente de verdade, cortadas e modificadas para este jogo. Obrigado a:
  - Volonda, martian, AuraVoice, carmsie, dmoran87, Teebee_Deael, Tac_333, ckvoiceover e jawbutch (CC0)
  - Alba MacKenna, "Universal Spurts", F.M.Audio e Beyer Creative, "Henchman #1 Fight Vocalizations" (CC BY 4.0)
  - Equipes do Glest e do MegaGlest, megaglest.org (CC BY-SA 3.0)
  - Wildfire Games, do 0 A.D., www.wildfiregames.com (CC BY-SA 3.0)
  - ala, do OpenClonk, openclonk.org (CC BY 3.0)
- Fogo, corda, bichos, água e outras gravações: Julien Matthey, volivieri, CGEffex, cmusounddesign, Halleck, primeval_polypod,
  dobroide, ala, Ringwaul e Sven2 (CC BY 3.0); /tg/station (CC BY-SA 3.0); qubodup, Sadiquecat e alienistcog (CC0)
- Arquivo por arquivo, com o endereço de cada um e onde toca: `tools/sons/gravacoes/AUTORES.md`
- Engine: Godot 4 (licença MIT).
A pasta `fonte-blender` tem os modelos do Blender e os scripts Python que geram personagens, sprites, efeitos e cenário.

# Licença
Copyright (C) 2026 gpgdevlab

Ruina é um projeto open source, com uma licença para o código e outra para as artes:
- **Código** (`scripts/`, `shaders/`, `scenes/`, `tools/`, `data/alcance_golpes.json`, arquivos do projeto
  e scripts de `fonte-blender/`):
  GNU General Public License, versão 3 ou posterior. Texto completo em `LICENSE`.
- **Artes, sons e história** (`assets/`, menos as fontes, `data/historia.json` e `fonte-blender/modelos/`):
  Creative Commons Atribuição-CompartilhaIgual 4.0 (CC BY-SA 4.0). Texto completo em `LICENSE-ASSETS`.
- **Gravações** (`tools/sons/gravacoes/`): continuam com a licença dos seus autores, listada em `AUTORES.md` na mesma pasta.
- **Fontes** (`assets/fontes/`): continuam com a licença dos seus autores, a SIL Open Font License 1.1.
  Os textos estão na mesma pasta.

Pode usar, estudar, modificar e distribuir, inclusive em projetos comerciais, desde que dê o crédito e
mantenha a sua versão aberta com a mesma licença. O programa é distribuído sem nenhuma garantia.
