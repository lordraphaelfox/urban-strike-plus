; Urban Strike - modo de 2 jogadores (P1 pilota, P2 mira e atira)
; Montar: python ferramentas\mdpatch.py projetos\urban-strike --testar
; Endereços e rotinas: ver ../NOTAS.md (achados com mdtrace/Ghidra).

        include "simbolos.inc"

; ------------------------------------------------------------------ constantes
TELA_L          equ 320             ; largura da tela (H40)
        ifdef   SEM_WIDE
MIRA_B          equ 0               ; quanto a mira do P2 passa dos 320 px, de cada lado
        else
MIRA_B          equ 40              ; = WIDE_B: a tela larga toda
        endif
TELA_A          equ 224
VRAM_MIRA       equ $BF80           ; 4 tiles livres (faixa $A400-$BFFF sem uso no jogo)
TILE_MIRA       equ VRAM_MIRA/32
ATTR_MIRA       equ $8000|(3<<13)|TILE_MIRA   ; prioridade, paleta 3 (cinzas), tile
MAGICO          equ $2B50
v_flags5072     equ $FF5072         ; bit 5: toque do botão 3 vira ação especial (bit 9)
POS_HELI        equ $22             ; (A0 = objeto do jogador) -> ponteiro da posição
                                    ; posição: +0 X.w, +4 Y.w, +8 Z.w, +C direção.l

; ------------------------------------------------------------------ RAM do mod
; Persistente: $FFFB84-$FFFB87, logo acima da faixa que o jogo zera ao recomeçar
; o ciclo ($FF0000-$FFFB7B, rotina $7A62) e ao lado do único byte que o jogo
; guarda ali ($FFFB80, campanha da demonstração). A pilha desce de $FFFDFC; o
; mais fundo medido foi $FFFC86. Nenhuma escrita do jogo em $FFFB84-$FFFBC3.
v_magico        equ $FFFB84         ; .w
v_2p            equ $FFFB86         ; 0 = 1 jogador, 1 = 2 jogadores
v_plus          equ $FFFB87         ; 1 = jogo NEW+

; Volátil: logo depois, na mesma faixa (zerada a cada entrada no menu por
; MarcaTela). Não fica em $FF1840: o jogo zera aquele bloco ao trocar de
; aeronave no meio da missão (estado $42, ex.: helicóptero tipo $32 na Hawaii).
; Pilha mais funda medida nas 10 campanhas: $FFFC18 (folga de ~110 bytes).
        phase   $FFFB88
v_p2pad         ds.b 1              ; controle 2 agora (SACBRLDU, 1 = apertado)
v_p2ant         ds.b 1              ; controle 2 no quadro anterior
v_tiroMira      ds.b 1              ; 1 = o disparo em curso é do P2 (trava falsa ligada)
v_telaPend      ds.b 1              ; 1 = mostrar a pergunta da derrota nesta entrada do menu
v_miraX         ds.w 1              ; posição da mira na tela
v_miraY         ds.w 1
v_mov           ds.w 1              ; quadros com o direcional do P2 preso (aceleração)
v_miraCamX      ds.w 1              ; câmera para a qual v_miraX/Y valem (PrendeMira)
v_miraCamY      ds.w 1
v_miraQuadro    ds.l 1              ; v_quadros da última atualização (mira visível)
v_linha         ds.b 1              ; linha selecionada na pergunta da derrota
v_alturaBuf     ds.b 1              ; altura do terreno sob o alvo (escrita por $CE40)
v_ocioso        ds.w 1              ; quadros sem tecla na tela dos slots; em voo, v_msgPouso
v_alvo          ds.w 6              ; alvo falso para MedeAlvo: X, 0, Y, 0, Z (terreno), 1
v_p1ant         ds.b 1              ; A/B/C do controle 1 no quadro anterior (largar carga)
v_fimVolatil:
; Save (save.asm). Sobrevivem à entrada no menu; zeradas só sem o número mágico.
v_slot          ds.b 1              ; slot em uso (0-2)
v_carrega       ds.b 1              ; 1 = voltar ao pouso, 2 = início da fase (sem briefing)
v_salvar        ds.b 1              ; pousou: gravar na próxima volta do laço
v_inicio        ds.b 1              ; fase começou: refazer o registro com o copiloto escolhido
v_novo          ds.b 1              ; jogo novo: o pouso guardado no slot não vale mais
v_modoTela      ds.b 1              ; 1 = a tela é a de derrota (LAST LANDING / MISSION START)
v_menuCont      ds.b 1              ; menu: 0 = NEW, 1 = CONTINUE
v_conf          ds.b 1              ; esperando a confirmação de OVERWRITE?
v_valido        ds.b 1              ; bits 0-2 início de fase, 4-6 pouso
v_opcao         ds.b 3              ; opção de cada slot
v_pzIni         ds.w 1              ; pouso vazio: quadro em que parou sobre o ponto
v_pzUlt         ds.w 1              ; último quadro parado sobre ele
v_pousoX        ds.w 1              ; onde pousou por último
v_pousoY        ds.w 1
v_pousou        ds.b 1              ; 1 = ainda não saiu de perto de v_pousoX/Y
v_semSteve      ds.b 1              ; sala aberta no meio da campanha: Steve indisponível
v_menuPlus      ds.b 1              ; menu em NEW: 1 = NEW+
v_npVez         ds.b 1              ; próximo bloco de inimigos que NpVolta olha
v_fimSave:
        dephase
