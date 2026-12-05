"""Lentidão de uma campanha de voo (Baja por padrão): quantos quadros de jogo por segundo em cada trecho, com e sem overclock.

python medir_lentidao.py [ROM] [--oc 400] [--normal] [--dois] [--campanha 1] [--quadros 1500]

Usa o núcleo Wide (o do PC e da TV box) com o CPU Speed pedido. Em cada trecho o helicóptero fica
invulnerável e atira ao acaso; a cada 60 quadros de vídeo conta os quadros de jogo ($FF12C2, que
sobe 1 por volta do laço principal; $FF2EF8 conta vblank e não serve). 60 = sem lentidão; o jogo
cai para 30 quando a volta não cabe num quadro. --normal mede a Baja original (NEW), para comparar.
"""
import argparse
import random
import sys
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI.parent / "testes"))
import us  # noqa: E402
import teste_save as ts  # noqa: E402
from mdtest import MD  # noqa: E402

NOMES = {0: "Hawaii", 1: "Baja"}
BAJA = {                        # (x0, x1, y0, y1)
    "costa NE": (2200, 3500, 100, 700),
    "plataforma oeste": (300, 1250, 1700, 2150),
    "plataforma leste": (2350, 2780, 1680, 1900),
    "plataforma norte": (1300, 1760, 660, 870),
    "mar entre plataformas": (1300, 2300, 1000, 1600),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom", nargs="?", default=str(us.ROM_MOD))
    ap.add_argument("--oc", default="400")
    ap.add_argument("--normal", action="store_true")
    ap.add_argument("--dois", action="store_true")
    ap.add_argument("--campanha", type=int, default=1)
    ap.add_argument("--quadros", type=int, default=1500)
    a = ap.parse_args()
    md = MD(a.rom, pad=3, nucleo=us.NUCLEO_WIDE, opcoes={"genesis_plus_gx_wide_overclock": a.oc.rstrip("%")})
    us.ate_menu(md); md.run(30)
    us.jogadores(md, a.dois)
    us.marca_plus(md, not a.normal)
    us.abre_slots(md)
    md.w16(0xFF10C2, a.campanha)
    for _ in range(3):
        if us.voando(md):
            break
        us.ate_tela(md, us.voando, max_frames=9000)
    md.run(120)
    assert md.r16(0xFF13E4) == a.campanha, "não chegou na campanha"
    if a.campanha == 1:
        trechos = BAJA
    else:                       # sem trechos conhecidos: o mapa em 3x3 partes
        d = md.r32(0xFF4542)
        rom = Path(a.rom).read_bytes()
        larg, alt = (8 * int.from_bytes(rom[d + k:d + k + 2], "big") for k in (0xE, 0xC))
        trechos = {f"parte {i * 3 + j + 1}": (j * larg // 3 + 100, (j + 1) * larg // 3 - 100, i * alt // 3 + 100, (i + 1) * alt // 3 - 100)
                   for i in range(3) for j in range(3)}
    rnd = random.Random(1)
    nome = NOMES.get(a.campanha, f"campanha {a.campanha}")
    print(f"{nome} {'NEW' if a.normal else 'NEW+'}{' 2P' if a.dois else ''}, CPU {a.oc}")
    for nome, (x0, x1, y0, y1) in trechos.items():
        amostras, f = [], 0
        while f < a.quadros:
            o = md.r32(0xFF49B4)
            if o and md.r16(0xFF12FC) < 0x26:
                md.w16(o + 0x2C, 1000); md.w16(0xFF10D6, 100)
                for e in (0xFFB190, 0xFFB1D0, 0xFFB210):
                    md.w16(e + 0x12, 500)
                if f % 300 == 0:
                    ts.pos_na(md, rnd.randrange(x0, x1), rnd.randrange(y0, y1))
            q = md.r16(0xFF12C2)
            for i in range(6):
                b = [k for k in ("UP", "LEFT", "RIGHT", "DOWN") if rnd.random() < .25] + rnd.sample("ABC", 1)
                md.run(10, *(b if i % 2 == 0 else []))
            f += 60
            amostras.append((md.r16(0xFF12C2) - q) & 0xFFFF)
        amostras = amostras[2:]                       # o começo é a chegada (teleporte)
        lentos = sum(1 for v in amostras if v < 50)
        seq = max_seq = 0
        for v in amostras:
            seq = seq + 1 if v < 50 else 0
            max_seq = max(max_seq, seq)
        print(f"  {nome:22} média {sum(amostras) / len(amostras):5.1f}  mín {min(amostras):3}  "
              f"segundos abaixo de 50: {lentos}/{len(amostras)} (maior sequência {max_seq}), heap {md.r32(0xFF4986) * 32}")


if __name__ == "__main__":
    main()
