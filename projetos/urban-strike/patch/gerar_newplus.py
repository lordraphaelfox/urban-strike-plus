"""Gera as campanhas do NEW+ (newplus.bin + newplus.inc): as originais com mais inimigos.

python gerar_newplus.py [--vazio] [--mapa CAMPANHA FUNDO SAIDA] [--orc CAMPANHA]

Tudo é montado a partir da ROM original: registros de unidade refeitos (os slots na RAM têm de
ter os móveis antes dos parados), listas por pedaço, tabela de slots e gatilhos. As posições
saem dos GRUPOS de cada campanha, sorteadas no terreno (1 ponto = 8 px: 0 prédio, 1 água,
2 areia, 3 terra, 4 mata), longe de prédios e reféns, dentro do orçamento de memória de cada
posição da câmera (newplus_heap*.json, medido por medir_newplus.py). Ver NOTAS.md, "NEW+".

Dados em NP_BASE: tabela de 10 ponteiros (campanha -> descritor NEW+ ou 0). Antes de cada
descritor, NP_CAB bytes de cabeçalho lidos pelo newplus.asm (ver NP_C_* no newplus.inc).
"""
import json
import math
import random
import struct
import sys
import zlib
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ROM = AQUI.parents[2] / "roms" / "Urban Strike (USA, Europe).bin"
BASE = 0x220000                 # endereço fixo na ROM expandida
TOPO = 0xFFFB56                 # slots descem daqui
TAM_FIXO, TAM_MOVEL = 0xE, 0x2A
CAB = 0x1C                      # cabeçalho antes do descritor

rom = ROM.read_bytes()
w = lambda a: struct.unpack_from(">H", rom, a)[0]
l = lambda a: struct.unpack_from(">I", rom, a)[0]

# tipo: definição, custo de heap, tiles
TIPOS = {
    "P": (0x19EF86, 400, 4), "M": (0x19EFD8, 400, 4), "L": (0x19F02A, 400, 4),
    "S": (0x1A1010, 400, 8),      # soldado com míssil
    "H": (0x1A219E, 528, 34),     # Humvee
    "A": (0x1A1B02, 528, 12),     # abrigo antiaéreo
    "G": (0x1A11BE, 528, 52),     # lancha (Hawaii)
    "B": (0x1A1160, 528, 68),     # barco da Baja
    "C": (0x1A162C, 848, 92),     # helicóptero da Baja
}
SOLD = {TIPOS[t][0] for t in "PMLS"}
MOVEIS = "BC"                   # tipos novos que andam (com roteiro); H e G novos ficam parados
# Os novos só existem como objetos perto da câmera (NpVolta, em newplus.asm)
PERTO_X, PERTO_Y = 270, 180

# Roteiros repetidos para sempre: pares (quadros, botões do controle): 1 = frente, 4/8 = gira, 0 = parado.
IDA_VOLTA = ((250, 1), (250, 1), (64, 8), (250, 1), (250, 1), (64, 8))     # soldado: 150 px
RONDA = ((90, 1), (40, 8), (90, 1), (40, 8), (90, 1), (40, 8), (90, 1), (40, 8))   # barco em volta
ROTEIRO_HELI = 0x1A3A90         # o dos helicópteros originais da Baja (voa e atira)


class Campanha:
    """Configuração de uma campanha do NEW+. O que não for dito fica vazio."""
    GRUPOS = CLAREIRAS = PATRULHAS = ()
    JUNTO = PREDIOS = {}
    VEICULOS = ()               # móveis novos: (nome, x, y, tipos, direção, roteiro, em campo?)
    POSTOS = ("LLM", "PLL", "LML", "LLLM")
    VAZIO = 190                 # distância a partir da qual um trecho de terra ganha um posto
    RESERVA = 2000              # heap que tem de sobrar em repouso numa janela
    RESERVA_TILES = 44
    VIDA = {}                   # definição -> vida no NEW+ (newplus.asm, NpVida)
    CONVES = ()                 # (nome, x0, y0, x1, y1, tipos): área cheia de esquadras, sem buraco grande
    SEGURO = 0                  # raio em volta de INICIO sem inimigo novo nenhum


