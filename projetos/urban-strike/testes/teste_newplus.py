"""NEW+ (headless, cada caso num processo). Rodar: python teste_newplus.py [ROM]. Sai 0/1.

- NEW usa a Hawaii original; NEW+ usa a nova; o modo fica guardado no slot e volta no CONTINUE.
- Pouso salvo em NEW+ (a RAM maior ainda cabe na SRAM) e volta ao ponto, com os inimigos novos.
- Vitória: volta ao menu, com o slot no início da Hawaii. Derrota: repete em NEW+.
- Prédio destruído no NEW+ tem a peça das ruínas (sem ela o mapa virava lixo).
- Soldados que morrem juntos têm cada um a sua animação; sem memória para ela, o tiro passa.
- Baja: barco e helicóptero com 150 de vida (no NEW, os originais); barcos só na água; soldado das plataformas
  só no piso cinza do convés (gerar_conves.py).
- Reforço de prédio destruído sai dos destroços um de cada vez (NpAtiva/NpSolta), não todos juntos, e nasce em cima
  da ruína. Usa uma
  montagem própria com -D NP_TESTE=1 (destrói a estrutura pedida em $FFFF10), feita das fontes atuais.
- Baja: nenhum inimigo novo em campo a menos de SEGURO px do início (a fragata).
- 1P, 2P e widescreen, na Hawaii e na Baja: combate ao acaso pelo mapa todo, sem parar e sem a pilha chegar na RAM
  do mod. Quem morreu não volta.
"""
import random
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import us  # noqa: E402
import teste_save as ts  # noqa: E402
from teste_transicoes import encerra  # noqa: E402

S = us.simbolo
DESC, NP = 0xFF4542, S("NP_BASE")
_rom = Path(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else us.ROM_MOD).read_bytes()
BASE = int.from_bytes(_rom[NP:NP + 4], "big")              # descritor NEW+ da Hawaii
BAJA = int.from_bytes(_rom[NP + 4:NP + 8], "big")          # e o da Baja
MAIN_RIG = int.from_bytes(_rom[0x1A4B9E + 8:0x1A4BA2 + 8], "big")
PILHA_INI, PILHA_FIM = 0xFFFBC4, 0xFFFC60


def voa(md, plus=True, dois=False, campanha=0):
    us.jogadores(md, dois)
    us.marca_plus(md, plus)
    us.abre_slots(md)
    if campanha:
        md.w16(0xFF10C2, campanha)
    for _ in range(3):                              # slot cheio pede confirmação
        if us.voando(md):
            break
        us.ate_tela(md, us.voando, max_frames=9000)
    md.run(120)


def modos(rom):
    md = ts.abre(rom); voa(md, False)
    assert md.r32(DESC) == 0x1A4BC6 and not md.r8(S("v_plus")), "NEW não é a Hawaii original"
    md.reset(); us.ate_menu(md); md.run(30); voa(md)
    assert md.r32(DESC) == BASE, "NEW+ não usou os dados novos"
    md.reset(); us.ate_menu(md); md.run(30)
    assert ts.continua(md) or us.voando(md)
    assert md.r32(DESC) == BASE and md.r8(S("v_plus")) == 1, "CONTINUE perdeu o NEW+"


def pouso(rom, dois):
    md = ts.abre(rom); voa(md, True, dois)
    md.run(200, "UP")
    ts.pos_na(md, 1369, 2000); md.run(900)
    h = md.r32(0xFF49B4)
    md.w16(h + 0x2C, 1000); md.w16(0xFF10D6, 100)
    assert ts.forca_pouso(md), "não salvou no meio do combate"
    tam = int.from_bytes(ts.sram(md)[ts.REG + 0x14:ts.REG + 0x16], "big")
    onde, n = ts.ponto(md)[:2], md.r16(0xFF49C4)
    md.reset(); us.ate_menu(md); md.run(30)
    assert ts.continua(md), "não voltou"
    p = ts.ponto(md)
    assert md.r32(DESC) == BASE and abs(p[0] - onde[0]) < 60 and abs(p[1] - onde[1]) < 60, (p, onde)
    assert ts.vivo(md)
    print(f"{tam} bytes de {ts.CAP}; {n} objetos")