v_msgPouso      equ v_ocioso        ; .b 1 = a barra de mensagem mostra o aviso de pouso

; ------------------------------------------------------------------ ganchos
        hookjmp $9BF8, LePadsMod, 56        ; AtualizaPad: leitura do controle 1 (3 ou 6 botões)
        hook    $9C84, Seis, 6              ; TrataBotoesEspeciais: tst.l ($FF10B4).l
        hook    $9CB2, Seis, 6              ; idem
        hook    $64C2, EntradaVoo, 6        ; EntradaJogo: move.w d0,(v_pad1).l
        hookjmp $F8E0, AlvoMira, 10         ; DisparaArma: movea.l 8(a3),a5 / cmpa.l #0,a5
        hookjmp $6DB0, FimSprites, 8        ; MontaSprites: subi.w #1,(v_numSprites).l
        hookjmp $F9D0, FimDisparo, 8        ; DisparaArma: bsr $F3BC / movem.l (sp)+,...
        hookjmp $6E98, Pausa, 12            ; laço principal: btst #7,(v_pad1+1).l / beq $6EA8
        hookjmp $702E, PulaAPe, 10          ; laço de campanhas: movea.l (a1,d1.w),a2 / move.l a2,($FF4542).l

        ; Controle de 6 botões como padrão. O header original só declara o de 3 ("J") e o
        ; emulador em modo automático entregava um de 3: o OPTIONS recusava "6 BUTTON".
        remendo $190, 2
        dc.b    "J6"
        fimremendo
        remendo $18FA, 10                   ; opções padrão: JOYSTICK = 6 BUTTON
        move.l  #1,($FF10B4).l
        fimremendo
        remendo $1F16, 2                    ; sair do OPTIONS: beq -> bra (não recusa; com
        dc.w    $6000                       ; controle de 3 o jogo lê como 3)
        fimremendo

        novo

; Z (eq) = modo 2P desligado; NE = 2P ligado e fora do demo. v_2p só vale com
; o número mágico (a RAM do mod não é zerada pelo jogo; o menu inicializa).
Modo2P:
        tst.b   (v_2p).l
        beq     .fim
        cmpi.w  #MAGICO,(v_magico).l
        bne     .desliga
        btst    #0,(v_demo+0).l             ; demo (tela de título parada) = 1 jogador
        eori    #4,ccr                      ; inverte Z: demo -> Z=1
.fim:
        rts
.desliga:
        ori     #4,ccr                      ; Z=1
        rts

; Z (eq) = não aplicar; NE = 2P, fora do demo e no helicóptero (não a pé)
Modo2PVoo:
        bsr   Modo2P
        beq   .fim
        cmpi.w  #$2E,(v_modoJogo).l         ; $2E = a pé
        beq   .fim                        ; Z=1
        andi    #$FB,ccr                    ; Z=0
.fim:
        rts

; START em voo. Na explosão do helicóptero o jogo pode ficar ~2 s sem objeto do
; jogador (não conseguiu criar o próximo); pausar ali travava, também no original.
Pausa:  btst    #7,($FF46E7).l
        beq     .nao
        tst.l   ($FF49B4).l
        beq     .nao
        jmp     ($6EA4).l
.nao:   jmp     ($6EA8).l

; Persistentes: só na primeira vez (sem o número mágico).
GaranteVars:
        cmpi.w  #MAGICO,(v_magico).l
        beq     .ok
        clr.b   (v_2p).l
        clr.b   (v_plus).l
        move.l  a0,-(sp)
        lea     (v_slot).l,a0
.z:     clr.b   (a0)+
        cmpa.l  #v_fimSave,a0
        blo     .z
        movea.l (sp)+,a0
        move.w  #MAGICO,(v_magico).l
.ok:
        rts

; Voláteis: a cada entrada no menu.
IniciaVolateis:
        move.l  a0,-(sp)
        lea     (v_p2pad).l,a0
.zera:  clr.b   (a0)+
        cmpa.l  #v_fimVolatil,a0
        blo     .zera
        movea.l (sp)+,a0
        rts

; NE = jogar com 6 botões: opção ligada, controle de 6 na porta 1 ($FF46EF = 0 na
; última leitura) e fora da demonstração (gravada com 3 botões).
Seis:   btst    #0,(v_demo).l
        bne     .nao
        tst.b   ($FF46EF).l
        bne     .nao
        tst.l   ($FF10B4).l
        rts
.nao:   ori     #4,ccr                      ; Z=1
        rts

