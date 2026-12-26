"""A pose, a câmera e a alma de cada lutador. A pose sai de uma animação que ele já tem e que conta quem ele é."""
# id: (ação:quadro, giro, altura da câmera, largura em m, dx, dy, inclinação, ossos girados a mais)
POSE = {
    "cassio":   ("special:10", -40, -4, .72, .00, .004, 0, "upperarm_r:0,0,-50;lowerarm_r:0,0,130"),   # pistola ao lado do rosto, sorriso torto
    "nyra":     ("victory:44", -42, -3, .64, .02, -.02, 0, "neck_01:0,0,-4;head:-6,6,-9"),              # bastão no ombro, provocando
    "thor":     ("intro:26", -40, -12, .86, .02, .02, 0, "neck_01:0,0,-4;head:4,0,-4"),                 # visto de baixo
    "varko":    ("intro:8", -46, 0, .78, .02, .005, 0, "neck_01:-16,0,0;head:-26,0,0"),                 # curvado, espreitando
    "calyx": ("walk_fwd:16", -36, -2, .70, .03, .01, 0, ""),        # ajeitando a máscara
    "grael": ("idle:0", -38, -8, .98, .02, .04, 0, ""),        # punhos acorrentados embaixo do sino
    "ogrum": ("victory:15", -36, -14, 1.02, .05, -.06, 0, ""),   # martelo no ombro, visto de baixo
    "crysse":   ("intro:17", -40, -8, .92, .00, .07, 0, ""),        # lança em pé, olhando de cima
    "quillon": ("victory:27", -44, -3, .88, .03, -.02, 0, ""),    # a reverência, com a chave das costas aparecendo
    "thallow": ("jab:2", -36, 0, .78, .03, .00, 0, ""),           # as duas adagas em volta do sorriso
    "vessra":   ("jab:2", -44, -4, .74, .03, -.03, 0, ""),          # adaga em pé junto do rosto
    "iskra":    ("intro:36", -42, 0, .78, .05, -.03, 0, ""),        # ouvindo as vozes no cajado
    "tisne":    ("special:11", -38, -4, .90, .00, .04, 0, ""),      # manchas soltas, punhos prontos
    "roma":     ("victory:19", -40, -8, .98, .03, .04, 0, ""),      # manopla no peito: a legião
    "limiar":   ("idle:0", -36, -5, 1.05, .03, .06, 0, ""),         # palma aberta: a porta
    "kessa":    ("special:5", -38, -2, .80, .04, .02, 0, ""),       # gancho armado
    "sael":     ("victory:45", -40, -3, .74, .04, .00, 0, ""),     # faca na altura dos olhos
    "solennar": ("idle:0", -36, -12, .86, .03, .04, 0, ""),        # visto de baixo, a coroa inteira
    "hexagor": ("idle:0", -36, -12, 1.20, .07, .00, 0, ""),      # espada cruzada na frente
    "hexagor_enxame": ("idle:0", -36, -12, 1.40, .07, .10, 0, ""), "hexagor_hidra": ("idle:0", -36, -12, 1.40, .07, .10, 0, ""),      # chifre e asas altos: câmera mais longe
    "hexagor_mare": ("idle:0", -36, -12, 1.30, .07, .05, 0, ""),
    "morrowen": ("special:11", -38, -4, .84, .03, .06, 0, ""),    # galhada na frente, cogumelos no ombro
    "odrane":   ("idle:0", -38, -6, 1.02, .07, .00, 0, ""),        # arpão em pé ao lado do escafandro
    "vaelor":   ("idle:0", -38, -8, 1.00, .08, -.02, 0, ""),       # espada de fogo
    "vespera":  ("victory:43", -38, -4, 1.00, -.04, .05, 0, "upperarm_l:0,0,-62;lowerarm_l:0,0,30"),      # asa aberta atrás, a mão chamando
    "ysolde":   ("idle:0", -38, -6, .84, .03, .00, 0, ""),         # a runa do punho na frente: o juramento
    "kobar":    ("kick_round:5", -40, -6, 1.02, .05, .055, 0, ""),        # as duas mãos na lança em pé, a lâmina com o vinco aceso ao lado do rosto
    "zahrak":   ("idle:0", -38, -4, .98, .05, .04, 0, ""),        # a lâmina curta erguida ao lado da máscara do sol cortado
    "aster":    ("idle:0", -38, -5, .96, .05, .05, 0, "anel_b:-60,0,0"),        # a máscara lisa dentro dos anéis, a meia-lua em pé na frente
    "tilde":    ("special:7", -34, -5, .98, .05, .05, 0, ""),        # o traço acabando de sair da mão, a outra solta atrás
    "cambara":  ("idle:0", -36, -5, 1.12, .00, .05, 0, ""),        # a flor aberta atrás do elmo, os punhos na guarda
    "vigia":    ("idle:0", -38, -10, .98, .05, .04, 0, ""),        # visto de baixo, o anel atrás do capuz vazio
    "colosso":  ("idle:0", -38, -10, 1.10, .05, .06, 0, ""),       # visto de baixo, a lanterna da cabeça entre os ombros
    "porteiro": ("victory:10", -30, -6, 1.0, .05, .04, 0, ""),       # o rosto é o arco: quase de frente, com a chave fora
    "peregrino": ("idle:0", -38, -8, .98, .05, .04, 0, ""),       # a ampulheta parada ao lado do chapéu
    "ilvar":    ("special:5", -40, -4, .98, .05, .04, 0, ""),        # o braço do arco esticado, a lâmina em pé na frente da máscara
}
CORTE = {"cassio": (116, 150, .07), "thor": (116, 146, .07)}      # por onde o golpe do logo corta o desenho: (x, y, inclinação)
# na tela de fim o lutador fica da cor do céu; só isto guarda a cor própria
ALMA = {
    "cassio": ("brasa", "iris", "arma", "cobre"), "nyra": ("iris", "raio", "coral", "concha", "concha_e"), "thor": ("iris", "raio", "ouro", "bronze"), "varko": ("iris", "brasa", "lona"),
    "calyx": ("iris", "elixir", "vidro"), "grael": ("espectro",), "ogrum": ("olho",), "crysse": ("geada", "cristal", "gelo"), "quillon": ("veludo", "rubi"), "thallow": ("brasa", "prata"),
    "vessra": ("iris", "osso"), "iskra": ("iris", "sangue"), "tisne": (), "roma": ("iris", "crista"), "limiar": (), "kobar": ("iris", "jaqueta", "dobra"), "ilvar": ("olho", "osso", "fita", "fita_m", "fita_p"), "zahrak": ("faixa", "bronze_c", "zinabre"), "aster": ("latao", "luz", "coral"), "tilde": ("tinta", "acafrao", "creme"), "cambara": ("coral", "nervura"), "vigia": ("luz", "ouro"), "colosso": ("luz", "faixa"), "peregrino": ("olho", "areia"), "porteiro": ("ceu", "ceu_c", "nuvem"), "kessa": ("iris",), "sael": ("iris", "lenco", "agua", "fogo"),
    "solennar": ("idle:0", -36, -12, .86, .03, .04, 0, ""),        # visto de baixo, a coroa inteira
}
COR = {      # as cores saem da paleta do sprite (modelagem/pxchar_*.py); aqui só o que é textura: um nome da paleta para cada tom, do escuro ao claro
    "grael": {"bronze": ("patina", "bronze")}, "ogrum": {"pedra": ("basalto",)}, "vespera": {"asa": ("asa_indigo", "asa_rosa", "asa_creme")},
}
# peças do modelo antigo, que a skin precisa saber qual rampa usa (o sprite resolve isso em classify)
COR_ANTIGA = {"ysolde": {"gibao": ("tecido",)}, "morrowen": {"adereco": ("casca", "folha_c")}, "grael": {"latao": ("bronze",)}, "odrane": {"vigia": ("vidro",)}}
# na tela de fim a skin também guarda a cor destas peças, senão ficaria igual à roupa normal
ALMA_SKIN = {
    ("ysolde", "futurista"): ("penacho", "ouro", "ouro_n"), ("ysolde", "vitral"): ("penacho", "aco_c"), ("morrowen", "futurista"): ("adereco", "cogumelo"), ("morrowen", "lua_fria"): ("adereco", "cogumelo"),
    ("calyx", "futurista"): ("cabelo",), ("ogrum", "futurista"): ("ferro", "coluna"), ("ogrum", "marmore"): ("ferro",), ("crysse", "futurista"): ("mascara_n",), ("crysse", "degelo"): ("flor", "flor_c", "folha", "boca"), ("crysse", "antes"): ("iris", "bordado", "pelo_c", "boca"),
    ("quillon", "futurista"): ("engrenagem", "engrenagem_n"), ("thallow", "futurista"): ("porcelana",), ("thallow", "tesouro"): ("porcelana",), ("odrane", "futurista"): ("coral", "alga"), ("odrane", "fossa"): ("coral", "alga"),
    ("vessra", "futurista"): ("lenco",), ("vessra", "noite_dunas"): ("lenco",), ("varko", "futurista"): ("pano", "forro"), ("varko", "propria"): ("pano", "forro"), ("sael", "futurista"): ("la",), ("sael", "propria"): ("agua",),
    ("cassio", "futurista"): ("gravata", "forro"), ("cassio", "propria"): ("gravata", "forro"), ("thor", "futurista"): ("barra",), ("thor", "propria"): ("cabelo", "barba", "sobrancelha"),
    ("kobar", "futurista"): ("jaqueta_e",), ("kobar", "pescador"): ("corda",), ("kobar", "manto"): ("linha", "lamina"), ("kobar", "gelo"): ("lamina", "lente"), ("ilvar", "verao"): ("tinta", "folha", "palha_c"), ("ilvar", "amanha"): ("remendo",), ("zahrak", "cheia"): ("veste", "onda", "escuro"), ("zahrak", "seco"): ("barba", "trapo_c"), ("aster", "papel"): ("risco",), ("aster", "ceu"): ("estrela", "noite_c"), ("tilde", "neon"): ("neon_m", "neon_c"), ("tilde", "jovem"): ("tinta", "coral", "verde", "creme"), ("cambara", "noite"): ("lume",), ("cambara", "chapa"): ("brasa", "ferrugem"),
}
# quem é feito de um material só não tem detalhe para guardar: a cor da skin entra misturada com a do céu
BANHO = {
    ("tisne", "futurista"): ("mancha", "bruma"), ("tisne", "propria"): ("mancha", "bruma"), ("limiar", "futurista"): ("ouro", "velho"), ("limiar", "propria"): ("ouro", "velho"),
    ("grael", "futurista"): ("bronze",), ("grael", "trovao"): ("bronze",), ("ogrum", "marmore"): ("pedra",), ("ogrum", "futurista"): ("pedra",), ("vespera", "aurora"): ("asa",), ("vespera", "futurista"): ("asa",),
}
def P3(*p): return [(x - 3, y - 3) for x, y in p]
BARBA_RALA = {"cassio": P3((116, 82), (120, 82), (122, 89), (126, 95), (133, 99), (139, 98), (146, 95), (153, 93), (163, 92), (164, 120), (118, 120), (117, 100))}      # barba por fazer é sombra na pele: costeleta, mandíbula, queixo e bigode
BOCA = (70, 22, 46); PELE = (140, 74, 98); COVA = (112, 52, 80)
RETOQUE = {      # acabamento à mão, em pixels do desenho
    "cassio": [(PELE, P3((162, 93), (162, 101))), (PELE, P3((161, 94), (161, 101))), (BOCA, P3((137, 97), (139, 100), (143, 102), (150, 102), (161, 101))), (BOCA, P3((154, 90), (156, 91)))],
    "nyra": [(PELE, P3((156, 94), (156, 95))), (BOCA, P3((142, 95), (144, 97), (147, 98), (152, 98), (157, 97))), (COVA, P3((140, 93), (139, 96))), (BOCA, P3((157, 90), (159, 90)))],
}
