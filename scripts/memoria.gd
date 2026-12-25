extends RefCounted
class_name Memoria
## Uma folha aberta ocupa de 15 a 60 MB de vídeo com as roupas e a luz; as dos 24 lutadores juntas passam de 1 GB.
## Por isso só fica guardado quem está em uso: a luta guarda os dois, o menu guarda quem está perto do cursor.

static var _tarefas := {}   # id -> [Thread, lista de texturas lidas] (leitura em segundo plano).
# Thread própria e não WorkerThreadPool: lá dentro cada load() abre outra tarefa do Godot, que não dá para esperar ao fechar o jogo

## esquece tudo que for de outros lutadores. ids = ["THOR", "NYRA"]. Quem ainda estiver na tela só some quando sair dela.
## vestidos: só destes ficam também as roupas (sem dizer = de todos os ids)
static func manter_so(ids: Array, vestidos = null) -> void:
	for guarda: Dictionary in [Sprites._cache, Skins._paginas, LuzPropria._mapas, LuzPropria._armas, FolhaEsp._guarda]:
		for k: String in guarda.keys():
			var i := k.find("/assets/")
			if i < 0: continue
			var de := k.substr(i + 8).get_slice("/", 0).to_upper(); var roupa := "#" in k or "/skins/" in k
			if de not in (vestidos if roupa and vestidos != null else ids): guarda.erase(k)
	for id: String in _tarefas.keys():   # leitura que terminou e ninguém veio buscar
		if not _tarefas[id][0].is_alive(): _tarefas[id][0].wait_to_finish(); _tarefas.erase(id)

static var _fechando := false

## Fecha o jogo. Sair no meio de uma leitura derruba o programa, então nenhuma começa mais e a que está em andamento para na página em que está.
## Espera quadro a quadro, sem bloquear: a leitura precisa da linha principal para entregar a textura, e as duas ficariam uma esperando a outra
static func fechar(arvore: SceneTree, codigo := 0) -> void:
	_fechando = true
	for id: String in _tarefas.keys():
		while _tarefas[id][0].is_alive(): await arvore.process_frame
		_tarefas[id][0].wait_to_finish()
	_tarefas.clear(); arvore.quit(codigo)

static func guardadas() -> int: return Sprites._cache.size()

## começa a ler do disco as páginas de um lutador sem travar a tela; Sprites.carregar() depois só junta. Devolve true quando já está guardado
static func adiantar(id: String, caminho: String) -> bool:
	if Sprites._cache.has(caminho): return true
	if _fechando: return false
	if not _tarefas.has(id):
		var lidas := []; var linha := Thread.new()
		_tarefas[id] = [linha, lidas]
		linha.start(func() -> void:
			lidas.append(load(caminho))
			for pasta in ["/", "/luz/"]:
				for n in 9:
					var p := "%s%s%s_%d.png" % [caminho.get_base_dir(), pasta, caminho.get_file().get_basename(), n]
					if _fechando or not ResourceLoader.exists(p): break
					lidas.append(load(p)))
	elif not _tarefas[id][0].is_alive():
		Sprites.carregar(caminho)
		_tarefas[id][0].wait_to_finish(); _tarefas.erase(id)
		return true
	return false
