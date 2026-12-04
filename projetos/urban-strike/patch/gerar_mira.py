"""Gera mira.bin (4 tiles 4bpp, sprite 2x2) e mira.png (prévia 8x).

Cores da paleta 3 do jogo em voo: 1 = branco, 4 = cinza escuro (contorno).
Centro do desenho no pixel (7,7); o patch posiciona o sprite em mira-7.
"""
from pathlib import Path
from math import hypot

AQUI = Path(__file__).parent
BRANCO, ESCURO = 1, 4
px = [[0] * 16 for _ in range(16)]
for y in range(15):
    for x in range(15):
        d = hypot(x - 7, y - 7)
        anel = 5.4 <= d <= 6.6 and min(abs(x - 7), abs(y - 7)) > 1   # anel com 4 aberturas
        risco = (x == 7 and (1 <= y <= 4 or 10 <= y <= 13)) or (y == 7 and (1 <= x <= 4 or 10 <= x <= 13))
        centro = x == 7 and y == 7
        if anel or risco or centro:
            px[y][x] = BRANCO
# contorno escuro em volta do branco
for y in range(16):
    for x in range(16):
        if px[y][x]:
            continue
        if any(0 <= y + dy < 16 and 0 <= x + dx < 16 and px[y + dy][x + dx] == BRANCO
               for dy in (-1, 0, 1) for dx in (-1, 0, 1)):
            px[y][x] = ESCURO

def tile(tx, ty):
    out = bytearray()
    for y in range(8):
        linha = px[ty * 8 + y][tx * 8:tx * 8 + 8]
        for i in range(0, 8, 2):
            out.append(linha[i] << 4 | linha[i + 1])
    return out

# sprite 2x2: ordem por coluna (sup-esq, inf-esq, sup-dir, inf-dir)
dados = tile(0, 0) + tile(0, 1) + tile(1, 0) + tile(1, 1)
(AQUI / "mira.bin").write_bytes(dados)
try:
    from PIL import Image
    cores = {0: (40, 90, 40), BRANCO: (255, 255, 255), ESCURO: (73, 73, 73)}
    img = Image.new("RGB", (16, 16))
    img.putdata([cores[v] for row in px for v in row])
    img.resize((128, 128), Image.NEAREST).save(AQUI / "mira.png")
except ImportError:
    pass
print(f"mira.bin: {len(dados)} bytes")