; AtualizaPad ($9BF8-$9C2F). Lê o controle 1 e, no 2P, o 2. D0 = SACBRLDU e, com 6
; botões, MXZY nos bits 11-8.
LePadsMod:
        tst.l   ($FF10B4).l
        beq     .tres
        jsr     ($9A32).l                   ; leitura de 6 botões
        tst.b   ($FF46EF).l
        bne     .byte                       ; o controle é de 3: X/Y/Z seriam lixo
        move.w  d1,-(sp)
        move.b  ($FF46F6).l,d1
        lsl.w   #8,d1
        or.w    d1,d0
        and.w   ($FF46E8).l,d0
        move.w  d0,d1                       ; troca Y e Z: bit 9 = Z (o jogo larga a carga),
        lsr.w   #1,d1                       ; bit 8 = Y (pousar, do mod)
        eor.w   d0,d1
        btst    #8,d1
        beq     .iguais
        eori.w  #$300,d0
.iguais:
        move.w  (sp)+,d1
        bsr     LePad2P
        move.w  d0,(v_pad1).l
        jmp     ($9C30).l
.tres:  jsr     (LePad1).l
.byte:  and.b   ($FF46E9).l,d0
        bsr     LePad2P
        move.b  d0,(v_pad1+1).l
        jmp     ($9C30).l

; D0 = controle 1 já mascarado. Lê o controle 2 e faz o START dele valer como START
; (pausa / começar).
LePad2P:
        tst.b   (v_2p).l                    ; caminho rápido do 1P
        beq     .grava
        bsr     Modo2P
        beq   .grava
        movem.l d0-d1/a0,-(sp)
        jsr     (LePad2).l                  ; d0 = controle 2 (preserva d1/a0)
        move.b  d0,d1                       ; cima+baixo ou esquerda+direita juntos é
        andi.b  #$03,d1                     ; impossível num direcional: porta vazia ou
        cmpi.b  #$03,d1                     ; sem controle (alguns emuladores leem tudo
        beq     .semControle                ; apertado). Ignora o controle 2.
        move.b  d0,d1
        andi.b  #$0C,d1
        cmpi.b  #$0C,d1
        bne     .temControle
.semControle:
        moveq   #0,d0
.temControle:
        move.b  (v_p2pad).l,(v_p2ant).l
        move.b  d0,(v_p2pad).l
        movem.l (sp)+,d0-d1/a0
        btst    #7,(v_p2pad).l
        beq   .grava
        bset    #7,d0
.grava:
        rts

; EntradaJogo ($64C2). D0 = controle já tratado (bits 0-7 do pad, 9 = ação
; especial, 10 = strafe). A0 = objeto do jogador. No 2P em voo: direcional do
; P1, strafe com qualquer A/B/C do P1, armas do P2.
EntradaVoo:
        tst.b   (v_2p).l                    ; caminho rápido do 1P
        beq.w   .grava
        bsr   Modo2PVoo
        beq.w   .grava
        movem.l d1-d3,-(sp)
        moveq   #0,d2
        move.b  (v_pad1+1).l,d2             ; controle 1 cru
        move.w  d0,d1
        andi.w  #$058F,d0                   ; fica direcional, START, strafe (X) e pouso (Y) do P1
        bsr     Seis
        beq     .semZ
        andi.w  #$0200,d1                   ; e o Z, que larga a carga
        or.w    d1,d0
.semZ:
        andi.b  #$70,d2                     ; P1 segurando A, B ou C?
        move.b  (v_p1ant).l,d1
        move.b  d2,(v_p1ant).l
        tst.b   d2
        beq   .semStrafe
        bset    #10,d0
        btst    #5,(v_flags5072+0).l        ; carga no guincho: o toque de A/B/C do P1
        beq   .semStrafe                  ; larga (ação especial, como o toque da arma 3)
        tst.b   d1
        bne   .semStrafe                  ; já estava apertado
        bset    #9,d0
.semStrafe:
        moveq   #0,d2
        move.b  (v_p2pad).l,d2
        move.w  (v_bitArma1).l,d3           ; armas 1 e 2: enquanto o P2 segura
        btst    d3,d2
        beq   .sem1
        bset    d3,d0
.sem1:
        move.w  (v_bitArma2).l,d3
        btst    d3,d2
        beq   .sem2
        bset    d3,d0
.sem2:
        move.w  (v_bitArma3).l,d3           ; arma 3 (Hellfire): no aperto do P2
        bclr    d3,(v_toqueArma).l          ; o toque do P1 não dispara mais
        btst    d3,d2
        beq   .sem3
        move.b  (v_p2ant).l,d1
        btst    d3,d1
        bne   .sem3                       ; já estava apertado
        btst    #5,(v_flags5072+0).l
        beq   .missil
        bset    #9,d0
        bra   .sem3
.missil:
        bset    d3,(v_toqueArma).l
.sem3:
        movem.l (sp)+,d1-d3
        bsr.w   AtualizaMira
.grava:
        move.w  d0,(v_pad1).l
        rts

; Move a mira (P2) e marca o quadro. A0 = objeto do jogador.
AtualizaMira:
        movem.l d0-d4/a1,-(sp)
        bsr     PrendeMira
        movea.l POS_HELI(a0),a1
        tst.w   8(a1)                       ; no chão: mira fica à frente do helicóptero
        bne   .voando
        move.l  $C(a1),d1
        jsr     (VetorDirecao).l            ; d2 = dx (escala 256), d3 = dy (escala 128)
        asr.l   #2,d2                       ; 64 px à frente (32 na vertical)
        asr.l   #2,d3
        move.w  (a1),d0
        sub.w   (v_camX).l,d0
        add.w   d2,d0
        move.w  d0,(v_miraX).l
        move.w  4(a1),d0
        sub.w   (v_camY).l,d0
        add.w   d3,d0
        move.w  d0,(v_miraY).l
        clr.w   (v_mov).l
        bra   .limites
