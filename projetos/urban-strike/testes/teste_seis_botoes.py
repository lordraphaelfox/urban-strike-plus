"""Controle de 6 botões: padrão com o emulador em automático (header), X/Y/Z em jogo, 2P,
e controle de 3 ainda funcionando. Um MD por processo: cada caso roda separado."""
import subprocess
import sys

import us
from mdtest import MD

OPCAO, DETECTADO, PAD = 0xFF10B4, 0xFF46EF, 0xFF46E6


def opcoes(md):
    """OPTIONS abre em 6 BUTTON, troca para 3 e de volta, e sai sempre."""
    for esperado, tecla in ((1, None), (0, "LEFT"), (1, "RIGHT")):
        md.run(8, "C"); md.run(200)
        for _ in range(2):
            md.run(8, "DOWN"); md.run(40)
        assert md.r8(0xFF045A) == 2, "linha do JOYSTICK"
        if tecla:
            md.run(8, tecla); md.run(60)
        assert md.r32(OPCAO) == esperado, f"JOYSTICK {md.r32(OPCAO)} em vez de {esperado}"
        md.run(8, "START"); md.run(200)
        assert md.r16(0xFF0490) == 0 and us.no_menu(md), "não saiu do OPTIONS"


def caso(rom, pad, dois):
    md = MD(rom, pad=pad)
    us.ate_menu(md); md.run(30)
    assert md.r32(OPCAO) == 1, "6 BUTTON deveria ser o padrão"
    seis = pad != 3
    assert (md.r8(DETECTADO) == 0) == seis, f"detecção: {md.r8(DETECTADO)}"
    opcoes(md)
    if dois:
        us.jogadores(md, True)
    us.ate_tela(md, us.voando, max_frames=9000); md.run(60)
    ruins = 0
    for k in range(300):                        # detecção estável, com o direcional mexendo
        md.run(1, ("UP", "DOWN", "LEFT", "RIGHT")[k // 20 % 4])
        ruins += (md.r8(DETECTADO) == 0) != seis
    assert not ruins, f"detecção falhou em {ruins} quadros"
    md.run(30)
    for botao, bit in (("X", 10), ("A", 10)):   # strafe: X no de 6, A segurado no de 3
        md.run(10, botao)
        tem = bool(md.r16(PAD) & 1 << bit)
        certo = dois and (botao == "A" or seis) or (botao == "X") == seis
        assert tem == certo, f"pad={pad} 2P={dois}: strafe com {botao} = {tem}"
        md.run(30)
    if dois:
        x = md.r16(us.simbolo("v_miraX"))
        md.run(30, "2:RIGHT")
        assert md.r16(us.simbolo("v_miraX")) != x, "P2 não move a mira"
        m = md.r16(0xFFB1A2)
        md.run(20, "2:C"); md.run(20)
        assert md.r16(0xFFB1A2) < m, "P2 não atira"


def demo(rom):
    """A demonstração foi gravada com 3 botões: o A segurado continua sendo strafe."""
    md = MD(rom, pad=6)
    for _ in range(60000):
        md.run(1)
        if md.r8(0xFF1056) & 1 and us.voando(md) and md.r16(PAD) & 0x40:
            md.run(1)
            assert md.r16(PAD) & 0x440 in (0x440, 0), "A na demonstração sem strafe"
            return
    print("   (a demonstração não usou o A)")


CASOS = [(p, d) for p in (0, 6, 3) for d in (0, 1)] + ["demo"]

if __name__ == "__main__":
    rom = sys.argv[1] if len(sys.argv) > 1 else str(us.ROM_MOD)
    if len(sys.argv) > 2:
        c = CASOS[int(sys.argv[2])]
        demo(rom) if c == "demo" else caso(rom, c[0], bool(c[1]))
        sys.exit(0)
    ps = [subprocess.Popen([sys.executable, __file__, rom, str(i)], stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True) for i in range(len(CASOS))]
    falhou = False
    for c, p in zip(CASOS, ps):
        s = p.communicate()[0]
        if p.returncode:
            falhou = True
            print(f"FALHOU {c}: {s.strip().splitlines()[-1]}")
        elif s.strip():
            print(s.rstrip())
    print("FALHOU" if falhou else "OK")
    sys.exit(falhou)
