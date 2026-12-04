; Urban Strike - menu principal, sala do copiloto e tela dos slots. Incluído pelo
; main.asm. Ver NOTAS.md, "Menu".
;
; A passa por NEW, NEW+ (v_menuPlus) e CONTINUE (v_menuCont); START abre os slots; B abre a sala do copiloto,
; onde escolher o Steve liga o modo de 2 jogadores e qualquer outro desliga.

PLANO_A         equ $40000003       ; VRAM $C000 (texto do menu)
PLANO_B         equ $60000003       ; VRAM $E000 (imagem de fundo do menu)
IMG_MENU        equ $1C9A0C         ; imagem de fundo do menu ($1FAE)
OCIOSO_MAX      equ 1800            ; 30 s parado nos slots: volta ao menu (demonstração)
STEVE           equ 8               ; cursor da sala; $FF10A4 só vale 8 dentro dela
SALA_TILES      equ 1007            ; tiles da sala; os do Steve vêm depois

        hook    $1F40, MarcaTela, 8         ; MenuPrincipal: move.w #1,($FF470A).l (entrada)
        hookjmp $1FFC, MenuHook, 10         ; movem.l .../movea.l #$7CA2C,a2
        hook    $201C, TextoModo, 10        ; movea.l #$7C950,a0 / movea.l (a0,d1.w),a2
        hook    $2034, NomeCopiloto, 10     ; movea.l #$7D6D2,a0 / movea.l (a0,d1.w),a2
        hookjmp $211A, IniciaJogo, 12       ; START: tst.l ($FF045C).l / blt / bra $218A
        hookjmp $212E, BotaoA, 8            ; A: move.w #$55,d0 / bsr $7CDC (senha)
        hookjmp $71F0, CopilotoPerdido, 8   ; início da fase: beq $71F8 / bsr $21CE

        hookjmp $1B28, EntraSala, 8         ; bsr $83B8 / bsr $1A82
        hookjmp $1A82, DesenhaSala, 8       ; move.b ($FF10A4).l,d1 / ext.w d1
        hookjmp $1B84, NavegaSala, 8        ; btst #2,d0 / beq $1BA4
        hookjmp $1BCC, ConfirmaSala, 12     ; move.b ($FF10A4).l,d1 / btst d1,($FF10A5).l
        hookjmp $3092, Habilidades, 10      ; ext.w d0 / asl.w #1,d0 / movea.l #$7CE72,a0

        remendo $1E3ECE, 2                  ; VRAM da sala: reserva também os tiles do Steve
        dc.w    (SALA_TILES+STEVE_TILES)*32
        fimremendo
        hook    $3D46, SemSenha, 10         ; vitória: movea.l #$FF1094,a2 / bsr $FD4

        novo

MarcaTela:
        bsr     GaranteVars
        bsr     IniciaVolateis
        move.b  (v_modoTela).l,(v_telaPend).l
        bne     .sai                        ; derrota: só a pergunta de onde voltar
        clr.b   (v_carrega).l
        bsr     ValidaSlots
        clr.b   (v_menuPlus).l
        clr.b   (v_menuCont).l              ; com save, CONTINUE já vem marcado
        tst.b   (v_valido).l
        beq     .sai
        move.b  #1,(v_menuCont).l
.sai:   move.w  #1,($FF470A).l
        rts

MenuHook:
        tst.b   (v_telaPend).l
        beq     .menu
        clr.b   (v_telaPend).l
        movem.l d0-d7/a0-a6,-(sp)
        bsr     TelaPerdeu
        movem.l (sp)+,d0-d7/a0-a6
        jmp     ($218A).l
.menu:  movem.l d2-d3/a2-a3,-(sp)
        lea     (TxMenu).l,a2
        jmp     ($2006).l

TextoModo:
        lea     (TxNovo).l,a2
        tst.b   (v_menuCont).l
        bne     .cont
        tst.b   (v_menuPlus).l
        beq     .sai
        lea     (TxPlus).l,a2
        rts
.cont:
        lea     (TxCont).l,a2
.sai:   rts

NomeCopiloto:
        tst.b   (v_menuPlus).l              ; o texto do modo já foi escrito
        beq     .nome
        tst.b   (v_menuCont).l
        bne     .nome
        movem.l d0-d1,-(sp)
        move.w  #$E000,d0
        move.w  #15*2+10*128,d1
        bsr     MaisGrande
        movem.l (sp)+,d0-d1
