"""Bordas: helicóptero nos 4 cantos do mapa (teletransporte pela RAM) e, em cada
um, a mira nos 4 cantos da tela larga (400 px) atirando com as 3 armas. Campanhas de
voo e a Hawaii do NEW+, 2P.
Rodar: python teste_bordas.py [ROM]. Sai 0 se passou, 1 se falhou.

Confere: mira presa dentro de [8-B, largura+B-8] x [8, altura-8]; mira na tabela de
sprites; cada tiro termina no ponto mirado (<= 2 px) ou para antes num
obstáculo; o jogo não para. Limites do mapa: X em $FF453A, Y em $FF453C (mín. 8).
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import us  # noqa: E402
from teste_campanhas import CAMPANHAS_DE_VOO, s16  # noqa: E402

CANTOS_TELA = [("2:UP", "2:LEFT"), ("2:UP", "2:RIGHT"), ("2:DOWN", "2:LEFT"), ("2:DOWN", "2:RIGHT")]


def campanha(rom, camp, plus=False):
    md = us.abrir(rom, wide=True)
    us.ate_menu(md); md.run(30)
    us.jogadores(md); us.marca_plus(md, plus); us.abre_slots(md)
    md.w16(0xFF10C2, camp)
    us.ate_tela(md, us.voando, max_frames=8000)
    md.run(80, "UP")                                   # decola
    v_alvo, mx, my = us.simbolo("v_alvo"), us.simbolo("v_miraX"), us.simbolo("v_miraY")
    larg, alt = md.r16(us.simbolo("v_telaL")), md.r16(us.simbolo("v_telaA"))
    b = us.simbolo("MIRA_B")                           # quanto a mira passa dos 320 px
    xs = set()
    xmax, ymax = md.r16(0xFF453A), md.r16(0xFF453C)
    armor0 = md.r16(md.r32(0xFF49B4) + 0x32)
    problemas, tiros_ok, obstaculo, total = [], 0, 0, 0
    for (cx, cy) in ((40, 40), (xmax - 40, 40), (40, ymax - 40), (xmax - 40, ymax - 40)):
        obj = md.r32(0xFF49B4)
        pos = md.r32(obj + 0x22)
        md.w16(pos, cx); md.w16(pos + 2, 0); md.w16(pos + 4, cy); md.w16(pos + 6, 0)
        md.w16(obj + 0x32, armor0)
        md.run(90)                                     # câmera acompanha
        if not us.voando(md):
            md.run(8, "START"); md.run(30)
        if md.r16(pos + 8) == 0:                       # no chão a mira segue a frente do heli
            md.run(60, "UP")
        for canto in CANTOS_TELA:
            md.run(160, *canto)
            x, y = s16(md.r16(mx)), md.r16(my)
            xs.add(x)
            if not (8 - b <= x <= larg + b - 8 and 8 <= y <= alt - 8):
                problemas.append(f"mira fora dos limites ({x},{y}) no canto {canto} do mapa ({cx},{cy})")
            for _ in range(5):                          # amostra com o quadro do jogo concluído
                if not md.r8(us.SUBTELA) & 1:
                    break
                md.run(1, *canto)
            if md.read(0xFF4A00, 8)[4:6] != bytes([0xE5, 0xFC]) and us.voando(md):
                problemas.append(f"mira ausente no canto {canto} do mapa ({cx},{cy})")
            for arma in ("2:C", "2:B", "2:A"):
                o = md.r32(0xFF49B4)
                minhas = {md.r32(o + k) for k in (0x34, 0x38, 0x3C)} - {0}
                antes = set()                          # objetos que já existiam (torre etc.)
                q = md.r32(0xFF49A8)
                while q:
                    antes.add(q); q = md.r32(q)
                traj = {}
                for f in range(70):
                    md.run(1, *([arma] if f < 6 else []))
                    q = md.r32(0xFF49A8)
                    while q:
                        if md.r32(q + 0x34) in minhas and q not in antes:
                            p = md.r32(q + 0x22)
                            if q not in traj:
                                traj[q] = [(md.r16(v_alvo), md.r16(v_alvo + 4))]
                            traj[q].append((s16(md.r16(p)), s16(md.r16(p + 4)), s16(md.r16(p + 8))))
                        q = md.r32(q)
                for t in traj.values():
                    if len(t) < 4 or len(t) > 200:
                        continue
                    alvo, ini, fim = t[0], t[1], t[-1]
                    e = max(abs(fim[0] - alvo[0]), abs(fim[1] - alvo[1]))
                    total += 1
                    if e <= 2:
                        tiros_ok += 1
                    elif abs(fim[0] - ini[0]) + abs(fim[1] - ini[1]) < abs(alvo[0] - ini[0]) + abs(alvo[1] - ini[1]):
                        obstaculo += 1
                    elif len(problemas) < 8:
                        problemas.append(f"tiro {arma} errou {e}px no canto {canto} do mapa ({cx},{cy}): alvo {alvo} fim {fim[:2]}")
                md.w16(md.r32(0xFF49B4) + 0x32, armor0)
    if not {8 - b, larg + b - 8} <= xs:
        problemas.append(f"mira não chegou às duas laterais: {sorted(xs)}")
    msg = f"campanha {camp + 1}{'+' if plus else ''}: {total} tiros, {tiros_ok} na mira, {obstaculo} em obstáculo"
    print(msg)
    for p in problemas:
        print("   ", p)
    assert not problemas, msg


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else str(us.ROM_MOD)

    def um(c):
        r = subprocess.run([sys.executable, __file__, rom, "--campanha", *c.split()], capture_output=True, text=True)
        return r.returncode, " | ".join(r.stdout.strip().splitlines()[-9:]) + r.stderr[-300:]
    falhas = 0
    with ThreadPoolExecutor(max_workers=7) as ex:
        for rc, saida in ex.map(um, [str(c) for c in CAMPANHAS_DE_VOO] + ["0 --plus"]):
            falhas += rc != 0
            print(f"   {'ok ' if rc == 0 else 'FALHOU'} {saida}")
    if falhas:
        print(f"FALHOU: {falhas} campanha(s)"); sys.exit(1)
    print("OK")


if __name__ == "__main__":
    if "--campanha" in sys.argv:
        try:
            campanha(sys.argv[1], int(sys.argv[sys.argv.index("--campanha") + 1]), "--plus" in sys.argv)
        except AssertionError as e:
            print(f"FALHOU: {e}"); sys.exit(1)
        sys.exit(0)
    main()
