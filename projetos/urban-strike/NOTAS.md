# Urban Strike (USA, Europe)

## ROM base

- Arquivo No-Intro: `Urban Strike (USA, Europe).zip` (`C:\Roms`)
- CRC32: CF690A75   SHA-1: 897a8f6a08d6d7d6e5316f8047532b3e4603e705
- Tamanho: 2 MiB ($000000-$1FFFFF)   Região: UEJ   Serial: GM T-50886 -00
- Disassembly pública: não há. Ghidra em `ghidra/`, cobertura em `cob.txt`.

## Objetivo do mod (v1: 2 jogadores)

P1 pilota; P2 move uma mira presa ao mapa (`PrendeMira`; a borda da tela a leva junto; até
04/12/2026 era presa à tela) e dispara as três armas, que acertam
exatamente o ponto da mira. O 2P liga escolhendo o Steve na sala do copiloto (ver
"Menu novo"). No 2P as campanhas a pé são puladas. Campanha com mais inimigos: seção 9, "NEW+".

## Proteções (achado em 02/12/2026, ao primeiro patch travar)

- **Soma de 32 bits no boot** (`$1FF0D4`): soma os longs de $0 a $1FF0D4,
  pulando o long em $18C, e exige `$9A7C5424`; senão tela preta e laço em
  $1FF122. O `mdpatch` compensa no vetor reservado `$0F0` (`[protecao]` no
  `projeto.ini`). Qualquer mudança abaixo de $1FF0D4 exige isso.
- **Fim da ROM no header ($1A4) não pode mudar**: o jogo usa esse valor; com
  $20FFFF trava. A ROM pode crescer além de 2 MiB (o Genesis Plus GX mapeia o
  arquivo inteiro), mas o header continua dizendo $1FFFFF e o checksum de $18E
  cobre só até ali (`fim_header = manter`).

## Campanhas

Nomes em $7C87E (tabela $7C950, índice `v_campanha` $FF10C0). Laço em
`FUN_6F4C`: `$6FE0` chama o menu; `$7014` copia $FF10C0 para
`v_campanhaAtual` $FF13E4; `$702E` carrega a campanha (tabela $1A4B9E, D1 =
campanha×4); ao vencer, `$7490` soma 1 e volta a $702E; D1 = $28 → fim ($74A4).
Senha grava $FF10C0 em $16E0.

| Nº | Nome | Personagem no início |
|---|---|---|
| 1 | Hawaii | Comanche ($06) |
| 2 | Baja Oil Rigs | Comanche |
| 3 | Main Rig | **a pé ($2E)** |
| 4 | Mexico | Comanche |
| 5 | San Francisco | Comanche |
| 6 | Alcatraz | **a pé** |
| 7 | New York | Comanche |
| 8 | Las Vegas | Comanche |
| 9 | Casino | **a pé** |
| 10 | Underground | Comanche |
| 11 | tela de vitória | |

(Medido entrando em cada campanha com $FF10C2 = n no menu.) Para o jogador, os
trechos a pé são parte da missão anterior: pousa no fim da 2, 5 e 8 e entra a pé.
Internamente são campanhas próprias (briefing e objetivos).

**Troca de aeronave no meio da missão existe** (estado `$42`, `$60B4` →
`AssumeControle` com o par em `$FF123C`): na Hawaii o jogador assume outro
helicóptero, tipo `$32`. Achado só em resistência de 60 min (a leitura estática
indicava que não era usado). O 2P funciona nele (mira, tiros na mira). A troca
**zera o bloco $FF13F0-$FF189F** (pelo menos $FF184A em diante), onde o mod
guardava variáveis: por isso elas foram para $FFFB84.

## Fim de missão, vidas e senhas

- `$FF12FE` = 1 quando os objetivos estão cumpridos (`FUN_9984`); o estado
  `$FF12FC = $2E` encerra a missão; `FUN_30FA` avalia: `v_resultado` $FF1112 =
  2 vitória (se $FF12FE), 10 incompleta, 6 sem vidas. Com 2 o laço avança a
  campanha ($7490); senão repete a mesma (game over reabre o briefing da
  campanha, não volta ao menu).
- Vidas: `$FF10DE` (desconta em $5CE6 a cada queda); continues: `$FF1310`;
  armadura: objeto controlado +$2C. Objeto controlado: `$FF49B4`.
- Senha: buffer `$FF1094` (11 caracteres; cima/baixo troca, direita avança);
  decodificada em `$1598`, que grava a campanha em $16E0. Senha fixa embutida:
  **9NHLQBW6SYL** = campanha 3 (Main Rig) com 5 vidas.
- Testes forçam vitória com $FF12FE = 1 + $FF12FC = $2E e game over com
  $FF1112 = 6 + $FF12FC = $2E (`testes/teste_transicoes.py`).

## Terreno e projéteis

- `$CE40`: altura do terreno sob uma posição (A2 = X/Y) gravada em +$2F de A0
  (byte com sinal; $80 = água, explode em Z ≤ 0). Na tela, Y_tela = Y − Z −
  câmera ($C36E).
- Bit 7 de `$FF1056` liga o recálculo do terreno durante o voo do projétil
  ($E640); ligado em mapas com degraus (Baja: plataformas e mar em −16/−31,
  Underground). Sem ele o projétil explode na altura herdada de onde saiu.
- Projétil explode quando Z ≤ terreno ($C94E); tiros travados não têm gravidade
  (bit 2 de +$39 limpo; gravidade = −$2000 por quadro em $E612).

## Controles e telas

- **Controle de 6 botões é o padrão do mod** (`LePadsMod`, `Seis` no `main.asm`; teste
  `teste_seis_botoes.py`). O jogo já tinha a opção (OPTIONS, JOYSTICK), mas o header só declarava
  `J` (3 botões): emulador em automático entregava um de 3 e o OPTIONS recusava "6 BUTTON"
  (`$FF46EF` ≠ 0). Agora o header diz `J6` e, com controle de 3 na porta, o jogo lê como 3 sozinho.
  Em 6 botões: **X = strafe, Z = larga a carga do guincho, Y = pousa**; o A fica só com o Hellfire (o `LePadsMod`
  troca Y e Z: no jogo original o Y é que largava). Bateria com 6
  botões: `US_PAD=6`. A demonstração foi gravada com 3 e continua lida assim.
