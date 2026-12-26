extends SceneTree
## Testa a grade de lutadores com teclas simuladas (sai com o número de falhas):
##   godot --headless --path . -s res://tools/teste_escolha.gd
var falhas := 0
var ti: Node

func _init() -> void: _rodar.call_deferred()

func ok(nome: String, certo: bool) -> void:
	print(("ok    " if certo else "FALHA ") + nome)
	if not certo: falhas += 1

func quadros(n: int) -> void:
	for i in n: await process_frame

func tecla(k: Key) -> void:
	for apertada in [true, false]:
		var e := InputEventKey.new(); e.physical_keycode = k; e.keycode = k; e.pressed = apertada
		Input.parse_input_event(e); Input.flush_buffered_events()
		await quadros(2)

func _rodar() -> void:
	change_scene_to_file("res://scenes/titulo.tscn"); await quadros(10)
	ti = current_scene
	var n: int = ti.ORDEM.size()
	await tecla(KEY_D)
	ok("D anda no menu do título", ti.opcao == 1)
	await tecla(KEY_A); await tecla(KEY_A)
	ok("A na primeira opção dá a volta até a última", ti.opcao == ti.MENU.size() - 1)
	await tecla(KEY_D)
	await tecla(KEY_ENTER)
	ok("ENTER em VERSUS abre a escolha", ti.estado == "escolha")
	ti.cursor[0] = 0; ti.cursor[1] = 5
	await tecla(KEY_A)
	ok("A na primeira casa dá a volta até a casa ?", ti.cursor[0] == n and ti.bonecos[0] == null)
	await tecla(KEY_K)
	ok("trocar de roupa na casa ? não faz nada", ti.skin[0] == 0)
	await tecla(KEY_W)
	ok("W sobe para a outra linha, na mesma coluna", ti.cursor[0] == n - ti.COLUNAS)
	var vistos := {}
	for i in n + 1:
		vistos[ti.cursor[0]] = true; await tecla(KEY_D)
	ok("D passa por todas as casas (%d)" % vistos.size(), vistos.size() == n + 1)
	ti.cursor[0] = 0; await tecla(KEY_K)
	ok("soco forte troca a roupa", ti.skin[0] == 1)
	await tecla(KEY_LEFT)
	ok("SETAS colocam o 2P na escolha", ti.p2_entrou and ti.cursor[1] == 5)
	await tecla(KEY_LEFT)
	ok("o 2P anda com as setas", ti.cursor[1] == 4)
	ti.cursor[0] = n; ti._trocar_modelo(0)
	await tecla(KEY_ENTER)
	ok("confirmar na casa ? sorteia um lutador", ti.confirmado[0] and ti.cursor[0] < n and ti.bonecos[0] != null)
	await tecla(KEY_ESCAPE)
	ok("ESC desfaz a confirmação", not ti.confirmado[0] and ti.estado == "escolha")
	await tecla(KEY_ENTER); await tecla(KEY_KP_ENTER)
	await create_timer(1.0).timeout
	ok("os dois confirmados vão para o mapa", ti.estado == "palco" and Personagens.p1 == ti.ORDEM[ti.cursor[0]] and Personagens.p2_humano)
	print("FALHAS ", falhas); load("res://scripts/memoria.gd").fechar(self, falhas)
