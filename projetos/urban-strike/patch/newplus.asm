; Urban Strike - NEW+: a campanha com mais inimigos. Incluído pelo main.asm.
; Ver NOTAS.md, "NEW+". Os dados vêm de gerar_newplus.py (newplus.bin, em NP_BASE).
;
; Os inimigos parados, originais e novos, só existem como objetos perto da câmera. É o
; mesmo que o jogo faz com os pedaços do mapa, num raio menor: a vida fica no slot e quem
; morreu não volta. Assim cabem muito mais inimigos no mapa.

        include "newplus.inc"

NP_HEAP         equ 2304/32         ; novos não nascem com menos que isto livre ($FF4986)
NP_CRIA_X       equ 265             ; distância do centro da tela
NP_CRIA_Y       equ 175
NP_TIRA_X       equ 285
NP_TIRA_Y       equ 190
NP_VE_X         equ 215             ; dentro disto estaria à vista (400 px no widescreen)
NP_VE_Y         equ 135
NP_POR_VOLTA    equ 80              ; a tabela NP_VOLTA é múltipla disto; v_npVez = bloco da vez

        hookjmp $B1B0, NpCria, 6            ; cria objeto do slot: move.l a0,-(sp) / move.l a2,-(sp) / movea.l (a2),a0

        hookjmp $F136, NpMorte, 10          ; efeito de uma reserva: bsr $EFE8 / movea.l a5,a2 / beq $F1DA

        novo

; O jogo reserva uma só animação de morte de soldado comum; quem morre enquanto ela está em
; uso some sem animação. No NEW+ isso é frequente: cria uma avulsa, como já é a do soldado M.
NP_MORTE_HEAP   equ 1024/32         ; memória que tem de estar livre
NpMorte:
        jsr     ($EFE8).l
        movea.l a5,a2
        beq     .vazia
        jmp     ($F140).l
.vazia: cmpa.l  #$FF4F48,a6
        bne     .nao
        bsr     NpJogo
        bne     .nao
        cmpi.l  #NP_MORTE_HEAP,($FF4986).l
        blo     .nao
        movea.l #$19D516,a1                 ; o mesmo objeto da reserva (tabela em $1A2956)
        jmp     ($F160).l
.nao:   jmp     ($F1DA).l

; Z = NEW+ em jogo (o descritor da fase é o dele).
NpJogo: cmpi.l  #NP_BASE,($FF4542).l
        rts

; A2 = slot. Recusa quem está longe e, se falta memória, os novos (NpVolta tenta depois).
NpCria: move.l  a0,-(sp)
        move.l  a2,-(sp)
        movea.l (a2),a0
        cmpa.l  #NP_REG_INI,a0
        blo     .cria
        cmpa.l  #NP_REG_FIM,a0
        bhs     .cria
        btst    #7,9(a2)                    ; móvel: não depende da distância
        bne     .heap
        movem.l d0-d1,-(sp)
        bsr     NpDist
        cmpi.w  #NP_CRIA_X,d0
        bhi     .longe
        cmpi.w  #NP_CRIA_Y,d1
        bhi     .longe
        movem.l (sp)+,d0-d1
.heap:  cmpa.l  #NP_REG_NOVOS,a0
        blo     .cria
        cmpi.l  #NP_HEAP,($FF4986).l
        bhs     .cria
.nao:   suba.l  a1,a1
        jmp     ($B29C).l                   ; como na falta de memória: Z, A1 = 0
.longe: movem.l (sp)+,d0-d1
        bra     .nao
.cria:  jmp     ($B1B6).l

; A0 = registro. D0.w/D1.w = distância X/Y ao centro da tela.
NpDist: move.w  $E(a0),d0
        sub.w   (v_camX).l,d0
        subi.w  #TELA_L/2,d0
        bpl     .x
        neg.w   d0
.x:     move.w  $C(a0),d1
        sub.w   (v_camY).l,d1
        subi.w  #TELA_A/2,d1
        bpl     .y
        neg.w   d1
.y:     rts