- Botão só conta se ficar **~6 quadros apertado** (o START do menu exige 4
  quadros contínuos: laço em $20EA).
- Mapeamento padrão (configurável em OPTIONS): **A = Hellfire** (toque curto,
  <16 quadros) **e strafe** (segurado), **B = Hydra**, **C = metralhadora**.
  O A faz as duas coisas porque `v_bitArma3` e `v_bitStrafe` apontam o mesmo bit.
- Menu principal: rotina `MenuPrincipal` $1F40; laço em $206A (lê `AtualizaPad`,
  A → campanha/senha $193E, B → copiloto $1B14, C → opções $1CB6). Texto por
  roteiro `[fonte][coluna][linha] "texto" 00 ... FF` desenhado por
  `DesenhaTexto` $1068 (roteiro do menu em $7CA2C, "Press Start" em $7CA8E).
  Fonte 0 = grande (2 colunas por letra), fonte 1 = pequena, só maiúsculas, sem
  `/`. O 1º byte do roteiro é a cor (0 azul, 1 amarelo, 2 verde); `$FF10A0`
  bit 0 = fonte grande (título e valores do menu).
- Montagem do menu: imagem de fundo `$1C9A0C` (`$4882` registra paleta e tiles,
  `$83B8` desenha no plano B, VRAM $E000); texto no plano A (VRAM $C000).
  `$83B8` reserva os tiles da imagem a cada chamada; redesenhar exige soltar antes com
  `$8120` (A0 = `(6(imagem))`). Tiles livres: `$FF498A` (long). `teste_menu.py` confere.
  Espera de quadro: `bclr #0,$FF0420` e esperar o bit voltar.
- **Copiloto no 2P** = Steve, "PLAYER 2": ver "Menu novo". O copiloto perdido (`$FF10A5`,
  bit = `$FF10A4`) volta sozinho; no 1P o jogo obriga a escolher outro no começo da fase
  (`$71F4` → `$21CE`).

## RAM (68000, $FF0000–$FFFFFF)

| Endereço | Tamanho | O que é | Como achei |
|---|---|---|---|
| $FF46E6 | w | `v_pad1`: controle 1 tratado (bits 0-7 SACBRLDU, 9 = ação especial, 10 = strafe) | diff de RAM com botão; mdtrace --watch |
| $FF46E7 | b | controle 1 cru (byte baixo do acima) | idem |
| $FF46E4 | w | `v_pad1Ant`: quadro anterior | `AtualizaPad` $9BEE |
| $FF46EB | b | `v_toqueArma`: bit da arma 3 = toque curto pendente | `TrataBotoesEspeciais` $9C50 |
| $FF46FA | l | quadros com o botão da arma 3 segurado | idem |
| $FF1020/22/24/26 | w | bit do botão de arma 1, 2, 3 e strafe (padrão 5, 4, 6, 6) | `ControlesVoo` $6554 |
| $FF10B4 | l | opção JOYSTICK: 0 = 3, 1 = 6 botões (padrão do mod) | `AtualizaPad` |
| $FF46EF | b | 0 = controle de 6 detectado na última leitura de 6 | $9A32 |
| $FF1056 | b | `v_demo`: bit 0 = demonstração rodando | menu $20AE |
| $FF1328 | w | `v_modoJogo`: tipo do personagem (6 = Comanche; $2E = a pé, **não verificado em jogo**) | `ControlesVoo` usa outro movimento com $2E |
| $FF1372 | w | `v_camY`: scroll Y (plano B) | `FUN_9376` grava no VSRAM |
| $FF1374 | w | `v_camX`: scroll X (plano B); tela = mundo − câmera | idem e conferido com o heli |
| $FF13CA | l | scroll do plano A (mesmo valor em voo) | idem |
| $FF2EF8 | l | `v_quadros`: contador do VBlank | VBlank $7D6A |
| $FF2EFC | l | fila de DMA do VBlank (len.w, src.l, dst.l ... 0) | VBlank |
| $FF2F00 | — | o VBlank salta para cá (código na RAM) | VBlank $7D72 |
| $FF470A | w | = 1 no menu principal (`TELA_MENU` dos testes) | menu $1F40 |
| $FF05D7 | b | estado de transição de tela (0 em jogo) | diff entre telas |
| $FF12FA | b | flags; bit 5 = voando (5 = tela de status) | diff entre telas |
| $FF49A8 | l | `v_listaObjetos`: cabeça da lista ligada de objetos | `MontaSprites`, `DisparaArma` |
| $FF49FC | w | `v_numSprites`: sprites na tabela (máx. 80) | `MontaSprites` |
| $FF4A00 | $280 | `v_SAT`: tabela de sprites na RAM, DMA para VRAM $0400 | busca por links 1,2,3…; `DMA_SAT` $7504 |
| $FF5072 | b | bit 5: toque da arma 3 vira ação especial (D0 bit 9 → $101D0) | $9C8E |
| $FFAFB0 | obj | jogador. +$22 → posição, +$26 → direção da torre, +$34/$38/$3C → armas 1/2/3 | bp em $64F6 |
| $FFB00A | — | posição do heli: +0 X.w, +4 Y.w, +8 Z.w (altura, 0 = no chão), +$C direção.l | diff de RAM voando |
| $FFB190/$FFB1D0/$FFB210 | $40 | armas (metralhadora/Hydra/Hellfire): +0 def, +8 trava, +$10 duração, +$12 munição, +$22/$24 vel. Y/X, +$26 ΔZ | `DisparaArma` |
| $FF55DE–$FFFB80, $FF0008–$FF0760, $FF4712–$FF4791 | | **zeradas ao começar a missão** ($A1C8) | mdtrace --bp $A1C8 |
| $FF0000–$FFFB7B | | **zerada ao recomeçar o ciclo** (depois da demonstração; rotina $7A62) | mdtrace --watch |
| $FFFB80 | b | campanha da demonstração (sobrevive à limpeza) | `FUN_2F4E` |
| $FFFB84–$FFFBBF | | **RAM do mod** (persistente $FFFB84-87: mágico, jogadores, campanha; volátil até $FFFBA9, save e pouso até $FFFBBF; a volátil é refeita a cada entrada no menu) | sem escrita do jogo em nenhuma das 10 campanhas (sentinelas, 60 min cada) |
| $FF13F0–$FF189F | | zerado ao trocar de aeronave no meio da missão | sentinela + reprodução |
| pilha | | mais fundo medido: $FFFC18 (Main Rig a pé); voo em 2P $FFFC80; original $FFFC6C | `mdtrace --minimo` nas 10 campanhas |
| $FFFDFC | | topo da pilha (desce) | Reset |

