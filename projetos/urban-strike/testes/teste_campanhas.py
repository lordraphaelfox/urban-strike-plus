"""Todas as campanhas com entradas aleatórias (headless): as de voo em 2P, as
a pé em 1P (no 2P o jogo as pula).
Rodar: python teste_campanhas.py [ROM] [--quadros N]   (padrão 3600 por campanha;
o teste longo usado na v1 foi 10800 = 3 min). Sai 0 se passou, 1 se falhou.

Em cada campanha: P1 voa ao acaso (inclusive strafe), P2 move a mira ou atira
(as duas coisas não ao mesmo tempo, para o alvo de cada rajada ficar fixo);
armadura e continues repostos pela RAM. Confere:
- o jogo não para (contador do VBlank anda);
- ninguém escreve nos bytes livres da RAM do mod (sentinelas) e v_2p/mágico
  não mudam;
- a tabela de sprites da RAM é uma cadeia válida (links e contagem);
- a mira está na entrada 0 da tabela de sprites quando se voa (amostras com o
  quadro do jogo concluído: $FF12FA bit 0 limpo);
- cada projétil do P2 que chega ao chão termina no ponto mirado (<= 2 px),
  exceto os que param antes por bater em obstáculo (parede, plataforma), que
  são contados à parte. Quando o jogo reaproveita o objeto para outro tiro
  (altura volta a subir ou a posição salta) a trajetória é dividida; projétil
  que some no ar não entra na conta.
"""
import random
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import us  # noqa: E402

CAMPANHAS_DE_VOO = [0, 1, 3, 4, 6, 7, 9]
CAMPANHAS_A_PE = [2, 5, 8]                  # testadas em 1P (no 2P o jogo as pula)
SENTINELA = 0xA5
# bytes da RAM do mod que ninguém deve escrever (sobra da área do mod, até $FFFBC3)
LIVRES = [(us.simbolo("v_fimSave"), 0xFFFBC4)]
MIN_NO_ALVO = 0.98
MAX_SEM_MIRA = 0.005


def s16(v):
    return v - 0x10000 if v >= 0x8000 else v


def cadeia_sat(md):
    """Confere a tabela de sprites da RAM: links sem repetição, todos < contagem,
    último link 0, contagem bate com $FF49FC. Devolve texto do erro ou None."""
    n = md.r16(0xFF49FC)
    if n == 0:
        return None
    sat = md.read(0xFF4A00, 80 * 8)
    vistos, i = set(), 0
    while True:
        if i in vistos or i >= max(n, 1) or i >= 80:
            return f"link inválido {i} (n={n})"
        vistos.add(i)
        link = sat[i * 8 + 3] & 0x7F
        if link == 0:
            break
        i = link
    if len(vistos) != n:
        return f"cadeia com {len(vistos)} entradas, contagem {n}"
    return None


