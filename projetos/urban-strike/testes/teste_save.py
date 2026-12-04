"""Save em SRAM (headless, cada caso e cada "ligada" do console num processo).
Rodar: python teste_save.py [ROM]. Sai 0 se passou, 1 se falhou.

- Pouso real na landing zone (passageiro a bordo, helicóptero posto sobre o pad)
  salva sozinho; desligar e ligar (SRAM recarregada noutro processo) volta ao mesmo
  ponto, munição, vidas e número de jogadores. Em 1P e 2P, no núcleo comum e no Wide.
- Pouso em cada campanha de voo e na troca de helicóptero da Hawaii, com jogo ao
  acaso antes e depois: cabe na SRAM e o jogo continua vivo.
- Vitória salva o início da fase seguinte; MISSION START; derrota pergunta de onde voltar.
- OVERWRITE?, slots independentes, sair por inatividade não começa jogo sozinho.
- SRAM vazia, zerada, aleatória ou com um bit trocado: o slot some, o jogo segue.
"""
import os
import random
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import us  # noqa: E402

S = us.simbolo
REG = 0x10                                  # registros dos slots na SRAM (32 bytes)
CAP = 0x5000
DADOS = 0x1000


def abre(rom, wide=False, sram=None):
    md = us.abrir(rom, wide)
    if sram is not None:
        md.load_sram(sram)
    us.ate_menu(md)
    md.run(30)
    return md


def sram(md) -> bytes:
    return md.sram().ljust(0x10000, b"\xff")


def comeca(md, campanha=0, dois=False):
    """Do menu (NEW) até o voo."""
    us.jogadores(md, dois)
    assert md.r8(S("v_menuCont")) == 0
    us.abre_slots(md)
    md.w16(0xFF10C2, campanha)
    us.ate_tela(md, us.voando, max_frames=9000)
    md.run(120)


def heli(md):
    return md.r32(md.r32(0xFF49B4) + 0x22) & 0xFFFFFF


def ponto(md):
    h = heli(md)
    return md.r16(h), md.r16(h + 4), md.r16(h + 8)


def pos_na(md, x, y):
    h = heli(md)
    md.w16(h, x); md.w16(h + 4, y)


def para_no_pad(md, x, y):
    """Segura o helicóptero sobre a landing zone até o jogo começar a pousar."""
    for _ in range(90):
        if md.r16(0xFF12FC) >= 0x32:
            return
        pos_na(md, x, y)
        md.run(10, "Y")                         # com 6 botões o pouso é no Y
    raise AssertionError("não pousou")


def espera_salvar(md, slot=0, quadros=1500):
    r = REG + slot * 32 + 0x10
    for _ in range(quadros):
        md.run(1)
        if sram(md)[r:r + 2] == b"\x5a\x32":
            return True
    return False


def forca_pouso(md, slot=0):
    """Mesmo sinal que o gancho do estado $46 dá (para fases sem pad à mão)."""
    md.w8(S("v_salvar"), 1)
    return espera_salvar(md, slot, 200)


def continua(md, max_quadros=1500):
    """CONTINUE no menu, com o último save, até o voo restaurado."""
    assert md.r8(S("v_menuCont")) == 1, "CONTINUE deveria vir marcado"
    us.abre_slots(md)
    md.run(8, "START")
    for _ in range(max_quadros):
        md.run(1)
        if us.voando(md) and not md.r8(S("v_carrega")):
            return True
    return False


def vivo(md):
    q = md.r32(0xFF2EF8)
    md.run(120)
    return md.r32(0xFF2EF8) - q >= 75 and us.voando(md)


