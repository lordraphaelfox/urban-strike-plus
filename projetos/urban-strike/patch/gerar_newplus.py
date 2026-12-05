"""Gera a Hawaii do NEW+ (newplus.bin + newplus.inc): a campanha original com mais inimigos.

python gerar_newplus.py [--mapa saida.png]

Tudo é montado a partir da ROM original: registros de unidade refeitos (os slots na RAM têm de
ter os móveis antes dos parados), listas por pedaço, tabela de slots e gatilhos. As posições
saem dos GRUPOS abaixo, sorteadas no terreno (newplus_terreno.png, 1 ponto = 8 px: 0 prédio,
1 água, 2 areia, 3 terra, 4 mata), longe de prédios e reféns, dentro do orçamento de memória
de cada janela de 2x2 pedaços. Ver NOTAS.md, "NEW+".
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
DESC = 0x1A4BC6                 # Hawaii
TOPO = 0xFFFB56                 # slots descem daqui
TAM_FIXO, TAM_MOVEL = 0xE, 0x2A
SEMENTE = 41                    # a que deixou menos telas vazias
PREVISTOS = 255                 # unidades em campo estimadas (memória fixa dos slots)
RESERVA = 2000                  # heap que tem de sobrar em repouso numa janela

rom = ROM.read_bytes()
w = lambda a: struct.unpack_from(">H", rom, a)[0]
l = lambda a: struct.unpack_from(">I", rom, a)[0]

# tipo: definição, custo de heap, tiles
TIPOS = {
    "P": (0x19EF86, 400, 4), "M": (0x19EFD8, 400, 4), "L": (0x19F02A, 400, 4),
    "S": (0x1A1010, 400, 8),      # soldado com míssil
    "H": (0x1A219E, 528, 34),     # Humvee
    "A": (0x1A1B02, 528, 12),     # abrigo antiaéreo
    "G": (0x1A11BE, 528, 52),     # lancha
}
# Os novos só existem como objetos perto da câmera (NpVolta, em newplus.asm)
PERTO_X, PERTO_Y = 270, 180
INICIO = 3160, 2384              # base do jogador: fica livre
VAZIO = 190                     # distância a partir da qual um trecho de estrada ganha um posto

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
# Patrulhas a pé: (nome, x, y, tipos, direção, roteiro). O roteiro repete para sempre: pares
# (quadros, botões do controle): 1 = frente, 4/8 = gira, 0 = parado.
IDA_VOLTA = ((250, 1), (250, 1), (64, 8), (250, 1), (250, 1), (64, 8))     # 150 px
PATRULHAS = [
    ("estrada do norte", 1060, 495, "LLP", 21, IDA_VOLTA),
    ("estrada do oeste", 490, 525, "LLM", 9, IDA_VOLTA),
]
# Saem junto com um soldado original que o jogo já solta de uma cabana: {índice original: tipos}
JUNTO = {47: "LL", 111: "LLM", 119: "LLM", 160: "LL", 77: "LL", 133: "LL"}
# Saem do prédio destruído: {slot da estrutura: tipos}
PREDIOS = {0: "PLLL", 19: "PLLL", 20: "PLLL", 34: "PLLL", 79: "PLLLM", 83: "PLLLM"}


class Terreno:
    def __init__(self):
        from PIL import Image
        im = Image.open(AQUI / "newplus_terreno.png")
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
    def __init__(s, d, x, y, z=0, dire=0, flags=0x4B, script=0, sobre=None, gat=()):
        s.d, s.x, s.y, s.z, s.dire, s.flags, s.script, s.gat = d, x, y, z, dire, flags, script, list(gat)
        s.tipo15 = 0x81 if script else 0
        s.sobre = sobre          # registro original
        s.pedaco = y // 512 * 7 + x // 512
        # só existe perto da câmera: inimigo parado
        s.custo = next((t[1:] for t in TIPOS.values() if t[0] == d), None)
        s.perto = s.custo is not None and not s.movel

    @property
    def movel(s):
        return bool(s.tipo15 & 0x80)


def monta():
    random.seed(SEMENTE)
    ter = Terreno()
    npeds, nuni, nest = w(DESC), w(DESC + 0x26), w(DESC + 0x28)
    tab = l(DESC + 0x50)
    desl = [struct.unpack_from(">h", rom, tab + 2 * i)[0] for i in range(nuni)]
    idx_de = {d: i for i, d in enumerate(desl)}
    orig, ped_de = [None] * nuni, [None] * nuni
    ordem = [[] for _ in range(npeds)]
    for p, regs in enumerate(listas(l(DESC + 0x46), npeds)):
        for r in regs:
            i = idx_de[l(r + 8) - 0x1000000 - (TOPO - 0x1000000) if l(r + 8) > 0xFFFFFF else l(r + 8) - TOPO]
            u = Unidade(l(r), w(r + 14), w(r + 12), sobre=r, gat=le_gatilhos(r + 0x1A))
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
    cams = {(x, y): [h - RESERVA, t - 44]
            for x, y, h, t in json.loads((AQUI / "newplus_heap.json").read_text())}

    def afeta(x, y):
        return [c for k, c in cams.items() if abs(k[0] - x) <= PERTO_X and abs(k[1] - y) <= PERTO_Y]

    def livre(x, y, t, folga=20):
        c = ter.em(x, y)
        if t == "G":
            return all(ter.em(x + a, y + b) == 1 for a in (-40, 0, 40) for b in (-32, 0, 32))
        if c not in (2, 3, 4) or not (24 <= x < 3540 and 24 <= y < 2520):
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

    # 1. reforços primeiro: o índice nos gatilhos é um byte
    reforco = {}                                        # índice original -> novos índices
    def dormente(x, y, tipos, r0, r1):
        ids, perto = [], []
        for t in tipos:
            p = acha(x, y, t, r0, r1, perto)
            if not p:
                continue
            u = Unidade(TIPOS[t][0], *p, dire=random.randrange(24), flags=0x43)
            ocupado.append(p); perto.append(p)
            ids.append(nuni + len(novos)); novos.append(u)
        return ids
    for i, tipos in JUNTO.items():
        assert orig[i].flags == 0x43, i
        reforco[i] = dormente(orig[i].x, orig[i].y, tipos, 18, 64)
    predio = {}
    for s, tipos in PREDIOS.items():
        x0, y0, x1, y1 = [v for v in (w(por_slot[s] + 6) * 8, w(por_slot[s] + 4) * 8, w(por_slot[s] + 10) * 8, w(por_slot[s] + 8) * 8)]
        predio[s] = dormente((x0 + x1) // 2, y1 + 24, tipos, 4, 90)
    assert nuni + len(novos) <= 256

    # 2. grupos, com o orçamento de cada janela
    for c in cams.values():
        c[0] -= len(novos) * TAM_FIXO + PREVISTOS * TAM_FIXO
    cortes, patrulha = [], []
    if "--vazio" in sys.argv:               # só para medir a memória livre (medir_newplus.py)
        GRUPOS.clear(); CLAREIRAS.clear(); PATRULHAS.clear(); novos.clear(); reforco.clear(); predio.clear()
    if '--orc' in sys.argv:
        for y in range(112, 2440, 256):
            print(y, *(f'{cams[x, y][0]:6}' for x in range(160, 3440, 256)))
    for nome, x, y, tipos, dire, script in PATRULHAS:
        for k, t in enumerate(tipos):                   # em fila, um pouco torta
            a = dire * math.pi / 12
            px, py = int(x - 26 * k * math.cos(a) + 5 * (k % 2)), int(y - 13 * k * math.sin(a) + 5 * (k % 2))
            assert ter.em(px, py) in (2, 3, 4), nome
            patrulha.append(Unidade(TIPOS[t][0], px, py, dire=dire, script=script))
            ocupado.append((px, py))
            for c in cams:                              # móvel: existe no pedaço carregado todo
                if abs(round(c[0] / 512) * 512 - px) <= 512 and abs(round(c[1] / 512) * 512 - py) <= 512:
                    cams[c][0] -= 440; cams[c][1] -= 4
    feitos = {g[0]: [] for g in GRUPOS}
    fortes = list(GRUPOS)
    def extra(nome, x, y, tipos, r1):
        f = []
        for t in tipos:
            custo, tl = TIPOS[t][1:]
            p = acha(x, y, t, 6, r1, [q[1] for q in f])
            js = p and afeta(*p)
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
                js = afeta(*p)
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
        if not volta:                   # clareiras antes de engrossar os pontos fortes
            for x, y, tipos in CLAREIRAS:
                extra(f"clareira {x},{y}", x, y, tipos, 100 if len(tipos) > 4 else 60)
    # trechos de estrada (ou terra) ainda longe de qualquer inimigo: um posto em cada
    if CLAREIRAS:
        pontos = [(x, y) for y in range(40, 2500, 24) for x in range(40, 3530, 24) if ter.em(x, y) == 3
                  and math.hypot(x - INICIO[0], y - INICIO[1]) > 480]
        while pontos:
            d = {p: min(math.hypot(p[0] - a, (p[1] - b) * 1.4) for a, b in ocupado) for p in pontos}
            p = max(pontos, key=d.get)
            if d[p] < VAZIO:
                break
            if not extra(f"posto {p[0]},{p[1]}", *p, random.choice(("LLM", "PLL", "LML", "LLLM")), 50):
                GRUPOS.pop()
            pontos = [q for q in pontos if q != p and math.hypot(q[0] - p[0], q[1] - p[1]) > 60]
    for g in GRUPOS:
        f = feitos[g[0]]
        if len(f) < len(g[3]):
            cortes.append(f"{g[0]} {len(f)}/{len(g[3])}")
        for t, p, *_ in f:
            novos.append(Unidade(TIPOS[t][0], *p, dire=random.randrange(24)))
    novos += patrulha

    # 3. gatilhos: quem ativa um original ativa também os companheiros
    def com_reforco(gat):
        out = []
        for e, c in gat:
            if c[0] == 6 and c[1] == 2:
                idx = list(c[3:3 + c[2]])
                mais = [k for i in idx for k in reforco.get(i, ())]
                if mais:
                    usados.update(i for i in idx if i in reforco)
                    e, c = ativa(e, idx + mais)
            out.append((e, c))
        return out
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

    out = bytearray()
    def poe(b):
        a = BASE + len(out)
        out.extend(b)
        if len(out) & 1:
            out.append(0)
        return a
    desc = bytearray(rom[DESC:DESC + 0x70 + 4 * npeds])       # +70: uma entrada por pedaço
    poe(desc)
    scripts = {}
    for u in novos:
        if u.script:
            if u.script not in scripts:
                scripts[u.script] = poe(bytes([1, 255]) + bytes(0x16) + bytes(v for p in u.script for v in p) + bytes(4))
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
        return poe(bytes(r) + grava_gatilhos(u.gat) + (b"" if u.gat else b"\0\0"))
    # ordem na ROM: fixos, originais que só existem perto da câmera, novos (parados e móveis)
    regs, marcas = [0] * len(todos), []
    for parte in (lambda i: i < nuni and not todos[i].perto, lambda i: i < nuni and todos[i].perto, lambda i: i >= nuni):
        marcas.append(BASE + len(out))
        for i in filter(parte, range(len(todos))):
            regs[i] = registro(i)
    fim_novos = BASE + len(out)
    for i in range(nuni, len(todos)):
        ordem[todos[i].pedaco].append(i)
    def por_pedaco(ls):
        ps = [poe(struct.pack(">H", len(x)) + b"".join(struct.pack(">I", r) for r in x)) if x else 0 for x in ls]
        return poe(b"".join(struct.pack(">I", p) for p in ps))
    lista_u = por_pedaco([[regs[i] for i in x] for x in ordem])
    novo_e = {}
    for r, g in subst.items():
        novo_e[r] = poe(rom[r:r + 0x22] + grava_gatilhos(g))
    ini_e = len(out)
    lista_e = por_pedaco([[novo_e.get(r, r) for r in x] for x in estr])
    fim_e = len(out)
    tab_s = poe(b"".join(struct.pack(">h", s) for s in slot))
    volta = [i for i in range(len(todos)) if todos[i].perto]
    volta += [volta[-1]] * (-len(volta) % 80)       # múltiplo de NP_POR_VOLTA
    tab_v = poe(b"".join(struct.pack(">HHH", TOPO + slot[i] & 0xFFFF, todos[i].x, todos[i].y) for i in volta))
    a, esp = l(DESC + 0x3E), bytearray()
    while l(a):
        esp += struct.pack(">I", TOPO + slot[idx_de[l(a) - TOPO]]); a += 4
    lista_v = poe(bytes(esp) + rom[a:a + 8])
    struct.pack_into(">H", out, 0x26, len(todos))
    struct.pack_into(">I", out, 0x3E, lista_v)
    struct.pack_into(">I", out, 0x42, lista_e)
    struct.pack_into(">I", out, 0x46, lista_u)
    struct.pack_into(">I", out, 0x50, tab_s)
    struct.pack_into(">I", out, 0x54, total)
    versao = zlib.crc32(bytes(out)) & 0xFFFF
    # Prédio destruído: o jogo ($A8FC) usa a peça das ruínas, 16 bytes ANTES do registro. As cópias
    # com ela vão para o fim, sem mudar nenhum outro endereço: os pousos já salvos continuam valendo.
    certo = {a: poe(rom[r - 16:r + 0x22] + grava_gatilhos(subst[r])) + 16 for r, a in novo_e.items()}
    for o in range(ini_e, fim_e, 2):
        a = struct.unpack_from(">I", out, o)[0]
        if a in certo:
            struct.pack_into(">I", out, o, certo[a])
    (AQUI / "newplus.bin").write_bytes(out)
    (AQUI / "newplus.inc").write_text(
        "; gerado por gerar_newplus.py\n"
        f"NP_BASE         equ ${BASE:X}\n"
        f"NP_REG_INI      equ ${marcas[1]:X}         ; registros de quem só existe perto da câmera\n"
        f"NP_REG_NOVOS    equ ${marcas[2]:X}         ; registros das unidades novas\n"
        f"NP_REG_FIM      equ ${fim_novos:X}\n"
        f"NP_VOLTA        equ ${tab_v:X}         ; slot, X e Y de cada um deles\n"
        f"NP_QTD          equ {len(volta)}\n"
        f"NP_VERSAO       equ ${versao:X}           ; pouso salvo só vale com os mesmos dados\n",
        encoding="utf-8")
    ativos = sum(1 for u in novos if u.flags == 0x4B)
    print(f"{len(novos)} novas ({ativos} em campo, {len(novos) - ativos} de reforço), slots {total} bytes "
          f"(+{total - l(DESC + 0x54)}), dados {len(out)} bytes")
    print("cortes:", "; ".join(cortes) or "nenhum")
    print("pior folga:", min(c[0] for c in cams.values()), "bytes,", min(c[1] for c in cams.values()), "tiles além da reserva")
    return todos, nuni


if __name__ == "__main__":
    todos, n = monta()
    if "--mapa" in sys.argv:
        from PIL import Image, ImageDraw
        fundo, saida = sys.argv[sys.argv.index("--mapa") + 1:][:2]
        im = Image.open(fundo).convert("RGB"); d = ImageDraw.Draw(im)
        cor = {v[0]: c for (k, v), c in zip(TIPOS.items(), ("red", "orange", "yellow", "magenta", "cyan", "white", "white"))}
        for i, u in enumerate(todos):
            if u.d in cor:
                c = cor[u.d]
                d.ellipse((u.x - 10, u.y - 10, u.x + 10, u.y + 10), fill=None if u.flags == 0x43 else c,
                          outline=c if i >= n else "black", width=4)
        im.save(saida)
