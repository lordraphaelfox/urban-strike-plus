"""Munição máxima e combustível: NEW como o original, NEW+ com mais. Rodar: python teste_recursos.py [ROM]."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import us  # noqa: E402
import teste_save as ts  # noqa: E402


def caso(rom, plus):
    md = us.abrir(rom)
    us.ate_menu(md); us.marca_plus(md, plus); us.abre_slots(md)
    us.ate_tela(md, us.voando, max_frames=9000); md.run(30)
    quer = [999, 180, 18] if plus else [1000, 60, 9]
    armas = [md.r32(md.r32(0xFF49B4) + k) for k in (0x34, 0x38, 0x3C)]
    mun = [md.r16(a + 0x12) for a in armas]
    assert mun == quer, f"munição {mun}"
    estado = md.save_state()                            # recarga: pousa na base quase sem munição
    x, y = md.r16(0xFF1260), md.r16(0xFF1262)
    md.run(240, "UP"); md.run(60, "C")
    for a in armas:
        md.w16(a + 0x12, 3)
    for _ in range(60):
        if md.r16(0xFF12FC) == 0x26:
            break
        ts.pos_na(md, x, y); md.run(10, "Y")
    assert ts.espera_salvar(md), "não pousou na base"
    mun = [md.r16(a + 0x12) for a in armas]
    assert mun == quer, f"recarga {mun}"
    md.load_state(estado)
    c0, q0 = md.r16(0xFF10D6), md.r32(0xFF12C0)
    for _ in range(16):
        md.run(300, "UP"); md.w16(md.r32(0xFF49B4) + 0x2C, 1000)
    q1, d = md.r32(0xFF12C0), 3 if plus else 1
    gasto, vezes = c0 - md.r16(0xFF10D6), (q1 >> 8) // d - (q0 >> 8) // d
    assert gasto > 0 and abs(gasto - 2 * vezes) <= 2, f"combustível -{gasto}, esperado -{2 * vezes}"
    print(f"{'NEW+' if plus else 'NEW'}: munição e recarga {mun}, combustível -{gasto} em {q1 - q0} quadros")


if __name__ == "__main__":
    rom = sys.argv[1] if len(sys.argv) > 1 else str(us.ROM_MOD)
    if len(sys.argv) > 2:
        caso(rom, sys.argv[2] == "1"); sys.exit(0)
    rs = [subprocess.run([sys.executable, __file__, rom, p], capture_output=True, text=True) for p in "01"]
    for r in rs:
        print("  ", r.stdout.strip() or r.stderr.strip()[-300:])
    ruim = any(r.returncode for r in rs)
    print("FALHOU" if ruim else "OK")
    sys.exit(ruim)
