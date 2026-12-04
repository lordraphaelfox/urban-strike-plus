"""Com 6 botões: o helicóptero só pousa com Y, com o aviso PRESS Y TO LAND, e o Z larga a
carga do guincho. Com 3 botões continua automático. Um MD por processo."""
import os
import subprocess
import sys

import us
import teste_save as ts

ESTADO, BARRA = 0xFF12FC, 0xFF12E4
S = us.simbolo


def voa(dois, campanha=0):
    md = ts.abre(sys.argv[1]); ts.comeca(md, campanha, dois)
    md.run(120, "UP"); md.run(60, "C")
    return md


def barra(md):
    t = int.from_bytes(md.read(BARRA, 4), "big", signed=True)
    return -1000 < t < 0


def aviso(md):
    return bool(md.r8(S("v_msgPouso"))) and barra(md)


def parado(md, x, y, n=40, *botoes):
    visto = 0
    for _ in range(n):
        ts.pos_na(md, x, y); md.run(10, *botoes)
        visto += aviso(md)
        if 0x26 <= md.r16(ESTADO) <= 0x46:
            return True, visto
    return False, visto


def lugar(qual, dois, passageiros=0):
    md = voa(dois)
    x, y = {"base": (md.r16(0xFF1260), md.r16(0xFF1262)), "zona": (3432, 2128), "troca": (3424, 856)}[qual]
    if passageiros:
        for k in range(2):
            md.write(0xFF50A2 + 4 * k, md.read(0xFF1256, 4))
        md.w16(0xFF555A, 2); md.w16(0xFF10DA, 2)
    if us_pad == 6:                             # a câmera assenta (carrega e descarrega áreas)
        assert not parado(md, x, y, 120)[0], "pousou sem o Y"
    pousou, visto = parado(md, x, y)
    if us_pad == 3:
        assert pousou and not visto, f"3 botões: pouso automático {pousou}, aviso {visto}"
        return
    assert not pousou, "pousou sem o Y"
    assert visto > 25, f"aviso em {visto} de 40 amostras"
    if len(sys.argv) > 4:
        md.image().convert("RGB").save(sys.argv[4])
    pos = (x - 400 if x > 1000 else x + 400, y)
    ts.pos_na(md, *pos); md.run(90)
    assert not aviso(md), "o aviso ficou depois de sair dali"
    pousou, _ = parado(md, x, y, 120)
    assert not pousou and aviso(md), "o aviso não voltou"
    pousou, _ = parado(md, x, y, 20, "Y")
    assert pousou, "Y não pousou"
    assert ts.espera_salvar(md), "não salvou"
    if passageiros:
        assert md.r16(0xFF555A) == 0, "passageiros não desceram"
    md.run(60, "UP"); md.run(300)
    assert ts.vivo(md), "travou depois do pouso"


def guincho(dois):
    import teste_guincho as tg
    md = us.abrir(sys.argv[1]); us.ate_menu(md); md.run(30); us.jogadores(md, dois); us.abre_slots(md)
    us.ate_tela(md, us.voando, max_frames=9000); md.run(80, "UP")
    armor = md.r16(md.r32(0xFF49B4) + 0x32)
    for x, y in tg.CAIXAS:
        for i in range(180):
            md.w16(0xFF10A8, 20); md.w16(md.r32(0xFF49B4) + 0x32, armor)
            dx, dy = tg.VOLTA[i // 10 % 9]
            ts.pos_na(md, x + dx, y + dy); md.run(8)
            if md.r8(tg.CARGA) & 0x20:
                break
        else:
            continue
        break
    assert md.r8(tg.CARGA) & 0x20, "sem carga"
    st = md.save_state()
    for b, larga in (("Y", False), ("X", dois and None), ("Z", True)):
        md.load_state(st); md.run(2); md.run(8, b); md.run(40)
        if larga is not None:
            assert (not md.r8(tg.CARGA) & 0x20) == larga, f"{b}: carga {md.r8(tg.CARGA):02X}"


CASOS = [(f"{q} {d + 1}P{' com reféns' if p else ''} pad {pad}", pad, lugar, (q, bool(d), p))
         for pad in (6, 3) for q, p in (("base", 0), ("zona", 0), ("zona", 2), ("troca", 0)) for d in (0, 1)]
CASOS += [(f"guincho {d + 1}P", 6, guincho, (bool(d),)) for d in (0, 1)]

if __name__ == "__main__":
    if len(sys.argv) > 2:
        nome, us_pad, f, args = CASOS[int(sys.argv[2])]
        f(*args); sys.exit(0)
    rom = sys.argv[1] if len(sys.argv) > 1 else str(us.ROM_MOD)
    ps = [subprocess.Popen([sys.executable, __file__, rom, str(i)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, env=os.environ | {"US_PAD": str(c[1])}) for i, c in enumerate(CASOS)]
    falhou = 0
    for c, p in zip(CASOS, ps):
        s = p.communicate()[0]
        if p.returncode:
            falhou += 1
            print(f"   FALHOU {c[0]}: {(s.strip().splitlines() or ['?'])[-1]}")
        else:
            print("   ok ", c[0])
    print(f"FALHOU: {falhou}" if falhou else "OK")
    sys.exit(bool(falhou))
