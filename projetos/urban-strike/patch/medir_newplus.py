"""Mede o heap e os tiles livres da Hawaii NEW+ numa grade de posições da câmera.

python medir_newplus.py ROM SAIDA.json [--resumo]
Para refazer newplus_heap.json: gerar_newplus.py --vazio, mdpatch, este script, gerar_newplus.py.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "testes"))
import us  # noqa: E402

PASSO = 192
md = us.abrir(sys.argv[1])
us.ate_menu(md); us.marca_plus(md); us.abre_slots(md)
us.ate_tela(md, us.voando, max_frames=8000); md.run(80, "UP")
CAMX, CAMY, VIDA = 0xFF1374, 0xFF1372, 0x2C


def cuida():
    o = md.r32(0xFF49B4)
    if o:
        md.w16(o + VIDA, 1000)
    md.w16(0xFF10DE, 5)
    md.w16(0xFF10D6, md.r16(0xFF10E8))          # combustível
    return o


res, fora = [], 0
ys = list(range(PASSO, 2500, PASSO))
for j, y in enumerate(ys):
    xs = list(range(PASSO, 3500, PASSO))
    for x in xs if j % 2 == 0 else xs[::-1]:
        for _ in range(60):                     # caiu: espera o próximo helicóptero
            if us.voando(md) and md.r32(0xFF49B4) and md.r16(0xFF12FC) < 0x26:
                break
            md.w16(0xFF10DE, 5); md.run(30)
        else:
            fora += 1; continue
        cuida()
        p = md.r32(md.r32(0xFF49B4) + 0x22)
        md.w16(p, x); md.w16(p + 2, 0); md.w16(p + 4, y); md.w16(p + 6, 0)
        ult, q = None, 0
        for _ in range(60):
            md.run(15); cuida()
            c = md.r16(CAMX), md.r16(CAMY)
            q = q + 1 if ult and abs(c[0] - ult[0]) + abs(c[1] - ult[1]) <= 1 else 0
            ult = c
            if q >= 4:
                break
        h = t = 10 ** 9
        lag = falha = 0
        for _ in range(60):
            md.run(1)
            h = min(h, md.r32(0xFF4986) * 32); t = min(t, md.r32(0xFF498A))
            lag += md.r8(0xFF12FA) & 1; falha |= md.r8(0xFF498E)
        res.append((ult[0] + 160, ult[1] + 112, h, t, lag * 100 // 60, falha, md.r16(0xFF49C4)))
json.dump([r[:4] for r in res], open(sys.argv[2], "w"))
hs = sorted(r[2] for r in res)
print(len(res), "pontos,", fora, "fora do voo; heap min/10%/mediana", hs[0], hs[len(hs) // 10], hs[len(hs) // 2],
      "tiles min", min(r[3] for r in res), "falhas", sum(r[5] > 0 for r in res),
      "atraso médio", sum(r[4] for r in res) // len(res), "objetos max", max(r[6] for r in res))
for r in sorted(res, key=lambda r: r[2])[:6]:
    print("  ", r)