; Uma vez por volta do laço principal: olha NP_POR_VOLTA inimigos, tira os que ficaram
; longe e cria, fora da vista, os que estão chegando.
NpVolta:
        bsr     NpJogo
        bne     .fim
        tst.l   ($FF49B4).l
        beq     .fim
        movem.l d0-d7/a0-a6,-(sp)
        ifdef   NP_TESTE                    ; -D NP_TESTE=1: destrói a estrutura do slot em $FFFF10
        move.l  ($FFFFFF10).w,d0
        beq     .semTeste
        clr.l   ($FFFFFF10).w
        movea.l d0,a5
        jsr     ($A89E).l
.semTeste:
        endif
        move.w  (v_camX).l,d3
        addi.w  #TELA_L/2,d3
        move.w  (v_camY).l,d4
        addi.w  #TELA_A/2,d4
        moveq   #0,d7
        move.b  (v_npVez).l,d7              ; blocos que faltam nesta passada
        bne     .bloco
        moveq   #NP_QTD/NP_POR_VOLTA,d7
.bloco: subq.w  #1,d7
        cmpi.w  #NP_QTD/NP_POR_VOLTA,d7
        blo     .ok
        moveq   #0,d7
.ok:    move.b  d7,(v_npVez).l
        mulu.w  #NP_POR_VOLTA*6,d7
        lea     (NP_VOLTA).l,a3             ; slot.w (estendido com sinal), X.w, Y.w
        adda.l  d7,a3
        moveq   #NP_POR_VOLTA-1,d5
.um:    movea.w (a3)+,a2
        move.w  (a3)+,d0
        sub.w   d3,d0
        bpl     .x
        neg.w   d0
.x:     move.w  (a3)+,d1
        sub.w   d4,d1
        bpl     .y
        neg.w   d1
.y:     move.l  4(a2),d2
        beq     .falta
        cmpi.w  #NP_TIRA_X,d0
        bhi     .tira
        cmpi.w  #NP_TIRA_Y,d1
        bls     .prox
.tira:  btst    #4,8(a2)                    ; morrendo: o jogo cuida
        bne     .prox
        movea.l d2,a0                       ; como em $B9B4-$BA4E
        btst    #7,$20(a0)
        bne     .prox
        bset    #3,$20(a0)
        bra     .prox
.falta: cmpi.w  #NP_CRIA_X,d0
        bhi     .prox
        cmpi.w  #NP_CRIA_Y,d1
        bhi     .prox
        cmpi.w  #NP_VE_X,d0
        bhi     .cria
        cmpi.w  #NP_VE_Y,d1
        bls     .prox
.cria:  move.b  8(a2),d0                    ; existe, ativa, viva
        andi.b  #$78,d0
        cmpi.b  #$48,d0
        bne     .prox
        movem.l d3-d7/a3,-(sp)
        move.l  a2,d0                       ; o jogo usa endereços de 24 bits nos slots
        andi.l  #$FFFFFF,d0
        movea.l d0,a2
        jsr     ($B2B8).l                   ; só se o pedaço está carregado
        movem.l (sp)+,d3-d7/a3
.prox:  dbf     d5,.um
        movem.l (sp)+,d0-d7/a0-a6
.fim:   rts


; Antes de salvar: zera a memória livre do heap. Inimigos indo e vindo deixam lixo nela, e o
; pouso não caberia na SRAM. $FF48C2: um bit por bloco de 32 bytes, 1 = livre, do mais alto.
NpZeraLivre:
        bsr     NpJogo
        bne     .sai
        movem.l d0-d3/a0-a1,-(sp)
        movea.l ($FF55D6).l,a0
        lea     ($FF48C2).l,a1
        move.l  ($FF4982).l,d0
        subq.w  #1,d0
        moveq   #0,d3
.long:  move.l  (a1)+,d1
        moveq   #31,d2
.bit:   add.l   d1,d1
        bcc     .usado
        rept    8
        move.l  d3,(a0)+
        endm
        dbf     d2,.bit
        bra     .prox
.usado: lea     32(a0),a0
        dbf     d2,.bit
.prox:  dbf     d0,.long
        movem.l (sp)+,d0-d3/a0-a1
.sai:   rts

; Cada slot de unidade começa com o ponteiro do registro, que a ROM já diz qual é: sai da RAM
; enquanto ela é comprimida (os slots ficam quase iguais) e volta depois.
NpTiraPonteiros:
        bsr     NpJogo
        bne     NpPtrFim
        movem.l d0-d2/a0-a3,-(sp)
        moveq   #0,d2
        bra     NpPtr
