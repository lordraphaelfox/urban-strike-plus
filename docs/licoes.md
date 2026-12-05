# Lições aprendidas

Do primeiro mod (Urban Strike 2P, dez/2026). Cada lição custou uma falha real;
os detalhes do jogo estão em `projetos/urban-strike/NOTAS.md`.

## Engenharia reversa

- **Conclusão de "nunca usado" vem de execução, não de leitura estática.** Achei
  uma troca de personagem no meio da missão "sem uso" porque nenhum código
  preenchia o ponteiro; 60 minutos de jogo aleatório mostraram a troca de
  aeronave acontecendo. Antes de afirmar que um caminho não roda, cubra-o com
  jogo (cobertura do mdtrace ou resistência no mdtest).
- **Variável de tela engana.** `$FF05D7` parecia "modo de jogo" e valia 13 na Baja;
  `$FF470A` = 1 vale para o menu *e* para a tela de status. Escolha marcadores
  conferindo em várias telas e campanhas, e prefira o que a própria rotina
  grava ao entrar (menu: `$FF470A = 1` gravado em $1F40).
- **O jogo pode ter a mecânica pronta.** A auto-mira já calculava velocidade e
  duração até o alvo; o tiro do P2 foi um alvo falso entrando nesse caminho.
  Antes de escrever física nova, procure o caminho do jogo que já faz quase o
  mesmo e entre nele.
- **Leia o caminho inteiro do objeto até o fim**, não só o nascimento: o
  projétil termina por altura do terreno, não por duração, e o terreno só é
  recalculado no voo em alguns mapas (bit 7 de `$FF1056`). Isso apareceu só
  depois de medir trajetórias quadro a quadro.

## Patch

- **Tela preta no boot depois do patch = proteção.** Urban Strike confere uma soma
  de 32 bits da ROM e o "fim da ROM" do header. `mdtrace --trace` no quadro
  travado mostra o laço; `[protecao] soma32` e `fim_header = manter` resolvem
  sem desligar a proteção.
- **Gancho sobre instrução que não é chamada**: `hookjmp` para trechos sem `rts`
  próximo; o relatório do `mdpatch` mostra o que foi coberto. Leia sempre.
- **Entrada vinda do hardware precisa de plausibilidade.** Porta 2 vazia, em
  alguns emuladores, lê "tudo apertado" e travou a tela nova. Cima+baixo ou
  esquerda+direita juntos = controle ausente.
- **Visibilidade com folga.** A mira sumia 1 quadro quando o jogo atrasava
  (exigia atualização no quadro anterior); tolerância de 8 quadros resolveu.
  Qualquer "mostrar só se atualizado agora" precisa tolerar quadros de atraso.

## RAM do mod

- **"Nunca foi diferente de zero" não prova nada**: o jogo escreve zeros. O
  Urban Strike zera, em momentos diferentes: blocos ao começar a missão, um bloco
  ao trocar de aeronave e quase toda a RAM ao recomeçar o ciclo da demonstração.
- **Procedimento**: achar as rotinas que zeram RAM (`mdtrace --bp` nelas, ver
  A1/D0); escolher fora delas e sem referência no código (`mdghidra faixa`);
  medir o fundo da pilha em todas as fases (`mdtrace --minimo`); e só então
  confirmar com **sentinelas** (bytes livres da área cheios de um padrão,
  conferidos em resistência longa em todas as fases). O lugar mais seguro
  costuma ser ao lado dos poucos bytes que o próprio jogo preserva.
- Inicialize com número mágico; variáveis voláteis, refaça na entrada do menu.

## Testes

- **Artefato de medição primeiro.** Metade dos "bugs" dos testes longos era do
  teste: amostra no meio da remontagem da tabela de sprites (quadro do jogo não
  concluído), objeto de projétil reaproveitado emendando trajetórias, objetos
  que não são projéteis apontando para a arma, endereços de estrutura fixos que
  mudam por fase. Antes de corrigir o mod, prove que a medição está certa.
- **Defasagem não é bug.** Jogos que pulam quadros quando a CPU aperta defasam
  a simulação em um passo com qualquer ciclo a mais. Use uma **ROM de controle**
  (mesmos ganchos, só a instrução original) e compare: se o controle também
  diverge, é tempo. Critério automático: a primeira diferença contínua nasce
  num quadro em que só uma das ROMs atrasou (bit de "quadro concluído").
- **Savestate não atravessa ROMs** (o núcleo travou). Para partir do mesmo
  ponto em ROMs diferentes, copie a RAM (`md.write`) e deixe a pilha.
- **Trapaça de RAM no lugar de jogar**: vitória forçada pelo mesmo caminho do
  jogo (objetivos cumpridos + estado de encerramento), game over idem, senha
  digitada pela interface, teletransporte para as bordas do mapa. Cobre
  transições que um robô não alcançaria jogando.
- **Bateria que funcionou** (`projetos/urban-strike/testes/`): funcional 1P/2P,
  1P x original em todas as fases, transições, bordas, resistência longa com
  sentinelas e cadeia de sprites, caos desde o boot (metade das sementes já
  dentro do modo testado, senão o caos nunca chega lá). Use como modelo.
- **Detector de travamento olha o laço principal, não só o VBlank.** A CPU pode
  sair dos trilhos com a interrupção ainda contando quadros. Use algo que só o
  laço principal atualiza (no Urban Strike, `v_miraQuadro` em voo).