.voando:
        move.b  (v_p2pad).l,d0
        andi.w  #$000F,d0
        bne   .anda
        clr.w   (v_mov).l
        bra   .limites
.anda:
        addq.w  #1,(v_mov).l
        move.w  (v_mov).l,d1                ; velocidade = 1 + quadros/8, até 4 px
        lsr.w   #3,d1
        addq.w  #1,d1
        cmpi.w  #4,d1
        bls   .vel
        moveq   #4,d1
.vel:
        btst    #0,d0
        beq   .n0
        sub.w   d1,(v_miraY).l
.n0:    btst    #1,d0
        beq   .n1
        add.w   d1,(v_miraY).l
.n1:    btst    #2,d0
        beq   .n2
        sub.w   d1,(v_miraX).l
.n2:    btst    #3,d0
        beq   .limites
        add.w   d1,(v_miraX).l
.limites:
        bsr     LimitaMira
        move.l  (v_quadros).l,(v_miraQuadro).l
        movem.l (sp)+,d0-d4/a1
        rts

; A mira fica parada sobre o mapa: desconta o que a câmera andou desde a última vez. Se
; o ponto sairia da tela, a borda a leva junto. Pode ser chamada quantas vezes for preciso
; no mesmo quadro. Salto grande da câmera (helicóptero novo, começo da fase) não conta.
MIRA_SALTO      equ 64
PrendeMira:
        movem.l d0-d4,-(sp)
        move.w  (v_camX).l,d3
        move.w  (v_camY).l,d4
        move.w  d3,d0
        sub.w   (v_miraCamX).l,d0
        move.w  d4,d1
        sub.w   (v_miraCamY).l,d1
        move.w  d3,(v_miraCamX).l
        move.w  d4,(v_miraCamY).l
        move.w  d0,d2
        addi.w  #MIRA_SALTO,d2
        cmpi.w  #MIRA_SALTO*2,d2
        bhi     .fim
        move.w  d1,d2
        addi.w  #MIRA_SALTO,d2
        cmpi.w  #MIRA_SALTO*2,d2
        bhi     .fim
        sub.w   d0,(v_miraX).l
        sub.w   d1,(v_miraY).l
        bsr     LimitaMira
.fim:   movem.l (sp)+,d0-d4
        rts

; Mantém a mira dentro da tela. Muda d0-d2.
LimitaMira:
        moveq   #8-MIRA_B,d1                ; X em [8-MIRA_B, largura+MIRA_B-8]
        move.w  #TELA_L+MIRA_B-8,d2
        move.w  (v_miraX).l,d0
        bsr     Limita
        move.w  d0,(v_miraX).l
        moveq   #8,d1
        move.w  #TELA_A-8,d2                ; Y em [8, altura-8]
        move.w  (v_miraY).l,d0
        bsr     Limita
        move.w  d0,(v_miraY).l
        rts

; d0 limitado a [d1, d2]
Limita:
        cmp.w   d1,d0
        bge   .min
        move.w  d1,d0
.min:   cmp.w   d2,d0
        ble   .max
        move.w  d2,d0
.max:   rts

; DisparaArma ($F8E0). No 2P o alvo é o ponto do chão sob a mira: sem auto-mira,
; sem limite de alcance; o jogo calcula velocidade e tempo de voo para o tiro
; acabar exatamente ali (mesmo caminho do alvo travado original, $F966).
AlvoMira:
        tst.b   (v_2p).l                    ; caminho rápido do 1P
        beq     .original
        bsr.w   Modo2PVoo
        beq     .original
        bsr     PrendeMira
        lea     (v_alvo).l,a5
        move.w  (v_camX).l,d0
        add.w   (v_miraX).l,d0
        move.w  d0,(a5)
        clr.w   2(a5)
        clr.w   6(a5)
        move.l  d1,-(sp)
        move.w  (v_camY).l,d1               ; d1 = Y da mira no mundo, sem altura
        add.w   (v_miraY).l,d1
        bsr     AlturaSobMira               ; d0 = altura do ponto que a mira mostra
        move.w  d1,4(a5)                    ; na tela Y_tela = Y - Z - câmera, então
        add.w   d0,4(a5)                    ; Y = câmera + mira + altura
        move.w  d0,8(a5)                    ; Z do alvo = altura do terreno
        move.w  #1,10(a5)                   ; (8,a5).l != 0 vira a "trava"
        move.l  (sp)+,d1
        move.b  #1,(v_tiroMira).l
        movea.l a5,a6
        jsr     (MedeAlvo).l                ; d2/d3 = dx/dy, d4/d5 = ângulos, d6 = distância
        jmp     ($F966).l
