extends RefCounted
class_name Memoria
## Uma folha aberta ocupa de 15 a 60 MB de vídeo com as roupas e a luz; as dos 24 lutadores juntas passam de 1 GB.
## Por isso só fica guardado quem está em uso: a luta guarda os dois, o menu guarda quem está perto do cursor.

static var _tarefas := {}   # id -> [tarefa, lista de texturas lidas] (leitura em segundo plano)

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
		if WorkerThreadPool.is_task_completed(_tarefas[id][0]):
			WorkerThreadPool.wait_for_task_completion(_tarefas[id][0]); _tarefas.erase(id)

## espera a leitura em andamento: sair do jogo no meio dela soltaria texturas depois de o desenho já ter fechado
static func esperar_leitura() -> void:
	for id: String in _tarefas: WorkerThreadPool.wait_for_task_completion(_tarefas[id][0])
	_tarefas.clear()

static func guardadas() -> int: return Sprites._cache.size()

## começa a ler do disco as páginas de um lutador sem travar a tela; Sprites.carregar() depois só junta. Devolve true quando já está guardado
static func adiantar(id: String, caminho: String) -> bool:
	if Sprites._cache.has(caminho): return true
	if not _tarefas.has(id):
		var lidas := []
		_tarefas[id] = [WorkerThreadPool.add_task(func() -> void:
			lidas.append(load(caminho))
			for pasta in ["/", "/luz/"]:
				for n in 9:
					var p := "%s%s%s_%d.png" % [caminho.get_base_dir(), pasta, caminho.get_file().get_basename(), n]
					if not ResourceLoader.exists(p): break
					lidas.append(load(p))), lidas]
	elif WorkerThreadPool.is_task_completed(_tarefas[id][0]):
		Sprites.carregar(caminho)
		WorkerThreadPool.wait_for_task_completion(_tarefas[id][0]); _tarefas.erase(id)
		return true
	return false
