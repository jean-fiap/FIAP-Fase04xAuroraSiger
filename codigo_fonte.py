"""
SIGIC - Sistema Inteligente de Gerenciamento da Infraestrutura da Colônia
Missão Aurora Siger | Fase 4 | FIAP | Grupo 38

A base marciana é representada como um GRAFO: os módulos são os vértices e as
conexões (cabo de energia + enlace de dados) são as arestas, com pesos.

O sistema permite: visualizar a rede, consultar módulos, calcular caminhos
mínimos (Dijkstra), explorar a rede (BFS e DFS), detectar conexões críticas,
analisar a eficiência da distribuição de energia, simular situações
operacionais e aplicar um modelo matemático com otimização.

Execução: python3 codigo_fonte.py
Não usa nenhuma biblioteca: apenas recursos básicos do Python.
"""

# =============================================================================
# 1. DADOS DA INFRAESTRUTURA
# =============================================================================

# TUPLAS: informações fixas de cada módulo (nome, função, posição em metros).
# Esses dados não mudam durante a operação, por isso ficam em tuplas.
INFO_FIXA = {
    "ENE": ("Armazenamento de Energia", "armazena a energia produzida pela base", (0, 0)),
    "CTR": ("Centro de Controle", "monitora e gerencia as operações da colônia", (40, 20)),
    "OXI": ("Produção de Oxigênio", "gera e distribui oxigênio para a base", (20, -50)),
    "HAB": ("Habitação", "acomoda a tripulação e dá suporte básico à vida", (80, -10)),
    "MED": ("Suporte Médico", "atendimento médico e monitoramento de saúde", (115, 5)),
    "AGR": ("Agricultura", "produz alimentos para a colônia", (70, -65)),
    "LAB": ("Laboratório Científico", "pesquisa materiais e condições marcianas", (130, -90)),
    "COM": ("Comunicação", "troca de dados entre módulos e com a Terra", (45, 75)),
}

# DICIONÁRIO: dados operacionais de cada módulo, acessados pela sigla (chave).
# prioridade: 1 = essencial à sobrevivência ... 4 = pode ser desligado primeiro.
ESTADO = {
    "ENE": {"consumo_kw": 2.0,  "prioridade": 1, "capacidade": 800, "unidade": "kWh de energia",
            "comunicacao_h": 60,  "status": "ativo"},
    "CTR": {"consumo_kw": 5.0,  "prioridade": 2, "capacidade": 30,  "unidade": "kWh de reserva",
            "comunicacao_h": 120, "status": "ativo"},
    "OXI": {"consumo_kw": 14.0, "prioridade": 1, "capacidade": 120, "unidade": "kg de oxigênio",
            "comunicacao_h": 30,  "status": "ativo"},
    "HAB": {"consumo_kw": 10.0, "prioridade": 1, "capacidade": 40,  "unidade": "kWh de reserva",
            "comunicacao_h": 20,  "status": "ativo"},
    "MED": {"consumo_kw": 6.0,  "prioridade": 2, "capacidade": 20,  "unidade": "kWh de reserva",
            "comunicacao_h": 15,  "status": "ativo"},
    "AGR": {"consumo_kw": 12.0, "prioridade": 3, "capacidade": 500, "unidade": "kg de alimentos",
            "comunicacao_h": 10,  "status": "ativo"},
    "LAB": {"consumo_kw": 9.0,  "prioridade": 4, "capacidade": 50,  "unidade": "amostras",
            "comunicacao_h": 12,  "status": "em manutenção"},
    "COM": {"consumo_kw": 4.0,  "prioridade": 3, "capacidade": 10,  "unidade": "kWh de reserva",
            "comunicacao_h": 200, "status": "em alerta"},
}

# LISTA de tuplas: cada conexão é (módulo A, módulo B, distância em metros,
# tempo de transmissão de dados em milissegundos). A rede é não direcionada.
CONEXOES = [
    ("ENE", "CTR", 45, 2), ("ENE", "OXI", 54, 3), ("ENE", "HAB", 81, 9),
    ("CTR", "HAB", 50, 2), ("CTR", "COM", 55, 1), ("CTR", "MED", 76, 8),
    ("HAB", "MED", 38, 2), ("HAB", "AGR", 56, 6), ("OXI", "AGR", 52, 3),
    ("OXI", "HAB", 72, 4), ("AGR", "LAB", 65, 5),
]