## ROM: rotinas e dados

| Endereço | O que é | Observação |
|---|---|---|
| $9BE0 | `AtualizaPad` | anterior ← atual, lê controle 1, grava $FF46E7; devolve D0 |
| $9B2A / $9B1E | `LePad1` / `LePad2` | leitura de 3 botões das portas 1 e 2 (SACBRLDU em D0) |
| $9A32 / $9A1E | leitura de 6 botões portas 1 e 2 | |
| $9C50 | `TrataBotoesEspeciais` | toque curto da arma 3, strafe (bit 10) |
| $6494 | `EntradaJogo` | entrada por quadro em jogo; despacha por `$FF12FC` |
| $6554 | `ControlesVoo` | armas 1/2 enquanto segura, arma 3 no toque, movimento |
| $9CD2 | `MovimentoVoo` | direcional → comandos (bit 10 = strafe: esquerda/direita sem girar) |
| $F8BC | `DisparaArma` | auto-mira: lista de objetos, alcance (def+$C), ângulo ±2; alvo → velocidade `(d<<8)/dist`, duração = dist |
| $F310 | `MedeAlvo` | A1 = atirador, A6 = alvo → D2/D3 = dx/dy, D5 = ângulo, D6 = distância (~|dx|+|dy|/2) |
| $F3BC | cria projétil | A5 = objeto, A6 = posição. Com trava (8,A3): não herda a velocidade do heli e calcula a queda até a altura do alvo; +dispersão de $F36C |
| $7EB4 | `VetorDirecao` | direção.l → D2 (escala 256) / D3 (escala 128): 24 direções, Y achatado 2:1 |
| $6D06 | `MontaSprites` | monta a SAT em $FF4A00 a partir da lista de objetos |
| $7504 | `DMA_SAT` | DMA da SAT ($FF49FC × 8 bytes) |
| $A5F6 | `FilaDMA` | DMA: D0 = origem, D1 = $40000000\|endereço VRAM, D2 = palavras |
| $A1C8 | zera RAM | A1 = início, D0 = bytes |
| $1FF0D4 | proteção | soma de 32 bits (ver Proteções) |
| $1A3814/$1A3898/$1A38C4 | definições das armas | +4 cadência, +6 munição máx., +$A deslocamento da velocidade (11), +$C alcance, +$10 duração padrão |

Projéteis: a duração não diminui; o voo acaba quando a altura chega a 0. O passo
é a velocidade 16.16 por quadro; N passos = duração/8.

## Gráficos

- Tela H40 (320×224). SAT na VRAM em $0400. VRAM sem uso em voo: $A400-$BFFF
  (224 tiles); a mira usa $BF80 (tile $5FC).
- Paleta 3 em voo é cinza (1 = branco, 2-4 cinzas). CRAM lida do savestate.

## Espaço livre na ROM

A ROM está cheia até $1FFFFF; o código novo vai em $200000+ (expansão).
`$0F0` (vetor reservado) é a compensação da soma.

## Diário

- 2026-12-02: projeto criado. Mapeados controles, armas, câmera, sprites,
  proteções. Mod 2P v1: menu, mira, tiros na mira (erro 0 px medido), strafe do
  P1, pausa pelo P2. Testes `teste_1p.py` e `teste_2p.py` passam.
  Não verificado em jogo: trecho a pé ($FF1328 = $2E) e campanhas além da 1.
- 2026-12-02 (2): tela nova de jogadores/campanha antes do menu (ganchos $1F40 e
  $1FFC; sai sozinha depois de 30 s parada para a demonstração continuar);
  linha do menu removida; skip das campanhas a pé no 2P (gancho $702E). A
  escolha ficava perdida na limpeza do ciclo ($7A62): foi para $FFFB84.
- 2026-12-02 (4): bateria ampliada (resistência 60 min x 10 campanhas com
  sentinelas e cadeia de sprites, pilha, bordas, caos desde o boot, 1P x
  original nas 10 campanhas, final do jogo). Corrigidos: variáveis do mod
  zeradas pela troca de aeronave (movidas para $FFFB84); controle 2 ausente lido
  como "tudo apertado" travava a tela nova (agora ignorado); mira piscava 1
  quadro quando o jogo atrasava (tolerância de 8 quadros). Bateria completa
  passa em ~53 s.
- 2026-12-02 (3): testes do jogo todo com trapaça de RAM. Achados e correções:
  queda do tiro arredondada para cima (passava um passo do alvo em tiros
  longos); alvo na altura do terreno sob a mira ($CE40), com busca consistente
  e borda de cima do mapa (na Baja os tiros passavam do ponto). Resultado: 7
  campanhas de voo x 3 min, 2.663 tiros, 2.662 na mira (<= 2 px; 1 na borda do
  mapa da Baja), mira presente em 99,9% das amostras; transições, game over e
  senha corretos.

- Controle de 6 botões (04/12/2026): padrão do mod; ver "Controles e telas". A nota de 02/12 ("X/Y/Z não fazem nada") valia para a opção em 3 BUTTON.

### 5. Guincho e crash relatado (02/12/2026, noite)

- **Guincho no 2P:** com carga pendurada (`$FF5072` bit 5), o toque de A/B/C do
  P1 larga a carga (D0 bit 9, a mesma ação especial do toque da arma 3); segurar
  continua strafe. O míssil do P2 também larga. `v_p1ant` guarda A/B/C do P1 do
  quadro anterior. Teste: `testes/teste_guincho.py` (põe o helicóptero
  sobre duas cargas da Hawaii: X/Y 2201,1637 e 1472,2001).