class Hawaii(Campanha):
    N = 0
    DESC = 0x1A4BC6
    TERRENO = "newplus_terreno.png"
    HEAP = "newplus_heap.json"
    SEMENTE = 41                # a que deixou menos telas vazias
    PREVISTOS = 255             # unidades em campo estimadas (memória fixa dos slots)
    INICIO = 3160, 2384         # base do jogador: fica livre
    LIMITE = 3540, 2520         # onde dá para pôr gente
    GRADE = 3530, 2500          # busca de trechos vazios
    # Cada grupo: (nome, x, y, tipos em ordem de prioridade, raio mínimo, raio máximo[, mínimo de novos]).
    # Se a janela não comporta todos, corta do fim; abaixo do mínimo, o grupo não entra.
    GRUPOS = [
        # praia, um setor diferente do outro
        ("praia: cerco ao avião caído", 1195, 2180, "LPLMLLLML", 64, 150, 6),
        ("praia: bunker leste", 2200, 1665, "SLLML", 36, 90),
        ("praia: cabeça de ponte", 2420, 1480, "PLLLMLLSLH", 12, 120, 6),
        ("praia: vigias da água", 1860, 1810, "LML", 10, 70),
        # estradas
        ("cruzamento central", 1277, 1665, "PLLHLML", 18, 90),
        ("cruzamento norte", 1279, 1156, "PLLL", 18, 80),
        ("cruzamento leste", 2050, 1276, "LPLL", 18, 80),
        ("escolta do Humvee oeste", 808, 1424, "LLML", 24, 70),
        ("escolta do Humvee do centro", 1488, 1248, "LLM", 24, 70),
        ("escolta do Humvee sudoeste", 304, 1896, "LLM", 24, 70),
        # pontos de pouso
        ("ilha do nordeste", 3440, 900, "PLLLMLLSLLMP", 56, 140),
        ("lancha da ilha do nordeste", 3300, 1010, "G", 0, 60, 1),
        ("clareira do sudoeste", 400, 2440, "LMLP", 40, 110),
        ("ilha do norte", 2690, 470, "PLLLMLSL", 30, 120),
        # observatórios
        ("observatório 1", 260, 430, "LLM", 16, 80),
        ("observatório 2", 590, 800, "LLM", 16, 80),
        ("observatório 3", 900, 925, "LL", 16, 80),
        ("observatório 4", 300, 1480, "LLM", 16, 80),
        # quem estava sozinho
        ("companhia 48", 896, 184, "LLL", 20, 60), ("companhia 72", 432, 800, "LL", 20, 60),
        ("companhia 74", 648, 1016, "LL", 20, 60), ("companhia 75", 640, 584, "LL", 20, 60),
        ("companhia 76", 1416, 736, "LLM", 20, 60), ("companhia 80", 1968, 552, "LLM", 20, 60),
        ("companhia 89", 152, 1472, "LL", 20, 60), ("companhia 92", 160, 1072, "LL", 20, 60),
        ("companhia 103", 2200, 1336, "LLM", 20, 60), ("companhia 16", 104, 1752, "LL", 20, 60),
        # embaixo das torres
        ("torre 45", 456, 448, "LLM", 20, 60), ("torre 54", 1688, 216, "LLLM", 20, 60),
        ("torre 81", 1712, 560, "LLM", 20, 60), ("torre 95", 560, 1256, "LLM", 20, 60),
        ("torre 97", 920, 1264, "LLM", 20, 60), ("torre 99", 1240, 1104, "LLM", 20, 60),
        ("torre 101", 1760, 1104, "LLM", 20, 60), ("torre 104", 2216, 1136, "LLM", 20, 60),
        ("torre 109", 2968, 1248, "LLMP", 20, 60), ("torre 116", 912, 1736, "LLM", 20, 60),
        ("torre 120", 1232, 1592, "LLM", 20, 60), ("torre 124", 1432, 1880, "LLM", 20, 60),
        ("torre 127", 1968, 1624, "LLM", 20, 60), ("torre 148", 712, 2368, "LLM", 20, 60),
    ]
    # Clareiras (terra aberta no meio da mata), colocadas depois do mínimo de cada um dos GRUPOS:
    # (x, y, tipos). Grandes têm um acampamento; pequenas, um posto.
    CLAREIRAS = [
        # grandes
        (134, 70, "PLLML"), (388, 709, "PLLL"), (1158, 710, "PLLMLL"), (2436, 1221, "PLLMLL"),
        (134, 1477, "PLL"), (134, 1733, "PLL"), (3456, 2117, "PLLML"),
        (1669, 2493, "PLLMLL"),
        # médias
        (888, 709, "LLML"), (1142, 582, "LLML"), (1696, 727, "LLM"), (1910, 966, "PLLL"), (376, 1989, "LLML"),
        (120, 2245, "PLLL"), (410, 1748, "LLM"), (2168, 837, "LLM"), (888, 453, "LLM"), (1657, 1606, "LML"),
        # pequenas
        (1953, 343, "LLM"), (1440, 599, "LML"), (1440, 983, "LLML"), (303, 994, "LLM"), (929, 1112, "LLM"),
        (416, 1239, "LML"), (1583, 1378, "LLM"), (416, 1623, "LLM"), (559, 1634, "LML"), (559, 1890, "LLM"),
        (855, 2263, "LLM"), (928, 2135, "LLM"), (1275, 1293, "LLM"),
    ]
    # Patrulhas a pé: (nome, x, y, tipos, direção, roteiro).
    PATRULHAS = [
        ("estrada do norte", 1060, 495, "LLP", 21, IDA_VOLTA),
        ("estrada do oeste", 490, 525, "LLM", 9, IDA_VOLTA),
    ]
    # Saem junto com um soldado original que o jogo já solta de uma cabana: {índice original: tipos}
    JUNTO = {47: "LL", 111: "LLM", 119: "LLM", 160: "LL", 77: "LL", 133: "LL"}
    # Saem do prédio destruído: {slot da estrutura: tipos}
    PREDIOS = {0: "PLLL", 19: "PLLL", 20: "PLLL", 34: "PLLL", 79: "PLLLM", 83: "PLLLM"}