# Conexões propostas para a expansão organizada da colônia (opção 7 do menu).
EXPANSAO_PROPOSTA = [("LAB", "MED", 96, 4), ("COM", "HAB", 92, 5)]

ORIGEM_ENERGIA = "ENE"

# Parâmetros elétricos do modelo matemático (valores simulados)
TENSAO_V = 400.0            # tensão do barramento de distribuição
RESISTIVIDADE = 1.68e-8     # resistividade do cobre (ohm x metro)
SECAO_MM2 = 16.0            # seção atual dos cabos (mm²)
HORIZONTE_H = 43800.0       # horizonte de análise: 5 anos em horas
CUSTO_CABO_WH_M3 = 2.0e9    # custo energético de cada m³ de cabo levado a Marte

PESO_DISTANCIA = 2          # posição da distância na tupla da conexão
PESO_TEMPO = 3              # posição do tempo de transmissão na tupla


# =============================================================================
# 2. REPRESENTAÇÃO DO GRAFO
# =============================================================================

def lista_de_siglas():
    """LISTA com as siglas dos módulos, na ordem de cadastro."""
    return list(INFO_FIXA.keys())


def construir_lista_adjacencia(siglas, conexoes):
    """Lista de adjacência: dicionário {módulo: [(vizinho, distância, tempo)]}.
    Boa para percorrer a rede, porque guarda só as conexões que existem."""
    adjacencia = {}
    for sigla in siglas:
        adjacencia[sigla] = []
    for a, b, distancia, tempo in conexoes:
        if a in adjacencia and b in adjacencia:
            adjacencia[a].append((b, distancia, tempo))
            adjacencia[b].append((a, distancia, tempo))
    return adjacencia


def construir_matriz_adjacencia(siglas, conexoes):
    """MATRIZ de adjacência: matriz[i][j] = distância entre os módulos i e j
    (0 quando não há conexão). Boa para consultar se dois módulos se ligam."""
    n = len(siglas)
    matriz = []
    for i in range(n):
        matriz.append([0] * n)
    for a, b, distancia, tempo in conexoes:
        i, j = siglas.index(a), siglas.index(b)
        matriz[i][j] = distancia
        matriz[j][i] = distancia
    return matriz


# =============================================================================
# 3. ALGORITMOS DE REDES
# =============================================================================

def bfs(adjacencia, origem):
    """Busca em largura: visita a rede por camadas a partir da origem.
    Devolve a ordem de visita, o nível (número de saltos) e o pai de cada módulo."""
    ordem = [origem]
    nivel = {origem: 0}
    pai = {origem: None}
    posicao = 0                       # a lista 'ordem' funciona como fila
    while posicao < len(ordem):
        atual = ordem[posicao]
        posicao += 1
        for vizinho, distancia, tempo in adjacencia[atual]:
            if vizinho not in nivel:
                nivel[vizinho] = nivel[atual] + 1
                pai[vizinho] = atual
                ordem.append(vizinho)
    return ordem, nivel, pai


def dfs(adjacencia, atual, visitados=None):
    """Busca em profundidade (recursiva): segue um caminho até o fim antes de
    voltar. Devolve a lista de módulos alcançados, na ordem de visita."""
    if visitados is None:
        visitados = []
    visitados.append(atual)
    for vizinho, distancia, tempo in adjacencia[atual]:
        if vizinho not in visitados:
            dfs(adjacencia, vizinho, visitados)
    return visitados