def acaso(md, quadros, semente):
    r = random.Random(semente)
    for _ in range(quadros // 20):
        md.run(20, *r.sample(["UP", "DOWN", "LEFT", "RIGHT", "A", "B", "C", "2:C", "2:B", "2:LEFT"], 2))


# --------------------------------------------------------------- casos
def pouso_grava(rom, arq, wide, dois):
    md = abre(rom, wide); comeca(md, 0, dois)
    md.run(120, "UP")
    md.run(60, "2:C" if dois else "C")
    for k in range(2):                          # dois passageiros a bordo
        md.write(0xFF50A2 + 4 * k, md.read(0xFF1256, 4))
    md.w16(0xFF555A, 2); md.w16(0xFF10DA, 2)
    para_no_pad(md, 3432, 2128)
    assert espera_salvar(md), f"não salvou sozinho (estado {md.r16(0xFF12FC):02X})"
    assert md.r16(0xFF555A) == 0, "passageiros não desceram"
    Path(arq).write_bytes(sram(md) + repr((ponto(md)[:2], md.r16(0xFFB1A2), md.r16(0xFF10DE))).encode())


def pouso_volta(rom, arq, wide, dois):
    b = Path(arq).read_bytes()
    onde, municao, vidas = eval(b[0x10000:])
    md = abre(rom, wide, b[:0x10000])
    assert md.r8(S("v_valido")) & 0x11 == 0x11, "o save não foi reconhecido"
    assert continua(md), "não voltou ao voo"
    p = ponto(md)
    assert abs(p[0] - onde[0]) <= 2 and abs(p[1] - onde[1]) <= 2, f"posição {p} x {onde}"
    assert md.r16(0xFFB1A2) == municao and md.r16(0xFF10DE) == vidas
    assert md.r8(S("v_2p")) == int(dois)
    md.run(200); acaso(md, 1200, 5)
    assert vivo(md), "não ficou vivo"


def caso_pouso(rom, wide, dois):
    arq = os.path.join(tempfile.mkdtemp(), "s.srm")
    for parte in ("grava", "volta"):
        r = subprocess.run([sys.executable, __file__, rom, "--parte", parte, arq, str(int(wide)), str(int(dois))],
                           capture_output=True, text=True)
        assert r.returncode == 0, f"{parte}: {r.stderr.strip().splitlines()[-1:]}"
    return "salvou e voltou"


def caso_vazio(rom, dois):
    """Sem reféns: pousa só depois de ~1 s parado sobre o ponto, uma vez por visita."""
    def pousando():
        return 0x32 <= md.r16(0xFF12FC) <= 0x46

    md = abre(rom); comeca(md, 0, dois)
    md.run(120, "UP"); md.run(60, "C")
    assert md.r16(0xFF555A) == 0
    pos_na(md, 3432, 2128); md.run(30)
    assert not pousando(), "pousou só de passar"
    zona = md.r32(0xFF5074) or next(z for z in lista(md) if md.r8(z + 13) == 0x86)
    marca = (md.r32(zona + 8) & 0xFFFFFF) + 0xB
    antes = md.r8(marca)
    para_no_pad(md, 3432, 2128)
    assert espera_salvar(md), "não salvou"
    assert md.r8(marca) == antes, "marcou o ponto como cumprido"
    md.run(60)
    for _ in range(600):
        md.run(1)
        assert not pousando(), "pousou de novo sem sair do lugar"
    md.reset(); us.ate_menu(md); md.run(30)
    assert continua(md), "não voltou"
    md.run(60)                                  # o save é da decolagem (estado $46)
    for _ in range(400):
        md.run(1)
        assert not pousando(), "pousou de novo ao voltar do save"
    pos_na(md, 3000, 2128); md.run(30)
    para_no_pad(md, 3432, 2128)                 # outra visita: pousa
    md.run(400); acaso(md, 900, 3)
    assert vivo(md)
    return "pousou, salvou e voltou"


def caso_base(rom, dois):
    """Pousar na base no meio da missão enche tudo e salva; voltando dali dá para decolar."""
    md = abre(rom); comeca(md, 0, dois)
    x, y = md.r16(0xFF1260), md.r16(0xFF1262)
    md.run(240, "UP"); md.run(60, "C")
    assert sram(md)[REG + 16:REG + 18] != b"Z2", "a decolagem inicial não deveria salvar"
    def cargas():
        h = md.r32(0xFF49B4) & 0xFFFFFF
        return (md.r16(0xFF10D6), md.r16(0xFFB1A2), md.r16(0xFFB1E2), md.r16(0xFFB222), md.r16(h + 0x2C),
                md.r16((md.r32(h + 8) & 0xFFFFFF) + 0xC))

    h = md.r32(0xFF49B4) & 0xFFFFFF
    md.w16(0xFF10D6, 40); md.w16(h + 0x2C, 300); md.w16((md.r32(h + 8) & 0xFFFFFF) + 0xC, 300)
    for a in (0xFFB1A2, 0xFFB1E2, 0xFFB222):
        md.w16(a, 3)
    for _ in range(60):
        if md.r16(0xFF12FC) == 0x26:
            break
        pos_na(md, x, y); md.run(10, "Y")
    assert espera_salvar(md), "não salvou na base"
    cheio = cargas()
    assert cheio == (100, 1000, 60, 9, 1000, 1000), f"não encheu: {cheio}"
    md.reset(); us.ate_menu(md); md.run(30)
    assert continua(md), "não voltou"
    p = ponto(md)
    assert abs(p[0] - x) <= 12 and abs(p[1] - y) <= 12, f"posição {p}"
    assert cargas() == cheio and md.r8(S("v_2p")) == int(dois)
    md.run(120, "UP"); md.run(30)               # decola com o direcional, como no início
    assert 0xA <= md.r16(0xFF12FC) <= 0x22, "não decolou"
    assert ponto(md)[:2] != p[:2], "não responde ao controle"
    acaso(md, 900, 4)
    assert vivo(md)
    return "salvou e voltou"


def lista(md):
    p = md.r32(0xFF49A8) & 0xFFFFFF
    while p:
        yield p
        p = md.r32(p) & 0xFFFFFF


def caso_campanha(rom, campanha, troca):
    """Save após jogo ao acaso; restaura no mesmo processo após reset."""
    md = abre(rom); comeca(md, campanha, True)
    if troca:                                   # pad de troca: vira o helicóptero $32
        md.run(120, "UP"); para_no_pad(md, 3424, 856)
        assert espera_salvar(md), "não salvou na troca"
        assert md.r16(0xFF1328) == 0x32, "não trocou de helicóptero"
        md.run(120)
    for k in range(6):                          # o save cresce com o jogo?
        acaso(md, 900, k)
        if us.voando(md):
            break
    for _ in range(40):
        if us.voando(md) and md.r16(0xFF12FC) == 0x12:
            break
        md.run(30)
    assert forca_pouso(md), "não salvou"
    s = sram(md)
    tam = int.from_bytes(s[REG + 0x14:REG + 0x16], "big")
    tipo, onde = md.r16(0xFF1328), ponto(md)
    md.reset(); us.ate_menu(md); md.run(30)
    assert continua(md), "não voltou"
    p = ponto(md)
    assert md.r16(0xFF1328) == tipo and md.r16(0xFF13E4) == campanha
    assert abs(p[0] - onde[0]) < 12 and abs(p[1] - onde[1]) < 12, f"posição {p} x {onde}"
    md.run(60); acaso(md, 1800, 9)
    for _ in range(40):                         # pode ter morrido: espera o próximo helicóptero
        if us.voando(md):
            break
        md.run(60)
    q = md.r32(0xFF2EF8); md.run(120)
    assert md.r32(0xFF2EF8) - q >= 75, "travou depois de voltar"
    assert tam < CAP - 1024, f"save de {tam} bytes: perto do limite"
    return f"{tam} bytes"


def encerra(md, resultado=None):
    if resultado is None:
        md.w16(0xFF12FE, 1)
    else:
        md.w16(0xFF1112, resultado)
    md.w16(0xFF12FC, 0x2E); md.w16(0xFF12C4, 0); md.w16(0xFF12C6, 0)


def caso_vitoria(rom, dois):
    """Vencer a Baja salva o início da fase seguinte (2P pula o trecho a pé) e
    invalida o pouso; o CONTINUE vai direto para ela."""
    md = abre(rom); comeca(md, 1, dois)
    assert forca_pouso(md)
    encerra(md)
    esperado = 3 if dois else 2
    for i in range(400):
        md.run(30)
        s = sram(md)
        if int.from_bytes(s[REG + 4:REG + 6], "big") == esperado:
            break
        if i % 4 == 0:
            md.run(8, "START")
    assert int.from_bytes(s[REG + 4:REG + 6], "big") == esperado, "não salvou a fase seguinte"
    assert s[REG + 0x10:REG + 0x12] == b"\0\0", "pouso velho continuou valendo"
    md.reset(); us.ate_menu(md); md.run(30)
    assert md.r8(S("v_valido")) == 1, "deveria oferecer só MISSION START"
    assert continua(md), "não voltou"
    assert md.r8(S("v_opcao")) == 1
    md.run(60)
    assert md.r16(0xFF13E4) == esperado and md.r8(S("v_2p")) == int(dois)
    assert vivo(md)
    return f"fase {esperado + 1}"


def caso_derrota(rom, inicio):
    md = abre(rom); comeca(md, 0, True)
    md.run(200, "UP"); onde = ponto(md)
    md.run(30)
    onde = ponto(md)
    assert forca_pouso(md)
    md.run(300, "LEFT")
    md.w16(0xFF10DE, 1)
    encerra(md, 6)
    for i in range(400):                        # até a tela de derrota
        md.run(10)
        if md.r8(S("v_modoTela")) and us.no_menu(md):
            break
        if i % 8 == 0:
            md.run(8, "START")
    assert md.r8(S("v_modoTela")), "a tela de derrota não apareceu"
    md.run(90)
    if inicio:
        md.run(8, "DOWN"); md.run(20)
    md.run(8, "START"); md.run(30)
    if inicio:
        us.ate_tela(md, us.voando, max_frames=9000); md.run(60)
    else:
        for _ in range(1500):
            md.run(1)
            if us.voando(md) and not md.r8(S("v_carrega")):
                break
    p = ponto(md)
    perto = abs(p[0] - onde[0]) < 12 and abs(p[1] - onde[1]) < 12
    assert perto != inicio, f"posição {p}, pouso {onde}"
    assert vivo(md) and md.r8(S("v_2p")) == 1
    return "início da fase" if inicio else "último pouso"


def caso_slots(rom):
    """NEW abre no primeiro slot vazio; em slot cheio pede confirmação; CONTINUE pula
    os vazios; jogo novo num slot não toca nos outros."""
    md = abre(rom); comeca(md, 0, True); assert forca_pouso(md)
    um = sram(md)[REG:REG + 32]
    md.reset(); us.ate_menu(md); md.run(30)
    assert md.r8(S("v_menuCont")) == 1
    us.abre_slots(md)
    assert md.r8(S("v_slot")) == 0
    md.run(4, "DOWN"); md.run(10)
    assert md.r8(S("v_slot")) == 0, "CONTINUE parou num slot vazio"
    md.run(4, "LEFT"); md.run(10); assert md.r8(S("v_opcao")) == 1
    md.run(4, "RIGHT"); md.run(10); assert md.r8(S("v_opcao")) == 0
    md.run(6, "B"); md.run(60)                  # volta ao menu
    md.run(8, "A"); md.run(30)
    assert md.r8(S("v_menuCont")) == 0, "A deveria alternar para NEW"
    us.abre_slots(md)
    assert md.r8(S("v_slot")) == 1, "NEW deveria abrir no primeiro vazio"
    md.run(4, "UP"); md.run(10)
    md.run(6, "START"); md.run(20)
    assert md.r8(S("v_conf")) == 1 and md.r8(S("v_novo")) == 0, "não pediu confirmação"
    md.run(4, "DOWN"); md.run(10)
    assert md.r8(S("v_conf")) == 0 and md.r8(S("v_slot")) == 1, "outra tecla deveria cancelar"
    md.run(6, "B"); md.run(60)
    comeca(md, 3)                               # slot 2, jogo novo na Mexico
    assert forca_pouso(md, 1)
    s = sram(md)
    assert s[REG:REG + 32] == um, "o slot 1 mudou"
    assert s[4] == 1 and s[REG + 32 + 5] == 3
    md.reset(); us.ate_menu(md); md.run(30)     # agora sobrescreve o slot 1
    md.run(8, "A"); md.run(30); us.abre_slots(md)
    assert md.r8(S("v_slot")) == 2
    md.run(4, "DOWN"); md.run(10); md.run(6, "START"); md.run(20); md.run(6, "START"); md.run(60)
    us.ate_tela(md, us.voando, max_frames=9000); md.run(60)
    s = sram(md)
    assert s[4] == 0 and s[REG + 16:REG + 18] == b"\0\0", "não sobrescreveu o slot 1"
    return "independentes"


def caso_inativo(rom):
    """30 s parado na tela dos slots: volta ao menu, sem começar nada."""
    md = abre(rom); comeca(md, 0); assert forca_pouso(md)
    antes = sram(md)[:0x70]
    md.reset(); us.ate_menu(md); md.run(30)
    menu = md.screen_hash()
    us.abre_slots(md)
    assert md.screen_hash() != menu
    md.run(1900)
    assert us.no_menu(md) and md.screen_hash() == menu, "deveria voltar ao menu"
    assert continua(md), "o save deveria continuar selecionado"
    assert sram(md)[:0x70] == antes
    return "save intacto"


def caso_ruim(rom, tipo):
    md = abre(rom); comeca(md, 0); assert forca_pouso(md)
    s = bytearray(sram(md))
    r = random.Random(3)
    if tipo == "zerada":
        s = bytearray(0x10000)
    elif tipo == "vazia":
        s = bytearray(b"\xff" * 0x10000)
    elif tipo == "aleatória":
        s = bytearray(r.randbytes(0x10000))
    elif tipo == "aleatória com cabeçalho":
        s = s[:0x70] + bytearray(r.randbytes(0x10000 - 0x70))
    elif tipo == "bit no pouso":
        s[DADOS + 5000] ^= 4
    elif tipo == "bit no registro":
        s[REG + 7] ^= 1
    arq = os.path.join(tempfile.mkdtemp(), "r.srm")
    Path(arq).write_bytes(s)
    p = subprocess.run([sys.executable, __file__, rom, "--parte", "ruim", arq, "0", "0"],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stderr.strip().splitlines()[-1:]
    valido = int(p.stdout.strip().splitlines()[-1])
    esperado = 1 if tipo in ("bit no pouso", "aleatória com cabeçalho") else 0
    assert valido == esperado, f"v_valido = {valido:b}"
    return f"v_valido = {valido:b}"


def ruim_abre(rom, arq, *_):
    md = abre(rom, sram=Path(arq).read_bytes())
    v = md.r8(S("v_valido"))
    if v:
        assert continua(md)
    else:
        comeca(md, 0); assert forca_pouso(md), "SRAM ruim deveria voltar a gravar"
    md.run(60)
    assert vivo(md)
    print(v)


CASOS = {f"pouso {'2P' if d else '1P'} núcleo {'Wide' if w else 'comum'}": (caso_pouso, (w, d))
         for w in (False, True) for d in (False, True)}
CASOS |= {f"campanha {c + 1}": (caso_campanha, (c, False)) for c in (0, 1, 3, 4, 6, 7, 9)}
CASOS |= {"pouso sem reféns 1P": (caso_vazio, (False,)), "pouso sem reféns 2P": (caso_vazio, (True,))}
CASOS |= {"pouso na base 1P": (caso_base, (False,)), "pouso na base 2P": (caso_base, (True,))}
CASOS |= {"helicóptero trocado (Hawaii)": (caso_campanha, (0, True)),
          "vitória 1P": (caso_vitoria, (False,)), "vitória 2P": (caso_vitoria, (True,)),
          "derrota, LAST LANDING": (caso_derrota, (False,)),
          "derrota, MISSION START": (caso_derrota, (True,)),
          "slots e OVERWRITE?": (caso_slots, ()), "inatividade": (caso_inativo, ())}
CASOS |= {f"SRAM {t}": (caso_ruim, (t,)) for t in
          ("vazia", "zerada", "aleatória", "aleatória com cabeçalho", "bit no pouso", "bit no registro")}


def rodar(rom, nome):
    r = subprocess.run([sys.executable, __file__, rom, "--caso", nome], capture_output=True, text=True,
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"}, encoding="utf-8", errors="replace")
    return nome, r.returncode, ((r.stdout + r.stderr).strip().splitlines() or [""])[-1]


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else str(us.ROM_MOD)
    falhas = 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        for nome, rc, saida in ex.map(lambda n: rodar(rom, n), CASOS):
            falhas += rc != 0
            print(f"   {'FALHOU' if rc else 'ok '} {nome}: {saida}")
    if falhas:
        print(f"FALHOU: {falhas} caso(s)")
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    if "--parte" in sys.argv:
        i = sys.argv.index("--parte")
        rom, (nome, arq, w, d) = sys.argv[1], sys.argv[i + 1:i + 5]
        {"grava": pouso_grava, "volta": pouso_volta, "ruim": ruim_abre}[nome](rom, arq, w == "1", d == "1")
    elif "--caso" in sys.argv:
        f, args = CASOS[sys.argv[sys.argv.index("--caso") + 1]]
        print(f(sys.argv[1], *args))
    else:
        main()
