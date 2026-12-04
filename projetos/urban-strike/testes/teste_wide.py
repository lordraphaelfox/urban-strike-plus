"""Widescreen (400 px) no núcleo Genesis Plus GX Wide.
Rodar: python teste_wide.py [ROM]. Sai 0 se passou, 1 se falhou.

- 10 campanhas, indo às bordas esquerda e direita do mapa: a janela de terreno
  desenhada no plano cobre sempre os 400 px, e a câmera para 40 px antes do fim;
- laterais pretas no título e na tela de status (pausa);
- a imagem do núcleo tem mesmo 400 px.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import us  # noqa: E402
from mdtest import MD  # noqa: E402

NUCLEO_WIDE = us.RAIZ / "ferramentas/bin/libretro/wide/genesis_plus_gx_wide_libretro.dll"
B = 40


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def laterais_pretas(md):
    im = md.image()
    assert im.size == (400, 224), f"imagem {im.size}"
    return all(im.crop(c).getcolors(99999) == [(40 * 224, (0, 0, 0))] for c in ((0, 0, 40, 224), (360, 0, 400, 224)))


def campanha(rom, camp):
    md = MD(rom, pad=3, nucleo=NUCLEO_WIDE)
    if camp == 0:
        md.run(1500)
        assert laterais_pretas(md), "título com sujeira nas laterais"
        md.reset()
    us.ate_menu(md); md.run(8, "START"); md.run(60)
    md.w16(0xFF10C2, camp)
    us.ate_tela(md, us.voando, max_frames=8000); md.run(60)
    mapa = LARGURA[camp]
    extremos = [9999, -9999]
    for lado in ("LEFT", "RIGHT"):
        # leva o jogador à borda em passos de 4 px (a câmera acompanha)
        for _ in range(mapa // 4 + 200):
            obj = md.r32(0xFF49B4); pos = md.r32(obj + 0x22)
            x = md.r16(pos) + (-4 if lado == "LEFT" else 4)
            if 8 <= x <= mapa - 8:
                md.w16(pos, x)
            md.w16(obj + 0x32, 0x7000)
            md.run(1)
            if not us.voando(md) or md.r8(us.SUBTELA) & 1:     # lógica no meio do quadro
                continue
            for cam, jan in ((0xFF1374, 0xFF1344), (0xFF13CC, 0xFF139C)):
                c, j = s16(md.r16(cam)), s16(md.r16(jan))
                assert j <= c - B and c + 320 + B <= j + 512, f"campanha {camp + 1}: câmera {c}, janela {j}"
            extremos = [min(extremos[0], c), max(extremos[1], c)]
    assert extremos[0] >= B and extremos[1] <= mapa - 320 - B, f"campanha {camp + 1}: câmera foi a {extremos}"
    if us.voando(md):
        md.run(8, "START"); md.run(150)
        if us.no_menu(md):
            assert laterais_pretas(md), f"campanha {camp + 1}: status com sujeira nas laterais"
    print(f"campanha {camp + 1}: câmera de {extremos[0]} a {extremos[1]} (mapa {mapa})")


# larguras dos mapas (descritor +$16, tabela $1A4B9E)
def larguras():
    d = us.ROM_ORIGINAL.read_bytes()
    r = []
    for i in range(10):
        p = int.from_bytes(d[0x1A4B9E + i * 4:0x1A4BA2 + i * 4], "big")
        r.append(int.from_bytes(d[p + 0x16:p + 0x18], "big"))
    return r


LARGURA = larguras()


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else str(us.ROM_MOD)

    def um(c):
        r = subprocess.run([sys.executable, __file__, rom, "--campanha", str(c)], capture_output=True, text=True)
        return r.returncode, (r.stdout + r.stderr).strip()[-300:]
    falhas = 0
    with ThreadPoolExecutor(max_workers=10) as ex:
        for rc, saida in ex.map(um, range(10)):
            falhas += rc != 0
            print(f"   {'ok ' if rc == 0 else 'FALHOU'} {saida}")
    print("OK" if not falhas else f"FALHOU: {falhas}")
    sys.exit(bool(falhas))


if __name__ == "__main__":
    if "--campanha" in sys.argv:
        campanha(sys.argv[1], int(sys.argv[3]))
    else:
        main()