def dijkstra(adjacencia, origem, peso=PESO_DISTANCIA):
    """Algoritmo de Dijkstra: menor custo da origem até todos os módulos.
    'peso' escolhe o critério: distância (m) ou tempo de transmissão (ms).
    Devolve dois dicionários: custo mínimo e módulo anterior no caminho."""
    infinito = float("inf")
    custo = {}
    anterior = {}
    for sigla in adjacencia:
        custo[sigla] = infinito
        anterior[sigla] = None
    custo[origem] = 0
    pendentes = list(adjacencia.keys())
    while pendentes:
        # escolhe o módulo pendente com menor custo conhecido
        atual = pendentes[0]
        for sigla in pendentes:
            if custo[sigla] < custo[atual]:
                atual = sigla
        if custo[atual] == infinito:
            break                     # os restantes são inalcançáveis
        pendentes.remove(atual)
        for aresta in adjacencia[atual]:
            vizinho = aresta[0]
            valor = aresta[peso - 1]  # aresta = (vizinho, distância, tempo)
            if custo[atual] + valor < custo[vizinho]:
                custo[vizinho] = custo[atual] + valor
                anterior[vizinho] = atual
    return custo, anterior


def reconstruir_caminho(anterior, destino):
    """Monta o caminho da origem até o destino seguindo os 'anteriores'."""
    caminho = []
    atual = destino
    while atual is not None:
        caminho.insert(0, atual)
        atual = anterior[atual]
    return caminho


def rede_conectada(siglas, conexoes):
    """A rede é conectada se a DFS alcança todos os módulos."""
    if not siglas:
        return True
    adjacencia = construir_lista_adjacencia(siglas, conexoes)
    return len(dfs(adjacencia, siglas[0])) == len(siglas)


def conexoes_criticas(siglas, conexoes):
    """Conexão crítica (ponte): se for removida, a rede se divide.
    Método: retirar uma conexão por vez e testar a conectividade com DFS."""
    criticas = []
    for conexao in conexoes:
        restantes = [c for c in conexoes if c != conexao]
        if not rede_conectada(siglas, restantes):
            criticas.append(conexao)
    return criticas


def modulos_criticos(siglas, conexoes):
    """Módulo crítico (ponto de articulação): se sair de operação, separa os
    demais. Método: retirar um módulo por vez e testar a conectividade."""
    criticos = []
    for sigla in siglas:
        outros = [s for s in siglas if s != sigla]
        restantes = [c for c in conexoes if sigla not in (c[0], c[1])]
        if not rede_conectada(outros, restantes):
            criticos.append(sigla)
    return criticos


def ordenar_por_prioridade(siglas):
    """Ordenação por inserção: prioridade 1 primeiro; em caso de empate,
    o módulo de menor consumo vem antes."""
    itens = siglas[:]
    for i in range(1, len(itens)):
        atual = itens[i]
        chave = (ESTADO[atual]["prioridade"], ESTADO[atual]["consumo_kw"])
        j = i - 1
        while j >= 0 and (ESTADO[itens[j]]["prioridade"], ESTADO[itens[j]]["consumo_kw"]) > chave:
            itens[j + 1] = itens[j]
            j -= 1
        itens[j + 1] = atual
    return itens


# =============================================================================
# 4. MODELAGEM MATEMÁTICA E OTIMIZAÇÃO
# =============================================================================
# Fenômeno: perda de energia nos cabos (efeito Joule).
#   corrente:      I = P / V
#   resistência:   R = rho * 2L / A        (2L: condutor de ida e de volta)
#   perda:         Pperda = R * I²  =  rho * 2L * P² / (A * V²)

def corrente_a(potencia_kw):
    return potencia_kw * 1000.0 / TENSAO_V


def perda_w(distancia_m, potencia_kw, secao_mm2=SECAO_MM2):
    """Potência perdida (W) ao entregar 'potencia_kw' por 'distancia_m' de cabo."""
    resistencia = RESISTIVIDADE * 2 * distancia_m / (secao_mm2 * 1e-6)
    return resistencia * corrente_a(potencia_kw) ** 2


def energia_total_kwh(secao_mm2, distancia_m, potencia_kw):
    """Função a minimizar: E(A) = energia investida no cabo + energia perdida
    no horizonte de análise. Cabo mais grosso perde menos, mas custa mais."""
    volume_m3 = secao_mm2 * 1e-6 * 2 * distancia_m
    energia_cabo = CUSTO_CABO_WH_M3 * volume_m3 / 1000.0
    energia_perdida = perda_w(distancia_m, potencia_kw, secao_mm2) * HORIZONTE_H / 1000.0
    return energia_cabo + energia_perdida