- **Crash que não se reproduz: ponha uma tela de diagnóstico.** Jogos com
  vetores de exceção vazios ($FFFFFFFF) param sem rastro; stubs nos vetores
  livres mostrando vetor, PC, registradores e pilha transformam o relato do
  jogador numa foto com a instrução culpada. Preserve vetores com código e a
  compensação de soma.
- **mdtrace**: dois eventos do mesmo botão no `--input` apagavam um ao outro
  (corrigido). Desconfie da ferramenta quando um caminho óbvio não acontece.

## Processo com quem pede o mod

- Ele decide por rodadas de perguntas até dizer "comece"; a especificação
  fechada vira resumo para confirmar antes de codar.
- Antes de afirmar algo sobre o jogo para ele (estrutura de fases, o que é
  "missão"), confira nos dados: ele conhece o jogo como jogador, e a estrutura
  interna pode diferir (os trechos a pé são "campanhas" internas, para ele são
  parte da missão).
- Trabalho autônomo enquanto ele está fora: testes por RAM e números, sem gerar
  imagem ou vídeo.

## Widescreen (núcleo Genesis Plus GX Wide)

- O núcleo só mostra o que já está no plano e na tabela de sprites. Primeiro ache a
  janela de terreno que o jogo mantém (origem + 512 px) e centre a câmera nela; no Urban
  Strike bastou deslocar os limites.
- A camada de janela (regs. 17/18) é desenhada diferente: use reg. 17 = 0 e janela
  horizontal. Ela começa 8 px antes dos 320.
- Telas fixas: meça as laterais (40 px) por cor em vez de olhar tela por tela; sobram
  poucas (gráfico pré-carregado fora da tela, cor de fundo que não é preta).
- Teste de regressão "igual ao original" precisa de uma montagem sem o widescreen.

## Save no meio da fase (SRAM)

- **Restaurar a RAM inteira funciona** se o jogo já está na mesma fase e no mesmo ponto
  do laço principal, e se há uma rotina que redesenha tudo: a volta da pausa. Prove antes
  de escrever assembly: `md.write` da RAM noutro processo, pausa, e compare tela e RAM.
- **ROM acima de 2 MiB:** SRAM em `$300000`, não em `$200000`. Teste com uma ROM mínima
  nos dois núcleos.
- `md.load_sram(dados)` (antes do 1º `run`) simula ligar o console com um save;
  `md.sram()` devolve só até o último byte diferente de $FF.
- **Variável nova na RAM do mod quebra as sentinelas** dos testes: elas começam em
  `v_fimSave`, o fim da área usada.
- **Script que edita arquivo: calcule o texto antes de abrir para gravar.**
  `open(p, "w").write(f(...))` zera o arquivo se `f` falhar; aconteceu com o `NOTAS.md`,
  que não está no git.

## Redesenhar tela do jogo pode vazar VRAM

A rotina de imagem do Urban Strike reserva tiles a cada chamada. O mod a chamava uma
segunda vez e o menu só soltava uma: a tela seguinte ficava sem espaço e o jogo, preto.
Ao chamar rotina gráfica do jogo, comparar o contador de tiles livres antes e depois.
O teste de caos passava com "0 amostras em voo": zero amostra é falha, não aprovação.

## Mudar o equilíbrio do jogo expõe defeitos dele

Dobrar a cadência de tiro fez aparecer um travamento que já existia no Urban Strike
(pausar na explosão do helicóptero). Depois de mudar cadência, velocidade ou número de
objetos, rodar várias sementes longas ao acaso, não só as que os testes já usavam: a
falha "não achei carga" do teste do guincho parecia só azar, e foi ao procurar outra
semente que o travamento apareceu.

## Teletransporte em teste: esperar a câmera parar

No Urban Strike a câmera leva até ~20 s para assentar depois de mudar a posição do helicóptero, e no caminho carrega e
descarrega áreas. Memória, objetos e atraso medidos antes disso são de outro lugar. E "o contador do VBlank parou" também
acontece em carregamento: deixar rodar mais 300 quadros antes de chamar de travamento.

## Mais inimigos: carregar só o que está perto da tela

Cabe pouco a mais se tudo fica na memória num raio grande. Procurar como o jogo já tira e devolve objetos (aqui, ao
trocar de pedaço do mapa) e usar o mesmo num raio menor rendeu mais que cortar inimigos. Efeito colateral: o heap fica
cheio de lixo e o save comprimido cresce; zerar a memória livre antes de comprimir. Orçamento por medição, não por conta.

## Teste que procura um estado jogando ao acaso quebra a cada mudança

O `teste_guincho` achava uma carga com sementes fixas; a mira do P2 mudou de limite,
as partidas tomaram outro rumo e ele falhou sem haver defeito. Use o acaso uma vez
para descobrir **onde** o estado acontece e, no teste, leve o jogo direto até lá
pela RAM (de vários minutos para 1 s).

## Defeito que só acontece com o jogador: capturar a RAM do emulador dele

Com o jogo aberto (mesmo pausado), dá para ler a memória do núcleo no processo do RetroArch, achar a RAM do 68000 e gravá-la
na bancada (`md.write`, até a RAM do mod) na mesma fase. O mapa corrompido do NEW+, que horas de tentativa não reproduziam,
apareceu em segundos; depois foi só tirar um item por vez das listas do jogo até o defeito sumir.

Ao copiar um registro do jogo para outro lugar da ROM, ver se algum código lê **antes** dele (deslocamento negativo).