- **Crash relatado em jogo (não reproduzido):** Hawaii em 2P, pousou, o
  piloto trocou para o 2º helicóptero (tipo $32), voaram alguns segundos, a
  metralhadora atirou e a tela virou pixels coloridos. Sequência da troca em
  `$FF12FC`: $12 → $32 → $36 → $3A → $3E → $42 (tipo vira $32) → $46 → $12.
  Tentado sem travar: fuzz com todos os botões nos dois controles (3 e 6
  botões) partindo de cada fase da troca, rajadas até a munição acabar,
  resistência na Hawaii com o núcleo do RetroArch do PC (versão de fev/2026,
  mais velha que a nossa). Vetores de exceção do jogo são $FFFFFFFF (original
  também): erro de endereço = CPU parada. Detector de travamento: contador do
  VBlank parado **ou** mira sem atualizar em voo (o laço principal pode morrer
  com o VBlank ainda rodando).
- Detalhes do relato: jogo normal (sem save state/rewind), sem carga, foram
  para o sul com o heli grande, o P2 deu a metralhadora e travou; **som preso
  num tom** (o laço do 68000 morreu). Grade 10x10 do mapa com o heli $32 e as
  três armas também não travou.
- **Tela de diagnóstico** (no mod, 1P e 2P): os vetores livres ($08-$5F,
  $84-$EF, $F4-$FF; ficam fora as interrupções, o código em $80 e a
  compensação em $0F0) apontam para stubs que gravam o vetor em `$FFFF00`,
  os registradores em `$FF0000` (SP em +60) e mostram vetor, PC, SR, endereço
  do acesso, D0-D7/A0-A7, `$FF12FC`/`$FF1328`/v_2p/campanha e 120 bytes da
  pilha. Fonte própria (`patch/gerar_diag.py`). Teste: `teste_diag.py`
  (ponteiro de rotina do heli ímpar → vetor 3, PC $68BA). Com a foto da tela
  dá para achar a instrução que quebrou.

### 6. Widescreen (03/12/2026)

Código em `patch/wide.asm` (separado do 2P, para reusar na fusão); sempre ligado.
`mdpatch ... -D SEM_WIDE=1` monta sem ele (é o que o `teste_1p` compara com o
original). Núcleo: **Genesis Plus GX Wide**, 10 colunas extras (padrão) = 400 px,
40 de cada lado. Decisões: mira do P2 na tela toda (`MIRA_B`;
mudado em 04/12/2026, antes só no miolo de 320; num núcleo 4:3 ela sai até 40 px da tela),
inimigos atiram como no original, câmera para 40 px antes da borda do mapa
(no 4:3 esses 40 px não aparecem), faixa preta nas telas fixas.

- **Câmera/terreno:** duas estruturas iguais, plano B em `$FF1382` e A em
  `$FF132A`: +$18/+$1A origem da janela de 512 px já desenhada, +$38..$3E faixa em que
  a câmera anda sem redesenhar, +$30..$36 limites no mapa, +$40..$46 retângulo de
  objetos visíveis, +$48/+$4A câmera Y/X. `$9592` anda com a câmera e a janela,
  `$8F46` fixa a janela, `$93D0` inicia a fase, `$8F04` calcula o alvo da câmera.
- **Objetos:** `$C36E` liga o bit 2 de +$20 (visível) dentro do retângulo; inimigo só
  atira com ele ligado (`$F6A8`). Retângulo alargado 24 px e o tiro preso ao original.
- **Barra de mensagem** (`$108C`): camada de janela com reg. 17 = $94, que no núcleo Wide
  vira faixa vertical; com 0 fica certo. O núcleo desenha 42 células da janela (x 32-367).
- **Título:** o "U" é pré-desenhado na coluna 41 (roteiro em `$91258`); foi para a 46.
- **Status:** fundo verde nas laterais; coberto com tile preto (`$BFE0`) no plano A.
- Sprite com X = 0 (ou $200 no núcleo normal) mascara os seguintes; trocado por +1.
- Defeito que sobrou: sprites muito largos ainda podem surgir até ~8 px dentro da
  borda (raro). Teste: `testes/teste_wide.py`.

### 7. Save em SRAM (03/12/2026)

Código em `patch/save.asm`; tela dos slots em `TelaSlots` (`menu.asm`). Teste: `testes/teste_save.py`.

- **O que salva:** início de cada fase (mesmos dados da senha: `$FF10C0`, `$FF1028`
  vidas, `$FF1114` pontos, `$FF10A5`/`$FF10A4` copilotos, mais 1P/2P) e cada pouso
  numa landing zone (a RAM do jogo, `$FF0000-$FFFB83`, em LZ4, 12 a 16 KB; ~0,5 s
  parado). 3 slots. Vencer a fase ou começar jogo novo invalida o pouso.
- **SRAM em `$300000-$30FFFF`** (header `$1B0`). Em `$200000`, o endereço usual, está o
  código do mod, e ali a SRAM só aparece com `$A130F1` ligado. Em `$300000` funciona sem
  registrador, no núcleo comum e no Wide. O núcleo só dá 64 KiB de SRAM.
- **Voltar ao pouso:** a fase começa normalmente (VRAM, som, pilha certos), a RAM é
  trocada na 1ª volta do laço principal (`$6E7A`) e `$35F8` + `$3666` (ida e volta da
  pausa) redesenham tudo. Conferido nas 10 campanhas contra a partida verdadeira: tela e
  RAM idênticas depois da pausa; jogando 60 s, 4 seguem idênticas e nas outras aparece
  defasagem (contadores 1 quadro à frente ou atrás).
- **Pouso:** estados `$32` → `$36` → `$3E` (descem) → **`$46` (`$6100`, vai decolar)**
  → `$12`. A troca de helicóptero passa por `$3A` e `$42` e também termina em `$46`.
  O jogo **só pousa com passageiro do tipo certo a bordo** (`$5556`, `$5558`, `$555A`),
  para o copiloto perdido ou para trocar de aeronave.
- **Pouso sem reféns** (`PousoVazio`, do mod): 1 s parado sobre a landing zone
  (`$FF5072` bit 0 = parado), uma vez por visita (128 unidades para rearmar; o
  `LacoPrincipal` confere). Entra no lugar das desistências de `$1079E`, `$10664` e
  `$106AC`, com `$FF131A` = 0. O guincho (`$FF5084`) fica em `$40C`, um estado inerte:
  o `$E` normal chamaria `$4FB2`, que cumpre o objetivo do ponto sem ninguém descer.
  Não vale na demonstração nem com a missão perdida.