def secao_otima_mm2(potencia_kw):
    """Seção ótima pelo cálculo diferencial.
    E(A) = c*2L*A + rho*2L*I²*T/A   ->   E'(A) = 2L*(c - rho*I²*T/A²)
    E'(A) = 0   ->   A* = I * raiz(rho*T/c).  Como E''(A) > 0, é um mínimo."""
    area_m2 = corrente_a(potencia_kw) * (RESISTIVIDADE * HORIZONTE_H / CUSTO_CABO_WH_M3) ** 0.5
    return area_m2 * 1e6


def secao_otima_numerica(distancia_m, potencia_kw):
    """Confere o resultado analítico testando seções de 1,0 a 100,0 mm²."""
    melhor, menor_energia = None, None
    decimos = 10
    while decimos <= 1000:
        secao = decimos / 10.0
        energia = energia_total_kwh(secao, distancia_m, potencia_kw)
        if menor_energia is None or energia < menor_energia:
            melhor, menor_energia = secao, energia
        decimos += 1
    return melhor


# =============================================================================
# 5. FUNÇÕES DE APOIO À INTERFACE
# =============================================================================

def titulo(texto):
    print("\n" + "=" * 72)
    print(" " + texto)
    print("=" * 72)


def nome(sigla):
    return INFO_FIXA[sigla][0]


def texto_caminho(caminho):
    return " -> ".join(caminho)


def texto_conexao(conexao):
    return f"{conexao[0]} <-> {conexao[1]} ({conexao[2]} m, {conexao[3]} ms)"


def ler(mensagem, padrao=""):
    """Lê uma resposta do usuário. Enter vazio devolve o valor padrão."""
    try:
        resposta = input(mensagem).strip()
    except EOFError:
        return padrao
    return resposta if resposta != "" else padrao


def escolher_modulo(mensagem, padrao):
    """Pede uma sigla de módulo e repete até receber uma válida."""
    siglas = lista_de_siglas()
    while True:
        resposta = ler(f"{mensagem} [{padrao}]: ", padrao).upper()
        if resposta in siglas:
            return resposta
        print("  Sigla inválida. Opções: " + ", ".join(siglas))
        if resposta == padrao:
            return padrao


# =============================================================================
# 6. FUNCIONALIDADES DO MENU
# =============================================================================

def visualizar_rede(conexoes=None):
    if conexoes is None:
        conexoes = CONEXOES
    siglas = lista_de_siglas()
    titulo("1. REDE DA COLÔNIA")
    print(f"Módulos (vértices): {len(siglas)} | Conexões (arestas): {len(conexoes)}\n")
    print("Módulos:")
    for sigla in siglas:
        e = ESTADO[sigla]
        print(f"  {sigla}  {nome(sigla):<25} prioridade {e['prioridade']} | "
              f"{e['consumo_kw']:>4.1f} kW | {e['status']}")
    print("\nLista de adjacência (vizinho: distância em metros):")
    adjacencia = construir_lista_adjacencia(siglas, conexoes)
    for sigla in siglas:
        vizinhos = ", ".join(f"{v}: {d}" for v, d, t in adjacencia[sigla])
        print(f"  {sigla} -> {vizinhos}")
    print("\nMatriz de adjacência (distância em metros; 0 = sem conexão):")
    matriz = construir_matriz_adjacencia(siglas, conexoes)
    print("       " + "".join(f"{s:>5}" for s in siglas))
    for i in range(len(siglas)):
        print(f"  {siglas[i]:<5}" + "".join(f"{valor:>5}" for valor in matriz[i]))