.nome:
        lea     (TxPlayer2).l,a2
        tst.b   (v_2p).l
        bne     .sai
        movea.l #$7D6D2,a0
        movea.l (a0,d1.w),a2
.sai:   rts

BotaoA: btst    #6,(v_pad1Ant+1).l          ; ainda preso
        bne     .nada
        bclr    #0,(v_menuCont).l           ; CONTINUE -> NEW -> NEW+ -> CONTINUE
        bne     .som
        bchg    #0,(v_menuPlus).l
        beq     .som
        tst.b   (v_valido).l                ; sem save não existe CONTINUE
        beq     .som
        move.b  #1,(v_menuCont).l
.som:   move.w  #$55,d0
        jsr     ($7CDC).l
        jmp     ($1FFC).l
.nada:  jmp     ($206A).l

; START (já solto) no menu.
IniciaJogo:
        tst.l   ($FF045C).l
        bge     .vai
        jmp     ($20FC).l
.vai:   movem.l d0-d7/a0-a6,-(sp)
        bsr     TelaSlots                   ; NE = escolheu
        movem.l (sp)+,d0-d7/a0-a6
        bne     .joga
        jmp     ($1FFC).l
.joga:  jmp     ($218A).l

; Cena da vitória: em vez de escrever a senha, apaga o "PASSWORD" da imagem (plano B,
; linha 22, colunas 25-32) com a célula vazia ao lado.
SemSenha:
        move    sr,-(sp)
        move    #$2700,sr
        move.w  #$8F02,($C00004).l
        move.l  #$2B300003,($C00004).l
        move.w  ($C00000).l,d0
        move.l  #$6B320003,($C00004).l
        moveq   #8-1,d1
.c:     move.w  d0,($C00000).l
        dbf     d1,.c
        move    (sp)+,sr
        rts

; ------------------------------------------------------------- copiloto / 2P
; Copiloto perdido na fase anterior: o jogo obriga a escolher outro ($21CE), e ali o
; Steve não vale. No 2P ele volta a ficar disponível. D0 = copiloto, Z = não perdido.
CopilotoPerdido:
        beq     .ok
        tst.b   (v_2p).l
        bne     .volta
        move.b  #1,(v_semSteve).l
        jsr     ($21CE).l
        clr.b   (v_semSteve).l
        bra     .ok
.volta: bclr    d0,($FF10A5).l
.ok:    jmp     ($71F8).l

; D0 = copiloto. Steve só melhora a cadência (um quarto do intervalo).
Habilidades:
        bsr     Modo2P
        beq     .jogo
        clr.w   ($FF10A6).l
        clr.w   ($FF10A8).l
        move.w  #2,($FF10AA).l
        rts
.jogo:  ext.w   d0
        add.w   d0,d0
        movea.l #$7CE72,a0
        jmp     ($309C).l

; ------------------------------------------------------------ sala do copiloto
; A0/D2 = imagem da sala e plano, como o jogo deixou para $83B8.
EntraSala:
        jsr     ($83B8).l
        moveq   #0,d0                       ; tiles do Steve, depois dos da sala
        move.w  ($FF0698).l,d0
        addi.w  #SALA_TILES,d0
        lsl.l   #5,d0
        movea.l d0,a0
        jsr     ($A348).l                   ; a0 = comando de escrita do VDP
        move    sr,-(sp)
        move    #$2700,sr
        move.w  #$8F02,($C00004).l
        move.l  a0,($C00004).l
        lea     (SteveTiles).l,a0
        move.w  #STEVE_TILES*16-1,d0
.t:     move.w  (a0)+,($C00000).l
        dbf     d0,.t
        move    (sp)+,sr
        tst.b   (v_2p).l
        beq     .des
        move.b  #STEVE,($FF10A4).l
.des:   bsr     DesenhaSala
        jmp     ($1B30).l

DesenhaSala:
        moveq   #0,d3
        move.b  ($FF10A4).l,d3
        lea     (ImgRetrato).l,a0
        cmpi.b  #STEVE,d3
        beq     .ret
        move.w  d3,d0
        lsl.w   #2,d0
        movea.l #$7D712,a0
        movea.l (a0,d0.w),a0