def vence(md, chegou, quadros=600):
    """Força a vitória e aperta START nas telas até chegou(md)."""
    for _ in range(60):                             # no começo da fase ($12FC 0 ou 2) o jogo desfaz o $2E
        if md.r16(0xFF12FC) not in (0, 2):
            break
        md.run(10)
    md.run(30)
    encerra(md)
    for i in range(quadros):
        md.run(30)
        if chegou(md):
            return
        if i % 4 == 0:
            md.run(8, "START")
    raise AssertionError("não chegou depois da vitória")


def em_jogo(desc):
    return lambda md: md.r32(DESC) == desc and md.r32(0xFF49B4) and not us.no_menu(md) and md.r16(0xFF12FC) < 0x26


def vitoria(rom, dois=False):
    """Hawaii -> Baja (NEW+) -> Main Rig (original; no 2P é pulada) -> menu, slot no início da Mexico."""
    md = ts.abre(rom); voa(md, True, dois)
    assert ts.forca_pouso(md)
    vence(md, lambda md: em_jogo(BAJA)(md) and us.voando(md))
    assert md.r16(0xFF13E4) == 1 and md.r8(S("v_plus")) == 1
    if not dois:
        vence(md, em_jogo(MAIN_RIG))
        assert md.r16(0xFF13E4) == 2
        md.run(300)
    vence(md, us.no_menu)
    md.run(60)
    assert md.r8(S("v_valido")) & 0x11 == 1, f"slot {md.r8(S('v_valido')):02X}: devia ter só o início"
    assert ts.sram(md)[ts.REG + 4:ts.REG + 6] == b"\0\3", "o slot não ficou na Mexico"
    assert md.r8(S("v_menuCont")) == 1
    us.abre_slots(md); us.ate_tela(md, us.voando, max_frames=9000); md.run(120)
    assert md.r16(0xFF13E4) == 3 and md.r8(S("v_plus")) == 1
    assert md.r32(DESC) == int.from_bytes(_rom[0x1A4B9E + 12:0x1A4BA2 + 12], "big"), "a Mexico ainda é a original"
    vence(md, lambda md: md.r16(0xFF13E4) == 4 and us.voando(md))   # dali em diante, o jogo segue
    md.reset(); us.ate_menu(md); md.run(30)
    us.marca_plus(md, False); us.abre_slots(md)     # NEW normal depois de NEW+
    for _ in range(3):
        if us.voando(md):
            break
        us.ate_tela(md, us.voando, max_frames=9000)
    assert md.r32(DESC) == 0x1A4BC6


def derrota(rom):
    md = ts.abre(rom); voa(md)
    encerra(md, 6); md.run(600)
    us.ate_tela(md, us.voando, max_frames=12000)
    assert md.r32(DESC) == BASE


def ruinas(rom):
    """Prédio destruído: o jogo lê a peça das ruínas 16 bytes antes do registro; a cópia do NEW+ tem de levá-la."""
    d = Path(rom).read_bytes()
    w, l = (lambda a: int.from_bytes(d[a:a + 2], "big")), (lambda a: int.from_bytes(d[a:a + 4], "big"))

    def regs(desc):
        listas = [l(l(desc + 0x42) + 4 * p) for p in range(w(desc))]
        return {l(r + 0x1E): r for q in listas if q for r in (l(q + 2 + 4 * k) for k in range(w(q)))}
    a, b = regs(0x1A4BC6), regs(BASE)
    assert a.keys() == b.keys() and len(a) > 100
    ruins = [hex(e) for e in a if d[a[e] - 16:a[e] + 0x1E] != d[b[e] - 16:b[e] + 0x1E]]
    assert not ruins, f"estruturas sem a peça das ruínas: {ruins}"