- **Pouso com o Y** (6 botões, pedido de 04/12/2026; `QuerPousar` em `save.asm`, teste `teste_pouso_y.py`):
  onde o jogo pousaria sozinho (helicóptero parado no alcance), a barra mostra PRESS Y TO LAND e ele só
  desce com o Y. Entradas: base `$5E60`; landing zones `$1079E`/`$10664`/`$106AC`, troca de aeronave
  `$106F4` e tipo 7 `$1072E`. Com 3 botões, na demonstração e a pé continua automático. A barra
  (`$11B8`) dura enquanto `$FF12E4` < 0; `v_msgPouso` divide o byte com `v_ocioso` (RAM do mod cheia).
- **Pousar na base** (estados `$26`/`$2A`) também salva: com a missão nem ganha
  (`$FF12FE`) nem perdida (`$FF1118`), o jogo volta ao estado `$6`, pousado até o jogador decolar (`$5EFE`, gancho `PousoBase`).
  O mod enche combustível, munição (`$ECBA`) e blindagem antes de salvar, como as caixas (`$FB04`-`$FB3E`).
- Landing zones por campanha (byte 15 da definição, `& $E0 = $80`): 1: 4, 2: 6, 4: 4,
  5: 1, 7: 4, 8: 2, 10: 1; as a pé não têm (só o início da fase é salvo).
- **Sem briefing:** de `$702E` direto a `$70B2` (o caminho da demonstração).
- **Derrota** (`$747A`): com pouso salvo, chama `MenuPrincipal` com `v_modoTela` = 1.
- Com a missão já perdida (`$FF1118` ≠ 0) o pouso não grava. Somas conferidas antes de
  usar qualquer dado da SRAM.
- RetroArch: autosave da SRAM já estava em 10 s nos aparelhos usados.

### 8. Menu novo e Steve (03/12/2026)

Código em `patch/menu.asm`. Teste: `testes/teste_menu.py`. Sem tela STRIKE e sem senha.

- **A** alterna NEW/CONTINUE (`v_menuCont`; CONTINUE só existe com save e já vem marcado).
  **START** abre os slots: NEW no primeiro vazio (cheio pede OVERWRITE?), CONTINUE pula
  os vazios. **B** ali volta ao menu; 30 s parado também. Opção nova (NEW+): `TextoModo`,
  `BotaoA` e os testes de `v_menuCont` em `save.asm`.
- **Sala do copiloto** (`$1B14`; `$1A82` desenha): cursor em `$FF10A4`, que vale 8 (Steve)
  só ali dentro. Confirmar o Steve liga `v_2p` e devolve 0 a `$FF10A4`; qualquer outro
  desliga. Na escolha forçada do meio da campanha (`v_semSteve`) ele não é aceito.
- **Gráficos:** retrato 8x9 (`$7D712`), faixa 38x13 com todo mundo e um selecionado
  (`$7D732`). O conjunto de tiles `$1E3EAC` tem 1007; o tamanho reservado na VRAM
  (`$1E3ECE`) foi aumentado e os do Steve são copiados logo depois. Para trocar o desenho:
  editar `patch/steve_corpo.png` e `steve_retrato.png` (não publicados) (mesma paleta) e rodar
  `patch/gerar_steve.py`. Até 240 tiles a mais.
- **Estrutura de imagem:** +0 largura, +2 altura, +6 → → conjunto de tiles, +$10 compressão
  (0/2 = palavras cruas), +$12 bytes, +$16 dados, +$1A comando do VDP. `$8272` desenha
  (A0, D0/D1 = coluna/linha, D2 = plano); `$83B8` também carrega os tiles.
- **Habilidades** (`$3092`): `$FF10A6` mira, `$FF10A8` guincho, `$FF10AA` deslocamento do
  intervalo de tiro. Steve = 0, 0, 2.
- **Senha:** a entrada `$193E` ficou sem chamada; na vitória (`$3D46`) o texto não é
  escrito e o "PASSWORD", que faz parte da imagem, é apagado do plano B.
- Cancelar uma tela com B exige esperar soltar: o menu lê o botão preso, não a borda.
- **Travamento ao pausar na explosão** (bug do jogo, 03/12/2026): em `$5CA4` o controle
  passa ao objeto `$FF4F74`; se ele não pôde ser criado, `$FF49B4` fica 0 por ~2 s e a
  pausa (`$3666` → `$BE9E`) lê o endereço 0. O gancho `Pausa` (`$6E98`) ignora o START
  nesse caso. Achado com `teste_campanhas.campanha(rom, 0, 80000, semente=5)`.

### 9. NEW+ (04/12/2026)

Hawaii com 251 inimigos a mais em campo e 40 de reforço (pontos fortes, clareiras e postos nos trechos vazios). Código em `patch/newplus.asm`; dados em
`newplus.bin`/`newplus.inc`, gerados por `patch/gerar_newplus.py` (grupos por lugar, com orçamento de memória).
Mudou um grupo: rodar `gerar_newplus.py`, `mdpatch.py --testar`. `--mapa FUNDO SAIDA` desenha as posições.

- **Entrada:** `PulaAPe` põe `NP_BASE` ($220000) em `$FF4542` se `v_plus` e a campanha é a 0, fora da demonstração.
- **Descritor da fase** (`$1A4B9E`[campanha]): +0 nº de pedaços, +20 índice da unidade do helicóptero, +26 nº de unidades,
  +3E slots de veículo, +42/+46 estruturas/unidades por pedaço, +50 índice → deslocamento do slot a partir de
  `$FFFB56`, +54 bytes de slots, **+70 uma entrada por pedaço** (copiar só até +$80 trava em `$8FEC`).
- **Slots** encadeados para baixo, pelo tamanho do atual: móveis ($2A) têm de vir antes dos parados ($E).
- **Gatilho:** `[evento][tamanho][alvo][ação][contagem][índices]`; alvo 06 unidade, 0A estrutura; ação 02 ativa;
  evento $32 destruída. Índice é byte: reforços ocupam os primeiros índices novos.
