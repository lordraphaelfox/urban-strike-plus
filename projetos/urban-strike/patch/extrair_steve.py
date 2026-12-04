"""Tira steve_mapas.bin e steve_tiles.bin do próprio patch publicado, sem precisar dos desenhos.

Os desenhos (steve_corpo.png, steve_retrato.png) partem da arte do jogo e não são publicados.
Aplica o .bps na ROM original e corta os dados do mod. Rodar: python extrair_steve.py
"""
import subprocess
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
DADOS = {"steve_mapas.bin": (0x20267A, 10404), "steve_tiles.bin": (0x204F1E, 2912)}     # o exportar.py atualiza

with tempfile.TemporaryDirectory() as t:
    rom = Path(t) / "mod.bin"
    subprocess.run([RAIZ / "ferramentas/bin/flips/flips.exe", "--apply", RAIZ / "patches/urban-strike-plus.bps",
                    RAIZ / "roms/Urban Strike (USA, Europe).bin", rom], check=True)
    d = rom.read_bytes()
for nome, (ini, tam) in DADOS.items():
    (AQUI / nome).write_bytes(d[ini:ini + tam])
    print(nome, tam, "bytes")
