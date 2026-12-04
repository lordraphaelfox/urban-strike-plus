"""Transições de campanha com a ROM do mod (headless, cada caso num processo).
Rodar: python teste_transicoes.py [ROM]. Sai 0 se passou, 1 se falhou.

- Fim de missão forçado pelo caminho do jogo ($FF12FE = 1 objetivos cumpridos,
  $FF12FC = $2E encerra): no 2P as missões que terminam pousando para o trecho a
  pé (Baja, San Francisco, Las Vegas) seguem para o próximo voo; no 1P vão para o
  trecho a pé; a Hawaii segue para a Baja nos dois.
- Game over (resultado 6, como em $5F06): o jogo reabre a mesma campanha; o 2P
  continua valendo.
- Vitória na última campanha: tela de vitória e volta à tela nova (2P lembrado).
- Senha fixa do jogo 9NHLQBW6SYL (campanha 3, a pé), digitada pela interface.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import us  # noqa: E402


def iniciar(md, dois):
    us.ate_menu(md); md.run(30)
    if dois:
        us.jogadores(md)
    us.abre_slots(md)


def voar_na(md, campanha):
    md.w16(0xFF10C2, campanha)
    us.ate_tela(md, us.voando, max_frames=8000); md.run(60)


def encerra(md, resultado=None):
    if resultado is None:
        md.w16(0xFF12FE, 1)                 # objetivos cumpridos
    else:
        md.w16(0xFF1112, resultado)
    md.w16(0xFF12FC, 0x2E); md.w16(0xFF12C4, 0); md.w16(0xFF12C6, 0)


def caso_vitoria(rom, dois, campanha):
    md = us.abrir(rom); iniciar(md, dois); voar_na(md, campanha)
    c0 = md.r16(0xFF13E4)
    encerra(md)
    for i in range(400):
        md.run(30)
        if md.r16(0xFF13E4) != c0 and us.voando(md):
            break
        if i % 4 == 0:
            md.run(8, "START")
    md.run(60)
    return md.r16(0xFF13E4) + 1, md.r16(0xFF1328)


def caso_gameover(rom):
    md = us.abrir(rom); iniciar(md, True); voar_na(md, 0)
    encerra(md, 6)
    md.run(600)
    us.ate_tela(md, us.voando, max_frames=8000); md.run(60, "UP"); md.run(30)
    m0 = md.r16(0xFFB1A2)
    mira = md.read(0xFF4A00, 8)[4:6] == bytes([0xE5, 0xFC])
    md.run(20, "C"); p1 = md.r16(0xFFB1A2)
    md.run(20, "2:C"); p2 = md.r16(0xFFB1A2)
    return md.r16(0xFF13E4) + 1, mira, m0 - p1, p1 - p2


def caso_final(rom):
    """Vence a Underground (última) em 2P: tela de vitória e volta ao início, ao
    menu principal, com o 2P lembrado."""
    md = us.abrir(rom); iniciar(md, True); voar_na(md, 9)
    marca = us.simbolo("v_linha")           # a entrada no menu principal zera
    encerra(md)
    md.w8(marca, 7)
    viu_vitoria = False
    for i in range(1500):
        md.run(30)
        viu_vitoria = viu_vitoria or md.r16(0xFF13E4) == 10
        if md.r8(marca) == 0:
            break
        if i % 4 == 0:
            md.run(8, "START")
    return viu_vitoria, md.r8(marca) == 0, md.r8(us.simbolo("v_2p"))


CASOS = {
    # nome: (função, args, esperado)
    "2P Hawaii vencida": ("vitoria", (True, 0), (2, 0x06)),
    "2P Baja vencida": ("vitoria", (True, 1), (4, 0x06)),
    "2P San Francisco vencida": ("vitoria", (True, 4), (7, 0x06)),
    "2P Las Vegas vencida": ("vitoria", (True, 7), (10, 0x06)),
    "1P Baja vencida": ("vitoria", (False, 1), (3, 0x2E)),
    "1P San Francisco vencida": ("vitoria", (False, 4), (6, 0x2E)),
    "1P Las Vegas vencida": ("vitoria", (False, 7), (9, 0x2E)),
    "2P game over": ("gameover", (), (1, True, 0, 7)),
    "2P final do jogo": ("final", (), (True, True, 1)),
}


def rodar_caso(rom, nome):
    r = subprocess.run([sys.executable, __file__, rom, "--caso", nome], capture_output=True, text=True)
    return nome, r.returncode, (r.stdout.strip().splitlines() or [""])[-1] + r.stderr[-300:]


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else str(us.ROM_MOD)
    falhas = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        for nome, rc, saida in ex.map(lambda n: rodar_caso(rom, n), CASOS):
            ok = rc == 0
            falhas += not ok
            print(f"   {'ok ' if ok else 'FALHOU'} {nome}: {saida}")
    if falhas:
        print(f"FALHOU: {falhas} caso(s)")
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    if "--caso" in sys.argv:
        rom, nome = sys.argv[1], sys.argv[sys.argv.index("--caso") + 1]
        tipo, args, esperado = CASOS[nome]
        res = {"vitoria": caso_vitoria, "gameover": caso_gameover, "final": caso_final}[tipo](rom, *args)
        print(res)
        sys.exit(0 if tuple(res) == esperado else 1)
    main()
