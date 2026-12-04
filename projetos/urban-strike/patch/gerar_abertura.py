"""Gera abertura.bin e abertura.inc: o PLUS (plus.jpeg) e o texto "Mod by" da abertura.
Rodar: python gerar_abertura.py [ROM]   (padrão: a original; só lê STRIKE e a fonte da VRAM)

PLUS: fundo verde recortado, girado 10 graus, reduzido a 98 px e 3 tons de vermelho
(cores 1, 2 e 4 da paleta 0, sem uso na abertura) com contorno preto (cor 3). Vai no
plano A, atrás das lâminas. As células que divide com o E de STRIKE saem compostas.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI.parent / "testes"))
import us  # noqa: E402

LARG, ANGULO = 98, 10
X0, Y0 = 218, 65                        # canto do desenho na tela de 320 px
TEXTO = "MOD BY STEVEMAUCARATER - 2026"
TILE = 0x500                            # 1º tile livre na VRAM (livres: $4ED a $5FF)
QUADRO = 1620                           # STRIKE, URBAN e a fonte já estão na VRAM


def desenho():
    im = np.asarray(Image.open(AQUI / "plus.jpeg").convert("RGB")).astype(float)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    bg = np.median(im[:40].reshape(-1, 3), 0)
    a = 1 - np.clip((g - np.maximum(r, b * .9)) / (bg[1] - max(bg[0], bg[2] * .9)), 0, 1)

    def gira(z):
        return np.asarray(Image.fromarray(z.astype("float32")).rotate(ANGULO, Image.BILINEAR, expand=True))
    r, a = gira(r * a), gira(a)                          # r já vem multiplicado por a
    m = a > .5
    cx, cy = np.where(m.sum(0) > 12)[0], np.where(m.sum(1) > 25)[0]
    x0, x1, y0, y1 = cx[0], cx[-1] + 1, cy[0], cy[-1] + 1
    h = round((y1 - y0) * LARG / (x1 - x0))

    def reduz(z):
        return np.asarray(Image.fromarray(z[y0:y1, x0:x1].astype("float32")).resize((LARG, h), Image.BOX))
    al = reduz(a)
    re = reduz(r) / np.maximum(al, .01)
    idx = np.zeros((h + 2, LARG + 2), int)
    for y in range(h):
        for x in range(LARG):
            if al[y, x] > .42:
                v = re[y, x]
                idx[y + 1, x + 1] = 1 if v > 190 else 2 if v > 135 else 4 if v > 70 else 3
    base = idx.copy()
    for y in range(h + 2):
        for x in range(LARG + 2):
            viz = [base[j, i] for j, i in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1))
                   if 0 <= j < h + 2 and 0 <= i < LARG + 2]
            if not base[y, x] and any(k in (1, 2, 4) for k in viz):
                idx[y, x] = 3
    return idx


def le_tile(v, n):
    return np.array([[c for b in v[n * 32 + 4 * k:n * 32 + 4 * k + 4] for c in (b >> 4, b & 15)] for k in range(8)])


def bytes_tile(t):
    return bytes(int(l[x]) << 4 | int(l[x + 1]) for l in t for x in range(0, 8, 2))


def main():
    md = us.abrir(sys.argv[1] if len(sys.argv) > 1 else us.RAIZ / "roms/Urban Strike (USA, Europe).bin", wide=True)
    md.run(QUADRO)
    v = md.vram()
    idx = desenho()
    tela = np.zeros((224, 320), int)
    for y, l in enumerate(idx):
        for x, c in enumerate(l):
            if X0 + x < 320:
                tela[Y0 + y, X0 + x] = c
    tiles, mapa = [], []
    for r in range(28):
        for c in range(40):
            novo = tela[r * 8:r * 8 + 8, c * 8:c * 8 + 8]
            if not novo.any():
                continue
            w = int.from_bytes(v[0xC000 + r * 128 + 2 * c:][:2], "big")
            t = le_tile(v, w & 0x7FF)
            if w & 0x7FF >= TILE:
                raise SystemExit("a ROM usada já tem o PLUS: use uma sem ele")
            if w & 0x800:
                t = t[:, ::-1]
            if w & 0x1000:
                t = t[::-1]
            assert not t.any() or not w & 0x6000, f"célula {c},{r} não usa a paleta 0"
            assert not np.isin(t, (1, 2, 4)).any()
            mapa.append((0xC000 + r * 128 + 2 * c, TILE + len(tiles)))
            tiles.append(np.where(novo, novo, t))
    t_texto = TILE + len(tiles)
    for ch in TEXTO.ljust(32):
        if ch == " ":
            t = np.zeros((8, 8), int)
        elif ch == "-":                                  # a fonte não tem hífen
            t = np.array([[7 if y in (3, 4) and 0 < x < 7 else 6 if 1 < y < 6 else 0 for x in range(8)] for y in range(8)])
        else:
            t = le_tile(v, 0x240 + int(ch) if ch.isdigit() else 0x226 + ord(ch) - 65)
        tiles.append(t)
    assert TILE + len(tiles) <= 0x5FC
    while len(tiles) % 8:
        tiles.append(np.zeros((8, 8), int))
    (AQUI / "abertura.bin").write_bytes(b"".join(map(bytes_tile, tiles)))
    L = ["; gerado por gerar_abertura.py", f"AB_TILE         equ ${TILE:X}", f"AB_TEXTO        equ ${t_texto:X}",
         f"AB_BLOCOS       equ {len(tiles) // 8}", f"AB_CELULAS      equ {len(mapa)}",
         f"AB_TEXTOX       equ {(320 - 8 * len(TEXTO)) // 2}", "AbMapa:"]
    for end, t in mapa:
        L.append(f"        dc.l    ${0x40000000 | (end & 0x3FFF) << 16 | end >> 14:08X}")
        L.append(f"        dc.w    ${t:04X}")
    (AQUI / "abertura.inc").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(len(mapa), "células,", len(tiles), "tiles")


if __name__ == "__main__":
    main()
