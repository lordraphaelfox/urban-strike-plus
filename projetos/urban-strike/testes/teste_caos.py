"""Caos desde o boot: os dois controles apertando botões ao acaso (menus, sala
do copiloto, slots, opções, briefing, pausa, voo), com rajadas de START dos dois.
Sementes pares começam no boot; ímpares começam voando em 2P numa campanha.
Rodar: python teste_caos.py [ROM] [--quadros N] [--sementes 4]. Sai 0/1.

Confere, a cada amostra: o jogo não para (VBlank anda); depois que o mod
inicializou, o número mágico continua lá e v_2p é 0 ou 1; em voo no 2P com o
quadro do jogo concluído, a mira está na entrada 0 da tabela de sprites e a
cadeia da tabela é válida; os bytes livres da área do mod não mudam.
"""
import random
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import us  # noqa: E402
from teste_campanhas import cadeia_sat  # noqa: E402

BOTOES = ["UP", "DOWN", "LEFT", "RIGHT", "A", "B", "C", "START"]


def caos(rom, semente, quadros):
    random.seed(semente)
    md = us.abrir(rom)
    v_2p, v_mag, fim_vol = us.simbolo("v_2p"), us.simbolo("v_magico"), us.simbolo("v_fimSave")
    if semente % 2:                                  # sementes ímpares: caos já voando em 2P
        us.ate_menu(md); md.run(30); us.jogadores(md); us.abre_slots(md)
        md.w16(0xFF10C2, random.choice([0, 1, 3, 4, 6, 7, 9]))
        us.ate_tela(md, us.voando, max_frames=8000)
    livres = None
    f, parado, q_ant, problemas, voos2p, sem_mira = 0, 0, md.r32(0xFF2EF8), [], 0, 0
    while f < quadros:
        r = random.random()
        if r < (0.08 if semente % 2 == 0 else 0.02):  # rajada de START (P1, P2 ou os dois)
            quem = random.choice([["START"], ["2:START"], ["START", "2:START"]])
            for _ in range(random.randint(2, 8)):
                md.run(random.randint(1, 10), *quem); md.run(random.randint(1, 6)); f += 12
        else:
            bts = random.sample(BOTOES, random.randint(0, 3))
            bts += ["2:" + b for b in random.sample(BOTOES, random.randint(0, 3))]
            n = random.randint(2, 40)
            md.run(n, *bts); f += n
        q = md.r32(0xFF2EF8)
        parado = parado + 1 if q == q_ant else 0
        q_ant = q
        if parado >= 40:
            problemas.append(f"jogo parou no quadro {f}"); break
        if md.r16(v_mag) == 0x2B50:
            if livres is None:
                livres = md.read(fim_vol, 0xFFFBC4 - fim_vol)
            elif md.read(fim_vol, 0xFFFBC4 - fim_vol) != livres:
                problemas.append(f"quadro {f}: bytes livres da área do mod mudaram"); break
            if md.r8(v_2p) not in (0, 1):
                problemas.append(f"quadro {f}: v_2p = {md.r8(v_2p)}"); break
        if md.r8(v_2p) == 1 and us.voando(md) and not md.r8(us.SUBTELA) & 1 and md.r16(0xFF1328) != 0x2E \
                and not md.r8(0xFF1056) & 1:
            voos2p += 1
            if md.read(0xFF4A00, 8)[4:6] != bytes([0xE5, 0xFC]):
                sem_mira += 1
            erro = cadeia_sat(md)
            if erro:
                problemas.append(f"quadro {f}: SAT {erro}"); break
    msg = (f"semente {semente}: {f} quadros, amostras voando em 2P {voos2p}, mira faltou {sem_mira}, "
           f"campanha {md.r16(0xFF13E4) + 1}, 2P={md.r8(v_2p)}")
    print(msg)
    if us.no_menu(md) and md.image().convert("L").getextrema()[1] == 0:
        md.run(600)
        if md.image().convert("L").getextrema()[1] == 0:
            problemas.append("menu preto")
    if sem_mira > voos2p * 0.005 + 1:
        problemas.append(f"mira faltou em {sem_mira} de {voos2p}")
    for p in problemas:
        print("   ", p)
    assert not problemas, msg


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else str(us.ROM_MOD)
    quadros = int(sys.argv[sys.argv.index("--quadros") + 1]) if "--quadros" in sys.argv else 36000
    n = int(sys.argv[sys.argv.index("--sementes") + 1]) if "--sementes" in sys.argv else 4

    def um(sd):
        r = subprocess.run([sys.executable, __file__, rom, "--semente", str(sd), "--quadros", str(quadros)],
                           capture_output=True, text=True)
        return r.returncode, " | ".join(r.stdout.strip().splitlines()[-4:]) + r.stderr[-300:]
    falhas = 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        for rc, saida in ex.map(um, range(n)):
            falhas += rc != 0
            print(f"   {'ok ' if rc == 0 else 'FALHOU'} {saida}")
    if falhas:
        print(f"FALHOU: {falhas} semente(s)"); sys.exit(1)
    print("OK")


if __name__ == "__main__":
    if "--semente" in sys.argv:
        try:
            caos(sys.argv[1], int(sys.argv[sys.argv.index("--semente") + 1]),
                 int(sys.argv[sys.argv.index("--quadros") + 1]))
        except AssertionError as e:
            print(f"FALHOU: {e}"); sys.exit(1)
        sys.exit(0)
    main()
