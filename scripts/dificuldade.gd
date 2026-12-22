class_name Dificuldade
## Dificuldade da CPU no versus (1P x CPU). Escolhida com W/S na tela do palco e salva em user://dificuldade.cfg.
## O modo história não usa isto: lá ela sobe sozinha a cada luta (ModoHistoria.dificuldade).
## Só muda o quanto a CPU PENSA (ataca, reage, tem pressa): dano e vida continuam iguais para os dois lados.

const ARQ := "user://dificuldade.cfg"
const NORMAL := 1
const NIVEIS := [
	{"nome": "FÁCIL", "agressividade": 0.38, "reacao": 0.18, "ritmo": 0.75},
	{"nome": "NORMAL", "agressividade": 0.55, "reacao": 0.42, "ritmo": 1.0},   # os valores padrão do cpu.gd
	{"nome": "DIFÍCIL", "agressividade": 0.74, "reacao": 0.70, "ritmo": 1.4},
]

static var nivel: int = _ler()   # índice em NIVEIS

static func _ler() -> int:
	var c := ConfigFile.new()
	if c.load(ARQ) != OK: return NORMAL
	return clampi(int(c.get_value("cpu", "nivel", NORMAL)), 0, NIVEIS.size() - 1)   # arquivo editado à mão não quebra

## não dá a volta: de DIFÍCIL não pula para FÁCIL. Devolve true se mudou.
static func mudar(d: int) -> bool:
	var novo := clampi(nivel + d, 0, NIVEIS.size() - 1)
	if novo == nivel: return false
	nivel = novo
	var c := ConfigFile.new()
	c.set_value("cpu", "nivel", nivel); c.save(ARQ)
	return true

static func nome() -> String:
	return NIVEIS[nivel]["nome"]

static func aplicar(ia: Node, n := nivel) -> void:
	for k in ["agressividade", "reacao", "ritmo"]: ia.set(k, NIVEIS[n][k])
