"""Tela de diagnóstico de crash: provoca um erro de endereço (ponteiro de rotina
do helicóptero com endereço ímpar) e confere que o stub gravou o vetor 3, os
registradores e a tela (fonte própria em VRAM $0020, texto "CRASH 03" no plano A).
Rodar: python teste_diag.py [ROM]. Sai 0 se passou, 1 se falhou.
"""
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import us  # noqa: E402

DIAG_VEC, DIAG_REGS = 0xFFFF00, 0xFF0000


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else str(us.ROM_MOD)
    md = us.abrir(rom)
    us.ate_menu(md); md.run(30)
    us.jogadores(md); us.abre_slots(md)
    us.ate_tela(md, us.voando, max_frames=8000)
    md.run(60, "UP")
    md.w8(DIAG_VEC, 0xEE)
    md.write(md.r32(0xFF49B4), bytes.fromhex("00001235"))   # rotina do objeto em endereço ímpar
    md.run(30)
    assert md.r8(DIAG_VEC) == 3, f"vetor {md.r8(DIAG_VEC)} (esperado 3, erro de endereço)"
    sp = md.r32(DIAG_REGS + 60)
    assert 0xFF0000 <= sp <= 0xFFFDFC, f"SP salvo {sp:06X}"
    vram = md.vram()
    fonte = (AQUI.parent / "patch" / "diag_fonte.bin").read_bytes()
    assert vram[0x20:0x20 + len(fonte)] == fonte, "fonte do diagnóstico não está na VRAM"
    # linha 1, coluna 2 do plano A ($C000, 64 colunas): C R A S H _ 0 3
    plano = vram[0xC000 + (1 * 64 + 2) * 2:][:16]
    tiles = [int.from_bytes(plano[i:i + 2], "big") for i in range(0, 16, 2)]
    assert tiles == [13, 20, 11, 19, 21, 0, 1, 4], f"texto da tela: {tiles}"
    print(f"OK (vetor 3, SP {sp:06X})")


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, TimeoutError) as e:
        print(f"FALHOU: {e}")
        sys.exit(1)