NpPoePonteiros:
        bsr     NpJogo
        bne     NpPtrFim
        movem.l d0-d2/a0-a3,-(sp)
        moveq   #-1,d2
NpPtr:  movea.l ($FF4542).l,a0
        move.w  (a0),d0                     ; pedaços
        subq.w  #1,d0
        movea.l $46(a0),a0
.ped:   move.l  (a0)+,d1
        beq     .prox
        movea.l d1,a1
        move.w  (a1)+,d1
        subq.w  #1,d1
.uni:   movea.l (a1)+,a2
        movea.l 8(a2),a3
        clr.l   (a3)
        tst.w   d2
        beq     .p
        move.l  a2,(a3)
.p:     dbf     d1,.uni
.prox:  dbf     d0,.ped
        movea.l ($FF4542).l,a0              ; estruturas: +C = registro, +8 = ele ou perto
        move.w  (a0),d0
        subq.w  #1,d0
        movea.l $42(a0),a0
.pedE:  move.l  (a0)+,d1
        beq     .proxE
        movea.l d1,a1
        move.w  (a1)+,d1
        subq.w  #1,d1
.est:   movea.l (a1)+,a2
        movea.l $1E(a2),a3
        tst.w   d2
        beq     .tira
        move.l  a2,$C(a3)
        move.l  a2,d2
        add.l   d2,8(a3)
        moveq   #-1,d2
        bra     .q
.tira:  clr.l   $C(a3)
        move.l  a2,d2
        sub.l   d2,8(a3)
        moveq   #0,d2
.q:     dbf     d1,.est
.proxE: dbf     d0,.pedE
        movem.l (sp)+,d0-d2/a0-a3
NpPtrFim:
        rts

; ------------------------------------------------------------------ o "+" na tela
TILE_MAIS       equ TILE_MIRA-1             ; faixa livre da VRAM no menu

; Célula(s) do "+" no plano A. d0.w = atributos, d1.w = coluna*2+linha*128.
MaisPequeno:
        movem.l d0-d2/a0,-(sp)
        moveq   #0,d2
        bra     Mais
MaisGrande:
        movem.l d0-d2/a0,-(sp)
        moveq   #1,d2
Mais:   move    sr,-(sp)
        move    #$2700,sr
        move.w  #$8F02,($C00004).l
        move.l  #$40000002|((TILE_MAIS*32-$8000)<<16),($C00004).l
        lea     (MaisTiles).l,a0
        swap    d2
        move.w  #5*16-1,d2
.t:     move.w  (a0)+,($C00000).l
        dbf     d2,.t
        ori.w   #TILE_MAIS,d0
        swap    d1
        clr.w   d1
        ori.l   #$40000003,d1
        move.l  d1,($C00004).l
        swap    d2
        tst.w   d2
        bne     .grande
        move.w  d0,($C00000).l
        bra     .fim
.grande:
        addq.w  #1,d0
        move.w  d0,($C00000).l
        addq.w  #1,d0
        move.w  d0,($C00000).l
        addi.l  #$800000,d1
        move.l  d1,($C00004).l
        addq.w  #1,d0
        move.w  d0,($C00000).l
        addq.w  #1,d0
        move.w  d0,($C00000).l
.fim:   move    (sp)+,sr
        movem.l (sp)+,d0-d2/a0
        rts

; Tiles do sinal de mais, que a fonte do jogo não tem: pequeno e grande (2x2).
MaisTiles:
        dc.l    $00666600,$00677600,$66677666,$67777776
        dc.l    $67777776,$66677666,$00677600,$00666600
        dc.l    $00000000,$00000000,$00000033,$00000044
        dc.l    $00000044,$00000055,$00555555,$00555555
        dc.l    $00000000,$00000000,$30000000,$40000000
        dc.l    $40000000,$50000000,$55555000,$55555000
        dc.l    $00333333,$00444444,$00000011,$00000011
        dc.l    $00000022,$00000033,$00000000,$00000000
        dc.l    $33333000,$44444000,$10000000,$10000000
        dc.l    $20000000,$30000000,$00000000,$00000000

        fimnovo

__np_volta      set *
        org     NP_BASE
        binclude "newplus.bin"
        org     __np_volta
