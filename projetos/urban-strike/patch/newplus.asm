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
NP_POR_VOLTA    equ 80              ; a tabela NP_C_VOLTA é múltipla disto; v_npVez = bloco da vez
NP_CADENCIA     equ 32              ; reforço dos destroços: sai um a cada tantas voltas do laço (potência de 2)
NP_ATE          equ 3               ; vencer antes desta campanha segue; ao chegar nela, volta ao menu

        hookjmp $B1B0, NpCria, 6            ; cria objeto do slot: move.l a0,-(sp) / move.l a2,-(sp) / movea.l (a2),a0

        hookjmp $F136, NpMorte, 10          ; efeito de uma reserva: bsr $EFE8 / movea.l a5,a2 / beq $F1DA

        hookjmp $B7C4, NpDano, 6            ; dano no objeto: sub.w d0,$2C(a5) / move.l a5,-(sp)
        hook    $AE48, NpVidaDef, 6         ; objeto novo: move.w 4(a3),$2C(a4) (vida da definição)
        hook    $B1FA, NpVidaSlot, 6        ; objeto do slot: move.w $C(a2),$2C(a1) (vida guardada)
        hookjmp $B372, NpAtiva, 8           ; gatilho ativa unidade: move.b 8(a5),d0 / andi.b #$70,d0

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

; Soldado que morreria sem animação (reserva ocupada e sem memória para uma avulsa) fica
; indestrutível até vagar: no NEW+ o tiro passa sem efeito. a5 = objeto, d0 = dano.
NpDano: cmp.w   $2C(a5),d0
        blt     .aplica                     ; não mata
        cmpi.w  #$7FFF,d0
        beq     .aplica                     ; morte forçada pelo jogo
        bsr     NpJogo
        bne     .aplica
        movem.l a0/a4,-(sp)
        movea.l 8(a5),a0                    ; slot
        btst    #3,8(a0)
        beq     .sim
        movea.l (a0),a4
        movea.l (a4),a4
        movea.l $32(a4),a4                  ; efeito de morte
        cmpa.l  #0,a4
        beq     .sim
        cmpi.l  #$FF4F48,(a4)
        bne     .sim
        tst.l   ($FF4F48).l
        bne     .sim
        cmpi.l  #NP_MORTE_HEAP,($FF4986).l
        bhs     .sim
        movem.l (sp)+,a0/a4
        ifdef   NP_DANO_LOG
        addq.w  #1,($FFFFFF16).w            ; e em $FFFF16 os que passaram sem efeito
        endif
        jmp     ($B7D4).l                   ; passa sem efeito
.sim:   movem.l (sp)+,a0/a4
.aplica:
        ifdef   NP_DANO_LOG                 ; -D NP_DANO_LOG=1: conta em $FFFF14 os tiros letais que passam
        cmp.w   $2C(a5),d0
        blt     .naoLetal
        addq.w  #1,($FFFFFF14).w
.naoLetal:
        endif
        sub.w   d0,$2C(a5)
        move.l  a5,-(sp)
        jmp     ($B7CA).l

; Z = NEW+ em jogo (o descritor da fase é um dos dele). Não muda registrador nenhum.
NpJogo: move.l  d0,-(sp)
        move.l  ($FF4542).l,d0
        cmpi.l  #NP_BASE,d0
        blo     .nao
        cmpi.l  #NP_FIM,d0
        bhs     .nao
        movem.l (sp)+,d0
        ori     #4,ccr
        rts
.nao:   movem.l (sp)+,d0
        andi    #$FB,ccr
        rts

; Barco e helicóptero da Baja com a vida do barco da Hawaii: a tabela NP_C_VIDA do descritor
; (definição.l, vida.w, até 0) é o teto da vida de quem vira objeto. d0 = definição, a0 = objeto.
NpLimita:
        bsr     NpJogo
        bne     .fim
        movem.l d1/a1,-(sp)
        movea.l ($FF4542).l,a1
        movea.l NP_C_VIDA(a1),a1
.prox:  move.l  (a1)+,d1
        beq     .sai
        cmp.l   d0,d1
        beq     .achou
        addq.l  #2,a1
        bra     .prox
.achou: move.w  (a1),d1
        cmp.w   $2C(a0),d1
        bge     .sai
        move.w  d1,$2C(a0)
.sai:   movem.l (sp)+,d1/a1
.fim:   rts

NpVidaDef:
        move.w  4(a3),$2C(a4)
        movem.l d0/a0,-(sp)
        move.l  a3,d0
        movea.l a4,a0
        bsr     NpLimita
        movem.l (sp)+,d0/a0
        rts

