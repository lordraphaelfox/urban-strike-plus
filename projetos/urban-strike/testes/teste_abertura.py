"""Abertura: PLUS com fade depois do N de URBAN e "MOD BY" fixo no rodapé.
Rodar: python teste_abertura.py [ROM]. Sai 0 se passou, 1 se falhou.

Confere: nada antes do N; 4 passos de cor; texto na cadeia de sprites do primeiro
crédito ao fim da abertura; e o menu fica igual saindo antes ou depois do PLUS.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import us  # noqa: E402

PASSO, ROTEIRO = 0xFF05AA, 0xFF0408


def cadeia(v):
    r, i = [], 0
    for _ in range(80):
        r.append(i)
        i = v[0x400 + i * 8 + 3] & 127
        if not i:
            break
    return r


def menu(md):
    us.ate_tela(md, us.no_menu)
    md.run(120)
    v = md.vram()
    planos = {int.from_bytes(v[b + 2 * k:b + 2 * k + 2], "big") & 0x7FF for b in (0xC000, 0xE000) for k in range(2048)}
    return md.image().convert("RGB").tobytes(), md.cram(), planos, cadeia(v)


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else str(us.ROM_MOD)
    md = us.abrir(rom, wide=True)
    ab, txt = us.simbolo("AB_TILE"), us.simbolo("AB_TEXTO")
    n = us.simbolo("AB_CELULAS")

    def plus():
        v = md.vram()
        return sum(ab <= int.from_bytes(v[0xC000 + 2 * k:0xC002 + 2 * k], "big") & 0x7FF < txt for k in range(2048))
    while md.r32(PASSO) < 545 and md.frame < 6000:      # URA já estão na tela, o N (passo 549) não;
        md.run(1)                                       # por passo, não por quadro: com overclock chega antes
    antes = md.save_state()
    assert plus() == 0, "PLUS antes do N"
    cores = []
    while md.r32(PASSO) < 600:
        md.run(1)
        c = tuple(md.cram()[k] for k in (1, 2, 4))
        if c not in cores:
            cores.append(c)
    assert plus() == n, f"{plus()} células do PLUS, esperava {n}"
    assert len(cores) == 5, f"fade com {len(cores) - 1} passos"
    md.run(60)
    meio = md.save_state()
    faltou = visto = 0
    while md.r32(ROTEIRO) == 0x911E4 and not us.no_menu(md) and md.frame < 12000:
        visto += 1
        s = cadeia(md.vram())
        faltou += s[-8:] != list(range(60, 68))
        assert plus() == n, f"PLUS sumiu no quadro {md.frame}"
        md.run(40)
    assert visto > 100 and faltou <= 1, f"texto faltou em {faltou} de {visto} amostras"
    md.load_state(antes); a = menu(md)
    md.load_state(meio); b = menu(md)
    for nome, x, y in zip(("imagem", "cores", "planos", "sprites"), a, b):
        assert x == y, f"menu diferente depois do PLUS: {nome}"
    print(f"OK ({visto} amostras, {n} células)")


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, TimeoutError) as e:
        print(f"FALHOU: {e}")
        sys.exit(1)