.ret:   moveq   #0,d0
        moveq   #0,d1
        move.l  #PLANO_A,d2
        jsr     ($8272).l
        move.w  d3,d0
        lsl.w   #5,d0
        lea     (ImgFaixas).l,a0
        adda.w  d0,a0
        moveq   #1,d0
        moveq   #10,d1
        jsr     ($8272).l
        cmpi.b  #STEVE,d3
        bne     .jogo
        lea     (TxSteve).l,a2
        tst.b   (v_semSteve).l
        beq     .steve
        lea     (TxSemSteve).l,a2
.steve: jsr     (DesenhaTexto).l
        bra     .fim
.jogo:  move.w  d3,d0
        lsl.w   #2,d0
        movea.l #$7D6F2,a2
        movea.l (a2,d0.w),a2
        move.w  d3,-(sp)
        jsr     (DesenhaTexto).l
        move.w  (sp)+,d3
        bsr     Indisponivel
        beq     .fim
        movea.l #$1EB130,a0                 ; aviso de indisponível, como em $1AF4
        moveq   #$11,d0
        moveq   #7,d1
        move.l  #PLANO_A,d2
        jsr     ($8272).l
.fim:   move.l  #-15,($FF045C).l
        rts

; D3 = cursor. NE = não pode ser escolhido. Em jogo novo todos podem (no original alguns só
; depois de resgatados); na troca forçada do meio da campanha, menos os perdidos.
Indisponivel:
        cmpi.b  #STEVE,d3
        beq     .steve
        tst.b   (v_semSteve).l
        beq     .steve                      ; Z = pode
        btst    d3,($FF10A5).l
        rts
.steve: tst.b   (v_semSteve).l
        rts

; D0 = controle. O Steve fica entre o 1 e o 2, como na sala.
NavegaSala:
        lea     (SalaAnt).l,a0
        btst    #2,d0
        bne     .vai
        lea     (SalaProx).l,a0
        btst    #3,d0
        beq     .nada
.vai:   moveq   #0,d1
        move.b  ($FF10A4).l,d1
        move.b  (a0,d1.w),($FF10A4).l
        bsr     DesenhaSala
.nada:  jmp     ($1B42).l

ConfirmaSala:
        moveq   #0,d3
        move.b  ($FF10A4).l,d3
        bsr     Indisponivel
        beq     .pode
        jmp     ($1BDC).l                   ; som de recusa
.pode:  tst.b   (v_semSteve).l
        bne     .sai                        ; troca forçada no meio da campanha
        clr.b   (v_menuCont).l              ; escolher copiloto é jogo novo
        clr.b   (v_2p).l
        cmpi.b  #STEVE,d3
        bne     .sai
        move.b  #1,(v_2p).l
        clr.b   ($FF10A4).l                 ; o jogo só conhece 0-7
.sai:   jmp     ($1BE6).l

SalaProx:   dc.b 1,8,3,4,5,6,7,0,2
SalaAnt:    dc.b 7,0,8,2,3,4,5,6,1
        align   2

; ------------------------------------------------------------- tela dos slots
; NE = começar (v_carrega, v_novo e o resto prontos); Z = voltar ao menu.
TelaSlots:
        move.l  #PLANO_B,d0
        bsr     LimpaPlano
        move.l  #PLANO_A,d0
        bsr     LimpaPlano
        bsr     PreparaSlots
        clr.w   (v_ocioso).l
        bset    #0,($FF10A0).l              ; fonte grande
        lea     (TxTitNovo).l,a2
        tst.b   (v_menuPlus).l
        beq     .tcont
        lea     (TxTitPlus).l,a2
.tcont: tst.b   (v_menuCont).l
        beq     .tit
        lea     (TxContinua).l,a2
.tit:   jsr     (DesenhaTexto).l
        tst.b   (v_menuCont).l
        bne     .rod
        tst.b   (v_menuPlus).l
        beq     .rod
        move.w  #$C000,d0
        move.w  #27*2+5*128,d1
        bsr     MaisGrande
.rod:
        bclr    #0,($FF10A0).l
        lea     (TxRodape).l,a2
        jsr     (DesenhaTexto).l
.des:   bsr     DesenhaSlots
.laco:  bsr     EsperaTecla                 ; d1 = apertado agora (borda)
        tst.b   d1
        bne     .tecla
        addq.w  #1,(v_ocioso).l
        cmpi.w  #OCIOSO_MAX,(v_ocioso).l
        blo     .laco
        bra     .volta
.tecla: clr.w   (v_ocioso).l
        btst    #7,d1                       ; START
        beq     .outra
        bsr     ConfirmaSlot
        bne     .sai
        bra     .muda                       ; OVERWRITE?