def campanha(rom, camp, quadros, dois=True, semente=None):
    random.seed(camp if semente is None else semente)
    md = us.abrir(rom)
    us.ate_menu(md); md.run(30)
    if dois:
        us.jogadores(md)
    us.abre_slots(md)
    md.w16(0xFF10C2, camp)
    us.ate_tela(md, us.voando, max_frames=8000)
    for a, b in LIVRES:
        md.write(a, bytes([SENTINELA]) * (b - a))
    v_2p = us.simbolo("v_2p")
    problemas = []
    tipos = {}
    acabados = []
    v_alvo = us.simbolo("v_alvo")
    armor0 = md.r16(md.r32(0xFF49B4) + 0x32)

    def armas():
        o = md.r32(0xFF49B4)
        return {md.r32(o + k) for k in (0x34, 0x38, 0x3C)} - {0}

    p1 = ["UP", "UP", "UP+LEFT", "UP+RIGHT", "LEFT", "RIGHT", "A+LEFT", "C+RIGHT", "DOWN", ""]
    p2 = ["2:UP", "2:DOWN", "2:LEFT", "2:RIGHT", "2:C", "2:B", "2:A", "2:C", "2:B", ""]
    voos = sem_mira = antes = 0
    erros, tiros = [], {}
    parado, q_ant, f, minhas = 0, md.r32(0xFF2EF8), 0, armas()
    while f < quadros:
        bts = [x for x in (random.choice(p1) + "+" + random.choice(p2)).split("+") if x]
        for _ in range(random.randint(4, 30)):
            md.run(1, *bts); f += 1
            o, vivos = md.r32(0xFF49A8), set()
            while o:
                if md.r32(o + 0x34) in minhas:
                    p = md.r32(o + 0x22)
                    pos = (s16(md.r16(p)), s16(md.r16(p + 4)), s16(md.r16(p + 8)))
                    t = tiros.get(o)
                    if t and len(t) > 1:
                        a = t[-1]           # o jogo reaproveitou o objeto para um tiro novo?
                        if pos[2] > a[2] + 3 or abs(pos[0] - a[0]) + abs(pos[1] - a[1]) > 40:
                            acabados.append(tiros.pop(o)); t = None
                    if not t:
                        tiros[o] = [(md.r16(v_alvo), md.r16(v_alvo + 4), s16(md.r16(v_alvo + 8)))]
                    tiros[o].append(pos)
                    vivos.add(o)
                o = md.r32(o)
            for o in [k for k in tiros if k not in vivos]:
                acabados.append(tiros.pop(o))
            while acabados:
                t = acabados.pop()
                if len(t) < 4:
                    continue
                if len(t) > 200:                    # não é projétil (ex.: torre da metralhadora)
                    continue
                if t[-1][2] > max(t[0][2], 0) + 1:   # sumiu no ar (acertou algo voando)
                    continue
                alvo, ini, fim = t[0], t[1], t[-1]
                e = max(abs(fim[0] - alvo[0]), abs(fim[1] - alvo[1]))
                if e > 2 and abs(fim[0] - ini[0]) + abs(fim[1] - ini[1]) < abs(alvo[0] - ini[0]) + abs(alvo[1] - ini[1]):
                    antes += 1                  # bateu em algo no caminho
                else:
                    erros.append(e)
        minhas = armas() or minhas
        if us.voando(md) and not md.r8(us.SUBTELA) & 1:
            voos += 1
            t = md.r16(0xFF1328)
            tipos[t] = tipos.get(t, 0) + 1
            if dois:
                sem_mira += md.read(0xFF4A00, 8)[4:6] != bytes([0xE5, 0xFC])
            erro = cadeia_sat(md)
            if erro and len(problemas) < 5:
                problemas.append(f"quadro {f}: SAT {erro}")
        for a, b in LIVRES:
            dados = md.read(a, b - a)
            if any(x != SENTINELA for x in dados) and len(problemas) < 5:
                k = next(i for i, x in enumerate(dados) if x != SENTINELA)
                problemas.append(f"quadro {f}: escrita alheia em ${a + k:06X}")
                md.write(a, bytes([SENTINELA]) * (b - a))
        if md.r8(v_2p) != (1 if dois else 0) or md.r16(us.simbolo("v_magico")) != 0x2B50:
            problemas.append(f"quadro {f}: v_2p/mágico alterados")
        obj = md.r32(0xFF49B4)
        if obj:
            md.w16(obj + 0x32, armor0)
        md.w16(0xFF1310, 5)
        if not us.voando(md) and random.random() < 0.3:
            md.run(8, "START")
        q = md.r32(0xFF2EF8)
        parado = parado + 1 if q == q_ant else 0
        q_ant = q
        assert parado < 50, f"jogo parou no quadro {f}"
    if len(tipos) > 1:
        print(f"   aeronaves usadas (tipo: amostras): {dict((hex(k), v) for k, v in tipos.items())}")
    for pr in problemas:
        print("   ", pr)
    assert not problemas, f"campanha {camp + 1}: {problemas[0]}"
    if not dois:
        print(f"campanha {camp + 1} (1P, a pé): {f} quadros, RAM do mod e SAT intactas")
        return
    no_alvo = sum(1 for e in erros if e <= 2)
    taxa = no_alvo / len(erros) if erros else 0
    msg = (f"campanha {camp + 1}: {f} quadros, mira faltou {sem_mira}/{voos}, tiros {len(erros)}, "
           f"na mira {no_alvo} ({taxa:.1%}), pior {max(erros) if erros else '-'} px, pararam em obstáculo {antes}")
    print(msg)
    assert erros and taxa >= MIN_NO_ALVO, msg
    assert sem_mira <= MAX_SEM_MIRA * voos + 1, msg


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else str(us.ROM_MOD)
    quadros = int(sys.argv[sys.argv.index("--quadros") + 1]) if "--quadros" in sys.argv else 3600

    def um(c):
        extra = ["--1p"] if c in CAMPANHAS_A_PE else []
        r = subprocess.run([sys.executable, __file__, rom, "--campanha", str(c), "--quadros", str(quadros)] + extra,
                           capture_output=True, text=True)
        return r.returncode, " | ".join(r.stdout.strip().splitlines()[-6:]) + r.stderr[-300:]
    falhas = 0
    with ThreadPoolExecutor(max_workers=10) as ex:
        for rc, saida in ex.map(um, CAMPANHAS_DE_VOO + CAMPANHAS_A_PE):
            falhas += rc != 0
            print(f"   {'ok ' if rc == 0 else 'FALHOU'} {saida}")
    if falhas:
        print(f"FALHOU: {falhas} campanha(s)")
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    if "--campanha" in sys.argv:
        try:
            campanha(sys.argv[1], int(sys.argv[sys.argv.index("--campanha") + 1]),
                     int(sys.argv[sys.argv.index("--quadros") + 1]), dois="--1p" not in sys.argv,
                     semente=int(sys.argv[sys.argv.index("--semente") + 1]) if "--semente" in sys.argv else None)
        except AssertionError as e:
            print(f"FALHOU: {e}"); sys.exit(1)
        sys.exit(0)
    main()