def avulsas(md):
    """Animações de morte criadas fora da reserva do jogo, que só tem uma (NpMorte)."""
    n, x = 0, md.r32(0xFF49A8) & 0xFFFFFF
    for _ in range(200):
        if not x:
            break
        slot = md.r32(x + 8) & 0xFFFFFF
        if md.r8(x + 0xE) & 0x20 and not md.r32(x + 0x40) and slot > 0xFF0000:
            n += md.r32(md.r32(slot) & 0xFFFFFF) == 0x19D516
        x = md.r32(x) & 0xFFFFFF
    return n


def mortes(rom):
    """Três soldados comuns morrem juntos: a reserva do jogo só tem uma animação. No NEW+ todos têm a sua."""
    md = ts.abre(rom)

    def efeitos(plus, n=3):
        md.reset(); us.ate_menu(md); md.run(30); voa(md, plus)
        livre = md.r32(0xFF4986)
        x, y, _ = ts.ponto(md)
        nos, q = [], md.r32(0xFF505C)                       # fila de efeitos com hora marcada ($F1E0)
        for _ in range(n):
            nos.append(q); q = md.r32(q)
        p32 = lambda a, v: md.write(a, (v & 0xFFFFFFFF).to_bytes(4, "big"))
        p32(0xFF505C, q); p32(q + 4, 0)
        for i, k in enumerate(nos):
            p32(k, nos[i + 1] if i + 1 < n else 0); p32(k + 4, nos[i - 1] if i else 0)
            p32(k + 8, 0); p32(k + 12, 0x1A2D40)            # tabela de morte do soldado comum
            md.w16(k + 16, x + 30 * i - 30); md.w16(k + 18, y - 40); md.w16(k + 20, 0)
        p32(0xFF5054, nos[0]); p32(0xFF5058, nos[-1]); md.w16(0xFF5064, n)
        vistos = 0
        for _ in range(40):
            md.run(1)
            vistos = max(vistos, avulsas(md) + (md.r32(0xFF4F48) == 0))
        md.run(400)
        assert ts.vivo(md) and md.r32(0xFF4F48) and not avulsas(md), "animação não terminou"
        return vistos, livre, md.r32(0xFF4986)
    a, b = efeitos(False), efeitos(True)
    print("animações juntas: NEW", a[0], "NEW+", b[0], "heap", b[1:], end="")
    assert a[0] == 1 and b[0] == 3, (a, b)