.original:
        movea.l 8(a3),a5
        cmpa.l  #0,a5
        jmp     ($F8EA).l                   ; beq $F91A (flags do cmpa)

; DisparaArma ($F9D0). Com a trava (8,A3) ligada, a criação do projétil ($F3BC)
; não soma a velocidade do helicóptero e calcula a queda para chegar à altura do
; alvo no fim do voo (caminho do alvo travado do jogo). A trava do P2 vale 1, não
; é ponteiro: desliga logo depois, antes que alguém a use como objeto.
FimDisparo:
        jsr     ($F3BC).l                   ; cria o projétil: A5 = objeto, A6 = posição
        tst.b   (v_tiroMira).l
        beq     .sai
        clr.b   (v_tiroMira).l
        clr.l   8(a3)
        cmpa.l  #v_alvo,a5                  ; A5 intacto = não havia objeto livre
        beq     .sai
        cmpa.l  $34(a5),a3
        bne     .sai
        bsr     CorrigeLancador
.sai:
        movem.l (sp)+,d0-d7/a1-a2/a4-a6
        jmp     ($F9D8).l

; O projétil nasce no lançador (fora do centro do helicóptero e em alturas que
; variam), e o voo termina quando a altura chega a 0. Refaz a velocidade a partir
; do ponto real de nascimento para X, Y e altura chegarem juntos ao alvo em N
; passos (N = duração/8, o mesmo ritmo do jogo). A6 = posição do projétil:
; +0 X.w, +4 Y.w, +8 Z.w, +$10 duração, +$18/+$1C/+$20 velocidade X/Y/Z 16.16.
CorrigeLancador:
        movem.l d0-d2/a2,-(sp)
        lea     (v_alvo).l,a2
        move.w  $10(a6),d2
        asr.w   #3,d2                       ; N passos
        ble     .fim
        ext.l   d2
        move.w  (a2),d0                     ; X: alvo - nascimento
        sub.w   (a6),d0
        bsr     .vel
        move.l  d0,$18(a6)
        move.w  4(a2),d0                    ; Y
        sub.w   4(a6),d0
        bsr     .vel
        move.l  d0,$1C(a6)
        moveq   #0,d0                       ; Z: do nascimento até a altura do terreno no
        move.w  8(a6),d0                    ; alvo em N passos, arredondando a descida
        sub.w   8(a2),d0                    ; para cima (senão chega ao chão um passo
        ble     .zsobe                      ; depois e passa do alvo)
        asl.l   #8,d0
        add.l   d2,d0
        subq.l  #1,d0
        divu.w  d2,d0
        andi.l  #$FFFF,d0
        asl.l   #8,d0
        neg.l   d0
        bra     .z0
.zsobe: neg.w   d0                          ; terreno acima do lançador (raro)
        bsr     .vel
.z0:    move.l  d0,$20(a6)
.fim:
        movem.l (sp)+,d0-d2/a2
        rts
; d0.w = distância em px -> d0.l = velocidade 16.16 por passo (distância/N)
.vel:
        ext.l   d0
        asl.l   #8,d0
        divs.w  d2,d0
        ext.l   d0
        asl.l   #8,d0
        rts

; d0.w = altura do ponto do chão que aparece sob a mira. d1 = Y da mira no mundo
; sem altura; (a5) = X. Sem o bit 7 de $FF1056 o jogo não recalcula o terreno sob
; o projétil durante o voo: ele explode na altura herdada do ponto de onde saiu,
; e é essa que vale. Com o bit 7, procura h = altura(X, Y_tela + h) (o terreno
; tem degraus: plataformas, mar), preferindo a superfície mais alta.
AlturaSobMira:
        movem.l d2-d3,-(sp)
        btst    #7,(v_demo+0).l
        bne     .terreno
        movea.l ($FF49B4).l,a6              ; objeto controlado (o helicóptero)
        move.b  $2F(a6),d0
        ext.w   d0
        cmpi.w  #-128,d0
        bne     .fim
        moveq   #0,d0
        bra     .fim
.terreno:
        move.w  d1,4(a5)
        bsr     AlturaAlvo                  ; h1 = altura(Y_tela)
        move.w  d0,d2
        move.w  d1,4(a5)
        add.w   d2,4(a5)
        bmi     .fim                        ; fora do mapa (borda de cima): fica h1
        bsr     AlturaAlvo                  ; altura(Y_tela + h1)
        cmp.w   d2,d0
        beq     .fim                        ; h1 é consistente
        move.w  d0,d3                       ; h2
        move.w  d1,4(a5)
        add.w   d3,4(a5)
        bmi     .usa2fora
        bsr     AlturaAlvo                  ; altura(Y_tela + h2)
        cmp.w   d3,d0
        bne     .maior
        cmp.w   d2,d3                       ; h2 consistente; se h1 também é candidato, o maior
        bge     .usa3
.maior: move.w  d2,d0                       ; sem consistência: a superfície mais alta
        cmp.w   d3,d0
        bge     .fim
.usa3:  move.w  d3,d0
        bra     .fim
.usa2fora:
        move.w  d2,d0
.fim:   movem.l (sp)+,d2-d3
        rts

