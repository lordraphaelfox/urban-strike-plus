"""Steve (o segundo jogador) na sala do copiloto.

Lê steve_corpo.png e steve_retrato.png (indexados na paleta da sala: editar à
vontade, sem trocar a paleta) e a sala original, capturada da ROM pelo mdtest, e
grava steve_tiles.bin (tiles a mais, depois dos 1007 da sala) e steve_mapas.bin:
9 faixas de 38x15 células (copilotos 0-7 e Steve selecionado) e o retrato de 8x9.
Palavras de mapa relativas ao primeiro tile da sala, como as do jogo.

    python projetos/urban-strike/patch/gerar_steve.py
"""
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "testes"))
import us  # noqa: E402

BASE, N_SALA = 252, 1007        # tiles da sala na VRAM capturada
COL, LIN, LARG, ALT = 1, 10, 38, 15
CORPO_X, CORPO_Y = 82, 86       # canto do steve_corpo.png na tela
N = 9


def captura():
    sys.argv = sys.argv[:1]
    md = us.abrir(us.ROM_ORIGINAL)
    us.ate_menu(md); md.run(30); md.run(8, "B"); md.run(250)
    v = []
    for _ in range(8):
        v.append(md.vram()); md.run(8, "RIGHT"); md.run(60)
    return v


def celula(v, x, y):
    a = 0xC000 + (y * 64 + x) * 2
    return int.from_bytes(v[a:a + 2], "big")


def pixels(t, e):
    px = [[t[y * 4 + x // 2] >> (0 if x & 1 else 4) & 15 for x in range(8)] for y in range(8)]
    if e & 0x800:
        px = [r[::-1] for r in px]
    return px[::-1] if e & 0x1000 else px


def empacota(px):
    return bytes(r[x] << 4 | r[x + 1] for r in px for x in (0, 2, 4, 6))


def main():
    vs = captura()
    sala = vs[0][BASE * 32:(BASE + N_SALA) * 32]
    indice = {}
    for i in range(N_SALA):
        indice.setdefault(sala[i * 32:i * 32 + 32], i)
    extra = []

    def tile(px):
        b = empacota(px)
        if b not in indice:
            indice[b] = N_SALA + len(extra)
            extra.append(b)
        return indice[b]

    corpo = Image.open(AQUI / "steve_corpo.png")
    cp = {(CORPO_X + x, CORPO_Y + y): corpo.getpixel((x, y))
          for y in range(corpo.height) for x in range(corpo.width) if corpo.getpixel((x, y))}
    borda = {(x + i, y + j) for x, y in cp for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))} - set(cp)

    saida = []
    for k in range(N):
        for y in range(LIN, LIN + ALT):
            for x in range(COL, COL + LARG):
                if k < 8:
                    e = celula(vs[k], x, y)
                else:               # ninguém selecionado: a versão mais comum da célula
                    e = Counter(celula(v, x, y) for v in vs).most_common(1)[0][0]
                t = e & 0x7FF
                px = [[0] * 8 for _ in range(8)]
                pal = e >> 13 & 3
                if BASE <= t < BASE + N_SALA:
                    px = pixels(vs[0][t * 32:t * 32 + 32], e)
                else:
                    assert y < 12, (x, y, hex(e))
                    pal, e = 0, None
                novo = [r[:] for r in px]
                for j in range(8):
                    for i in range(8):
                        p = (x * 8 + i, y * 8 + j)
                        if px[j][i] == 0:       # quem já está na sala fica na frente
                            if p in cp:
                                novo[j][i] = cp[p]
                            elif k == 8 and p in borda:
                                novo[j][i] = 1
                if novo == px:
                    w = (e - BASE) if e is not None else tile(px)
                else:
                    if k == 8 and pal == 0 and any((x * 8 + i, y * 8 + j) in borda for i in range(8) for j in range(8)):
                        novo = [[9 if px[j][i] == 1 else novo[j][i] for i in range(8)] for j in range(8)]
                        pal = 1
                    assert pal in (0, 1)
                    w = tile(novo) | pal << 13 | ((e or 0) & 0x8000)
                saida.append(w & 0xFFFF)
    ret = Image.open(AQUI / "steve_retrato.png")
    assert ret.size == (64, 72)
    for y in range(9):
        for x in range(8):
            saida.append(tile([[ret.getpixel((x * 8 + i, y * 8 + j)) for i in range(8)] for j in range(8)]))
    (AQUI / "steve_tiles.bin").write_bytes(b"".join(extra))
    (AQUI / "steve_mapas.bin").write_bytes(b"".join(w.to_bytes(2, "big") for w in saida))
    print(f"{len(extra)} tiles a mais, {len(saida) * 2} bytes de mapas")
    assert len(extra) <= 240


if __name__ == "__main__":
    main()