- **Só perto da câmera:** soldado, SAM e abrigo parados (originais e novos) só viram objeto a 265x175 px do centro da tela e
  saem além de 285x190 (`NpCria` em `$B1B0`, `NpVolta` no laço principal). É o mecanismo do jogo ao trocar de pedaço
  (`bset #3,$20(objeto)`): vida no slot, morto não volta. Libera ~4 KB de heap. Novos não nascem com menos de 2304 bytes livres.
  `NpVolta` olha 80 por volta do laço: com 20, voando rápido, 14% dos soldados não apareciam a tempo (hoje ~2%).
- **Limite:** cada unidade nova custa 14 bytes de RAM no mapa todo e 400 perto da câmera. `PREVISTOS` tem de ser >= as
  novas em campo; `SEMENTE` é a que deixou menos telas vazias entre 150 testadas.
- **`newplus_heap.json`:** memória livre medida sem os novos. Refazer com `gerar_newplus.py --vazio`, `mdpatch`,
  `medir_newplus.py ROM patch/newplus_heap.json`, `gerar_newplus.py`.
- **Save:** `R_PLUS` no registro; `R_PVER` invalida só o pouso quando os dados mudam. Para caber na SRAM,
  `NpZeraLivre` limpa o heap livre (mapa de bits `$FF48C2`) e `NpTiraPonteiros` tira da RAM o que a ROM já diz.
- **Vitória:** volta ao menu ($6FB8, desfazendo a pilha de `$6FF4`); o slot fica no início da Hawaii.
- **Ruínas (mapa virando lixo, corrigido em 04/12/2026):** ao destruir um prédio com o bit 2 de `$19(nó)`, `$A8FC` faz
  `8(nó) -= 16`: a peça das ruínas fica nos 16 bytes ANTES do registro. O gerador copiava 6 registros sem eles, e o prédio em
  (572, 728) enchia os dois planos com um tile só. As cópias certas ficam no fim dos dados e `NP_VERSAO` é calculada antes
  delas, para os pousos já salvos continuarem valendo. `teste_newplus.py` (caso "ruínas") confere.
- **Animação de morte:** `$F0BC` cria o efeito a partir da tabela do inimigo (+$32 da definição): +0 = reserva (`$FF4F20` + 8n,
  quantidades em `$1A2956`) ou, se 0, +4 = objeto avulso. O soldado comum (P e L) usa a reserva `$FF4F48`, que tem **um** objeto:
  no NEW+ 40% deles sumiam sem animação. `NpMorte` cria um avulso quando ela está vazia e há 1 KB livre no heap.
- **Patrulha:** roteiro de pares (quadros, botões). Soldado anda 0,3 px/quadro, gira 180° em 64 quadros; para ao ver o jogador.
- As caixas do jogo original já dão recarga completa ($FB04/$FB16/$FB24) e pontos não dão vida: nada a fazer.
- A fonte do jogo não tem "+": tiles próprios (`MaisPequeno`, `MaisGrande`).
- `mdpatch -D NP_TESTE=1`: gravar o slot de uma estrutura em `$FFFFFF10` a destrói (testar reforços).

### 10. Abertura com PLUS e "MOD BY" (04/12/2026)

Código em `patch/abertura.asm`; gráficos por `patch/gerar_abertura.py` a partir de
`patch/plus.jpeg` (lê STRIKE e a fonte da VRAM rodando a ROM original). Decisões:
PLUS atrás das lâminas, fade como o de STRIKE, texto fixo do primeiro crédito ao fim.

- **Roteiro:** a lista em `$912A6` aponta para a tela `$911E4`, tocada por `$493C`
  (`$FF0408` = tela atual, `$FF05AA` = passo, um por quadro). Comandos a partir de
  +$20: tempo.w (negativo = relativo ao anterior), tipo.b, flags.b, dados. Tipos: $02
  imagem no plano A (X, Y, ponteiro), $06 som, $1A animação de sprites, $1E rolagem,
  $22 créditos, $12 paleta. N de URBAN entra no passo 549; créditos, no 609.
- **Fade de STRIKE:** uma paleta por quadro da animação (`$FF043E`), 4 passos de 8
  quadros. Depois do passo 241 nada mais reescreve a CRAM.
- **Cores livres na abertura:** 1, 2 e 4 da paleta 0 (gravadas também em `$FF4714` e
  `$FF471A`, a cópia usada para escurecer a tela ao sair).
- **VRAM livre na abertura:** tiles `$4ED` a `$5FF`.
- **Sprites:** o jogo copia a tabela para `$FF0208` e a envia à VRAM `$0400`; o texto
  ocupa as entradas 60 a 67, emendadas pelo elo da última (`$40FC`).
- A fonte dos créditos só tem maiúsculas, sem hífen. Teste: `testes/teste_abertura.py`.

### 11. Munição, combustível e copilotos (04/12/2026)

`patch/recursos.asm`, **só no NEW+** (o NEW fica como o original): metralhadora 999 (era 1000), Hydra 180 (era 60),
Hellfire 18 (era 9), combustível gasta 1/3. Teste: `testes/teste_recursos.py`.

- Munição máxima: +6 da definição da arma, lida ao criar a arma (`$EFA6`) e nas recargas (`$ECBA`). Outras unidades usam a
  mesma definição do Hydra; por isso `MunCria` só muda as listas de armas `$1A0998`-`$1A0C42`.
- Combustível: `$5B44` tira `$FF105E` (2) de `$FF10D6` a cada 256 quadros (`$FF12C0` com byte baixo 0).
- Copilotos: no original `$FF10A5` começa em `$8A` (1, 3 e 7 presos). Em jogo novo (NEW e NEW+) ela é zerada
  (`ConfirmaSlot`) e a sala aceita todos; só a escolha forçada do meio da campanha ainda recusa os perdidos.

### 12. NEW+ na Baja (05/12/2026)

Segunda fase do NEW+: Baja Oil Rigs com 260 unidades novas (216 desde o início seguro de 05/12/2026) (195 soldados em campo, 47 de reforço, 8 barcos em patrulha,
4 helicópteros em campo e 6 de reforço). A Main Rig (a pé) continua a original. `gerar_newplus.py` virou multicampanha
(classes `Hawaii` e `Baja`; a Hawaii sai idêntica).

