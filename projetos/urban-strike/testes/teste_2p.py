"""Teste do modo 2 jogadores (headless). Rodar: python teste_2p.py [ROM_DO_MOD]
Sai 0 se passou, 1 se falhou."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import us  # noqa: E402

# RAM do mod: endereços lidos do listing do patch
V_2P, V_P2PAD = us.simbolo("v_2p"), us.simbolo("v_p2pad")
V_MIRAX, V_MIRAY, V_ALVO = us.simbolo("v_miraX"), us.simbolo("v_miraY"), us.simbolo("v_alvo")
ATTR_MIRA = b"\xe5\xfc"
ARMAS = {"C": 0xFFB190, "B": 0xFFB1D0, "A": 0xFFB210}   # metralhadora, Hydra, Hellfire
MUNICAO = {0xFFB190: 0xFFB1A2, 0xFFB1D0: 0xFFB1E2, 0xFFB210: 0xFFB222}


def s16(v):
    return v - 0x10000 if v >= 0x8000 else v


def ponto_mira(md):
    """Ponto do mapa sob a mira (sem altura)."""
    return (s16(md.r16(V_MIRAX)) + md.r16(us.simbolo("v_miraCamX")),
            s16(md.r16(V_MIRAY)) + md.r16(us.simbolo("v_miraCamY")))


def mira_na_sat(md):
    return any(md.read(0xFF4A00 + 8 * k, 8)[4:6] == ATTR_MIRA for k in range(80))


def municao(md):
    return tuple(md.r16(MUNICAO[a]) for a in (ARMAS["C"], ARMAS["B"], ARMAS["A"]))


def projeteis(md, arma):
    out, o = {}, md.r32(0xFF49A8)
    while o:
        if md.r32(o + 0x34) == arma:
            p = md.r32(o + 0x22)
            out[o] = (s16(md.r16(p)), s16(md.r16(p + 4)), s16(md.r16(p + 8)))
        o = md.r32(o)
    return out


def main():
    md = us.abrir()
    us.ate_menu(md); md.run(30)
    assert md.r8(V_2P) == 0, "começa em 1 jogador"
    for dois in (True, False, True):         # Steve liga, outro copiloto desliga
        us.jogadores(md, dois)

    us.ate_tela(md, us.voando)
    md.run(30)
    assert md.read(0xFF4A00, 8)[4:6] == ATTR_MIRA, "mira na entrada 0 da tabela de sprites"
    voo = md.save_state()

    md.run(60, "UP"); md.run(20)
    x0, y0 = ponto_mira(md)
    md.run(25, "2:LEFT"); md.run(10)
    x1, y1 = ponto_mira(md)
    assert x1 < x0 - 20 and y1 == y0, f"P2 move a mira: {x0, y0} -> {x1, y1}"

    # mira presa ao mapa enquanto o P1 voa; na borda da tela, é levada junto
    b = us.simbolo("MIRA_B")
    presa = levada = 0
    for k in range(400):
        antes = ponto_mira(md)
        md.run(1, "UP")
        if md.r8(us.SUBTELA) & 1:               # lógica no meio: mira ainda não limitada
            continue
        x, y = s16(md.r16(V_MIRAX)), s16(md.r16(V_MIRAY))
        agora = ponto_mira(md)
        assert 8 - b <= x <= 312 + b and 8 <= y <= 216, f"mira fora da tela: {x},{y}"
        if x in (8 - b, 312 + b) or y in (8, 216):
            levada += agora != antes
        else:
            presa += 1
            assert agora == antes, f"mira saiu do ponto: {antes} -> {agora}, tela {x},{y}"
    assert presa > 20 and levada > 20, f"mira presa {presa}, levada {levada}"

    m0 = municao(md)
    md.run(20, "C"); md.run(8, "B"); md.run(8, "A"); md.run(30)
    assert municao(md) == m0, f"P1 não atira no 2P: {m0} -> {municao(md)}"

    d0 = md.r16(0xFFB016)
    md.run(40, "A", "LEFT")
    assert md.r16(0xFFB016) == d0, "A+esquerda do P1 = strafe (não gira)"

    # cada arma do P2 acerta o ponto da mira (parado e em movimento)
    for botao, arma in ARMAS.items():
        for andando in (False, True):
            md.load_state(voo)
            md.run(40, "UP"); md.run(25, "2:LEFT"); md.run(10)
            m0 = municao(md)
            vistos = {}
            for f in range(60):
                bts = (["UP"] if andando else []) + ([f"2:{botao}"] if f < 6 else [])
                md.run(1, *bts)
                for o, pos in projeteis(md, arma).items():
                    vistos.setdefault(o, []).append(pos)
            assert municao(md) != m0, f"P2 {botao} atira"
            alvo = (md.r16(V_ALVO), md.r16(V_ALVO + 4))
            tiros = [t for t in vistos.values() if t[0][2] > 0 and t[-1][2] <= 0]
            assert tiros, f"P2 {botao}: projétil chegou ao chão"
            for t in tiros:
                ex, ey = t[-1][0] - alvo[0], t[-1][1] - alvo[1]
                assert abs(ex) <= 2 and abs(ey) <= 2, f"P2 {botao} (andando={andando}) erro {ex},{ey}"

    # START do P2 pausa
    md.load_state(voo)
    md.run(60, "UP"); md.run(8, "2:START"); md.run(40)
    assert not md.r8(us.SUBTELA) & 0x20, "START do P2 pausa"

    import subprocess as sp                 # um MD por processo: o skip roda em outros
    for pedida, esperada in ((2, 3), (5, 6), (8, 9), (7, 7)):
        r = sp.run([sys.executable, __file__, us.ROM_MOD.as_posix() if len(sys.argv) < 2 else sys.argv[1],
                    "--pular", str(pedida)], capture_output=True, text=True)
        assert r.returncode == 0 and r.stdout.strip() == str(esperada),             f"2P: campanha {pedida + 1} deveria virar {esperada + 1}: {r.stdout}{r.stderr}"
    r = sp.run([sys.executable, __file__, us.ROM_MOD.as_posix() if len(sys.argv) < 2 else sys.argv[1],
                "--ciclo"], capture_output=True, text=True)
    assert r.returncode == 0, f"escolha lembrada depois da demonstração: {r.stdout}{r.stderr}"
    print(f"OK (frame {md.frame})")


def ciclo(rom):
    """A escolha de 2P sobrevive à limpeza de RAM do ciclo de demonstração."""
    md = us.abrir(rom)
    us.ate_menu(md); md.run(30)
    us.jogadores(md)
    assert md.r8(V_2P) == 1
    md.run(1500)                                    # menu parado: vai para a demonstração
    for _ in range(700):                            # depois de uma tecla o jogo espera 5 min
        md.run(30)
        if not us.no_menu(md):
            break
    assert not us.no_menu(md), "saiu do menu para a demonstração"
    md.run(3000)                                    # ciclo da demonstração (zera a RAM)
    us.ate_tela(md, us.no_menu, max_frames=6000)    # START volta ao início
    md.run(30)
    assert md.r8(V_2P) == 1, "2P lembrado"


def pular(rom, campanha):
    """2P: campanha a pé é pulada (imprime a campanha jogada, base 0)."""
    md = us.abrir(rom)
    us.ate_menu(md); md.run(30)
    us.jogadores(md); us.abre_slots(md)
    md.w16(0xFF10C2, campanha)
    us.ate_tela(md, us.voando, max_frames=8000)
    assert md.r16(0xFF1328) == 0x06
    print(md.r16(0xFF13E4))


if __name__ == "__main__":
    if "--ciclo" in sys.argv:
        ciclo(sys.argv[1]); sys.exit(0)
    if "--pular" in sys.argv:
        pular(sys.argv[1], int(sys.argv[sys.argv.index("--pular") + 1])); sys.exit(0)
    try:
        main()
    except (AssertionError, TimeoutError) as e:
        print(f"FALHOU: {e}")
        sys.exit(1)