; d0.w = altura do terreno em v_alvo (X, Y), pela rotina do jogo $CE40 (a mesma que
; grava +$2F nos objetos). $80 = água/sem chão: o projétil explode ao chegar a 0.
AlturaAlvo:
        movem.l d3-d7/a0/a2/a4,-(sp)
        lea     (v_alvo).l,a2
        lea     (v_alturaBuf-$2F).l,a0
        jsr     ($CE40).l
        movem.l (sp)+,d3-d7/a0/a2/a4
        move.b  (v_alturaBuf).l,d0
        ext.w   d0
        cmpi.w  #-128,d0
        bne     .ok
        moveq   #0,d0
.ok:    rts

; MontaSprites ($6DB0): fim original + mira na entrada 0 da tabela (desenhada
; primeiro, então nunca some no limite de sprites por linha).
FimSprites:
        subi.w  #1,(v_numSprites).l
        beq   .vazia
        move.b  #0,-5(a3)
        ifndef  SEM_WIDE
        bsr.w   WideSprites
        endif
.vazia:
        tst.b   (v_2p).l                    ; caminho rápido do 1P
        beq     .fim
        bsr.w   Modo2P
        beq   .fim
        movem.l d0-d2/a0-a1,-(sp)
        move.l  (v_quadros).l,d0
        sub.l   (v_miraQuadro).l,d0
        cmpi.l  #8,d0                       ; mira só aparece em voo (atualizada há até 8
                                            ; quadros: tolera os quadros em que o jogo atrasa)
        bhi   .sai
        bsr     PrendeMira                  ; a câmera já andou neste quadro
        lea     (v_SAT).l,a0
        move.w  (v_numSprites).l,d0
        beq   .sozinha
        cmpi.w  #80,d0
        bhs   .cheia
        move.w  d0,d1                       ; antiga entrada 0 vai para a vaga d0
        lsl.w   #3,d1
        lea     (a0,d1.w),a1
        move.l  (a0),(a1)
        move.l  4(a0),4(a1)
        move.b  d0,d2                       ; mira -> antiga entrada 0 -> resto
        addq.w  #1,(v_numSprites).l
        bra   .escreve
.cheia:
        move.b  3(a0),d2                    ; tabela cheia: a mira toma a entrada 0
        bra   .escreve
.sozinha:
        moveq   #0,d2
        move.w  #1,(v_numSprites).l
.escreve:
        move.w  (v_miraY).l,d1
        addi.w  #128-7,d1
        move.w  d1,(a0)
        move.b  #$05,2(a0)                  ; 2x2 tiles
        move.b  d2,3(a0)
        move.w  #ATTR_MIRA,4(a0)
        move.w  (v_miraX).l,d1
        addi.w  #128-7,d1
        move.w  d1,6(a0)
        move.l  #MiraTiles,d0               ; tiles da mira (64 palavras) a cada quadro
        move.l  #$40000000|VRAM_MIRA,d1
        moveq   #64,d2
        jsr     (FilaDMA).l
.sai:
        movem.l (sp)+,d0-d2/a0-a1
.fim:
        rts

; Zera um plano de 64x32 células. d0 = comando de escrita na VRAM.
LimpaPlano:
        move    sr,-(sp)
        move    #$2700,sr
        move.w  #$8F02,($C00004).l
        move.l  d0,($C00004).l
        move.w  #64*32-1,d1
.z:     move.w  #0,($C00000).l
        dbra    d1,.z
        move    (sp)+,sr
        rts

; ------------------------------------------------------------------ fases a pé
; Laço de campanhas ($702E, D1 = campanha*4, A1 = tabela). No 2P, campanha a pé
; conta como cumprida: avança antes do briefing (vale também para senha).
PulaAPe:
        bsr     Modo2P
        beq     .carrega
.testa:
        move.w  (v_campanhaAtual).l,d0
        lea     (CampanhasAPe).l,a2
.procura:
        move.b  (a2)+,d2
        bmi     .carrega                    ; não é a pé
        cmp.b   d0,d2
        bne     .procura
        addq.w  #1,(v_campanhaAtual).l      ; pula
        addq.l  #4,d1
        cmp.l   #$28,d1
        blt     .testa
        jmp     ($74A4).l                   ; acabou (mesmo destino do jogo)
.carrega:
        bsr     SalvaInicio                 ; venceu a fase anterior ou começou o jogo
        move.b  #1,(v_inicio).l
        clr.b   (v_salvar).l
        movea.l (a1,d1.w),a2
        tst.b   (v_plus).l
        beq     .desc
        btst    #0,(v_demo).l
        bne     .desc
        cmp.l   #$28,d1                     ; campanha com NEW+: o descritor novo
        bhs     .desc
        lea     (NP_BASE).l,a0
        move.l  (a0,d1.w),d0
        beq     .desc
        movea.l d0,a2
.desc:  move.l  a2,($FF4542).l
        tst.b   (v_carrega).l
        bne     .semBriefing
        jmp     ($7038).l
.semBriefing:                               ; CONTINUE: como $7038, pulando as cenas
        movem.l d1/a1,-(sp)
        moveq   #1,d1
        jsr     ($72C).l
        cmpi.b  #2,(v_carrega).l
        bne     .vai
        clr.b   (v_carrega).l