- **Layout dos dados:** em `NP_BASE` uma tabela de 10 longs (campanha → descritor NEW+, 0 = original). Antes de cada
  descritor, um cabeçalho de `NP_CAB` ($18) bytes: REG_INI, REG_NOVOS, REG_FIM, VOLTA, VIDA, BLOCOS (`NP_C_*`, negativos).
  `PulaAPe` lê a tabela; `NpJogo` (Z = NEW+ em jogo) testa NP_BASE <= `$FF4542` < NP_FIM.
- **Fluxo:** Hawaii → Baja → Main Rig → menu, slot no início da Mexico (`NP_ATE` = 3, em `FimCampanha`). No 2P a Main Rig é
  pulada (`CampanhasAPe`), como no jogo.
- **Vida:** quem vira objeto pega a vida da definição em `$AE48` (`move.w 4(a3),$2C(a4)`) ou do slot em `$B1FA`
  (`move.w $C(a2),$2C(a1)`). `NpVidaDef`/`NpVidaSlot` aplicam o teto da tabela VIDA do cabeçalho: helicóptero da Baja
  `$1A162C` (300, também usado em NY) e barco `$1A1160` ficam com 150, a do barco da Hawaii (`$1A11BE`). Só no NEW+.
  **O teto tem de valer também para o slot (`$C`)**, e `NpVidaSlot` o aplica: a morte se decide pela vida do slot
  (`$B5E6`: `sub.w d0,$C(a5)`, `ble` → `$B4F6`), não pela do objeto. Até 05/12/2026 só o objeto ficava com 150: depois
  de 150 de dano ele chegava a 0, `$B7BC` (`tst.w $2C / ble`) passava a ignorar os tiros e o slot ficava com 150.
  Era o "helicóptero quase indestrutível" da Baja (notado em jogo desde as primeiras versões). Vida 0 escrita direto no
  objeto não mata: só um tiro mata. Teste "vida na Baja" confere a vida do slot.
- **Dano** é fixo: Hellfire 100, Hydra 25, metralhadora 5. Objeto: `$B7B2` (`sub.w d0,$2C(a5)` em `$B7C4`, depois `$B5E6`
  no slot, que chama `$B4F6` na morte: efeito por `$F0BC` a partir de +$32 da definição). Morte forçada pelo jogo usa
  d0 = $7FFF (`$CCE0`) ou a vida inteira.
- **Soldado indestrutível (`NpDano`, hookjmp `$B7C4`):** no NEW+, se o tiro mataria um soldado de reserva `$FF4F48` (P e L),
  a reserva está ocupada e o heap tem menos de 1 KB (sem animação avulsa), o tiro passa sem efeito. Teste
  "soldado sem animação não morre": 0 de 9 morrem preso, 31 de 41 depois. M usa outra tabela (`$1A2DF6`, reserva `$FF4F50`).
- **Tiles de sprite** são o gargalo dos veículos: cada objeto pede VRAM (`$D434` → `$A56E`), livres em `$FF498A` (de `$527`).
  Barco da Baja 68 tiles e 528 bytes de heap, helicóptero 92 e 848, soldado 4 e 400. Falta de tile não trava: o objeto não nasce.
  `newplus_heap_baja.json` guarda heap e tiles medidos (`medir_newplus.py --campanha 1`).
- **Terreno:** altura por `$CE40`: `$FF4536` (por pedaço de 512 px) → tabela +6C do descritor → blocos 256x128 → byte por
  célula de 8 px. Na Baja o mar é -16; plataformas e terra 0. `gerar_terreno.py` gera `newplus_terreno_baja.png`.
- **Geometria da Baja:** costa NE x 2048-3576, y 0-760; plataforma oeste 256-1272 x 1664-2168; leste 2304-2808 x
  1664-1912; norte 1280-1784 x 640-888; o jogador começa em (3352, 56).
- **Lentidão** (`patch/medir_lentidao.py`, núcleo Wide): `$FF12C2` sobe 1 por volta do laço principal (`$FF2EF8` é vblank e
  não serve); o jogo roda a 60 e cai para 30 quando a volta não cabe. A 100% de CPU o NEW+ fica em ~35 por segundo (a Baja
  original, 44-58); a 500% (`genesis_plus_gx_wide_overclock`), 57-60, com quedas de até 3 s na plataforma leste, como o
  original. A 400% (critério do projeto: sem lentidão), 59-60 em todo lugar menos a plataforma leste: 4 s de 23 abaixo de 50,
  no máximo 3 seguidos (a Baja original a 400% também cai ali, 2 s). Tiro alternado dos soldados não foi preciso.
- **Critério 100/400/500% (05/12/2026):** bateria inteira (`MD_OC=400 python testes/teste_X.py ROM`) passa nas três
  velocidades. Lentidão a 400%: Hawaii NEW+ 59-60 em 9 partes do mapa, menos uma (parte 8, 3 s seguidos abaixo de 50);
  Baja na plataforma leste, como acima. A 100%, ~30-50 (lento, sem crash).
- Testes que contavam quadros fixos quebravam com overclock (o jogo anda mais por quadro): `teste_abertura` espera o
  passo da abertura (`$FF05AA`), não o quadro 1560.
- Soldado que encosta no que não deve (`$C6D0` → `$F238` → `$B486`) é destruído sem dano: aí `NpDano` não age e ele some
  sem animação como no original. Raro (2 de 33 no pior caso). Contadores de depuração: `-D NP_DANO_LOG=1`
  ($FFFF14 tiros letais aplicados, $FFFF16 barrados).
