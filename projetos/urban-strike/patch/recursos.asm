; Urban Strike - munição e combustível do helicóptero no NEW+. Incluído pelo main.asm.
; O NEW fica como o original: metralhadora 1000, Hydra 60, Hellfire 9.

COMB_VEZES      equ 3                       ; no NEW+ gasta uma vez a cada tantas do original

        hook    $5B44, Combustivel, 12      ; move.w ($FF105E).l,d0 / sub.w d0,($FF10D6).l
        hook    $ECCE, MunEnche, 6          ; $ECBA: move.w 6(a3),$12(a2), uma por arma
        hook    $ECE4, MunEnche, 6
        hook    $ECFA, MunEnche, 6
        hook    $EFA6, MunCria, 6           ; arma nova: move.w 6(a2),$12(a1)

        novo

; Chamada a cada 256 quadros ($FF12C0 = contador). O jogo testa as flags na volta.
Combustivel:
        bsr     NpJogo
        bne     .gasta
        move.l  ($FF12C0).l,d0
        lsr.l   #8,d0
        divu.w  #COMB_VEZES,d0
        swap    d0
        tst.w   d0
        bne     .nao
.gasta: move.w  ($FF105E).l,d0
        sub.w   d0,($FF10D6).l
        rts
.nao:   tst.w   ($FF10D6).l
        rts

; A3 = definição da arma do jogador, A2 = arma.
MunEnche:
        move.l  d0,-(sp)
        move.l  a3,d0
        bsr     MunMaxima
        move.w  d0,$12(a2)
        move.l  (sp)+,d0
        rts

; A2 = definição, A1 = arma, A4 = entrada na lista de armas da unidade. Outras unidades usam
; as mesmas definições: só mudam as dos dois helicópteros do jogador ($1A0998-$1A0C42).
MunCria:
        move.w  6(a2),$12(a1)
        cmpa.l  #$1A0998,a4
        blo     .fim
        cmpa.l  #$1A0C42,a4
        bhi     .fim
        move.l  d0,-(sp)
        move.l  a2,d0
        bsr     MunMaxima
        move.w  d0,$12(a1)
        move.l  (sp)+,d0
.fim:   rts

; D0 = definição -> D0.w = munição máxima.
MunMaxima:
        move.l  a0,-(sp)
        bsr     NpJogo
        bne     .orig
        lea     (MunPlus).l,a0
.proc:  tst.l   (a0)
        beq     .orig
        cmp.l   (a0)+,d0
        beq     .achou
        addq.l  #2,a0
        bra     .proc
.achou: move.w  (a0),d0
        movea.l (sp)+,a0
        rts
.orig:  movea.l d0,a0
        move.w  6(a0),d0
        movea.l (sp)+,a0
        rts

MunPlus:
        dc.l    $1A3814                     ; metralhadora do Comanche
        dc.w    999
        dc.l    $1A3840                     ; metralhadora do outro helicóptero da Hawaii
        dc.w    999
        dc.l    $1A3898                     ; Hydra
        dc.w    60*3
        dc.l    $1A38C4                     ; Hellfire
        dc.w    9*2
        dc.l    0

        fimnovo
