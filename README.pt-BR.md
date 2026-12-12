# Urban Strike Plus

[English](README.md) | **Português**

Mod do Urban Strike de Mega Drive com 2 jogadores, widescreen, save e uma campanha com mais inimigos. Versão 0.9.4 beta.

![Abertura do jogo com o PLUS ao lado de STRIKE](imagens/abertura.png)

**[Baixar o mod (urban-strike-plus.bps)](../../raw/main/patches/urban-strike-plus.bps)**

O arquivo tem 25 KB e traz só as mudanças. Para jogar você precisa da sua própria ROM do Urban Strike.

O meu segundo mod, o [Zero Tolerance Plus](https://github.com/lordraphaelfox/zero-tolerance-plus), põe co-op em tela dividida e widescreen no Zero Tolerance.

- [O que muda](#o-que-muda)
- [Como aplicar o mod](#como-aplicar-o-mod)
- [Como jogar](#como-jogar)
- [O que ainda falta e o que pode dar errado](#o-que-ainda-falta-e-o-que-pode-dar-errado)
- [Como o mod foi feito](#como-o-mod-foi-feito)
- [As ferramentas](#as-ferramentas)
- [Como montar o mod a partir do código](#como-montar-o-mod-a-partir-do-código)
- [Créditos e licença](#créditos-e-licença)

## O que muda

- **2 jogadores.** Um pilota o helicóptero. O outro move uma mira pela tela e atira com as três armas. A mira fica parada no mapa enquanto o piloto desvia dos tiros.
- **Widescreen.** A imagem passa de 320 para 400 pixels de largura. É mais mapa na tela, sem esticar nada.
- **Save.** São 3 slots. O jogo salva quando você pousa num ponto de resgate ou na base, e a senha saiu.
- **Pouso livre.** Dá para pousar nos pontos de resgate sem ninguém a bordo. Pousar na base reabastece tudo.
- **6 botões.** O controle de 6 já vem ligado. Com ele, o helicóptero só pousa quando você aperta Y.
- **Copilotos.** Dá para começar um jogo novo com qualquer um deles. No original, três ficam bloqueados.
- **NEW+.** A Hawaii e a Baja Oil Rigs com inimigos a mais: 291 na Hawaii e 216 na Baja, contando os reforços que saem um a um dos prédios destruídos. Os helicópteros inimigos da Baja têm metade da vida, a mesma do barco da Hawaii, e a fragata onde você começa fica livre de inimigo novo em volta. Para aguentar, o helicóptero leva 180 foguetes em vez de 60, 18 mísseis em vez de 9 e gasta um terço do combustível.

![Praia da Hawaii no NEW+, com a mira do segundo jogador](imagens/praia.png)

## Como aplicar o mod

Você vai juntar dois arquivos: a sua ROM e o `.bps` deste repositório. A ROM certa é esta:

| | |
|---|---|
| Nome | Urban Strike (USA, Europe) |
| Tamanho | 2 MB (2.097.152 bytes) |
| CRC32 | `CF690A75` |
| SHA-1 | `897a8f6a08d6d7d6e5316f8047532b3e4603e705` |

Não peça a ROM nas Issues. Ela não está aqui e não vai estar.

### Pelo navegador

1. Baixe o [urban-strike-plus.bps](../../raw/main/patches/urban-strike-plus.bps).
2. Se a sua ROM está em `.zip`, extraia antes.
3. Abra o [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/).
4. Em **ROM file**, escolha a sua ROM.
5. Em **Patch file**, escolha o `.bps`.
6. Clique em **Apply patch** e guarde o arquivo que ele baixar. Esse é o jogo com o mod.

Se aparecer um erro de checksum, a ROM é outra versão. Compare o CRC32 com o da tabela.

### No Windows, com o Flips

1. Baixe o [Flips](https://github.com/Sir-Walrus/Flips) e abra.
2. Clique em **Apply Patch**, escolha o `.bps` e depois a ROM.
3. Salve com outro nome, para guardar a ROM original.

## Como jogar

Eu jogo no [RetroArch](https://www.retroarch.com/) com o núcleo **Genesis Plus GX Wide**. Os testes automáticos também rodam no Genesis Plus GX comum. Outros emuladores e o console de verdade não foram testados.

1. No RetroArch, vá em **Online Updater > Core Downloader** e baixe o Genesis Plus GX Wide.
2. Abra a ROM com esse núcleo.
3. Em **Settings > Saving**, ligue o **SaveRAM Autosave Interval** em 10 segundos. Sem isso, o save só vai para o disco quando você fecha o jogo.

No núcleo comum a imagem fica em 4:3 e a mira do segundo jogador pode sair até 40 pixels da tela.

### Os botões

| | Controle de 6 botões | Controle de 3 botões |
|---|---|---|
| A | Hellfire | Hellfire (toque), anda de lado (segure) |
| B | Hydra | Hydra |
| C | metralhadora | metralhadora |
| X | anda de lado (segure) | |
| Y | pousa | |
| Z | solta a carga do guincho | |

Pare o helicóptero em cima do ponto de pouso e espere o aviso PRESS Y TO LAND. Com 3 botões ele pousa sozinho, e um toque no A solta a carga.

### Para ligar os 2 jogadores

No menu, aperte **B** para entrar na sala dos copilotos e escolha o Steve, à direita da porta. Nesse modo as fases a pé são puladas.

![Steve na sala dos copilotos](imagens/steve.png)

| | Jogador 1 | Jogador 2 |
|---|---|---|
| Direcional | pilota | move a mira |
| A | anda de lado (segure) | Hellfire |
| B | anda de lado (segure) | Hydra |
| C | anda de lado (segure) | metralhadora |
| START | pausa | pausa |

Com uma carga no guincho, um toque em A, B ou C do jogador 1 solta a carga. No controle de 6 botões, o X, o Y e o Z dele fazem o mesmo que no jogo de 1 jogador.

### Para jogar o NEW+

No menu, aperte **A** até aparecer **NEW+**.

![Menu com a opção NEW+](imagens/menu.png)

## O que ainda falta e o que pode dar errado

- O NEW+ tem a Hawaii e a Baja Oil Rigs. Depois da Baja vem a Main Rig original, a pé, e então o jogo volta ao menu. Quero levar o NEW+ às outras fases de voo, sem data.
- Se você jogou uma versão anterior, o pouso salvo no NEW+ não vale mais. O slot recomeça do início da Hawaii.
- Nos combates grandes do NEW+ o jogo pode ficar lento. No RetroArch, o CPU Speed do núcleo Genesis Plus GX Wide em 400% resolve.
- Tive um travamento na Hawaii, com 2 jogadores, depois de trocar para o helicóptero maior. Nunca consegui repetir. Por isso o mod tem uma tela de diagnóstico: se ela aparecer, tire uma foto e abra uma [Issue](../../issues).
- No widescreen, algum objeto muito largo pode surgir já dentro da borda.

Achou outro defeito? Abra uma [Issue](../../issues) dizendo o emulador, a fase, quantos jogadores e o que aconteceu. Quem quiser mexer no código pode mandar um pull request.

## Como o mod foi feito

Eu não sou programador. Este mod é um experimento para aprender a usar IA, e vou fazer outros. Não quero ganhar dinheiro com ele. Quero trocar conhecimento e dividir a diversão com quem jogou esses jogos.

Quem escreveu o código foi o Claude, pelo Claude Code. Eu decidi o que o jogo devia ser, joguei e disse o que estava errado.

O [episódio 56](https://www.youtube.com/watch?v=panSL1LeIsY) do podcast [Primeira Fase](https://www.youtube.com/channel/UCKn3Cl7ErKVC5BNXsdqEW_w) é sobre este mod. Assista para ver como ficou.

### Os números

| | |
|---|---|
| Período | 4 dias, de 1 a 4 de dezembro de 2026 |
| Conversas com o Claude | 6 |
| Mensagens que eu escrevi | 52 |
| Perguntas que ele me fez | 160, em 61 rodadas |
| Ações dele (comandos, leituras, edições) | 1.746 |
| Código do mod | 2.771 linhas de assembly |
| Testes automáticos | 13 |

A conta vai até a versão 0.9 e inclui uma ideia que abandonei no caminho: juntar Desert, Jungle e Urban Strike num jogo só.

### 1. Primeiro a oficina

Meu primeiro pedido não falava do Urban Strike. Pedi uma pesquisa sobre tudo que se usa para modificar jogos de Mega Drive e um projeto preparado para isso.

Depois perguntei se ele conseguia testar sem abrir o emulador na minha tela. Saiu daí a ferramenta que eu mais recomendo copiar: ela roda o jogo sem janela, a uns 1.800 quadros por segundo, aperta botões e lê a memória. Um minuto de jogo passa em dois segundos.

Só no segundo dia, com a oficina pronta, pedi o mod.

### 2. "Não comece, faça perguntas"

Quase todo pedido grande meu termina assim. O Claude pergunta, eu respondo, e ele só começa quando eu mando. No modo de 2 jogadores foram nove rodadas antes da primeira linha de código.

Algumas das perguntas, com o que eu decidi:

| Pergunta | Decisão |
|---|---|
| Quais armas ficam com o segundo jogador? | As três |
| Então o que fazem os botões do piloto? | Andar de lado, que o jogo já tinha |
| A mira fica presa à tela ou ao chão? | À tela |
| O tiro vai na direção da mira ou até o ponto dela? | Explode no ponto, até o da metralhadora |
| A mira automática do jogo continua? | Para o segundo jogador, não |
| O modo de 1 jogador muda? | Não, fica como o original |
| A dificuldade muda com 2 jogadores? | Não |
| E as fases a pé? | Puladas com 2 jogadores |
| Precisa rodar no console de verdade? | Só em emulador |

Cada resposta dessas muda o código. Sem a pergunta, a IA escolhe por você e você só descobre jogando.

No save e no NEW+ foi igual. "O que acontece se o jogo salvar com pouca vida?" virou a opção de voltar ao início da fase. "E se a memória estiver cheia quando o reforço chegar?" virou a regra de que ele espera.

No fim das perguntas, o Claude escreve um resumo e eu confirmo. Se tem algo errado, é ali que aparece.

### 3. Uma coisa por vez

A ordem foi esta: 2 jogadores, widescreen, save, menu novo com o Steve, NEW+ e abertura. Quase todo pedaço grande ganhou a própria conversa, e o que se descobriu ficou escrito em arquivos que a conversa seguinte lê.

O save veio de um problema. Depois daquele travamento, eu não queria recomeçar a fase toda vez que fosse procurar outro. Pedi para salvar a cada pouso.

### 4. Como se muda um jogo sem ter o código dele

O caminho que o Claude seguiu, para quem quiser repetir:

1. **Achar o dado.** Rodar o jogo, apertar um botão e ver que endereço da memória mudou.
2. **Achar o código.** Vigiar esse endereço e anotar que instrução escreve nele.
3. **Entender.** Abrir essa instrução no Ghidra, que transforma o código de máquina em algo legível, e dar nome a ela.
4. **Desviar.** Trocar uma instrução do jogo por um salto para o código novo, que fica depois do fim da ROM.
5. **Testar.** Rodar a bateria inteira a cada mudança.

O primeiro patch deu tela preta. O Urban Strike soma a própria ROM ao ligar e trava se o resultado muda. O mod compensa a soma num espaço que o jogo não usa.

### 5. O que deu errado e o que eu aprendi

- **A IA afirma coisas erradas com segurança.** Ela leu o código e concluiu que o jogo nunca troca de helicóptero no meio da missão. Uma hora de jogo aleatório mostrou a troca acontecendo. Para dizer "isso nunca acontece", tem que rodar.
- **Quem jogou sabe coisas que o código não conta.** Para o jogo, as fases a pé são campanhas separadas. Para mim, são um trecho da missão. Tive que explicar.
- **Teste que passa pode não ter testado nada.** Um deles dava certo com zero amostras. Zero virou falha.
- **Metade dos defeitos dos testes longos era do próprio teste.** Antes de consertar o jogo, confira a medição.
- **Mexer no equilíbrio acorda defeito antigo.** Dobrar a velocidade dos tiros mostrou um travamento que já vinha no jogo de 1994.
- **Defeito que não se repete pede uma armadilha.** A tela de diagnóstico existe para isso.
- **Peça as lições por escrito.** Pedi ao Claude que anotasse cada erro para as próximas conversas. É o arquivo [docs/licoes.md](docs/licoes.md).
- **Desistir também é decisão.** A fusão dos três jogos já tinha terreno do Desert Strike rodando dentro do Urban. Preferi fazer o NEW+.

### 6. Se você quer tentar

1. Escolha um jogo que você conhece bem. Você vai ser o juiz.
2. Peça as ferramentas e os testes antes do mod.
3. Descreva o que quer jogar e termine com "não comece, faça perguntas".
4. Confirme o resumo antes de liberar o trabalho.
5. Jogue cada pedaço antes de pedir o próximo.
6. Guarde as descobertas em arquivo. A IA não lembra da conversa passada.

As instruções que o Claude lê neste projeto estão no [CLAUDE.md](CLAUDE.md). Pode copiar.

## As ferramentas

Feitas neste projeto, na pasta [ferramentas](ferramentas):

| Ferramenta | O que faz |
|---|---|
| `mdtest.py` | Roda o jogo sem janela, aperta botões, lê a memória e grava a tela |
| `mdtrace.py` | Mostra que código escreve num endereço e que trechos rodam |
| `mdghidra.py` | Usa o Ghidra pela linha de comando |
| `mdpatch.py` | Monta o código novo, aplica na ROM, gera o `.bps` e roda os testes |
| `mdis.py` | Mostra as instruções de um trecho da ROM |
| `mdpar.py` | Acha funções iguais em dois jogos |
| `mdtool.py` | Lê o cabeçalho da ROM, corrige a soma, compara e exporta gráficos |

De outras pessoas, e sem elas não haveria mod:

- [Genesis Plus GX](https://github.com/libretro/Genesis-Plus-GX) e [Genesis Plus GX Wide](https://github.com/libretro/Genesis-Plus-GX-Wide): emulação
- [MAME](https://github.com/mamedev/mame): depuração
- [Ghidra](https://github.com/NationalSecurityAgency/ghidra) e [ghidra_sega_ldr](https://github.com/lab313ru/ghidra_sega_ldr): engenharia reversa
- [AS](https://github.com/flamewing/asl-releases): montador de assembly
- [Flips](https://github.com/Sir-Walrus/Flips) e [Rom Patcher JS](https://github.com/marcrobledo/RomPatcher.js): patches
- [Plutiedev](https://plutiedev.com/) e [Sega Retro](https://segaretro.org/): documentação

A lista completa está em [docs/ferramentas.md](docs/ferramentas.md). O que se descobriu do jogo por dentro está em [NOTAS.md](projetos/urban-strike/NOTAS.md).

## Como montar o mod a partir do código

Só para quem quer mexer no código. Precisa de Windows e Python 3.10 ou mais novo.

1. Baixe as ferramentas:

   ```powershell
   powershell -ExecutionPolicy Bypass -File ferramentas\setup.ps1 asl flips mame libretro
   pip install pillow numpy
   ```

2. Ponha a sua ROM em `roms\Urban Strike (USA, Europe).bin`.
3. Gere os dados que saem da ROM. Eles não estão no repositório porque contêm partes do jogo:

   ```powershell
   python projetos\urban-strike\patch\extrair_steve.py
   python projetos\urban-strike\patch\gerar_abertura.py
   python projetos\urban-strike\patch\gerar_newplus.py
   ```

4. Monte e teste:

   ```powershell
   python ferramentas\mdpatch.py projetos\urban-strike --testar
   ```

O jogo sai em `projetos\urban-strike\build\mod.bin`.

## Créditos e licença

Mod por SteveMauCarater, 2026, com código escrito pelo Claude, da Anthropic.

- O mod, os textos e as imagens que são meus: [CC BY-NC-SA 4.0](LICENSE). Pode modificar e republicar, com crédito e sem vender.
- As ferramentas da pasta `ferramentas`: [MIT](ferramentas/LICENSE).

Urban Strike é da Electronic Arts. Este projeto não tem ligação com a EA nem com a Sega.
