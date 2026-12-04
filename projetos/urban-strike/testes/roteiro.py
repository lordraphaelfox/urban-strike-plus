"""Roteiro fixo de jogo (do boot ao voo, voando e atirando) e coleta de estado.
Usado para comparar a ROM original com o mod em modo 1P."""
import sys, json, hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import us

ENTRADAS = [("UP", 120), (None, 20), ("C", 40), ("RIGHT", 30), ("B", 8), (None, 30), ("UP", 60),
            ("A", 6), (None, 40), ("LEFT", 20), ("A+LEFT", 40), ("UP+C", 60), ("START", 8), (None, 60),
            ("START", 8), (None, 60), ("DOWN", 30), ("B", 8), (None, 120)]


def rodar(rom, saida, igualar=None, salvar=None, campanha=0):
    """salvar: grava a RAM no início do voo; igualar: copia essa RAM (menos a área
    do mod e a pilha) para esta ROM no início do voo, para as duas partirem iguais."""
    md = us.abrir(rom)
    us.ate_menu(md)
    md.w16(0xFF10C2, campanha)
    us.ate_tela(md, us.voando)
    assert md.r16(0xFF13E4) == campanha, f"campanha {md.r16(0xFF13E4)} em vez de {campanha}"
    if salvar:
        Path(salvar).write_bytes(md.ram())
    if igualar:
        ram = bytearray(Path(igualar).read_bytes())
        atual = md.ram()
        ram[0xF000:] = atual[0xF000:]
        md.write(0xFF0000, bytes(ram))
    reg = []
    for bt, n in ENTRADAS:
        for _ in range(n):
            md.run(1, *(bt.split("+") if bt else []))
            ram = bytearray(md.ram())
            ram[0xFB84:0xFBC4] = bytes(0x40)            # área do mod
            ram[0xF000:] = bytes(0x1000)                # pilha (chamadas a mais deixam lixo abaixo do SP)
            reg.append([hashlib.md5(bytes(ram)).hexdigest()[:8], md.screen_hash()[:8],
                        md.r8(0xFF12FA) & 1])            # 1 = quadro em que a lógica atrasou
    Path(saida).write_text(json.dumps({"frame_voo": md.frame, "quadros": reg}))


if __name__ == "__main__":
    import argparse
    a = argparse.ArgumentParser()
    a.add_argument("rom"); a.add_argument("saida")
    a.add_argument("--igualar"); a.add_argument("--salvar"); a.add_argument("--campanha", type=int, default=0)
    x = a.parse_args()
    rodar(x.rom, x.saida, x.igualar, x.salvar, x.campanha)
