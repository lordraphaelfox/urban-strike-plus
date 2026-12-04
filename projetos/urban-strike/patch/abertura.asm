; Urban Strike - abertura: PLUS ao lado de STRIKE e "MOD BY" no rodapé.
; A abertura é um roteiro ($911E4) tocado por $493C; $FF05AA conta os passos (1 por
; quadro do laço). N de URBAN entra no passo 549 e os créditos, no 609.

AB_ROTEIRO      equ $911E4
AB_CARGA        equ 553             ; tiles: 8 por passo
AB_PLUS         equ 572             ; 4 cores, uma a cada 8 passos, como em STRIKE
AB_CREDITO      equ 609
AB_SPR          equ 60              ; entradas 60 a 67 da tabela de sprites (o jogo usa até 23)

        hook    $4D92, AberturaPasso, 8     ; bsr $43EA / bsr $42FC
        hook    $40FC, AberturaSprites, 6   ; movea.l $FF067E,a1

        novo
AberturaPasso:
        jsr     ($43EA).l
        jsr     ($42FC).l
        cmpi.l  #AB_ROTEIRO,($FF0408).l
        bne     .fora
        movem.l d0-d2/a0-a1,-(sp)
        move.l  ($FF05AA).l,d0
        subi.l  #AB_CARGA,d0
        bmi     .fim
        cmpi.l  #AB_CREDITO-AB_CARGA,d0
        bhi     .fim
        lea     ($C00004).l,a1
        move    sr,-(sp)
        move    #$2700,sr
        move.w  #$8F02,(a1)
        cmpi.w  #AB_BLOCOS,d0
        blo     .tiles
        cmpi.w  #AB_PLUS-AB_CARGA,d0
        beq     .mapa
        cmpi.w  #AB_PLUS+8-AB_CARGA,d0
        beq     .cor1
        cmpi.w  #AB_PLUS+16-AB_CARGA,d0
        beq     .cor2
        cmpi.w  #AB_PLUS+24-AB_CARGA,d0
        beq     .cor3
        cmpi.w  #AB_CREDITO-1-AB_CARGA,d0
        beq     .texto
.sai:   move    (sp)+,sr
.fim:   movem.l (sp)+,d0-d2/a0-a1
.fora:  rts

.tiles: lsl.w   #8,d0                       ; 8 tiles = 256 bytes
        lea     (AbTiles).l,a0
        adda.w  d0,a0
        moveq   #0,d1
        move.w  #AB_TILE*32,d1
        add.w   d0,d1
        lsl.l   #2,d1                       ; endereço -> comando do VDP
        lsr.w   #2,d1
        ori.w   #$4000,d1
        swap    d1
        move.l  d1,(a1)
        moveq   #63,d2
.t:     move.l  (a0)+,-4(a1)
        dbf     d2,.t
        bra     .sai

.mapa:  lea     (AbMapa).l,a0
        move.w  #AB_CELULAS-1,d2
.m:     move.l  (a0)+,(a1)
        move.w  (a0)+,-4(a1)
        dbf     d2,.m
        lea     (AbCores).l,a0
        bra     .cor
.cor1:  lea     (AbCores+6).l,a0
        bra     .cor
.cor2:  lea     (AbCores+12).l,a0
        bra     .cor
.cor3:  lea     (AbCores+18).l,a0
.cor:   move.l  #$C0020000,(a1)             ; cores 1, 2 e 4 da paleta 0
        move.l  (a0),-4(a1)
        move.l  #$C0080000,(a1)
        move.w  4(a0),-4(a1)
        move.l  (a0),($FF4714).l            ; cópia usada para escurecer a tela na saída
        move.w  4(a0),($FF471A).l
        bra     .sai

.texto: move.l  #$40000000|(($400+AB_SPR*8)<<16),(a1)
        move.w  #AB_TEXTO|$8000,d1
        move.w  #128+AB_TEXTOX,d2
        move.w  #$0C00|(AB_SPR+1),d0        ; 4x1 tiles, elo com o próximo
.s:     move.w  #128+212,-4(a1)
        cmpi.w  #$0C00|(AB_SPR+8),d0
        bne     .elo
        move.w  #$0C00,d0
.elo:   move.w  d0,-4(a1)
        move.w  d1,-4(a1)
        move.w  d2,-4(a1)
        addq.w  #4,d1
        addi.w  #32,d2
        addq.w  #1,d0
        cmpi.w  #$0C01,d0
        bne     .s
        bra     .sai

; Tabela de sprites da abertura pronta em $FF0208 (a5 = fim): emenda os do texto.
AberturaSprites:
        movea.l ($FF067E).l,a1
        cmpi.l  #AB_ROTEIRO,($FF0408).l
        bne     .fim
        cmpi.l  #AB_CREDITO,($FF05AA).l
        blo     .fim
        move.b  #AB_SPR,-5(a5)
.fim:   rts

;               claro meio  escuro (0BGR)
AbCores:
        dc.w    $0204,$0202,$0002
        dc.w    $0228,$0006,$0004
        dc.w    $022A,$0008,$0004
        dc.w    $022E,$000A,$0006
        include "abertura.inc"
        align   2
AbTiles:
        binclude "abertura.bin"
        fimnovo