NpVidaSlot:
        move.w  $C(a2),$2C(a1)
        movem.l d0/a0,-(sp)
        movea.l (a2),a0                     ; registro -> definição
        move.l  (a0),d0
        movea.l a1,a0
        bsr     NpLimita
        move.w  $2C(a1),d0                  ; a morte se decide pela vida do slot ($B5E6):
        cmp.w   $C(a2),d0                   ; sem o teto nela, o objeto chega a 0, ignora os
        bge     .ok                         ; tiros ($B7BC) e o slot fica com o resto (imortal)
        move.w  d0,$C(a2)
.ok:    movem.l (sp)+,d0/a0
        rts

; Gatilho "ativa unidade" (ação 02, $B372). A5 = slot; só D0 pode mudar. No NEW+, o soldado novo
; dormente (reforço de prédio e companheiro de reforço original) não aparece na hora: fica com o bit 2
; do byte 8 do slot (o jogo não usa) e NpVolta solta um a cada NP_CADENCIA voltas. Sem efeito: o jogo não
; tem animação de surgir, e efeito de outra fase mostra tiles que não estão carregados (soldado gigante).
NpAtiva:
        bsr     NpJogo
        bne     NpAtivaJa
        move.b  8(a5),d0
        andi.b  #$78,d0
        cmpi.b  #$40,d0                     ; existe, inativo, vivo
        bne     NpAtivaJa
        btst    #7,9(a5)                    ; móvel (helicóptero, barco): na hora
        bne     NpAtivaJa
        move.l  a1,-(sp)
        movea.l ($FF4542).l,a1
        move.l  (a5),d0                     ; registro
        cmp.l   NP_C_REG_NOVOS(a1),d0
        blo     .orig
        cmp.l   NP_C_REG_FIM(a1),d0
        bhs     .orig
        movea.l (sp)+,a1
        bset    #2,8(a5)
        rts
.orig:  movea.l (sp)+,a1
NpAtivaJa:
        move.b  8(a5),d0
        andi.b  #$70,d0
        jmp     ($B37A).l

; Uma vez por volta (de NpVolta, registradores já salvos): solta o primeiro da fila. Perto da câmera,
; só se ele aparece (memória e tiles de sprite); senão volta para a fila, ou ficaria invisível até a
; câmera sair dali. Longe, só é ativado: NpVolta cria o objeto quando ele chegar perto.
NpSolta:
        move.w  ($FF12C2).l,d0
        andi.w  #NP_CADENCIA-1,d0
        bne     .fim
        movea.l ($FF4542).l,a1
        movea.l NP_C_ESPERA(a1),a1
        move.w  (a1)+,d3
        bra     .conta
.um:    movea.w (a1)+,a5
        btst    #2,8(a5)
        bne     .achou
.conta: dbf     d3,.um
.fim:   rts
.achou: moveq   #0,d4                       ; 1 = perto da câmera
        movea.l (a5),a0                     ; registro
        bsr     NpDist
        cmpi.w  #NP_CRIA_X,d0
        bhi     .solta
        cmpi.w  #NP_CRIA_Y,d1
        bhi     .solta
        cmpi.l  #NP_HEAP,($FF4986).l
        blo     .fim                        ; espera memória
        moveq   #1,d4
.solta: bclr    #2,8(a5)
        move.l  a5,d0                       ; o jogo usa endereços de 24 bits nos slots
        andi.l  #$FFFFFF,d0
        movea.l d0,a5
        bsr     NpAtivaJa
        tst.l   4(a5)                       ; virou objeto?
        bne     .fim
        tst.b   d4
        beq     .fim
        bclr    #3,8(a5)                    ; perto e não apareceu (sem tiles): de volta à fila
        bset    #2,8(a5)
        rts

; A2 = slot. Recusa quem está longe e, se falta memória, os novos (NpVolta tenta depois).
NpCria: move.l  a0,-(sp)
        move.l  a2,-(sp)
        movea.l (a2),a0
        bsr     NpJogo
        bne     .cria
        movea.l ($FF4542).l,a1              ; cabeçalho do descritor (a1 é saída: livre aqui)
        cmpa.l  NP_C_REG_INI(a1),a0
        blo     .cria
        cmpa.l  NP_C_REG_FIM(a1),a0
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
.heap:  cmpa.l  NP_C_REG_NOVOS(a1),a0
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
        bsr     NpSolta
        move.w  (v_camX).l,d3
        addi.w  #TELA_L/2,d3
        move.w  (v_camY).l,d4
        addi.w  #TELA_A/2,d4
        movea.l ($FF4542).l,a3
        move.w  NP_C_BLOCOS(a3),d6
        moveq   #0,d7
        move.b  (v_npVez).l,d7              ; blocos que faltam nesta passada
        bne     .bloco
        move.w  d6,d7
.bloco: subq.w  #1,d7
        cmp.w   d6,d7
        blo     .ok
        moveq   #0,d7
.ok:    move.b  d7,(v_npVez).l
        mulu.w  #NP_POR_VOLTA*6,d7
        movea.l NP_C_VOLTA(a3),a3           ; slot.w (estendido com sinal), X.w, Y.w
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
