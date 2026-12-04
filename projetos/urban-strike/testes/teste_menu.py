"""Menu principal: A (NEW/NEW+/CONTINUE), B (sala do copiloto, com o Steve), C (opções) e a
tela dos slots abrem, respondem, não vazam VRAM e o jogo ainda começa."""
import subprocess
import sys

import us

LIVRES = 0xFF498A       # tiles livres na VRAM (long)
CONT, SEM, PLUS = us.simbolo("v_menuCont"), us.simbolo("v_semSteve"), us.simbolo("v_menuPlus")


def abre(rom):
    md = us.abrir(rom)
    us.ate_menu(md); md.run(30)
    return md


def claro(md):
    return md.image().convert("L").getextrema()[1] > 100


def botao_a(rom):
    md = abre(rom)
    menu = md.vram()[0xC000:0xF000]
    for esperado in (1, 0):                     # sem save: só NEW e NEW+
        md.run(30, "A"); md.run(30)
        assert (md.r8(CONT), md.r8(PLUS)) == (0, esperado), "sem save, A troca NEW e NEW+"
    assert md.vram()[0xC000:0xF000] == menu, "NEW deveria estar escrito"
    us.ate_tela(md, us.voando, max_frames=9000); md.run(60)
    md.reset(); us.ate_menu(md); md.run(30)
    assert md.r8(CONT) == 1, "com save, CONTINUE vem marcado"
    for esperado in ((0, 0), (0, 1), (1, 0), (0, 0)):
        md.run(30, "A"); md.run(30)             # preso não fica alternando
        assert (md.r8(CONT), md.r8(PLUS)) == esperado, f"A: {md.r8(CONT)}, {md.r8(PLUS)} em vez de {esperado}"
    assert md.vram()[0xC000:0xF000] == menu, "NEW deveria estar escrito"


def abre_fecha(rom, botao):
    md = abre(rom)
    livres = md.r32(LIVRES)
    for _ in range(4):
        md.run(8, botao); md.run(200)
        assert claro(md), f"{botao}: tela preta"
        antes = md.screen_hash()
        if botao == "B":
            md.run(8, "RIGHT"); md.run(60)
            assert md.screen_hash() != antes, "copiloto não muda"
            md.run(8, "LEFT"); md.run(60)
        md.run(8, "B" if botao == "START" else "START"); md.run(200)
        assert us.no_menu(md) and claro(md), f"{botao}: não voltou ao menu"
        assert md.r32(LIVRES) == livres, f"{botao}: tiles livres {livres} -> {md.r32(LIVRES)}"
    us.ate_tela(md, us.voando, max_frames=9000)


def sala(rom):
    """As 9 posições da sala nos dois sentidos; indisponível não entra; Steve desliga CONTINUE."""
    md = abre(rom)
    us.ate_tela(md, us.voando, max_frames=9000); md.run(60)
    md.reset(); us.ate_menu(md); md.run(30)
    assert md.r8(CONT) == 1
    md.run(8, "B"); md.run(200)
    for tecla, ordem in (("RIGHT", (1, 8, 2, 3, 4, 5, 6, 7, 0)), ("LEFT", (7, 6, 5, 4, 3, 2, 8, 1))):
        for k in ordem:
            md.run(8, tecla); md.run(40)
            assert md.r8(0xFF10A4) == k, f"{tecla}: {md.r8(0xFF10A4)} em vez de {k}"
    md.run(8, "START"); md.run(200)
    assert md.r8(0xFF10A4) == 1 and us.no_menu(md) and md.r8(CONT) == 0, "Legal tem de poder desde o começo"
    md.run(8, "B"); md.run(200)
    md.run(8, "RIGHT"); md.run(40); md.run(8, "START"); md.run(200)
    assert md.r8(us.simbolo("v_2p")) == 1 and md.r8(CONT) == 0 and md.r8(0xFF10A4) == 0
    md.run(8, "B"); md.run(200)
    assert md.r8(0xFF10A4) == 8, "em 2P a sala abre no Steve"
    md.run(8, "START"); md.run(200)
    us.ate_tela(md, us.voando, max_frames=9000); md.run(60)
    assert [md.r16(a) for a in (0xFF10A6, 0xFF10A8, 0xFF10AA)] == [0, 0, 2], "habilidades do Steve"