def consultar_modulo(sigla):
    titulo(f"2. CONSULTA DE MÓDULO: {sigla}")
    nome_modulo, funcao, posicao = INFO_FIXA[sigla]     # desempacota a tupla
    e = ESTADO[sigla]
    print(f"Nome:                {nome_modulo}")
    print(f"Função:              {funcao}")
    print(f"Posição na base:     x = {posicao[0]} m, y = {posicao[1]} m")
    print(f"Consumo energético:  {e['consumo_kw']} kW")
    print(f"Prioridade:          {e['prioridade']} (1 = essencial à sobrevivência)")
    print(f"Armazenamento:       {e['capacidade']} {e['unidade']}")
    print(f"Comunicação:         {e['comunicacao_h']} mensagens por hora")
    print(f"Status operacional:  {e['status']}")
    adjacencia = construir_lista_adjacencia(lista_de_siglas(), CONEXOES)
    print("Conexões diretas:")
    for vizinho, distancia, tempo in adjacencia[sigla]:
        print(f"  {vizinho} ({nome(vizinho)}): {distancia} m, {tempo} ms")
    if sigla != ORIGEM_ENERGIA:
        custo, anterior = dijkstra(adjacencia, ORIGEM_ENERGIA)
        caminho = reconstruir_caminho(anterior, sigla)
        print(f"Rota de energia:     {texto_caminho(caminho)} ({custo[sigla]} m)")


def caminho_minimo(origem, destino):
    titulo(f"3. CAMINHO MÍNIMO: {origem} -> {destino}")
    adjacencia = construir_lista_adjacencia(lista_de_siglas(), CONEXOES)
    print(f"De {nome(origem)} para {nome(destino)}\n")

    custo, anterior = dijkstra(adjacencia, origem, PESO_DISTANCIA)
    caminho = reconstruir_caminho(anterior, destino)
    potencia = ESTADO[destino]["consumo_kw"]
    perda = perda_w(custo[destino], potencia)
    print(f"Menor distância (Dijkstra):  {texto_caminho(caminho)}")
    print(f"   {custo[destino]} m de cabo | perda de {perda:.0f} W ao entregar "
          f"{potencia} kW ({perda / (potencia * 10):.2f}%)")

    custo_t, anterior_t = dijkstra(adjacencia, origem, PESO_TEMPO)
    print(f"Menor tempo de dados (Dijkstra):  "
          f"{texto_caminho(reconstruir_caminho(anterior_t, destino))}")
    print(f"   {custo_t[destino]} ms de transmissão")

    ordem, nivel, pai = bfs(adjacencia, origem)
    print(f"Menos saltos (BFS):  {texto_caminho(reconstruir_caminho(pai, destino))}")
    print(f"   {nivel[destino]} conexões percorridas")


def explorar_rede(origem):
    titulo(f"4. EXPLORAÇÃO DA REDE A PARTIR DE {origem}")
    siglas = lista_de_siglas()
    adjacencia = construir_lista_adjacencia(siglas, CONEXOES)
    ordem, nivel, pai = bfs(adjacencia, origem)
    print("BFS (busca em largura), por camadas:")
    maior = 0
    for sigla in ordem:
        if nivel[sigla] > maior:
            maior = nivel[sigla]
    for n in range(maior + 1):
        camada = [s for s in ordem if nivel[s] == n]
        print(f"  {n} salto(s): " + ", ".join(camada))
    print("\nDFS (busca em profundidade), ordem de visita:")
    print("  " + texto_caminho(dfs(adjacencia, origem)))
    alcancados = len(ordem)
    print(f"\nMódulos alcançados: {alcancados} de {len(siglas)} -> rede "
          + ("CONECTADA" if alcancados == len(siglas) else "DIVIDIDA"))


def analisar_pontos_criticos(conexoes=None, mostrar_titulo=True):
    if conexoes is None:
        conexoes = CONEXOES
    siglas = lista_de_siglas()
    if mostrar_titulo:
        titulo("5. CONEXÕES E MÓDULOS CRÍTICOS")
    pontes = conexoes_criticas(siglas, conexoes)
    print(f"Conexões críticas (sem rota alternativa): {len(pontes)}")
    for conexao in pontes:
        print(f"  {texto_conexao(conexao)}")
    articulacoes = modulos_criticos(siglas, conexoes)
    print(f"Módulos críticos (se pararem, isolam outros): {len(articulacoes)}")
    for sigla in articulacoes:
        print(f"  {sigla} ({nome(sigla)})")
    if not pontes and not articulacoes:
        print("  Nenhum ponto único de falha: toda conexão tem rota alternativa.")
    return pontes, articulacoes