.vai:   move.w  #4,($FF470A).l              ; fora do menu (as cenas é que mudariam isto)
        jmp     ($70B2).l

; Campanhas que começam com o soldado (tipo $2E): Main Rig, Alcatraz, Casino.
CampanhasAPe:
        dc.b    2, 5, 8, $FF

        align   2

; ------------------------------------------------------------------ diagnóstico
; Os vetores de exceção do jogo valem $FFFFFFFF: um erro de endereço, instrução
; ilegal etc. para a CPU sem deixar rastro. Aqui cada vetor livre cai num
; stub que grava o número do vetor e mostra uma tela com vetor, PC, SR,
; endereço do acesso (erros 2 e 3), registradores, estado do jogo e o topo da
; pilha. Só roda quando o jogo já morreu (1P e 2P).
DIAG_VEC        equ $FFFFFF00       ; número do vetor (byte)
DIAG_REGS       equ $FFFF0000       ; d0-d7, a0-a6, sp (16 longs)
DIAG_PILHA      equ $FFFFFE00
G_P             equ 17              ; tiles da fonte (1-16 = 0-F)
G_X             equ 18
G_S             equ 19
G_R             equ 20
G_H             equ 21
G_T             equ 22

DiagStubs:
__n     set     0
        rept    64
        move.b  #__n,(DIAG_VEC).w
        bra.w   Diag
__n     set     __n+1
        endm

Diag:
        move    #$2700,sr
        movem.l d0-d7/a0-a6,(DIAG_REGS).l
        move.l  sp,(DIAG_REGS+60).l
        lea     (DIAG_PILHA).l,sp
        ; som: solta as notas do FM, para o Z80 e cala o PSG
        move.w  #$100,($A11100).l
        move.w  #$100,($A11200).l
        move.w  #$7FFF,d0
.z80:   btst    #0,($A11100).l
        dbeq    d0,.z80
        lea     ($A04000).l,a0
        lea     DiagTeclas(pc),a1
        moveq   #5,d1
.fm:    bsr     .ym
        move.b  #$28,(a0)
        bsr     .ym
        move.b  (a1)+,1(a0)
        dbra    d1,.fm
        move.w  #0,($A11200).l
        lea     ($C00011).l,a1
        move.b  #$9F,(a1)
        move.b  #$BF,(a1)
        move.b  #$DF,(a1)
        move.b  #$FF,(a1)
        ; VDP do zero: fonte própria, plano A em $C000, 40 colunas
        lea     ($C00000).l,a4
        lea     ($C00004).l,a5
.dma:   move.w  (a5),d0
        btst    #1,d0
        bne     .dma
        lea     DiagVdp(pc),a0
        moveq   #12,d0
.reg:   move.w  (a0)+,(a5)
        dbra    d0,.reg
        move.l  #$40000000,(a5)
        move.w  #$7FFF,d0
.limpa: move.w  #0,(a4)
        dbra    d0,.limpa
        move.l  #$40000010,(a5)
        move.l  #0,(a4)
        move.l  #$C0000000,(a5)
        move.w  #$0000,(a4)
        move.w  #$0EEE,(a4)
        move.l  #$40200000,(a5)             ; VRAM $0020 = tile 1
        lea     DiagFonte,a0
        move.w  #704/2-1,d0
.fonte: move.w  (a0)+,(a4)
        dbra    d0,.fonte
        ; quadro da exceção: erros 2/3 têm 14 bytes (acesso, IR, SR, PC)
        movea.l (DIAG_REGS+60).l,a6
        moveq   #0,d5                       ; endereço do acesso
        moveq   #0,d6
        move.b  (DIAG_VEC).w,d6
        cmpi.b  #3,d6
        bhi     .curto
        move.l  2(a6),d5
        move.w  8(a6),d6                    ; SR
        move.l  10(a6),d7                   ; PC
        bra     .tela
.curto: move.w  (a6),d6
        move.l  2(a6),d7
.tela:  moveq   #1,d0                       ; CRASH vv
        moveq   #2,d1
        bsr     DPos
        lea     TxCrash(pc),a0
        bsr     DTxt
        moveq   #0,d2
        move.b  (DIAG_VEC).w,d2
        moveq   #2,d3
        bsr     DHex
        moveq   #3,d0                       ; PC pppppppp  SR ssss  AD aaaaaaaa
        bsr     DPos
        lea     TxPC(pc),a0
        bsr     DTxt
        move.l  d7,d2
        moveq   #8,d3
        bsr     DHex
        lea     TxSR(pc),a0
        bsr     DTxt
        move.l  d6,d2
        moveq   #4,d3
        bsr     DHex
        lea     TxAD(pc),a0
        bsr     DTxt
        move.l  d5,d2
        moveq   #8,d3
        bsr     DHex
        lea     (DIAG_REGS).l,a1            ; D0-D7 e A0-A7
        lea     (DIAG_REGS+32).l,a2
        moveq   #0,d4
