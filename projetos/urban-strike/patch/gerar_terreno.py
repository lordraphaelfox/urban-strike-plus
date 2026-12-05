"""Mapa de terreno de uma campanha para o gerar_newplus.py (1 ponto = 8 px): 1 água, 3 terra firme.

python gerar_terreno.py CAMPANHA SAIDA.png

Lê a altura do terreno como a rotina $CE40 do jogo: $FF4536 (por pedaço de 512 px) → tabela +6C do
descritor → blocos de 256x128 → byte por célula de 8 px. Sem tabela (Hawaii) a altura é sempre 0, e o
mapa da Hawaii (newplus_terreno.png) foi feito à mão a partir das cores. Altura < 0 ou $80 = água.
Roda a ROM do mod (build/mod.bin) para chegar à campanha.
"""
import struct
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "testes"))
import us  # noqa: E402

camp, saida = int(sys.argv[1]), sys.argv[2]
md = us.abrir(str(us.ROM_MOD))
us.ate_menu(md); md.run(30); us.abre_slots(md); md.w16(0xFF10C2, camp)
us.ate_tela(md, us.voando, max_frames=8000); md.run(30)
rom = us.ROM_MOD.read_bytes()
l = lambda a: struct.unpack_from(">I", rom, a)[0]
w = lambda a: struct.unpack_from(">H", rom, a)[0]
sg = lambda v: v - (1 << 32) if v & 0x80000000 else v
D, A, T = md.r32(0xFF4542), md.r32(0xFF4536), md.r32(0xFF453E)
cw, ch = w(D + 0xE), w(D + 0xC)
out = bytearray(cw * ch)
for cy in range(ch):
    for cx in range(cw):
        x, y = cx * 8, cy * 8
        b = md.r8(A + (((y & 0xFE00) >> 5) | ((x & 0xFE00) >> 9))) if A >= 0xFF0000 else \
            rom[A + (((y & 0xFE00) >> 5) | ((x & 0xFE00) >> 9))]
        if b == 0xFF or not T:
            h = 0x80 if b == 0xFF else 0
        else:
            p = l(T + 4 * b)
            if sg(p) < 0x100:
                h = p & 0xFF
            else:
                q = l(p + (((y & 0x180) >> 4) | ((x & 0x100) >> 6)))
                h = q & 0xFF if sg(q) < 0x100 else rom[q + (((y & 0x78) << 2) | ((x & 0xF8) >> 3))]
        out[cy * cw + cx] = 1 if h >= 0x80 else 3
from PIL import Image  # noqa: E402
im = Image.new("P", (cw, ch))
im.putpalette([0, 0, 0, 0, 0, 160, 220, 200, 120, 200, 200, 120, 0, 120, 0])
im.putdata(out)
im.save(saida)
print(f"{cw}x{ch}: {out.count(3)} pontos de terra firme")