- Teste de vitória: forçar `$FF12FC = $2E` logo na entrada da fase (estado 0 ou 2) é desfeito pelo jogo; `vence()` espera.
- **Convés (05/12/2026, pedido ao ver soldados na água e na parede):** o mapa de altura dá 0 ao convés e também à lateral e às pernas da plataforma (o losango inteiro), e a borda não bate com o desenho. `patch/gerar_conves.py` sobrevoa as plataformas na Baja original, espera a câmera parar (ela passa do ponto e volta; `$FF1382+$4A/+$48` = câmera X/Y, tela = mundo − câmera para Z = 0) e marca como convés a célula de 8 px com 60% ou mais do cinza do piso (98,101,98 / 139,137,139 / 172,170,172 / 205,206,205). Dentro das caixas das plataformas o terreno fica 3 só no convés e 0 no resto. Rodar depois do `gerar_terreno.py`. Os grupos fixos e a grade das plataformas saíram: `CONVES` + `enche()` põe esquadras de 2 a 4 sempre no maior vazio do piso (sorteado entre os 15% maiores), cada uma com abertura de 24-46 px, membros em ângulo ao acaso e a 12+ px da beira (senão viram fila na borda dos buracos). Os grupos concentrados esgotavam as janelas do meio da plataforma oeste (76 bytes) e bloqueavam o resto do convés, que tinha 5-9 KB livres. O teto é o heap por janela da câmera: ~20 soldados novos por janela (400 bytes cada; o jogo só cria com 2304 livres). Preferiu-se manter a densidade a diminuir o raio de criação (265x175) ou trocar barcos e helicópteros por soldados. Resultado: oeste 57, norte 14, leste 18; Baja com 237 novas (185 em campo). Teste "soldados no convés": 62 vistos nas plataformas, 0 fora do piso.
- Testes novos em `teste_newplus.py`: "vida na Baja" e caos na Baja (1P, 2P, wide) conferindo vida <= 150 e barco só na água.
- **Reforço sai dos destroços, um de cada vez (05/12/2026, pedido em teste):** o gatilho "ativa unidade" (ação 02 do
  interpretador `$B7D6`, salto em `$B820`+ação) chama `$B372`: se `(8(slot) & $70) == $40` e o bit 3 estava livre, liga o
  bit 3 (ativo), cria o objeto por `$B2B8` (só se o pedaço `$A(slot)` está entre os 4 carregados em `$FF468C`; ele cai em
  `$B1B0`/`NpCria`) e dispara o evento 2 da unidade (`$B914`). A outra chamada de `$B372` é `$5D80`, a do helicóptero do
  jogador (`$FF1240`). `NpAtiva` (hookjmp `$B372`) põe na fila o soldado novo dormente (registro entre REG_NOVOS e REG_FIM,
  sem o bit 7 de `9(slot)`, que é móvel): liga o **bit 2 do byte 8 do slot**, que o jogo não usa (bit 0 e 1 usados, 3 ativo,
  4 morrendo, 5 destruído — `$B3A0` —, 6 existe, 7 testado em `$B914`). `NpSolta` (de `NpVolta`, quando `$FF12C2` é múltiplo
  de 32: ~0,5 s a 60 voltas/s) solta o primeiro da lista NP_C_ESPERA (cabeçalho -$1C: .w n, n slots.w). Perto da câmera, só
  com 2304 bytes livres, e se não virou objeto (faltam tiles de sprite, `$FF498A`) volta para a fila; longe, só ativa.
  **Sem efeito ao surgir.** O jogo não tem animação de surgir (soldado original de reforço só aparece). Primeira versão
  usou `$1A2F14` como "poeira": é a **animação de morte do soldado a pé da Main Rig** (definição `$1A0D7E`, só no
  descritor da campanha 2); na Hawaii os tiles dela não estavam carregados e pareciam poeira bege, na Baja apareceu o
  soldado gigante morrendo (visto em jogo ao destruir o tanque branco, slot 13). Efeito de outra fase mostra tiles que não
  estão carregados: não usar. `$1A2CA4` (impacto de metralhadora no chão, reserva `$FF4F40`) é seguro mas é um brilho de
  tiro. `F0BC` recebe A4 = efeito, D0/D1/D2 = X/Y/Z, A2 = posição.
  **Onde fica a ruína:** o retângulo do registro do prédio (+4..+A, células de 8 px) não é o desenho. Prédio e ruína ficam
  no **centro dele, um pouco à esquerda** (Hawaii 79 ≈ −0,15 da largura, Baja 13 ≈ −0,115, Baja 38 ≈ −0,08) e de 0 a +0,12
  da altura para baixo. Fotos antes/depois: tanque branco da Baja `$0E6618` slot 13, prédio 38 da Baja, prédio 79 da Hawaii.
  **Na tela larga (núcleo wide) a tela tem 40 px a mais à esquerda: tela X = mundo X − v_camX + 40.** A 2ª versão esqueceu
  esses 40 nas fotos, concluiu "metade direita" e pôs os soldados fora da cratera (apontado sobre a própria foto).
  O gerador põe os soldados de `PREDIOS` numa elipse em (centro − 0,12 L, centro + 0,05 A), raios 0,22 L e 0,18 A, longe
  dos outros, sorteados à parte (`random.Random(SEMENTE*1000+1)`): o resto do mapa sai igual (Hawaii: só esses 26
  mudaram). O prédio 55 da Baja (plataforma leste) fica todo sobre "água" no mapa de altura: soldado no chão mais perto.
  Para conferir se um sprite aparece: salvar estado, mover só ele (posição +600), rodar 4 quadros e comparar as telas.
  O soldado é 6x12 px e escuro: na cratera da Hawaii quase não se vê, mas está lá.
  A primeira versão punha os soldados 12-34 px fora do retângulo, até 50 px da ruína: "nos arredores".
  A estrutura destruída não tem contador de tempo (`$14` zera e fica); por isso a cadência usa `$FF12C2`.
  Teste "reforço dos destroços" (Hawaii prédio 0, Baja prédio 13; confere que nasce dentro da ruína): monta uma ROM com `-D NP_TESTE=1` e `--bps` à parte.
- **Início seguro na Baja (05/12/2026, pedido em teste: "já aparece cercado e tomando tiro"):** `SEGURO = 340` px em volta
  de INICIO (3352, 56), sem inimigo novo em campo (a tela inicial inteira cabe no raio). Reforço dormente de prédio perto
  dali continua (só aparece se ele destruir o prédio). Saíram 21 soldados (185 → 164 em campo). Do jogo original ficam a
  torre `$1A219E` em (3056, 176) e o tanque `$1A1746` em (3144, 408): pairando logo acima da fragata, a Baja original
  também perde ~400 de vida em 30 s. Parado no convés da fragata (estado 6, Z = 0) nada acerta. Teste "início da Baja livre".
- A câmera anda ~4 px por quadro atrás do helicóptero teleportado e passa do ponto; com o helicóptero no estado 6 ela
  chega a ficar presa no canto (40, 0) antes de vir. Em teste, espere ela parar **e** estar perto do alvo.