.regs:  moveq   #5,d0
        add.w   d4,d0
        moveq   #2,d1
        bsr     DPos
        move.w  #14,(a4)                    ; D
        move.w  d4,d2
        addq.w  #1,d2
        move.w  d2,(a4)
        move.w  #0,(a4)
        move.l  (a1)+,d2
        moveq   #8,d3
        bsr     DHex
        move.l  #0,(a4)
        move.w  #0,(a4)
        move.w  #11,(a4)                    ; A
        move.w  d4,d2
        addq.w  #1,d2
        move.w  d2,(a4)
        move.w  #0,(a4)
        move.l  (a2)+,d2
        moveq   #8,d3
        bsr     DHex
        addq.w  #1,d4
        cmpi.w  #8,d4
        blo     .regs
        moveq   #14,d0                      ; ST estado tipo 2p campanha
        moveq   #2,d1
        bsr     DPos
        lea     TxST(pc),a0
        bsr     DTxt
        move.w  ($FF12FC).l,d2
        moveq   #4,d3
        bsr     DHex
        move.w  #0,(a4)
        move.w  ($FF1328).l,d2
        bsr     DHex
        move.w  #0,(a4)
        move.b  (v_2p).l,d2
        moveq   #2,d3
        bsr     DHex
        move.w  #0,(a4)
        move.w  ($FF10C2).l,d2
        moveq   #4,d3
        bsr     DHex
        moveq   #16,d4                      ; pilha: 10 linhas de 3 longs
.pilha: move.w  d4,d0
        moveq   #2,d1
        bsr     DPos
        move.l  a6,d2
        moveq   #6,d3
        bsr     DHex
        moveq   #2,d1
.pl:    move.w  #0,(a4)
        move.l  (a6)+,d2
        moveq   #8,d3
        bsr     DHex
        dbra    d1,.pl
        addq.w  #1,d4
        cmpi.w  #26,d4
        blo     .pilha
.fim:   bra     .fim
.ym:    move.w  #$FF,d0
.ymw:   btst    #7,(a0)
        dbeq    d0,.ymw
        rts

; d0 = linha, d1 = coluna: posiciona a escrita no plano A ($C000)
DPos:   movem.l d0-d1,-(sp)
        andi.l  #$3F,d0
        lsl.w   #7,d0
        add.w   d1,d1
        add.w   d1,d0
        swap    d0
        ori.l   #$40000003,d0
        move.l  d0,(a5)
        movem.l (sp)+,d0-d1
        rts

; d2 = valor, d3 = dígitos (1-8)
DHex:   movem.l d2-d4,-(sp)
        moveq   #8,d4
        sub.w   d3,d4
        lsl.w   #2,d4
        rol.l   d4,d2
        subq.w  #1,d3
.dig:   rol.l   #4,d2
        move.w  d2,d4
        andi.w  #$F,d4
        addq.w  #1,d4
        move.w  d4,(a4)
        dbra    d3,.dig
        movem.l (sp)+,d2-d4
        rts

; a0 = tiles (byte cada, 0 = espaço) até $FF
DTxt:   move.l  d4,-(sp)
.c:     moveq   #0,d4
        move.b  (a0)+,d4
        cmpi.b  #$FF,d4
        beq     .f
        move.w  d4,(a4)
        bra     .c
.f:     move.l  (sp)+,d4
        rts

DiagVdp:   dc.w $8004,$8144,$8230,$8407,$8578,$8700,$8B00,$8C81,$8D3F,$8F02,$9001,$9100,$9200
DiagTeclas: dc.b 0,1,2,4,5,6
TxCrash:   dc.b 13,G_R,11,G_S,G_H,0,$FF               ; "CRASH "
TxPC:      dc.b G_P,13,0,$FF                           ; "PC "
TxSR:      dc.b 0,0,G_S,G_R,0,$FF                      ; "  SR "
TxAD:      dc.b 0,0,11,14,0,$FF                        ; "  AD "
TxST:      dc.b G_S,G_T,0,$FF                          ; "ST "
        align   2
DiagFonte:
        binclude "diag_fonte.bin"

        align   128                         ; DMA não pode cruzar bloco de 128 KiB
MiraTiles:
        binclude "mira.bin"

        fimnovo

; vetores livres (eram $FFFFFFFF) -> stubs do diagnóstico. Ficam de fora: 0-1
; (pilha e reset), 24-32 (interrupções; o 32 tem código em $80) e 60 ($0F0,
; compensação da soma de 32 bits).
        remendo $08, 22*4
__n     set     2
        rept    22
        dc.l    DiagStubs+__n*10
__n     set     __n+1
        endm
        fimremendo
        remendo $84, 27*4
__n     set     33
        rept    27
        dc.l    DiagStubs+__n*10
__n     set     __n+1
        endm
        fimremendo
        remendo $F4, 3*4
__n     set     61
        rept    3
        dc.l    DiagStubs+__n*10
__n     set     __n+1
        endm
        fimremendo

        include "newplus.asm"
        include "save.asm"
        include "menu.asm"
        include "abertura.asm"
        include "recursos.asm"

; Widescreen. "mdpatch ... -D SEM_WIDE=1" monta sem ele (usado pelo teste_1p).
        ifndef  SEM_WIDE
        include "wide.asm"
        endif