def analisar_distribuicao(conexoes=None, mostrar_titulo=True):
    """Eficiência operacional: rota, distância e perda para abastecer cada módulo."""
    if conexoes is None:
        conexoes = CONEXOES
    siglas = lista_de_siglas()
    if mostrar_titulo:
        titulo("6. DISTRIBUIÇÃO DE ENERGIA E EFICIÊNCIA DA REDE")
    adjacencia = construir_lista_adjacencia(siglas, conexoes)
    custo, anterior = dijkstra(adjacencia, ORIGEM_ENERGIA)
    print(f"Origem: {ORIGEM_ENERGIA} ({nome(ORIGEM_ENERGIA)}) | cabos de {SECAO_MM2:.0f} mm² | "
          f"{TENSAO_V:.0f} V\n")
    print(f"  {'Módulo':<7}{'Rota de menor distância':<26}{'Dist.':>7}{'Carga':>9}{'Perda':>9}{'Perda %':>9}")
    total_carga, total_perda = 0.0, 0.0
    for sigla in siglas:
        if sigla == ORIGEM_ENERGIA:
            continue
        if custo[sigla] == float("inf"):
            print(f"  {sigla:<7}SEM ROTA: módulo isolado da fonte de energia")
            continue
        potencia = ESTADO[sigla]["consumo_kw"]
        perda = perda_w(custo[sigla], potencia)
        total_carga += potencia * 1000
        total_perda += perda
        rota = texto_caminho(reconstruir_caminho(anterior, sigla))
        print(f"  {sigla:<7}{rota:<26}{custo[sigla]:>5} m{potencia:>6.1f} kW{perda:>7.0f} W"
              f"{perda / (potencia * 10):>8.2f}%")
    eficiencia = 100 * total_carga / (total_carga + total_perda) if total_carga else 0.0
    print(f"\nCarga entregue: {total_carga / 1000:.1f} kW | perda total: {total_perda:.0f} W | "
          f"eficiência da rede: {eficiencia:.2f}%")
    print("Simplificação: cada entrega é calculada separadamente, sem somar correntes")
    print("nos trechos compartilhados.")
    return total_perda


def simular_falha(conexao):
    titulo(f"7a. SIMULAÇÃO: FALHA NA CONEXÃO {conexao[0]} <-> {conexao[1]}")
    siglas = lista_de_siglas()
    restantes = [c for c in CONEXOES if c != conexao]
    antes, ant_antes = dijkstra(construir_lista_adjacencia(siglas, CONEXOES), ORIGEM_ENERGIA)
    depois, ant_depois = dijkstra(construir_lista_adjacencia(siglas, restantes), ORIGEM_ENERGIA)
    isolados, alterados = [], []
    for sigla in siglas:
        if depois[sigla] == float("inf"):
            isolados.append(sigla)
        elif depois[sigla] != antes[sigla]:
            alterados.append(sigla)
    if isolados:
        print("ALERTA: módulos SEM ENERGIA: " + ", ".join(f"{s} ({nome(s)})" for s in isolados))
        carga = sum(ESTADO[s]["consumo_kw"] for s in isolados)
        print(f"  Carga desligada: {carga:.1f} kW. Esta é uma conexão crítica.")
        for sigla in isolados:
            if ESTADO[sigla]["prioridade"] == 1:
                print(f"  EMERGÊNCIA: {sigla} é essencial à sobrevivência.")
    else:
        print("A rede continua conectada: há rota alternativa.")
    for sigla in alterados:
        print(f"  {sigla}: nova rota {texto_caminho(reconstruir_caminho(ant_depois, sigla))} "
              f"({depois[sigla]} m, antes {antes[sigla]} m, +{depois[sigla] - antes[sigla]} m)")
    if not isolados and not alterados:
        print("  Nenhuma rota de energia usava essa conexão.")