.outra: btst    #4,d1                       ; B
        bne     .cancela
        clr.b   (v_conf).l
        move.b  d1,d2
        andi.b  #$0F,d1
        beq     .des
        andi.b  #$03,d1
        beq     .lado
        bsr     TrocaSlot
        bra     .muda
.lado:  bsr     TrocaOpcao
.muda:  move.w  #$55,d0                     ; som de item do menu
        jsr     ($7CDC).l
        bra     .des
.cancela:
        tst.b   (v_conf).l                  ; B no OVERWRITE? só desiste dele
        beq     .volta
        clr.b   (v_conf).l
        bra     .muda
.volta: clr.b   (v_conf).l
.solta: bsr     EsperaTecla                 ; o B preso abriria a sala do copiloto
        btst    #4,d0
        bne     .solta
        move.l  #PLANO_A,d0
        bsr     LimpaPlano
        movea.l #IMG_MENU,a0                ; os tiles do menu continuam na VRAM
        moveq   #0,d0
        moveq   #0,d1
        move.l  #PLANO_B,d2
        jsr     ($8272).l
        moveq   #0,d0
.sai:   rts

; Cópia do roteiro $7CA2C, com "CAMPAIGN" no lugar de "CAMPAIGN #".
TxMenu: dc.b    2, 8, 4, "URBAN STRIKE", 0
        dc.b    2, 8, 6, "_______________________", 0
        dc.b    0, 5, 8, "A:", 0, 0, 9, 8, "CAMPAIGN", 0
        dc.b    0, 5, $D, "B:", 0, 0, 9, $D, "COPILOT", 0
        dc.b    0, 5, $12, "C:", 0, 0, 9, $12, "OPTIONS", 0, $FF
TxNovo: dc.b    3, 9, 10, "NEW     ", 0, $FF
TxPlus: dc.b    3, 9, 10, "NEW     ", 0, $FF
TxCont: dc.b    3, 9, 10, "CONTINUE", 0, $FF
TxPlayer2:
        dc.b    3, 9, $F, "PLAYER 2", 0, $FF
TxTitNovo:
        dc.b    2, 12, 5, "NEW GAME", 0, $FF
TxTitPlus:
        dc.b    2, 11, 5, "NEW GAME", 0, $FF
TxRodape:
        dc.b    1, 9, $18, "START: OK    B: BACK", 0, $FF
TxtStart:
        dc.b    1, 14, $18, "PRESS START", 0, $FF
TxSteve:                                    ; linhas de 31 colunas, como as outras fichas
        dc.b    3, 9, 1, "Steve: PLAYER 2                ", 0
        dc.b    3, 9, 2, "                               ", 0
        dc.b    3, 9, 4, "Never flew a chopper, but he   ", 0
        dc.b    3, 9, 5, "owns a second controller. Pick ", 0
        dc.b    3, 9, 6, "him for 2 players. On-foot     ", 0
        dc.b    3, 9, 7, "stages will be skipped.        ", 0
        dc.b    3, 9, 8, "                               ", 0, $FF
TxSemSteve:
        dc.b    3, 9, 1, "Steve: PLAYER 2                ", 0
        dc.b    3, 9, 2, "                               ", 0
        dc.b    3, 9, 4, "Only joins in a new game.      ", 0
        dc.b    3, 9, 5, "                               ", 0
        dc.b    3, 9, 6, "                               ", 0
        dc.b    3, 9, 7, "                               ", 0
        dc.b    3, 9, 8, "                               ", 0, $FF
        align   2

; Imagens do jogo: largura, altura, sala ($1E3EA8), compressão 0, dados.
imagem  macro   larg, alt, dados
        dc.w    larg, alt, 0
        dc.l    $1E3EA8
        dc.w    0, alt, larg*2, 0
        dc.l    larg*alt*2, dados, PLANO_A
        dc.w    $8000
        endm
ImgFaixas:
FAIXA   set     0
        rept    9
        imagem  38, 15, SteveMapas+FAIXA*38*15*2
FAIXA   set     FAIXA+1
        endm
ImgRetrato:
        imagem  8, 9, SteveMapas+9*38*15*2
SteveMapas:                                 ; gerar_steve.py
        binclude "steve_mapas.bin"
SteveTiles:
        binclude "steve_tiles.bin"
FimSteveTiles:
STEVE_TILES     equ (FimSteveTiles-SteveTiles)/32
        align   2

        fimnovo
