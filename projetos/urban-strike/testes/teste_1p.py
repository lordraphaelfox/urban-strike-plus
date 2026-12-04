"""Teste do modo 1 jogador: tem de se comportar como o jogo original.
Rodar: python teste_1p.py [ROM_DO_MOD]. Sai 0 se passou, 1 se falhou.

1. Funcional (ROM do mod): sem mira, controle 2 ignorado, P1 atira normalmente.
2. Comparação com a ROM original: o mod recebe a RAM do original no início
   do voo e roda o mesmo roteiro, quadro a quadro, nas 10 campanhas. O jogo pula
   quadros quando a CPU aperta; os poucos ciclos dos ganchos podem mudar o
   quadro em que isso acontece e defasar a simulação em um passo (medido:
   ganchos que não fazem nada já causam isso). Por isso a comparação exige que
   diferenças isoladas sejam passageiras e o primeiro trecho contínuo de
   diferença (>= 5 quadros) nasça a até 10 quadros de um quadro em que só uma
   das duas atrasou.
3. Campanhas a pé continuam a pé.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import us  # noqa: E402
from teste_2p import ATTR_MIRA, municao, mira_na_sat  # noqa: E402



def funcional(rom):
    md = us.abrir(rom)
    us.ate_o_voo(md)
    md.run(60, "UP"); md.run(20)
    assert not mira_na_sat(md), "sem mira no 1P"
    m0 = municao(md)
    md.run(20, "2:C"); md.run(8, "2:B"); md.run(8, "2:A"); md.run(8, "2:START"); md.run(30)
    assert municao(md) == m0 and md.r8(us.SUBTELA) & 0x20, "controle 2 ignorado no 1P"
    md.run(20, "C"); md.run(30)
    assert municao(md)[0] < m0[0], "P1 atira com C"
    assert md.read(0xFF4A00, 8)[4:6] != ATTR_MIRA


def comparar(rom, campanha):
    """Mesmo ponto de partida (a RAM do original no início do voo é copiada para o
    mod) e mesmo roteiro. Passa se as duas ficam idênticas ou se a primeira
    diferença nasce num quadro em que só uma das duas atrasou (lógica igual,
    defasada em um passo pelo tempo de CPU dos ganchos)."""
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        r = AQUI / "roteiro.py"
        c = ["--campanha", str(campanha)]
        assert subprocess.run([sys.executable, str(r), str(us.ROM_ORIGINAL), str(t / "orig.json"),
                               "--salvar", str(t / "voo.ram")] + c).returncode == 0
        assert subprocess.run([sys.executable, str(r), str(rom), str(t / "mod.json"),
                               "--igualar", str(t / "voo.ram")] + c).returncode == 0
        a = json.loads((t / "orig.json").read_text())["quadros"]
        b = json.loads((t / "mod.json").read_text())["quadros"]
    dif = [i for i, (x, y) in enumerate(zip(a, b)) if x[:2] != y[:2]]
    if not dif:
        return f"campanha {campanha + 1}: idêntica nos {len(a)} quadros"
    # trecho contínuo de diferença (>= 5 quadros seguidos); antes disso, só diferença passageira
    conj = set(dif)
    inicio = next((i for i in dif if all(i + k in conj for k in range(5))), None)
    if inicio is None:
        return f"campanha {campanha + 1}: {len(dif)} quadros com diferença passageira (tempo), a partir do {dif[0]}"
    atraso = next((k for k in range(max(0, inicio - 10), min(len(a), inicio + 11)) if a[k][2] != b[k][2]), None)
    assert atraso is not None, f"campanha {campanha + 1}: diverge a partir do quadro {inicio} sem atraso por perto"
    return (f"campanha {campanha + 1}: igual até o quadro {inicio} (fora {len([i for i in dif if i < inicio])} "
            f"passageiros); no quadro {atraso} só uma atrasou e a simulação defasou um passo")


def fase_a_pe(rom):
    """No 1P a campanha 3 (Main Rig) continua a pé."""
    md = us.abrir(rom)
    us.ate_menu(md); md.run(30)
    md.run(8, "START"); md.run(60)          # sai da tela nova em 1P
    md.w16(0xFF10C2, 2)                     # campanha 3
    us.ate_tela(md, us.voando, max_frames=8000)
    assert md.r16(0xFF1328) == 0x2E and md.r16(0xFF13E4) == 2, "1P: campanha 3 a pé"


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else str(us.ROM_MOD)
    funcional(rom)
    # a comparação com o original é dos ganchos do 2P: usa o mod montado sem o
    # widescreen, que muda a câmera e os objetos desenhados de propósito
    sem_wide = us.ROM_MOD.with_name("mod-sem-wide.bin")
    r = subprocess.run([sys.executable, str(us.RAIZ / "ferramentas" / "mdpatch.py"), str(AQUI.parent),
                        "-D", "SEM_WIDE=1", "-o", str(sem_wide), "--bps", str(sem_wide.with_suffix(".bps"))],
                       capture_output=True, text=True)
    assert r.returncode == 0, "montagem sem widescreen: " + r.stdout[-300:] + r.stderr[-300:]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=10) as ex:
        for linha in ex.map(lambda c: comparar(sem_wide, c), range(10)):
            print("  ", linha)
    import subprocess as sp                 # um MD por processo: a pé roda em outro
    r = sp.run([sys.executable, __file__, rom, "--a-pe"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    print("OK")


if __name__ == "__main__":
    if "--a-pe" in sys.argv:
        fase_a_pe(sys.argv[1]); sys.exit(0)
    try:
        main()
    except (AssertionError, TimeoutError) as e:
        print(f"FALHOU: {e}")
        sys.exit(1)