def perdido(rom, dois):
    """Copiloto perdido na fase anterior: 1P escolhe outro (Steve não vale), 2P segue."""
    md = abre(rom)
    us.jogadores(md, dois)
    us.abre_slots(md)
    md.run(8, "START")                                  # jogo novo libera todos: perde depois
    md.run(10)
    assert md.r8(0xFF10A5) == 0, "jogo novo tem de liberar todos"
    md.w8(0xFF10A5, 1)
    if dois:
        us.ate_tela(md, us.voando, max_frames=9000)
        assert not md.r8(0xFF10A5) & 1, "o copiloto deveria voltar"
        return
    for _ in range(300):
        md.run(8, "START"); md.run(30)
        if md.r8(SEM):
            break
    assert md.r8(SEM), "a escolha forçada não apareceu"
    md.run(200)
    for _ in range(2):
        md.run(8, "RIGHT"); md.run(60)
    assert md.r8(0xFF10A4) == 8
    md.run(8, "START"); md.run(120)
    assert md.r8(SEM) and md.r8(0xFF10A4) == 8, "Steve não deveria ser aceito"
    if len(sys.argv) > 3:
        md.image().convert("RGB").save(sys.argv[3])
    md.run(8, "RIGHT"); md.run(60); md.run(8, "START"); md.run(60)
    us.ate_tela(md, us.voando, max_frames=9000)
    assert md.r8(0xFF10A4) == 2 and not md.r8(SEM) and not md.r8(us.simbolo("v_2p"))


def todos(rom, k):
    """Jogo novo com cada copiloto: entra em voo com ele, sem escolha forçada."""
    md = abre(rom)
    md.run(8, "B"); md.run(200)
    for _ in range(10):
        if md.r8(0xFF10A4) == k:
            break
        md.run(8, "RIGHT"); md.run(40)
    md.run(8, "START"); md.run(200)
    assert us.no_menu(md) and md.r8(0xFF10A4) == k, "não foi aceito"
    us.abre_slots(md)
    for _ in range(300):
        assert not md.r8(SEM), "pediu outro copiloto"
        if us.voando(md):
            break
        md.run(8, "START"); md.run(30)
    assert us.voando(md) and md.r8(0xFF10A4) == k


CASOS = {"A alterna NEW, NEW+ e CONTINUE": botao_a, "sala do copiloto": sala,
         "copiloto perdido 1P": lambda r: perdido(r, False), "copiloto perdido 2P": lambda r: perdido(r, True)}
for _k in range(8):
    CASOS[f"jogo novo com o copiloto {_k}"] = lambda r, k=_k: todos(r, k)
for _b, _n in (("B", "copiloto"), ("C", "opções"), ("START", "slots")):
    CASOS[f"abre e fecha: {_n}"] = lambda r, b=_b: abre_fecha(r, b)

if __name__ == "__main__":
    rom = sys.argv[1] if len(sys.argv) > 1 else str(us.ROM_MOD)
    if len(sys.argv) > 2:
        list(CASOS.values())[int(sys.argv[2])](rom)
        sys.exit(0)
    falhas = 0
    for i, nome in enumerate(CASOS):
        r = subprocess.run([sys.executable, __file__, rom, str(i)], capture_output=True, text=True)
        falhas += r.returncode != 0
        print(f"   {'FALHOU' if r.returncode else 'ok '} {nome} " + (r.stderr.strip().splitlines() or [""])[-1])
    print("FALHOU" if falhas else "OK")
    sys.exit(bool(falhas))
