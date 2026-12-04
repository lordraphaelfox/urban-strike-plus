"""NEW+ (headless, cada caso num processo). Rodar: python teste_newplus.py [ROM]. Sai 0/1.

- NEW usa a Hawaii original; NEW+ usa a nova; o modo fica guardado no slot e volta no CONTINUE.
- Pouso salvo em NEW+ (a RAM maior ainda cabe na SRAM) e volta ao ponto, com os inimigos novos.
- Vitória: volta ao menu, com o slot no início da Hawaii. Derrota: repete em NEW+.
- 1P, 2P e widescreen: combate ao acaso pelo mapa todo, sem parar e sem a pilha chegar na RAM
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
DESC, BASE = 0xFF4542, S("NP_BASE")
PILHA_INI, PILHA_FIM = 0xFFFBC4, 0xFFFC60


def voa(md, plus=True, dois=False):
    us.jogadores(md, dois)
    us.marca_plus(md, plus)
    us.abre_slots(md)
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


def vitoria(rom):
    md = ts.abre(rom); voa(md)
    assert ts.forca_pouso(md)
    encerra(md)
    for i in range(600):
        md.run(30)
        if us.no_menu(md):
            break
        if i % 4 == 0:
            md.run(8, "START")
    assert us.no_menu(md), "não voltou ao menu"
    md.run(60)
    assert md.r8(S("v_valido")) & 0x11 == 1, f"slot {md.r8(S('v_valido')):02X}: devia ter só o início"
    assert ts.sram(md)[ts.REG + 4:ts.REG + 6] == b"\0\0", "o slot saiu da Hawaii"
    for _ in range(3):                              # e o ciclo continua: de novo, sem vazar a pilha
        assert md.r8(S("v_menuCont")) == 1
        us.abre_slots(md); us.ate_tela(md, us.voando, max_frames=9000); md.run(120)
        assert md.r32(DESC) == BASE
        encerra(md)
        for i in range(600):
            md.run(30)
            if us.no_menu(md):
                break
            if i % 4 == 0:
                md.run(8, "START")
        assert us.no_menu(md); md.run(60)
    us.marca_plus(md, False); us.abre_slots(md)     # NEW normal depois de NEW+
    us.ate_tela(md, us.voando, max_frames=9000)
    assert md.r32(DESC) == 0x1A4BC6


def derrota(rom):
    md = ts.abre(rom); voa(md)
    encerra(md, 6); md.run(600)
    us.ate_tela(md, us.voando, max_frames=12000)
    assert md.r32(DESC) == BASE


def caos(rom, semente, dois, wide, quadros=40000):
    rnd = random.Random(semente)
    md = ts.abre(rom, wide); voa(md, True, dois)
    md.write(PILHA_INI, b"\xa5" * (PILHA_FIM - PILHA_INI))
    dados = Path(rom).read_bytes()
    n = int.from_bytes(dados[BASE + 0x26:BASE + 0x28], "big")
    tab = int.from_bytes(dados[BASE + 0x50:BASE + 0x54], "big")
    slots = [0xFFFB56 + int.from_bytes(dados[tab + 2 * i:tab + 2 * i + 2], "big", signed=True) for i in range(168, n)]
    mortos, f, parado, falhas, heap, prox, voos, tam = set(), 0, 0, 0, 10 ** 9, 0, 0, 0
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
                ts.pos_na(md, rnd.randrange(200, 3400), rnd.randrange(200, 2400))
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
        if md.r32(DESC) == BASE and us.voando(md):
            agora = {a for a in slots if md.r8(a + 8) & 0x20}
            if len(agora) < len(mortos) - 5:
                mortos = set()                              # fase recomeçou
            assert mortos <= agora, "inimigo morto voltou"
            mortos = agora
    lista = int.from_bytes(dados[BASE + 0x42:BASE + 0x46], "big")       # campo que o save refaz
    if md.r32(DESC) == BASE:
        for p in range(35):
            q = int.from_bytes(dados[lista + 4 * p:lista + 4 * p + 4], "big")
            for k in range(int.from_bytes(dados[q:q + 2], "big") if q else 0):
                r = int.from_bytes(dados[q + 2 + 4 * k:q + 6 + 4 * k], "big")
                e = int.from_bytes(dados[r + 0x1E:r + 0x22], "big")
                assert md.r32(e + 0xC) == r, f"estrutura {e:X} com outro registro"
    pilha = md.read(PILHA_INI, PILHA_FIM - PILHA_INI)
    fundo = next((PILHA_INI + i for i, v in enumerate(pilha) if v != 0xA5), PILHA_FIM)
    print(f"mortos {len(mortos)}, heap min {heap}, criações negadas {falhas}, save até {tam}, pilha até {fundo:X}, amostras em voo {voos}")
    assert fundo > PILHA_INI + 16, f"pilha chegou a {fundo:X}"
    assert voos > 200


CASOS = {"NEW, NEW+ e CONTINUE": modos, "pouso 1P": lambda r: pouso(r, False), "pouso 2P": lambda r: pouso(r, True),
         "vitória": vitoria, "derrota": derrota}
for _s, _d, _w in ((1, False, False), (2, True, False), (3, False, True), (4, False, False), (5, True, True), (6, False, False)):
    CASOS[f"caos {_s} {'2P' if _d else '1P'}{' wide' if _w else ''}"] = lambda r, s=_s, d=_d, w=_w: caos(r, s, d, w)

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
