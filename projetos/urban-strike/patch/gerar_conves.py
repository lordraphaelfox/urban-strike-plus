"""Convés das plataformas da Baja: onde o piso cinza aparece na tela, para os soldados do NEW+ ficarem em cima dele.

python gerar_conves.py

O mapa de altura ($CE40) dá 0 para o convés e também para a lateral e as pernas da plataforma, e não bate
com o desenho na borda: soldado sorteado ali aparecia na água ou na parede. Aqui o helicóptero sobrevoa cada
plataforma na Baja original; com a câmera parada, cada pixel da tela vale o ponto do mundo
(X − câmera X, Y − câmera Y, Z = 0; câmera em $FF1382+$4A/+$48). Célula de 8 px é convés se a maior parte
dela for cinza do piso em alguma das telas. Dentro das caixas das plataformas, newplus_terreno_baja.png
fica 3 (terra firme) só no convés e 0 (não serve) no resto; a água continua 1.
Rodar depois de gerar_terreno.py, antes de gerar_newplus.py.
"""
import sys
from pathlib import Path

from PIL import Image

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "testes"))
import us  # noqa: E402
import teste_save as ts  # noqa: E402
from mdtest import MD  # noqa: E402

PLATAFORMAS = {                 # caixas (x0, y0, x1, y1) com folga, de NOTAS.md
    "oeste": (200, 1600, 1330, 2230),
    "leste": (2250, 1600, 2870, 1980),
    "norte": (1220, 580, 1850, 950),
}
CINZA = {(98, 101, 98), (139, 137, 139), (172, 170, 172), (205, 206, 205)}   # piso, faixas claras
HUD = 192                       # abaixo disto a tela tem as mensagens


def estavel(md):
    """A câmera passa do ponto e volta; espera ela ficar parada 90 quadros."""
    ant, iguais = None, 0
    for i in range(60):
        md.w16(md.r32(0xFF49B4) + 0x2C, 1000)
        md.run(30)
        c = md.r16(0xFF1382 + 0x4A), md.r16(0xFF1382 + 0x48)
        iguais = iguais + 1 if c == ant else 0
        if i >= 10 and iguais >= 3:
            return c
        ant = c
    raise AssertionError("câmera não parou")


def main():
    md = MD(str(us.ROM_MOD), pad=3)
    us.ate_menu(md); md.run(30); us.jogadores(md, False); us.marca_plus(md, False); us.abre_slots(md)
    md.w16(0xFF10C2, 1)
    for _ in range(3):
        if us.voando(md):
            break
        us.ate_tela(md, us.voando, max_frames=9000)
    md.run(120)
    assert md.r16(0xFF13E4) == 1
    arq = AQUI / "newplus_terreno_baja.png"
    ter = Image.open(arq)
    larg, alt = ter.size
    cinza = {}                  # célula -> maior fração de cinza vista
    for nome, (x0, y0, x1, y1) in PLATAFORMAS.items():
        for hy in range(y0, y1 + 1, 90):
            for hx in range(x0, x1 + 1, 140):
                ts.pos_na(md, hx, hy)
                cx, cy = estavel(md)
                md.shot("_conves.png")
                im = Image.open("_conves.png").convert("RGB")
                px = im.load()
                w = im.size[0]
                conta = {}
                for sy in range(HUD):
                    for sx in range(w):
                        c = ((cx + sx) // 8, (cy + sy) // 8)
                        n = conta.setdefault(c, [0, 0])
                        n[0] += px[sx, sy] in CINZA
                        n[1] += 1
                for c, (g, n) in conta.items():
                    if n == 64:
                        cinza[c] = max(cinza.get(c, 0), g / 64)
        print(nome, "ok")
    Path("_conves.png").unlink(missing_ok=True)
    d = ter.load()
    total = 0
    for x0, y0, x1, y1 in PLATAFORMAS.values():
        for cy in range(y0 // 8, min(y1 // 8 + 1, alt)):
            for cx in range(x0 // 8, min(x1 // 8 + 1, larg)):
                if d[cx, cy] != 1:
                    conves = cinza.get((cx, cy), 0) >= .6
                    d[cx, cy] = 3 if conves else 0
                    total += conves
    ter.save(arq)
    print(f"{total} células de convés")


if __name__ == "__main__":
    main()