def simular_racionamento(disponivel_kw):
    titulo(f"7b. SIMULAÇÃO: RACIONAMENTO COM {disponivel_kw:.0f} kW DISPONÍVEIS")
    total = sum(ESTADO[s]["consumo_kw"] for s in lista_de_siglas())
    print(f"Consumo total da base: {total:.0f} kW. Atendimento por ordem de prioridade:\n")
    usado = 0.0
    desligados = []
    for sigla in ordenar_por_prioridade(lista_de_siglas()):
        consumo = ESTADO[sigla]["consumo_kw"]
        if usado + consumo <= disponivel_kw:
            usado += consumo
            situacao = "LIGADO"
        else:
            desligados.append(sigla)
            situacao = "DESLIGADO"
        print(f"  prioridade {ESTADO[sigla]['prioridade']} | {sigla} {nome(sigla):<25}"
              f"{consumo:>5.1f} kW  {situacao}")
    print(f"\nPotência usada: {usado:.0f} de {disponivel_kw:.0f} kW | "
          f"desligados: {', '.join(desligados) if desligados else 'nenhum'}")
    essenciais = [s for s in desligados if ESTADO[s]["prioridade"] == 1]
    if essenciais:
        print("EMERGÊNCIA: energia insuficiente para os módulos essenciais: " + ", ".join(essenciais))


def simular_expansao():
    titulo("7c. SIMULAÇÃO: EXPANSÃO ORGANIZADA DA REDE")
    print("Rede atual:")
    analisar_pontos_criticos(CONEXOES, mostrar_titulo=False)
    nova_rede = CONEXOES + EXPANSAO_PROPOSTA
    cabo = sum(c[2] for c in EXPANSAO_PROPOSTA)
    print("\nConexões propostas: " + "; ".join(texto_conexao(c) for c in EXPANSAO_PROPOSTA))
    print(f"Cabo adicional: {cabo} m\n")
    print("Rede após a expansão:")
    analisar_pontos_criticos(nova_rede, mostrar_titulo=False)


def modelo_matematico():
    titulo("8. MODELO MATEMÁTICO: PERDA DE ENERGIA E SEÇÃO ÓTIMA DO CABO")
    print("Perda em uma conexão:  Pperda = rho * 2L * P² / (A * V²)")
    print(f"  rho = {RESISTIVIDADE} ohm.m (cobre) | V = {TENSAO_V:.0f} V | A = {SECAO_MM2:.0f} mm²")
    print("  L = distância da conexão (m) | P = potência entregue (W)\n")
    print("A perda cresce em linha reta com a distância (exemplo: 10 kW):")
    for distancia in (50, 100, 150, 200):
        print(f"  L = {distancia:>3} m -> {perda_w(distancia, 10.0):>6.1f} W")
    print("e com o quadrado da potência (exemplo: 100 m):")
    for potencia in (5.0, 10.0, 20.0):
        print(f"  P = {potencia:>4.1f} kW -> {perda_w(100, potencia):>6.1f} W")

    print("\nOtimização da seção do cabo (cálculo diferencial):")
    print("  E(A) = c*2L*A + rho*2L*I²*T/A      energia do cabo + energia perdida")
    print("  E'(A) = 0  ->  A* = I * raiz(rho*T/c)")
    print(f"  T = {HORIZONTE_H:.0f} h (5 anos) | c = {CUSTO_CABO_WH_M3:.1e} Wh por m³ de cabo\n")
    exemplo = "OXI"
    potencia = ESTADO[exemplo]["consumo_kw"]
    distancia = 54
    print(f"Exemplo: conexão ENE -> {exemplo} ({distancia} m, {potencia} kW, "
          f"I = {corrente_a(potencia):.1f} A)")
    for secao in (6.0, 10.0, 16.0, 25.0, 35.0, 50.0):
        print(f"  A = {secao:>4.0f} mm² -> E = {energia_total_kwh(secao, distancia, potencia):>7.0f} kWh")
    otima = secao_otima_mm2(potencia)
    print(f"  Seção ótima pela derivada:  A* = {otima:.1f} mm² "
          f"(E = {energia_total_kwh(otima, distancia, potencia):.0f} kWh)")
    print(f"  Conferência numérica:       A  = {secao_otima_numerica(distancia, potencia):.1f} mm²")

    print("\nSeção ótima por módulo (depende da corrente, não da distância):")
    for sigla in lista_de_siglas():
        if sigla != ORIGEM_ENERGIA:
            p = ESTADO[sigla]["consumo_kw"]
            print(f"  {sigla}: {p:>4.1f} kW, {corrente_a(p):>4.1f} A -> A* = {secao_otima_mm2(p):>4.1f} mm²")