def indestrutivel(rom):
    """Sem a animação de morte (reserva ocupada e pouca memória) o soldado comum não morre: o tiro
    passa. Com memória de novo, morre normalmente."""
    md = ts.abre(rom); voa(md, True)
    dados = Path(rom).read_bytes()
    R = lambda a: int.from_bytes(dados[a:a + 4], "big") & 0xFFFFFF
    p32 = lambda a, v: md.write(a, (v & 0xFFFFFFFF).to_bytes(4, "big"))

    def soldados():
        r, x = [], md.r32(0xFF49A8) & 0xFFFFFF
        for _ in range(300):
            if not x:
                break
            s = md.r32(x + 8) & 0xFFFFFF
            if s > 0xFF0000 and md.r8(s + 8) & 8 and not md.r8(s + 8) & 0x20:
                e = R(R(md.r32(s) & 0xFFFFFF) + 0x32)
                if e and R(e) == 0xFF4F48:
                    r.append((x, s))
            x = md.r32(x) & 0xFFFFFF
        return r
    rnd, vistos, mortos, f, indevidas, livres = random.Random(1), set(), set(), 0, 0, 0
    depois = set()
    while f < 4000 or (len(depois) <= 5 and f < 20000):
        o = md.r32(0xFF49B4)
        if o and md.r16(0xFF12FC) < 0x26:
            md.w16(o + 0x2C, 1000); md.w16(0xFF10D6, 100)
            for a in (0xFFB190, 0xFFB1D0, 0xFFB210):
                md.w16(a + 0x12, 500)
        sl = soldados(); vistos |= {s for _, s in sl}
        if not sl or f % 1600 == 0:                 # sem alvo, ou preso em alvos que o tiro não alcança
            if f % 80 == 0:
                ts.pos_na(md, rnd.randrange(200, 3400), rnd.randrange(200, 2400))
        else:
            for x, _ in sl:
                md.w16(x + 0x2C, 1)
            if f % 120 == 0:
                p = md.r32(sl[(f // 120) % len(sl)][0] + 0x22) & 0xFFFFFF
                ts.pos_na(md, md.r16(p) + rnd.randrange(-60, 60), md.r16(p + 4) + rnd.randrange(20, 90))
        b = [k for k in ("UP", "LEFT", "RIGHT", "DOWN") if rnd.random() < .2] + [rnd.choice("ABC")]
        for i in range(8):
            preso = f < 4000 and sl                  # reserva ocupada e só 256 bytes livres
            if preso:
                res, heap = md.r32(0xFF4F48), md.r32(0xFF4986)
                p32(0xFF4F48, 0); p32(0xFF4986, 8)
            md.run(1, *(b if i < 4 else [])); f += 1
            agora = {s for s in vistos if md.r8(s + 8) & 0x20} - mortos
            if preso:
                # memória vagou no meio do quadro (objeto liberado, animação devolvida): aí morrer é o certo
                solto = md.r32(0xFF4986) >= 32 or md.r32(0xFF4F48)
                indevidas += 0 if solto else len(agora)
                livres += len(agora) if solto else 0
                p32(0xFF4986, heap + md.r32(0xFF4986) - 8)
                if not md.r32(0xFF4F48):
                    p32(0xFF4F48, res)
            elif f > 4000:
                depois |= agora
            mortos |= agora
        if f == 4000:
            presos = len(vistos)
    print(f"sem memória: {indevidas} morreram sem animação de {presos} (mais {livres} quando vagou); "
          f"depois: {len(depois)} morreram", end="")
    # Tiro letal nunca passa (NpDano). Colisão ($C6D0 -> $F238 -> $B486) destrói o objeto direto, sem dano:
    # aí o soldado some como no jogo original. É raro (2 de 33 no pior caso medido a 400%).
    assert presos >= 3 and indevidas <= max(2, presos // 10) and len(depois) > 5, (presos, indevidas, len(depois))
    assert ts.vivo(md)


def objetos(md, dados):
    """(objeto, definição) de quem está na tela agora."""
    r, x = [], md.r32(0xFF49A8) & 0xFFFFFF
    for _ in range(300):
        if not x:
            break
        s = md.r32(x + 8) & 0xFFFFFF
        if s > 0xFF0000:
            reg = md.r32(s) & 0xFFFFFF
            if 0 < reg < len(dados) - 4:
                r.append((x, int.from_bytes(dados[reg:reg + 4], "big") & 0xFFFFFF))
        x = md.r32(x) & 0xFFFFFF
    return r


BARCO, HELI = 0x1A1160, 0x1A162C
ORIGINAL = {0: 0x1A4BC6, 1: 0x1A897E}


def agua():
    """Mapa de água da Baja (gerar_terreno.py), com folga de 16 px para a beira das plataformas."""
    from PIL import Image
    im = Image.open(AQUI.parent / "patch/newplus_terreno_baja.png")
    w, h = im.size
    px = im.load()
    return lambda x, y: any(px[min(max(x // 8 + dx, 0), w - 1), min(max(y // 8 + dy, 0), h - 1)] == 1
                            for dx in (-2, 0, 2) for dy in (-2, 0, 2))


def caos(rom, semente, dois, wide, quadros=40000, campanha=0):
    rnd = random.Random(semente)
    md = ts.abre(rom, wide); voa(md, True, dois, campanha)
    md.write(PILHA_INI, b"\xa5" * (PILHA_FIM - PILHA_INI))
    dados = Path(rom).read_bytes()
    D = (BASE, BAJA)[campanha]
    assert md.r32(DESC) == D
    larg, alt = 8 * int.from_bytes(dados[D + 0xE:D + 0x10], "big"), 8 * int.from_bytes(dados[D + 0xC:D + 0xE], "big")
    n = int.from_bytes(dados[D + 0x26:D + 0x28], "big")
    n0 = int.from_bytes(dados[ORIGINAL[campanha] + 0x26:ORIGINAL[campanha] + 0x28], "big")
    tab = int.from_bytes(dados[D + 0x50:D + 0x54], "big")
    slots = [0xFFFB56 + int.from_bytes(dados[tab + 2 * i:tab + 2 * i + 2], "big", signed=True) for i in range(n0, n)]
    na_agua = agua() if campanha == 1 else None
    barcos = vidas = 0
    mortos, f, parado, falhas, heap, prox, voos, tam, extra = set(), 0, 0, 0, 10 ** 9, 0, 0, 0, 0
    while f < quadros:
        o = md.r32(0xFF49B4)
        if us.voando(md) and o and md.r16(0xFF12FC) < 0x26:
            voos += 1
            md.w16(o + 0x2C, 1000); md.w16(0xFF10D6, 100); md.w16(0xFF10DE, 3)
            for a in (0xFFB190, 0xFFB1D0, 0xFFB210):        # munição
                md.w16(a + 0x12, 500)
            if f >= prox:
                prox = f + 2500
                if f and not md.r32(0xFF1118):              # pouso no meio do combate: tem de caber
                    assert ts.forca_pouso(md), f"pouso não coube no quadro {f}"
                    tam = max(tam, int.from_bytes(ts.sram(md)[ts.REG + 0x14:ts.REG + 0x16], "big"))
                    md.sram()
                ts.pos_na(md, rnd.randrange(200, larg - 200), rnd.randrange(200, alt - 200))
        b = [x for x in ("UP", "LEFT", "RIGHT", "DOWN", "A", "B", "C") if rnd.random() < (.5 if x in "ABC" else .25)]
        if dois:
            b += ["2:" + x for x in ("UP", "LEFT", "RIGHT", "DOWN", "A", "B", "C") if rnd.random() < .4]
        if not us.voando(md) and rnd.random() < .3:
            b.append("START")
        q, k = md.r32(0xFF2EF8), rnd.randint(6, 30)
        md.run(k, *b); f += k
        parado = parado + 1 if md.r32(0xFF2EF8) == q else 0
        assert parado < 60, f"parou no quadro {f}, vetor {md.r8(0xFFFF00)}"
        heap = min(heap, md.r32(0xFF4986) * 32); falhas += md.r8(0xFF498E)
        if md.r32(DESC) == D and us.voando(md):
            extra += avulsas(md) > 0
            if na_agua:
                for x, d in objetos(md, dados):
                    v = md.r16(x + 0x2C)
                    if d in (BARCO, HELI):
                        vidas += 1
                        assert v <= 150 or v >= 0x8000, f"{d:X} com vida {v}"
                    if d == BARCO and 0 < v < 0x8000:
                        p = md.r32(x + 0x22) & 0xFFFFFF
                        barcos += 1
                        assert na_agua(md.r16(p), md.r16(p + 4)), f"barco em terra em {md.r16(p)},{md.r16(p + 4)}"
            agora = {a for a in slots if md.r8(a + 8) & 0x20}
            if len(agora) < len(mortos) - 5:
                mortos = set()                              # fase recomeçou
            assert mortos <= agora, "inimigo morto voltou"
            mortos = agora
    lista = int.from_bytes(dados[D + 0x42:D + 0x46], "big")             # campo que o save refaz
    if md.r32(DESC) == D:
        for p in range(35):
            q = int.from_bytes(dados[lista + 4 * p:lista + 4 * p + 4], "big")
            for k in range(int.from_bytes(dados[q:q + 2], "big") if q else 0):
                r = int.from_bytes(dados[q + 2 + 4 * k:q + 6 + 4 * k], "big")
                e = int.from_bytes(dados[r + 0x1E:r + 0x22], "big")
                assert md.r32(e + 0xC) == r, f"estrutura {e:X} com outro registro"
    pilha = md.read(PILHA_INI, PILHA_FIM - PILHA_INI)
    fundo = next((PILHA_INI + i for i, v in enumerate(pilha) if v != 0xA5), PILHA_FIM)
    print(f"mortos {len(mortos)}, heap min {heap}, criações negadas {falhas}, save até {tam}, pilha até {fundo:X}, amostras em voo {voos}, com animação avulsa {extra}"
          + (f", barcos vistos {barcos}, vidas conferidas {vidas}" if na_agua else ""))
    assert fundo > PILHA_INI + 16, f"pilha chegou a {fundo:X}"
    assert voos > 200
    assert not na_agua or (barcos > 20 and vidas > 20), (barcos, vidas)


def vida_baja(rom):
    """Barco e helicóptero da Baja: no NEW+ com a vida do barco da Hawaii (150); no NEW, a original.
    A vida do slot ($C) tem de seguir a do objeto: é ela que decide a morte ($B5E6). Com 300 no slot e
    150 no objeto, o objeto chegava a 0, o jogo ignorava os tiros e o helicóptero ficava imortal."""
    dados = Path(rom).read_bytes()
    r, slot = {}, {}
    for plus in (False, True):
        md = ts.abre(rom); voa(md, plus, campanha=1)
        rnd, vistos = random.Random(2), {}
        for f in range(0, 9000, 30):
            o = md.r32(0xFF49B4)
            if o and md.r16(0xFF12FC) < 0x26:
                md.w16(o + 0x2C, 1000)
                if f % 300 == 0:
                    ts.pos_na(md, rnd.randrange(300, 3300), rnd.randrange(300, 2800))
            md.run(30)
            for x, d in objetos(md, dados):
                if d in (BARCO, HELI):
                    vistos[d] = max(vistos.get(d, 0), md.r16(x + 0x2C))
                    sl = md.r32(x + 8) & 0xFFFFFF
                    slot[(plus, d)] = max(slot.get((plus, d), 0), md.r16(sl + 0xC))
        r[plus] = vistos
        md.close()
    print(f"NEW {r[False]}, NEW+ {r[True]}, slots {slot}", end="")
    assert r[True].get(HELI) == 150 and r[True].get(BARCO) == 150, r
    assert slot[(True, HELI)] <= 150 and slot[(True, BARCO)] <= 150, slot
    assert r[False].get(HELI, 300) == 300, r


SOLDADOS = (0x19EF86, 0x19EFD8, 0x19F02A, 0x1A1010)
PLATAFORMAS = {"oeste": (200, 1600, 1330, 2230), "leste": (2250, 1600, 2870, 1980), "norte": (1220, 580, 1850, 950)}


def conves(rom):
    """Baja NEW+: todo soldado numa plataforma está no piso cinza (newplus_terreno_baja.png = 3), não na água nem na parede."""
    from PIL import Image
    im = Image.open(AQUI.parent / "patch/newplus_terreno_baja.png")
    px = im.load()
    dados = Path(rom).read_bytes()
    md = ts.abre(rom); voa(md, True, campanha=1)
    vistos, fora = {}, []
    for nome, (x0, y0, x1, y1) in PLATAFORMAS.items():
        for hy in range(y0 + 60, y1, 150):
            for hx in range(x0 + 60, x1, 200):
                ts.pos_na(md, hx, hy)
                for _ in range(6):
                    md.w16(md.r32(0xFF49B4) + 0x2C, 1000); md.run(30)
                for x, d in objetos(md, dados):
                    p = md.r32(x + 0x22) & 0xFFFFFF
                    if d not in SOLDADOS or not md.r16(x + 0x2C) or md.r16(x + 0x2C) >= 0x8000:
                        continue
                    X, Y = md.r16(p), md.r16(p + 4)
                    k = (md.r32(x + 8), X, Y)
                    if k in vistos or not any(a <= X < c and b <= Y < e for a, b, c, e in PLATAFORMAS.values()):
                        continue
                    vistos[k] = px[X // 8, Y // 8]
                    if vistos[k] != 3:
                        fora.append((X, Y, vistos[k]))
    print(f"soldados nas plataformas {len(vistos)}, fora do convés {len(fora)} {fora[:8]}", end="")
    assert len(vistos) > 60 and not fora


def destroi(rom, camp, s):
    """Destrói o prédio s com o helicóptero em cima; devolve [(quadro, tinha objeto)] de cada reforço que saiu."""
    import tempfile
    tmp = Path(tempfile.mkdtemp())
    raiz = AQUI.parents[2]
    subprocess.run([sys.executable, str(raiz / "ferramentas/mdpatch.py"), str(AQUI.parent), "-D", "NP_TESTE=1",
                    "-o", str(tmp / "t.bin"), "--bps", str(tmp / "t.bps")], check=True, capture_output=True)
    rom = str(tmp / "t.bin")
    dados = Path(rom).read_bytes()
    w = lambda a: int.from_bytes(dados[a:a + 2], "big")
    md = ts.abre(rom, True); voa(md, True, campanha=camp)
    md.write(0xFFFF10, bytes(4))            # o jogo deixa lixo ali; com NP_TESTE isso destruiria alguma coisa
    desc = md.r32(DESC)
    esp = int.from_bytes(dados[desc - 0x1C:desc - 0x18], "big")
    e = 0xFF55DE + 0x1E * s
    r = md.r32(e + 0xC)
    x0, y0, x1, y1 = w(r + 6) * 8, w(r + 4) * 8, w(r + 10) * 8, w(r + 8) * 8
    meus = [0xFF0000 | w(esp + 2 + 2 * k) for k in range(w(esp))]   # os da fila; os deste prédio são os que saem
    ts.pos_na(md, (x0 + x1) // 2, (y0 + y1) // 2)
    ant, iguais = None, 0
    for i in range(200):                    # a câmera anda ~4 px por quadro e passa do ponto
        md.w16(md.r32(0xFF49B4) + 0x2C, 1000); md.run(30)
        c = md.r16(0xFF1374), md.r16(0xFF1372)
        iguais = iguais + 1 if c == ant else 0
        ant = c
        if i >= 10 and iguais >= 3 and abs(c[1] + 112 - (y0 + y1) // 2) < 60:
            break
    assert all(not md.r8(a + 8) & 0xC for a in meus), "reforço já ativo antes"
    md.write(0xFFFF10, e.to_bytes(4, "big"))
    saiu = {}
    for f in range(1200):
        md.run(1); md.w16(md.r32(0xFF49B4) + 0x2C, 1000)
        for a in meus:
            if a not in saiu and md.r8(a + 8) & 8:
                g = md.r32(a) & 0xFFFFFF
                X, Y = w(g + 0xE), w(g + 0xC)                       # a ruína: o meio do retângulo do prédio
                assert abs(X - (x0 + x1) / 2) <= (x1 - x0) * .36 and abs(Y - (y0 + y1) / 2) <= (y1 - y0) * .3,                     f"nasceu fora da ruína: {X},{Y}"
                saiu[a] = (f, md.r32(a + 4) != 0)
    assert all(not md.r8(a + 8) & 4 for a in meus), "ficou na fila"
    return sorted(saiu.values()), len(saiu)


def reforco(rom, camp, s):
    """Os reforços do prédio saem um de cada vez, com intervalo, já como objeto (à vista)."""
    saidas, n = destroi(rom, camp, s)
    q = [f for f, _ in saidas]
    print(f"{('Hawaii', 'Baja')[camp]} prédio {s}: {n} soldados, saem nos quadros {q}", end="")
    assert n >= 3 and len(saidas) == n, (n, saidas)
    assert all(b - a >= 20 for a, b in zip(q, q[1:])), "saíram juntos"
    assert all(o for _, o in saidas), "saiu sem virar objeto"


def inicio_baja(rom):
    """Baja NEW+: nenhum inimigo novo em campo a menos de SEGURO px da fragata (registros dos novos, flags $4B)."""
    sys.path.insert(0, str(AQUI.parent / "patch"))
    from gerar_newplus import Baja
    dados = Path(rom).read_bytes()
    l = lambda a: int.from_bytes(dados[a:a + 4], "big")
    w = lambda a: int.from_bytes(dados[a:a + 2], "big")
    novos, fim = l(BAJA - 0x14), l(BAJA - 0x10)
    perto, n = [], 0
    lista = l(BAJA + 0x46)
    for p in range(w(BAJA)):
        q = l(lista + 4 * p)
        for k in range(w(q) if q else 0):
            r = l(q + 2 + 4 * k)
            if novos <= r < fim and dados[r + 0x14] == 0x4B:
                n += 1
                x, y = w(r + 0xE), w(r + 0xC)
                if ((x - Baja.INICIO[0]) ** 2 + (y - Baja.INICIO[1]) ** 2) ** .5 < Baja.SEGURO:
                    perto.append((x, y))
    print(f"novos em campo {n}, a menos de {Baja.SEGURO} px do início {len(perto)} {perto[:5]}", end="")
    assert n > 100 and not perto


CASOS = {"NEW, NEW+ e CONTINUE": modos, "pouso 1P": lambda r: pouso(r, False), "pouso 2P": lambda r: pouso(r, True),
         "vitória": vitoria, "vitória 2P": lambda rom: vitoria(rom, True), "derrota": derrota, "ruínas": ruinas, "mortes juntas": mortes,
         "soldado sem animação não morre": indestrutivel,
         "vida na Baja": vida_baja, "soldados no convés": conves, "reforço dos destroços": lambda r: reforco(r, 0, 0),
         "reforço dos destroços Baja": lambda r: reforco(r, 1, 13),
         "início da Baja livre": inicio_baja}
for _s, _d, _w in ((1, False, False), (2, True, False), (3, False, True), (4, False, False), (5, True, True), (6, False, False)):
    CASOS[f"caos {_s} {'2P' if _d else '1P'}{' wide' if _w else ''}"] = lambda r, s=_s, d=_d, w=_w: caos(r, s, d, w)
for _s, _d, _w in ((7, False, False), (8, True, False), (9, False, True)):
    CASOS[f"caos Baja {_s} {'2P' if _d else '1P'}{' wide' if _w else ''}"] = \
        lambda r, s=_s, d=_d, w=_w: caos(r, s, d, w, campanha=1)

if __name__ == "__main__":
    rom = sys.argv[1] if len(sys.argv) > 1 else str(us.ROM_MOD)
    if len(sys.argv) > 2:
        list(CASOS.values())[int(sys.argv[2])](rom)
        sys.exit(0)

    def um(i):
        return subprocess.run([sys.executable, __file__, rom, str(i)], capture_output=True, text=True)
    falhas = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        for nome, r in zip(CASOS, ex.map(um, range(len(CASOS)))):
            falhas += r.returncode != 0
            print(f"   {'FALHOU' if r.returncode else 'ok '} {nome}: {r.stdout.strip()} "
                  + (r.stderr.strip().splitlines() or [""])[-1])
    print("FALHOU" if falhas else "OK")
    sys.exit(bool(falhas))
