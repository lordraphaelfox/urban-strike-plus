"""Apoio aos testes do Urban Strike: endereços de RAM e roteiro até o voo."""
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "ferramentas"))
from mdtest import MD  # noqa: E402

ROM_ORIGINAL = RAIZ / "roms" / "Urban Strike (USA, Europe).bin"
ROM_MOD = Path(__file__).resolve().parents[1] / "build" / "mod.bin"

# RAM (ver NOTAS.md)
TELA = 0xFF05D7        # estado de transição de tela; 0 em jogo
TELA_MENU = 0xFF470A   # palavra = 1 no menu principal (gravado pela rotina $1F40)
SUBTELA = 0xFF12FA     # flags; bit $20 ligado = voando (5 = tela de status)
PAD1 = 0xFF46E5        # controle 1 (bits: $40 A, $08 RIGHT ...)

JOGO = 0


def simbolo(nome: str) -> int:
    """Endereço de um símbolo do patch, lido da tabela do listing (build/mod.lst)."""
    import re
    lst = ROM_MOD.with_suffix(".lst").read_text(encoding="cp1252", errors="replace")
    m = re.search(r"(?:^|\|)\s*\*?" + re.escape(nome) + r"\s*:\s+([0-9A-F]+)\s", lst, re.M)
    if not m:
        raise KeyError(nome)
    return int(m.group(1), 16)


def quadro_pronto(md):
    """Avança até um quadro em que a lógica terminou: no meio dela, posições ainda não
    limitadas (mira, câmera) são lidas como erro."""
    for _ in range(10):
        if not md.r8(SUBTELA) & 1:
            return
        md.run(1)


def no_menu(md) -> bool:
    return md.r16(TELA_MENU) == 1


def voando(md) -> bool:
    # $FF05D7 não serve: na Baja o voo tem 13. Bit 5 de $FF12FA = voando; $FF470A
    # vale 1 no menu e também na tela de status (pausa).
    return bool(md.r8(SUBTELA) & 0x20) and not no_menu(md)


NUCLEO_WIDE = RAIZ / "ferramentas/bin/libretro/wide/genesis_plus_gx_wide_libretro.dll"


def abrir(rom=None, wide=False) -> MD:
    rom = rom or (sys.argv[1] if len(sys.argv) > 1 else ROM_MOD)
    extra = {"nucleo": NUCLEO_WIDE} if wide else {}
    return MD(rom, pad=int(os.environ.get("US_PAD", 3)), **extra)   # US_PAD=6: bateria com 6 botões


def apertar(md: MD, botao="START", frames=8, depois=40):
    """O jogo lê o controle devagar: botão precisa ficar ~6 frames apertado."""
    md.run(frames, botao)
    md.run(depois)


def ate_tela(md: MD, cond, botao="START", max_frames=4000):
    inicio = md.frame
    while not cond(md):
        if md.frame - inicio > max_frames:
            raise TimeoutError(f"tela não chegou (frame {md.frame}, TELA={md.r8(TELA)})")
        apertar(md, botao)


def ate_o_voo(md: MD) -> int:
    """Do boot até o helicóptero no heliponto da campanha 1. Devolve o frame."""
    ate_menu(md)
    ate_tela(md, voando)
    return md.frame


def ate_menu(md: MD) -> int:
    """Do boot até o menu principal (A: campanha, B: copiloto, C: opções)."""
    md.run(300)
    ate_tela(md, no_menu)
    md.run(60)
    return md.frame


def jogadores(md: MD, dois=True):
    """No menu principal: 2P escolhendo o Steve na sala do copiloto, 1P o Bravo."""
    v_2p = simbolo("v_2p")
    if bool(md.r8(v_2p)) == bool(dois):
        return
    md.run(8, "B"); md.run(200)
    alvo = 8 if dois else 0
    for _ in range(10):
        if md.r8(0xFF10A4) == alvo:
            break
        md.run(8, "RIGHT"); md.run(40)
    assert md.r8(0xFF10A4) == alvo, "não achou o copiloto na sala"
    md.run(8, "START"); md.run(200)
    assert bool(md.r8(v_2p)) == bool(dois) and no_menu(md), "a sala não trocou o número de jogadores"


def abre_slots(md: MD):
    """Do menu principal à tela dos slots (NEW ou CONTINUE, o que estiver marcado)."""
    md.run(8, "START"); md.run(60)


def marca_plus(md: MD, plus=True):
    """No menu principal: deixa NEW+ (ou NEW) marcado."""
    for _ in range(4):
        if md.r8(simbolo("v_menuPlus")) == int(plus) and not md.r8(simbolo("v_menuCont")):
            return
        md.run(8, "A"); md.run(40)
    raise AssertionError("o menu não chegou a NEW+")