def demonstracao_completa():
    """Executa todas as funcionalidades em sequência, com valores de exemplo."""
    visualizar_rede()
    consultar_modulo("MED")
    caminho_minimo("ENE", "MED")
    caminho_minimo("COM", "MED")
    explorar_rede("ENE")
    analisar_pontos_criticos()
    analisar_distribuicao()
    simular_falha(CONEXOES[2])          # ENE <-> HAB: existe rota alternativa
    simular_falha(CONEXOES[10])         # AGR <-> LAB: conexão crítica
    simular_racionamento(40.0)
    simular_expansao()
    modelo_matematico()


# =============================================================================
# 7. MENU PRINCIPAL
# =============================================================================

def menu_simulacoes():
    print("\n  a) Falha de uma conexão")
    print("  b) Racionamento de energia")
    print("  c) Expansão organizada da rede")
    opcao = ler("  Escolha [a]: ", "a").lower()
    if opcao == "b":
        resposta = ler("  Potência disponível em kW [40]: ", "40").replace(",", ".")
        try:
            disponivel = float(resposta)
        except ValueError:
            print("  Valor inválido. Usando 40 kW.")
            disponivel = 40.0
        simular_racionamento(disponivel)
    elif opcao == "c":
        simular_expansao()
    else:
        for i in range(len(CONEXOES)):
            print(f"   {i + 1:>2}) {texto_conexao(CONEXOES[i])}")
        resposta = ler("  Número da conexão que falhou [3]: ", "3")
        if resposta.isdigit() and 1 <= int(resposta) <= len(CONEXOES):
            simular_falha(CONEXOES[int(resposta) - 1])
        else:
            print("  Número inválido.")


def mostrar_menu():
    titulo("SIGIC | Gerenciamento da Infraestrutura da Colônia Aurora")
    print("  1) Visualizar a rede da colônia")
    print("  2) Consultar um módulo")
    print("  3) Caminho mínimo entre dois módulos (Dijkstra)")
    print("  4) Explorar a rede (BFS e DFS)")
    print("  5) Detectar conexões e módulos críticos")
    print("  6) Distribuição de energia e eficiência da rede")
    print("  7) Simular situações operacionais")
    print("  8) Modelo matemático e otimização")
    print("  9) Demonstração completa")
    print("  0) Sair")


def main():
    while True:
        mostrar_menu()
        opcao = ler("\nEscolha uma opção: ", "0")
        if opcao == "1":
            visualizar_rede()
        elif opcao == "2":
            consultar_modulo(escolher_modulo("Sigla do módulo", "MED"))
        elif opcao == "3":
            origem = escolher_modulo("Módulo de origem", "ENE")
            destino = escolher_modulo("Módulo de destino", "MED")
            caminho_minimo(origem, destino)
        elif opcao == "4":
            explorar_rede(escolher_modulo("Módulo inicial", "ENE"))
        elif opcao == "5":
            analisar_pontos_criticos()
        elif opcao == "6":
            analisar_distribuicao()
        elif opcao == "7":
            menu_simulacoes()
        elif opcao == "8":
            modelo_matematico()
        elif opcao == "9":
            demonstracao_completa()
        elif opcao == "0":
            print("\nSIGIC encerrado.")
            break
        else:
            print("\nOpção inválida. Digite um número de 0 a 9.")


if __name__ == "__main__":
    main()
