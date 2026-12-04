"""Carga no guincho em 2P: o toque de A, B ou C do P1 larga a carga (segurar
continua strafe); o toque do míssil do P2 também larga, como antes.
Rodar: python teste_guincho.py [ROM]. Sai 0 se passou, 1 se falhou.

Põe o helicóptero sobre uma carga da Hawaii, em 2P, até o bit 5 de $FF5072 ligar.
"""
import sys
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import us  # noqa: E402
import teste_save as ts  # noqa: E402

CARGA = 0xFF5072        # bit 5: carga no guincho (o toque da arma 3 vira "largar")


CAIXAS = [(2201, 1637), (1472, 2001)]                   # cargas da Hawaii (achadas jogando ao acaso)
VOLTA = [(0, 0), (12, 0), (-12, 0), (0, 12), (0, -12), (24, 24), (-24, -24), (24, -24), (-24, 24)]


def estado_com_carga(rom):
    md = us.abrir(rom)
    us.ate_menu(md); md.run(30)
    us.jogadores(md); us.abre_slots(md)
    us.ate_tela(md, us.voando, max_frames=9000)
    md.run(80, "UP")                                   # decola
    armor = md.r16(md.r32(0xFF49B4) + 0x32)
    for x, y in CAIXAS:
        for i in range(180):
            md.w16(0xFF10A8, 20)                        # alcance máximo do guincho
            md.w16(md.r32(0xFF49B4) + 0x32, armor)
            dx, dy = VOLTA[i // 10 % 9]
            ts.pos_na(md, x + dx, y + dy)
            md.run(8)
            if us.voando(md) and md.r8(CARGA) & 0x20:
                return md, md.save_state()
    raise AssertionError("não achei carga no guincho")


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else str(us.ROM_MOD)
    md, st = estado_com_carga(rom)

    def carga(*passos):
        md.load_state(st)
        md.run(2)
        for n, b in passos:
            md.run(n, *b)
        return bool(md.r8(CARGA) & 0x20)
    assert carga((60, ())), "carga cai sozinha"
    assert carga((60, ("UP",)), (30, ("2:C",))), "metralhadora do P2 não larga"
    for b in "ABC":
        assert not carga((8, (b,)), (40, ())), f"toque de {b} do P1 não largou"
    assert not carga((8, ("2:A",)), (40, ())), "míssil do P2 não largou"
    print("OK")


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, TimeoutError) as e:
        print(f"FALHOU: {e}")
        sys.exit(1)