def plataforma(nome, x0, y0, x1, y1, passo, tipos):
    """Convés lotado: um grupo a cada `passo` px dentro da caixa (o que não for terra firme não entra)."""
    return [(f"{nome} {x},{y}", x, y, tipos, 0, passo * 3 // 4)
            for y in range(y0 + passo // 2, y1, passo) for x in range(x0 + passo // 2, x1, passo)]


class Baja(Campanha):
    N = 1
    DESC = 0x1A897E
    TERRENO = "newplus_terreno_baja.png"
    HEAP = "newplus_heap_baja.json"
    SEMENTE = 7
    PREVISTOS = 250
    INICIO = 3352, 56            # fragata do jogador
    SEGURO = 340                # fora da tela inicial: começar sem estar cercado (pedido em teste, 05/12/2026)
    LIMITE = 3560, 3050
    GRADE = 3540, 3040
    VAZIO = 160
    POSTOS = ("PLLML", "LLMLP", "LMLLS", "PLLLM")
    # Grupos grandes primeiro (o mínimo de cada um vem antes do resto): a costa e as plataformas.
    GRUPOS = [
        # costa do nordeste, cada trecho com uma defesa
        ("costa: cais oeste", 2160, 300, "PLLMLLSLH", 10, 130, 6),
        ("costa: depósitos", 2560, 220, "PLLMLLLSL", 10, 120, 6),
        ("costa: estrada da colina", 2800, 560, "LLMLLPH", 10, 120, 5),
        ("costa: radar", 3200, 420, "PLLLMLLSLL", 10, 130, 6),
        ("costa: ponta norte", 3440, 160, "LLMLLP", 10, 110, 4),
        # barcos em patrulha (só a frente do grupo precisa caber; o resto é corte)
        ("barcos: entrada oeste", 200, 1500, "BB", 0, 90, 2),
        ("barcos: sul da plataforma oeste", 760, 2400, "BBB", 0, 90, 2),
        ("barcos: entre as plataformas", 1800, 1400, "BB", 0, 90, 2),
        ("barcos: norte", 1000, 600, "BB", 0, 90, 2),
        ("barcos: leste", 3000, 1400, "BBB", 0, 90, 2),
        ("barcos: sul", 2000, 2500, "BB", 0, 90, 2),
    ]
    # Convés lotado (só o piso cinza: gerar_conves.py): esquadras de 2 a 4 no maior vazio, até a memória acabar.
    CONVES = [("oeste", 200, 1600, 1330, 2230, "LLLLPMMS"), ("norte", 1220, 580, 1850, 950, "LLLPMMS"),
              ("leste", 2250, 1600, 2870, 1980, "LLLPMMS")]
    # Costa: o que ainda couber depois dos grupos de cima.
    CLAREIRAS = [(x, y, t) for _, x, y, t, *_ in plataforma("costa", 2048, 0, 3576, 760, 128, "PLLML")]
    # Helicópteros em campo e de reforço: (nome, x, y, tipos, direção, roteiro, em campo?)
    VEICULOS = [
        ("helicópteros do oeste", 1300, 2300, "CC", 15, ROTEIRO_HELI, True),
        ("helicópteros do norte", 1200, 400, "CC", 9, ROTEIRO_HELI, True),
        ("helicópteros do leste", 2900, 1500, "CC", 3, ROTEIRO_HELI, True),
    ]
    # Saem do prédio destruído: {slot da estrutura: tipos}; "C" decola dali.
    PREDIOS = {38: "PLLLM", 39: "PLLLM", 40: "PLLLMCC", 44: "PLLL", 49: "PLLL", 55: "PLLLMCC",
               6: "PLLLM", 7: "PLLLMCC", 13: "PLLL", 14: "PLLL", 15: "PLLLM"}
    # De onde vêm os helicópteros de reforço de cada prédio (mar aberto, com memória de vídeo)
    HELI_DE = {40: (560, 1300), 55: (2400, 2400), 7: (3000, 1300)}
    # Barco e helicóptero com a vida do barco da Hawaii (150).
    VIDA = {0x1A162C: 150, 0x1A1160: 150}


class Terreno:
    def __init__(self, arq):
        from PIL import Image
        im = Image.open(AQUI / arq)
        self.l, self.a = im.size
        self.d = im.tobytes()

    def em(self, x, y):
        x, y = int(x) // 8, int(y) // 8
        return self.d[y * self.l + x] if 0 <= x < self.l and 0 <= y < self.a else 0


def le_gatilhos(a):
    """Lista de gatilhos em a -> [(evento, corpo)]."""
    out = []
    while rom[a]:
        n = rom[a + 1]
        out.append((rom[a], bytes(rom[a + 2:a + 2 + n])))
        a += 2 + n
    return out


def ativa(evento, idx):
    """Gatilho: no evento, ativa as unidades idx."""
    corpo = bytes([6, 2, len(idx)]) + bytes(idx)
    return evento, corpo + b"\0" * (len(corpo) & 1)


def grava_gatilhos(g):
    b = b"".join(bytes([e, len(c)]) + c for e, c in g) + b"\0"
    return b + b"\0" * (len(b) & 1)


def listas(a, n):
    """Lista por pedaço -> [[registros]]."""
    out = []
    for p in range(n):
        q = l(a + 4 * p)
        out.append([l(q + 2 + 4 * k) for k in range(w(q))] if q else [])
    return out


class Unidade:
    def __init__(s, d, x, y, z=0, dire=0, flags=0x4B, script=0, sobre=None, gat=(), largura=7):
        s.d, s.x, s.y, s.z, s.dire, s.flags, s.script, s.gat = d, x, y, z, dire, flags, script, list(gat)
        s.tipo15 = 0x81 if script else 0
        s.sobre = sobre          # registro original
        s.pedaco = y // 512 * largura + x // 512
        # só existe perto da câmera: inimigo parado
        s.custo = next((t[1:] for t in TIPOS.values() if t[0] == d), None)
        s.perto = s.custo is not None and not s.movel

    @property
    def movel(s):
        return bool(s.tipo15 & 0x80)


class Saida:
    """newplus.bin em montagem: endereços absolutos a partir de BASE."""
    def __init__(s):
        s.b = bytearray()

    def poe(s, b):
        a = BASE + len(s.b)
        s.b.extend(b)
        if len(s.b) & 1:
            s.b.append(0)
        return a


def monta(C, out, vazio=False, orc=False):
    """Monta a campanha C em out. Devolve (descritor, unidades, nº de originais, acerto das ruínas)."""
    DESC = C.DESC
    random.seed(C.SEMENTE)
    ter = Terreno(C.TERRENO)
    npeds, nuni, nest = w(DESC), w(DESC + 0x26), w(DESC + 0x28)
    larg = (w(DESC + 0xE) * 8 + 511) // 512
    U = lambda *a, **k: Unidade(*a, largura=larg, **k)
    tab = l(DESC + 0x50)
    desl = [struct.unpack_from(">h", rom, tab + 2 * i)[0] for i in range(nuni)]
    idx_de = {d: i for i, d in enumerate(desl)}
    orig, ped_de = [None] * nuni, [None] * nuni
    ordem = [[] for _ in range(npeds)]
    for p, regs in enumerate(listas(l(DESC + 0x46), npeds)):
        for r in regs:
            i = idx_de[l(r + 8) - 0x1000000 - (TOPO - 0x1000000) if l(r + 8) > 0xFFFFFF else l(r + 8) - TOPO]
            u = U(l(r), w(r + 14), w(r + 12), sobre=r, gat=le_gatilhos(r + 0x1A))
            u.tipo15, u.flags = rom[r + 0x15], rom[r + 0x14]
            u.perto = u.perto and not u.movel
            orig[i], ped_de[i] = u, p
            ordem[p].append(i)
    assert all(orig)
    estr = listas(l(DESC + 0x42), npeds)
    ret, por_slot = [], {}
    for p, regs in enumerate(estr):
        for r in regs:
            ret.append((w(r + 6) * 8, w(r + 4) * 8, w(r + 10) * 8, w(r + 8) * 8))
            por_slot[(l(r + 0x1E) - 0xFF55DE) // 0x1E] = r

    inimigos = {t[0] for t in TIPOS.values()} | {0x1A1D90, 0x1A00DE}
    civis = [(u.x, u.y) for u in orig if u.d not in inimigos and (u.d >> 8) in (0x19EB, 0x19E9, 0x19EC, 0x19F4, 0x19F7)
             or u.d in (0x19FB20, 0x19FADE, 0x19FBA4, 0x19F648, 0x19F6CC)]
    ocupado = [(u.x, u.y) for u in orig if u.d in inimigos]
    novos = []
    # orçamento por posição da câmera: (x, y, heap, tiles) medidos sem inimigos novos
    cams = {(x, y): [h - C.RESERVA, t - C.RESERVA_TILES]
            for x, y, h, t in (json.loads((AQUI / C.HEAP).read_text()) if (AQUI / C.HEAP).exists() else [])}

    def afeta(x, y):
        return [c for k, c in cams.items() if abs(k[0] - x) <= PERTO_X and abs(k[1] - y) <= PERTO_Y]

    def no_pedaco(x, y):
        """Móvel: existe no pedaço carregado todo."""
        return [c for k, c in cams.items()
                if abs(round(k[0] / 512) * 512 - x) <= 512 and abs(round(k[1] / 512) * 512 - y) <= 512]

    seguro = [0]                                        # reforço dormente pode ficar perto do início
    def livre(x, y, t, folga=20):
        if math.hypot(x - C.INICIO[0], y - C.INICIO[1]) < seguro[0]:
            return False
        c = ter.em(x, y)
        if t in "GB":
            return all(ter.em(x + a, y + b) == 1 for a in (-40, 0, 40) for b in (-32, 0, 32)) and \
                (t == "G" or all(math.hypot(x - a, y - b) >= 60 for a, b in ocupado))
        if c not in (2, 3, 4) or not (24 <= x < C.LIMITE[0] and 24 <= y < C.LIMITE[1]):
            return False
        borda = 24 if t in "HA" else 10
        if any(ter.em(x + a, y + b) in (0, 1) for a in (-borda, borda) for b in (-borda, borda)):
            return False
        if any(a - borda < x < c2 + borda and b - borda < y < d + borda for a, b, c2, d in ret):
            return False
        if any(math.hypot(x - a, y - b) < 44 for a, b in civis):
            return False
        f = 44 if t in "HA" else folga
        return all(math.hypot(x - a, y - b) >= f for a, b in ocupado)

    def acha(x, y, t, r0, r1, perto=()):
        """Ponto livre a até r1 de (x, y); prefere areia/terra e gente por perto, sem fila."""
        melhor = None
        for _ in range(500):
            a, r = random.random() * 2 * math.pi, r0 + (r1 - r0) * random.random() ** .7
            px, py = int(x + r * math.cos(a)), int(y + r * math.sin(a) * .8)
            if not livre(px, py, t):
                continue
            nota = random.random() * 1.5 + (2 if ter.em(px, py) == 2 else 1.5 if ter.em(px, py) == 3 else 0)
            if perto:
                nota -= min(abs(math.hypot(px - a, py - b) - 34) for a, b in perto) / 18
            if melhor is None or nota > melhor[0]:
                melhor = (nota, px, py)
        return melhor and melhor[1:]

    def roteiro(t, dire):
        """Unidade nova: móvel ganha roteiro (barco dá voltas; helicóptero, o do jogo)."""
        if t == "C":
            return ROTEIRO_HELI
        if t == "B":
            return RONDA
        return 0

    # 1. reforços primeiro: o índice nos gatilhos é um byte
    reforco = {}                                        # índice original -> novos índices
    def dormente(x, y, tipos, r0, r1):
        ids, perto = [], []
        for t in tipos:
            if t == "C":                                # chega do mar, onde sobra memória de vídeo
                hx, hy = C.HELI_DE[s_atual]
                p = (hx + 60 * len(perto), hy + 30 * len(perto))
            else:
                p = acha(x, y, t, r0, r1, perto)
            if not p:
                continue
            dire = random.randrange(24)
            u = U(TIPOS[t][0], *p, dire=dire, flags=0x43, script=roteiro(t, dire))
            ocupado.append(p); perto.append(p)
            ids.append(nuni + len(novos)); novos.append(u)
        return ids
    for i, tipos in C.JUNTO.items():
        assert orig[i].flags == 0x43, i
        reforco[i] = dormente(orig[i].x, orig[i].y, tipos, 18, 64)
    predio = {}
    for s_atual, tipos in C.PREDIOS.items():
        s = s_atual
        x0, y0, x1, y1 = [v for v in (w(por_slot[s] + 6) * 8, w(por_slot[s] + 4) * 8, w(por_slot[s] + 10) * 8, w(por_slot[s] + 8) * 8)]
        predio[s] = dormente((x0 + x1) // 2, y1 + 24, tipos, 4, 90)
    assert nuni + len(novos) <= 256
    seguro[0] = C.SEGURO

    # 2. grupos, com o orçamento de cada janela
    for c in cams.values():
        c[0] -= len(novos) * TAM_FIXO + C.PREVISTOS * TAM_FIXO
    # reforços móveis (helicópteros) custam onde surgem
    for u in novos:
        if u.movel:
            t = next(k for k, v in TIPOS.items() if v[0] == u.d)
            for c in afeta(u.x, u.y):
                c[0] -= TIPOS[t][1]; c[1] -= TIPOS[t][2]
    cortes, patrulha = [], []
    GRUPOS, CLAREIRAS, PATRULHAS, VEICULOS = list(C.GRUPOS), list(C.CLAREIRAS), list(C.PATRULHAS), list(C.VEICULOS)
    if vazio:                               # só para medir a memória livre (medir_newplus.py)
        GRUPOS.clear(); CLAREIRAS.clear(); PATRULHAS.clear(); VEICULOS.clear(); novos.clear(); reforco.clear(); predio.clear()
    if orc:
        for y in range(112, C.LIMITE[1], 256):
            print(y, *(f'{cams[x, y][0]:6}' if (x, y) in cams else '     -' for x in range(160, C.LIMITE[0], 256)))
    for nome, x, y, tipos, dire, script in PATRULHAS:
        for k, t in enumerate(tipos):                   # em fila, um pouco torta
            a = dire * math.pi / 12
            px, py = int(x - 26 * k * math.cos(a) + 5 * (k % 2)), int(y - 13 * k * math.sin(a) + 5 * (k % 2))
            assert ter.em(px, py) in (2, 3, 4), nome
            patrulha.append(U(TIPOS[t][0], px, py, dire=dire, script=script))
            ocupado.append((px, py))
            for c in no_pedaco(px, py):
                c[0] -= 440; c[1] -= 4
    for nome, x, y, tipos, dire, script, campo in VEICULOS:
        for k, t in enumerate(tipos):                   # helicópteros em par
            px, py = x + 40 * k, y + 24 * k
            custo, tl = TIPOS[t][1:]
            js = afeta(px, py)
            if any(c[0] < custo or c[1] < tl for c in js):
                cortes.append(f"{nome}: {t} sem memória")
                continue
            for c in js:
                c[0] -= custo; c[1] -= tl
            patrulha.append(U(TIPOS[t][0], px, py, dire=dire, script=script, flags=0x4B if campo else 0x43))
    feitos = {g[0]: [] for g in GRUPOS}
    fortes = list(GRUPOS)
    def custo_de(t, p):
        """Janelas afetadas por um inimigo novo em p (o móvel, onde surge; depois anda)."""
        return afeta(*p)
    def extra(nome, x, y, tipos, r1):
        f = []
        for t in tipos:
            custo, tl = TIPOS[t][1:]
            p = acha(x, y, t, 6, r1, [q[1] for q in f])
            js = p and custo_de(t, p)
            if not p or any(c[0] < custo or c[1] < tl for c in js):
                continue
            for c in js:
                c[0] -= custo; c[1] -= tl
            ocupado.append(p); f.append((t, p, custo, tl, js))
        if len(f) < 2:                                  # soldado nunca sozinho
            for t, p, custo, tl, js in f:
                ocupado.remove(p)
                for c in js:
                    c[0] += custo; c[1] += tl
            f.clear()
        GRUPOS.append((nome, x, y, tipos)); feitos[nome] = f
        return bool(f)
    def folga_borda(x, y):
        """Distância (até 32) do piso até a beira: buraco, parede, prédio ou água."""
        for r in (8, 16, 24, 32):
            if any(ter.em(x + r * math.cos(a), y + r * math.sin(a)) in (0, 1) for a in (k * math.pi / 4 for k in range(8))):
                return r - 8
        return 32

    def esquadra(nome, x, y, tipos):
        """Esquadra solta: cada um num ângulo e distância ao acaso do centro, longe da beira (senão vira fila na borda)."""
        abre = random.randint(24, 46)
        f = []
        for t in tipos:
            custo, tl = TIPOS[t][1:]
            melhor = None
            for _ in range(80):
                a, r = random.random() * 2 * math.pi, (random.random() ** .6) * abre if f else random.random() * 10
                q = (int(x + r * math.cos(a)), int(y + r * math.sin(a) * .8))
                if not livre(*q, t, folga=random.randint(15, 22)):
                    continue
                b = folga_borda(*q)
                if b < 12:
                    continue
                nota = min(b, 24) / 8 + random.random() * 2
                if melhor is None or nota > melhor[0]:
                    melhor = (nota, q)
            js = melhor and custo_de(t, melhor[1])
            if not melhor or any(c[0] < custo or c[1] < tl for c in js):
                continue
            for c in js:
                c[0] -= custo; c[1] -= tl
            ocupado.append(melhor[1]); f.append((t, melhor[1], custo, tl, js))
        if len(f) < 2:                                  # soldado nunca sozinho
            for t, q, custo, tl, js in f:
                ocupado.remove(q)
                for c in js:
                    c[0] += custo; c[1] += tl
            f.clear()
        GRUPOS.append((nome, x, y, tipos)); feitos[nome] = f
        return bool(f)

    def enche(nome, x0, y0, x1, y1, pool, vao=56):
        """Esquadras de 2 a 4 sempre no maior vazio do piso (sorteado entre os quase maiores), cada uma com um
        espaçamento próprio: o convés fica cheio por igual, sem fila nem grade, até a memória não deixar."""
        cands = [(x + random.randint(-5, 5), y + random.randint(-5, 5)) for y in range(y0, y1, 12) for x in range(x0, x1, 12)]
        cands = [q for q in cands if livre(*q, "L") and folga_borda(*q) >= 16]
        vazio = lambda p: min((math.hypot(p[0] - a, (p[1] - b) * 1.25) for a, b in ocupado), default=1e9)
        k = 0
        while cands:
            d = {p: vazio(p) for p in cands}
            maior = max(d.values())
            if maior < vao:
                break
            p = random.choice([q for q in cands if d[q] >= maior * .85])
            n = random.choices((2, 3, 4), (3, 4, 2))[0]
            tipos = "L" + "".join(random.choice(pool) for _ in range(n - 1))
            k += 1
            if not esquadra(f"convés {nome} {k}", *p, tipos):
                GRUPOS.pop()
                cands = [q for q in cands if math.hypot(q[0] - p[0], q[1] - p[1]) > 48]
            else:
                cands = [q for q in cands if q != p]

    for volta in (0, 1):                    # primeiro o mínimo de todos, depois os pontos fortes
        # a praia vem antes; depois, quem já estava sozinho no jogo original
        for g in fortes if volta else sorted(fortes, key=lambda g: (g[0][:5] != "praia", g[0][:5] not in ("compa", "torre"))):
            nome, x, y, tipos, r0, r1 = g[:6]
            minimo = min(len(tipos), g[6] if len(g) > 6 else 2 if nome[:5] in ("compa", "torre") else 3)
            f = feitos[nome]
            if volta and len(f) < minimo:
                continue
            for t in tipos[minimo:] if volta else tipos[:minimo]:
                custo, tl = TIPOS[t][1:]
                p = acha(x, y, t, r0, r1, [q[1] for q in f])
                if not p:
                    continue
                js = custo_de(t, p)
                if any(c[0] < custo or c[1] < tl for c in js):
                    continue
                for c in js:
                    c[0] -= custo; c[1] -= tl
                ocupado.append(p); f.append((t, p, custo, tl, js))
            if not volta and len(f) < min(2, minimo):
                for t, p, custo, tl, js in f:
                    ocupado.remove(p)
                    for c in js:
                        c[0] += custo; c[1] += tl
                f.clear()
        if not volta:                   # convés e clareiras antes de engrossar os pontos fortes
            for nome, x0, y0, x1, y1, pool in C.CONVES:
                enche(nome, x0, y0, x1, y1, pool)
            for x, y, tipos in CLAREIRAS:
                extra(f"clareira {x},{y}", x, y, tipos, 100 if len(tipos) > 4 else 60)
    # trechos de estrada (ou terra) ainda longe de qualquer inimigo: um posto em cada
    if CLAREIRAS:
        pontos = [(x, y) for y in range(40, C.GRADE[1], 24) for x in range(40, C.GRADE[0], 24) if ter.em(x, y) == 3
                  and math.hypot(x - C.INICIO[0], y - C.INICIO[1]) > 480]
        while pontos:
            d = {p: min(math.hypot(p[0] - a, (p[1] - b) * 1.4) for a, b in ocupado) for p in pontos}
            p = max(pontos, key=d.get)
            if d[p] < C.VAZIO:
                break
            if not extra(f"posto {p[0]},{p[1]}", *p, random.choice(C.POSTOS), 50):
                GRUPOS.pop()
            pontos = [q for q in pontos if q != p and math.hypot(q[0] - p[0], q[1] - p[1]) > 60]
    for g in GRUPOS:
        f = feitos[g[0]]
        if len(f) < len(g[3]):
            cortes.append(f"{g[0]} {len(f)}/{len(g[3])}")
        for t, p, *_ in f:
            dire = random.randrange(24)
            novos.append(U(TIPOS[t][0], *p, dire=dire, script=roteiro(t, dire)))
    novos += patrulha

    # Reforço dos prédios sai dos destroços, um de cada vez (NpAtiva): nasce EM CIMA da ruína, que fica no centro do
    # retângulo do registro, um pouco à esquerda (~75% da largura, ~60% da altura; medido na tela, ver NOTAS). A área de nascer é a parte
    # do meio dela. Sorteio à parte, para o resto do mapa sair igual.
    rnd = random.Random(C.SEMENTE * 1000 + 1)
    for s, ids in predio.items():
        r = por_slot[s]
        x0, y0, x1, y1 = w(r + 6) * 8, w(r + 4) * 8, w(r + 10) * 8, w(r + 8) * 8
        cx, cy = (x0 + x1) / 2 - (x1 - x0) * .12, (y0 + y1) / 2 + (y1 - y0) * .05
        rx, ry = (x1 - x0) * .22, (y1 - y0) * .18
        postos = []
        for i in ids:
            u = novos[i - nuni]
            if u.movel:
                continue
            ocupado.remove((u.x, u.y))
            melhor = None
            for _ in range(400):
                a, k = rnd.random() * 2 * math.pi, rnd.random() ** .5
                px, py = int(cx + rx * k * math.cos(a)), int(cy + ry * k * math.sin(a))
                if ter.em(px, py) == 1:
                    continue
                folga = min((math.hypot(px - a2, py - b2) for a2, b2 in postos), default=99)
                nota = min(folga, 16) + rnd.random() * 4
                if melhor is None or nota > melhor[0]:
                    melhor = (nota, px, py)
            if not melhor:                      # ruína sem chão no mapa (prédio 55 da Baja): o chão mais perto dela
                melhor = min(((math.hypot(px - cx, py - cy) + 30 * any(math.hypot(px - a2, py - b2) < 14
                                                                     for a2, b2 in postos), 0, px, py)
                              for py in range(int(cy) - 80, int(cy) + 81, 4) for px in range(int(cx) - 80, int(cx) + 81, 4)
                              if ter.em(px, py) in (2, 3, 4)))[1:]
                print(f"  prédio {s}: ruína sem chão, soldado em {melhor[1:]}")
            u.x, u.y = melhor[1:]
            ocupado.append((u.x, u.y)); postos.append((u.x, u.y))
    if orc:                                 # folga de cada janela depois de tudo posto
        for (x, y), (h, t) in sorted(cams.items(), key=lambda k: (k[0][1], k[0][0])):
            n = sum(1 for u in novos if abs(u.x - x) <= PERTO_X and abs(u.y - y) <= PERTO_Y)
            print(f"  janela {x},{y}: sobra {h} bytes, {t} tiles, {n} novos perto")
        for nome, x0, y0, x1, y1, _ in C.CONVES:
            print(f"  convés {nome}: {sum(1 for u in novos if x0 <= u.x < x1 and y0 <= u.y < y1 and u.d in SOLD)} soldados")
    assert nuni + len(novos) <= 0x7FFF

    # 3. gatilhos: quem ativa um original ativa também os companheiros
    def com_reforco(gat):
        res = []
        for e, c in gat:
            if c[0] == 6 and c[1] == 2:
                idx = list(c[3:3 + c[2]])
                mais = [k for i in idx for k in reforco.get(i, ())]
                if mais:
                    usados.update(i for i in idx if i in reforco)
                    e, c = ativa(e, idx + mais)
            res.append((e, c))
        return res
    usados = set()
    for u in orig:
        u.gat = com_reforco(u.gat)
    subst = {}                                          # estrutura -> gatilhos novos
    for p, regs in enumerate(estr):
        for r in regs:
            antes = le_gatilhos(r + 0x22) if l(r + 0x1E) else []
            g = com_reforco(antes)
            s = (l(r + 0x1E) - 0xFF55DE) // 0x1E
            if predio.get(s):
                g = [ativa(0x32, predio[s])] + g
            if g != antes:
                subst[r] = g
    sem = set(reforco) - usados
    if sem:
        print("sem gatilho que os solte:", sorted(sem))

    # 4. slots: móveis originais, móveis novos, parados originais, parados novos
    todos = orig + novos
    seq = [i for m in (True, False) for i in range(len(todos)) if todos[i].movel == m]
    pos, slot = 0, [0] * len(todos)
    for i in seq:
        slot[i] = -pos
        pos += TAM_MOVEL if todos[i].movel else TAM_FIXO
    # o slot seguinte fica abaixo do atual pelo tamanho do ATUAL (como no original)
    total = pos
    if not novos:
        assert slot == desl and total == l(DESC + 0x54)

    cab = out.poe(bytes(CAB))                                   # preenchido no fim
    desc = bytearray(rom[DESC:DESC + 0x70 + 4 * npeds])       # +70: uma entrada por pedaço
    a_desc = out.poe(desc)
    d0 = a_desc - BASE
    scripts = {}
    for u in novos:
        if u.script and not isinstance(u.script, int):
            if u.script not in scripts:
                scripts[u.script] = out.poe(bytes([1, 255]) + bytes(0x16) + bytes(v for p in u.script for v in p) + bytes(4))
            u.script = scripts[u.script]
    def registro(i):
        u = todos[i]
        if u.sobre:
            r = bytearray(rom[u.sobre:u.sobre + 0x1A])
        else:
            r = bytearray(0x1A)
            struct.pack_into(">IIIHHH", r, 0, u.d, u.script, 0, u.y, u.x, u.z)
            r[0x12] = r[0x13] = u.dire
            r[0x14], r[0x15], r[0x16] = u.flags, u.tipo15, u.pedaco
        struct.pack_into(">I", r, 8, TOPO + slot[i])
        return out.poe(bytes(r) + grava_gatilhos(u.gat) + (b"" if u.gat else b"\0\0"))
    # ordem na ROM: fixos, originais que só existem perto da câmera, novos (parados e móveis)
    regs, marcas = [0] * len(todos), []
    for parte in (lambda i: i < nuni and not todos[i].perto, lambda i: i < nuni and todos[i].perto, lambda i: i >= nuni):
        marcas.append(BASE + len(out.b))
        for i in filter(parte, range(len(todos))):
            regs[i] = registro(i)
    fim_novos = BASE + len(out.b)
    for i in range(nuni, len(todos)):
        ordem[todos[i].pedaco].append(i)
    def por_pedaco(ls):
        ps = [out.poe(struct.pack(">H", len(x)) + b"".join(struct.pack(">I", r) for r in x)) if x else 0 for x in ls]
        return out.poe(b"".join(struct.pack(">I", p) for p in ps))
    lista_u = por_pedaco([[regs[i] for i in x] for x in ordem])
    novo_e = {}
    for r, g in subst.items():
        novo_e[r] = out.poe(rom[r:r + 0x22] + grava_gatilhos(g))
    ini_e = len(out.b)
    lista_e = por_pedaco([[novo_e.get(r, r) for r in x] for x in estr])
    fim_e = len(out.b)
    tab_s = out.poe(b"".join(struct.pack(">h", s) for s in slot))
    volta = [i for i in range(len(todos)) if todos[i].perto]
    volta += [volta[-1]] * (-len(volta) % 80)       # múltiplo de NP_POR_VOLTA
    tab_v = out.poe(b"".join(struct.pack(">HHH", TOPO + slot[i] & 0xFFFF, todos[i].x, todos[i].y) for i in volta))
    a, esp = l(DESC + 0x3E), bytearray()
    while l(a):
        esp += struct.pack(">I", TOPO + slot[idx_de[l(a) - TOPO]]); a += 4
    lista_v = out.poe(bytes(esp) + rom[a:a + 8])
    vida = out.poe(b"".join(struct.pack(">IH", d, v) for d, v in C.VIDA.items()) + bytes(6))
    # todo soldado novo que nasce dormente sai um de cada vez (NpAtiva põe na fila em vez de ativar)
    espera = [TOPO + slot[i] & 0xFFFF for i in range(nuni, len(todos)) if todos[i].flags == 0x43 and not todos[i].movel]
    lista_esp = out.poe(struct.pack(f">H{len(espera)}H", len(espera), *espera))
    struct.pack_into(">H", out.b, d0 + 0x26, len(todos))
    struct.pack_into(">I", out.b, d0 + 0x3E, lista_v)
    struct.pack_into(">I", out.b, d0 + 0x42, lista_e)
    struct.pack_into(">I", out.b, d0 + 0x46, lista_u)
    struct.pack_into(">I", out.b, d0 + 0x50, tab_s)
    struct.pack_into(">I", out.b, d0 + 0x54, total)
    struct.pack_into(">IIIIIIHH", out.b, cab - BASE, lista_esp, marcas[1], marcas[2], fim_novos, tab_v, vida,
                     len(volta) // 80, 0)
    ativos = sum(1 for u in novos if u.flags == 0x4B)
    n_ref = sum(1 for u in novos if u.flags == 0x43)
    if total - l(DESC + 0x54) > (C.PREVISTOS + n_ref) * TAM_FIXO and not vazio:
        print(f"  AVISO: slots cresceram {total - l(DESC + 0x54)} bytes, mais que o previsto "
              f"({(C.PREVISTOS + n_ref) * TAM_FIXO}); aumente PREVISTOS")
    print(f"{type(C).__name__}: {len(novos)} novas ({ativos} em campo, {len(novos) - ativos} de reforço), "
          f"slots {total} bytes (+{total - l(DESC + 0x54)})")
    print("  cortes:", "; ".join(cortes) or "nenhum")
    if cams:
        print("  pior folga:", min(c[0] for c in cams.values()), "bytes,", min(c[1] for c in cams.values()), "tiles além da reserva")

    def ruinas():
        # Prédio destruído: o jogo ($A8FC) usa a peça das ruínas, 16 bytes ANTES do registro. As cópias
        # com ela vão para o fim, sem mudar nenhum outro endereço: os pousos já salvos continuam valendo.
        certo = {a: out.poe(rom[r - 16:r + 0x22] + grava_gatilhos(subst[r])) + 16 for r, a in novo_e.items()}
        for o in range(ini_e, fim_e, 2):
            a = struct.unpack_from(">I", out.b, o)[0]
            if a in certo:
                struct.pack_into(">I", out.b, o, certo[a])
    return a_desc, todos, nuni, ruinas


CAMPANHAS = [Hawaii(), Baja()]


def gera(vazio=False, orc=None):
    out = Saida()
    out.poe(bytes(40))                                  # campanha -> descritor
    feitos, ruinas = {}, []
    for C in CAMPANHAS:
        if not (AQUI / C.HEAP).exists():
            print(f"{type(C).__name__}: sem {C.HEAP}; rode com --vazio, mdpatch e medir_newplus.py")
            vazio_aqui = True
        else:
            vazio_aqui = vazio
        a, todos, n, r = monta(C, out, vazio_aqui, orc == C.N)
        struct.pack_into(">I", out.b, 4 * C.N, a)
        feitos[C.N] = (todos, n); ruinas.append(r)
    versao = zlib.crc32(bytes(out.b)) & 0xFFFF
    for r in ruinas:
        r()
    (AQUI / "newplus.bin").write_bytes(out.b)
    (AQUI / "newplus.inc").write_text(
        "; gerado por gerar_newplus.py\n"
        f"NP_BASE         equ ${BASE:X}         ; campanha -> descritor NEW+ (long, 0 = sem)\n"
        f"NP_CAB          equ ${CAB:X}            ; cabeçalho antes do descritor:\n"
        "NP_C_ESPERA     equ -$1C            ;   .w n, n slots.w: reforço que sai um de cada vez (NpAtiva)\n"
        "NP_C_REG_INI    equ -$18            ;   registros de quem só existe perto da câmera\n"
        "NP_C_REG_NOVOS  equ -$14            ;   registros das unidades novas\n"
        "NP_C_REG_FIM    equ -$10\n"
        "NP_C_VOLTA      equ -$C             ;   slot, X e Y de cada um deles\n"
        "NP_C_VIDA       equ -8              ;   definição.l, vida.w ... 0 (NpVida)\n"
        "NP_C_BLOCOS     equ -4              ;   .w blocos de NP_POR_VOLTA\n"
        f"NP_FIM          equ ${BASE + len(out.b):X}\n"
        f"NP_VERSAO       equ ${versao:X}           ; pouso salvo só vale com os mesmos dados\n",
        encoding="utf-8")
    print(f"dados {len(out.b)} bytes")
    return feitos


if __name__ == "__main__":
    orc = int(sys.argv[sys.argv.index("--orc") + 1]) if "--orc" in sys.argv else None
    feitos = gera("--vazio" in sys.argv, orc)
    if "--mapa" in sys.argv:
        from PIL import Image, ImageDraw
        c, fundo, saida = sys.argv[sys.argv.index("--mapa") + 1:][:3]
        todos, n = feitos[int(c)]
        im = Image.open(fundo).convert("RGB"); d = ImageDraw.Draw(im)
        esc = im.width / (w(CAMPANHAS[int(c)].DESC + 0xE) * 8)
        cor = {v[0]: c for (k, v), c in zip(TIPOS.items(), ("red", "orange", "yellow", "magenta", "cyan", "white",
                                                         "white", "blue", "lime"))}
        for i, u in enumerate(todos):
            if u.d in cor:
                c = cor[u.d]; x, y, r = u.x * esc, u.y * esc, max(2, 10 * esc)
                d.ellipse((x - r, y - r, x + r, y + r), fill=None if u.flags == 0x43 else c,
                          outline=c if i >= n else "black", width=max(1, int(4 * esc)))
        im.save(saida)
