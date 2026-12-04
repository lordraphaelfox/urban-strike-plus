; Urban Strike - widescreen (400 px) para o núcleo Genesis Plus GX Wide.
; Incluído pelo main.asm. Não depende do modo 2P: pode ir para outro projeto
; com o mesmo motor trocando só os endereços.
;
; O núcleo desenha WIDE_B pixels a mais de cada lado dos 320 do H40. O plano tem
; 512 px; o jogo mantém nele uma janela do mapa com origem em +$18/+$1A da
; estrutura da câmera ($FF1382 e $FF132A) e só anda com ela quando a câmera sai
; de [janela, janela+192]. Aqui a câmera fica em [janela+40, janela+152], com
; terreno já desenhado dos dois lados.

WIDE_B          equ 40              ; múltiplo de 8 (400 px = padrão do núcleo, 10 colunas)

        hook    $9430, WideLimites, 12      ; move.l $14(a0),$34(a1) / subi.w #$141,$36(a1)
        hook    $9442, WideInicio, 8        ; move.w d2,$4A(a1) / move.w d3,$48(a1)
        hook    $8FA0, WideFaixa, 12        ; move.l $1C(a1),$3C(a1) / subi.w #$140,$3E(a1)
        hook    $8F38, WideAlvo, 6          ; movea.l #$FF4694,a2

        remendo $95E6, 4                    ; andi.w #-8,d2 (8F46 já alinha em 8)
        subi.w  #WIDE_B,d2
        fimremendo
        remendo $95FE, 4                    ; addi.w #-$B8,d2
        addi.w  #-($B8-WIDE_B),d2
        fimremendo

; Barra de mensagem ("DANGER ZONE!"), camada de janela. O jogo liga a janela à
; direita da coluna 40 (reg. 17 = $94), que na tela larga vira uma faixa vertical
; de 32 px. Com 0 vale só o reg. 18 (da linha 200 para baixo). O núcleo desenha
; 42 células da janela (x = 32 a 367): a barra ganha 2 e o texto é recentrado.
        remendo $10AA, 8                    ; move.w #$9194,(VDP_CTRL).l
        move.w  #$9100,($C00004).l
        fimremendo
        remendo $10D4, 2                    ; moveq #$25,d0 (miolo da barra)
        moveq   #$27,d0
        fimremendo
        remendo $1130, 2                    ; moveq #$28,d3 (largura para centrar o texto)
        moveq   #$2A,d3
        fimremendo

; Objetos são desenhados até 64 px fora dos 320 originais; a 400 px isso deixava
; sprites grandes surgirem já dentro da tela. Margem em X: 64 -> 64+WIDE_M.
WIDE_M          equ 24
        remendo $9482, 4                    ; subi.w #$40,(a2)+  (plano A, início da fase)
        subi.w  #$40+WIDE_M,(a2)+
        fimremendo
        remendo $948E, 4                    ; addi.w #$180,(a2)
        addi.w  #$180+WIDE_M,(a2)
        fimremendo
        remendo $94A4, 4                    ; idem, plano B ($FF13C2)
        subi.w  #$40+WIDE_M,(a2)+
        fimremendo
        remendo $94B0, 4
        addi.w  #$180+WIDE_M,(a2)
        fimremendo
        remendo $95B0, 4                    ; idem, a cada movimento da câmera
        subi.w  #$40+WIDE_M,(a2)+
        fimremendo
        remendo $95BC, 4
        addi.w  #$180+WIDE_M,(a2)
        fimremendo
        hookjmp $F6A8, WideTiroInimigo, 10  ; btst #2,$20(a0) / beq $F874

; Título: o "U" de URBAN é pré-desenhado fora da tela, na coluna 41, que a tela
; larga mostra. Vai para a 46.
        remendo $91258, 2                   ; dc.w $29 (roteiro da abertura)
        dc.w    46
        fimremendo

; Tela de status (pausa): as laterais mostrariam a cor de fundo (verde); faixa preta.
        hook    $38C0, WideStatus, 6        ; move.l #$60000003,d2

        novo

; Cobre as colunas fora dos 320 px com um tile preto opaco no plano A (cor 5 da
; paleta 0 é preta nessa tela em todas as campanhas). Usa o último tile da área
; da mira, refeito a cada quadro em voo. Chamada com interrupções desligadas.
WIDE_TILE       equ $BFE0
WideStatus:
        movem.l d0-d2/a0,-(sp)
        lea     ($C00004).l,a0
        move.w  #$8F02,(a0)
        move.l  #$40000002|((WIDE_TILE&$3FFF)<<16),(a0)
        moveq   #7,d0
.tile:  move.l  #$55555555,-4(a0)
        dbf     d0,.tile
        move.l  #$40500003,d1               ; plano A, linha 0, coluna 40
        moveq   #27,d0
.linha: move.l  d1,(a0)
        bsr.s   .cinco
        move.l  d1,d2
        addi.l  #(59-40)*2<<16,d2
        move.l  d2,(a0)
        bsr.s   .cinco
        addi.l  #$800000,d1
        dbf     d0,.linha
        movem.l (sp)+,d0-d2/a0
        move.l  #$60000003,d2
        rts
.cinco: move.l  #($8000|WIDE_TILE/32)<<16|($8000|WIDE_TILE/32),-4(a0)
        move.l  #($8000|WIDE_TILE/32)<<16|($8000|WIDE_TILE/32),-4(a0)
        move.w  #$8000|WIDE_TILE/32,-4(a0)
        rts

; Inimigo só atira se estiver a até 64 px dos 320 originais, como no jogo
; original (a margem maior acima é só para desenhar).
WideTiroInimigo:
        btst    #2,$20(a0)
        beq     .nao
        movem.l d0/a1,-(sp)
        movea.l $22(a0),a1
        move.w  (a1),d0
        sub.w   ($FF13CC).l,d0              ; X na tela (câmera X)
        addi.w  #$40,d0
        cmpi.w  #$40+$180,d0                ; sem sinal: -64..384
        movem.l (sp)+,d0/a1                 ; não mexe nas flags
        bhi     .nao
        jmp     ($F6B2).l
.nao:
        jmp     ($F874).l

; Sprite com X = 0 esconde os seguintes na mesma linha (máscara do VDP). Com
; objetos desenhados mais longe da tela isso aconteceria mais: troca por 1.
; Chamada no fim de MontaSprites; preserva tudo.
WideSprites:
        movem.l d0/a0,-(sp)
        move.w  (v_numSprites).l,d0
        beq     .fim
        lea     (v_SAT+6).l,a0
        subq.w  #1,d0
.laco:  tst.w   (a0)
        beq     .troca
        cmpi.w  #$200,(a0)                  ; no núcleo normal $200 vale 0
        bne     .ok
.troca: addq.w  #1,(a0)
.ok:    addq.l  #8,a0
        dbf     d0,.laco
.fim:   movem.l (sp)+,d0/a0
        rts

; Limites da câmera no mapa: 40 px para dentro de cada lado.
WideLimites:
        move.l  $14(a0),$34(a1)
        subi.w  #$141+WIDE_B,$36(a1)
        addi.w  #WIDE_B,$32(a1)
        rts

; Começo da fase: a janela começa 40 px à esquerda da câmera.
WideInicio:
        move.w  d2,$4A(a1)
        move.w  d3,$48(a1)
        subi.w  #WIDE_B,d2
        rts

; Faixa em que a câmera anda sem redesenhar colunas.
WideFaixa:
        move.l  $1C(a1),$3C(a1)
        subi.w  #$140+WIDE_B,$3E(a1)
        addi.w  #WIDE_B,$3A(a1)
        rts

; Alvo da câmera (segue o jogador): mesmos limites de WideLimites.
WideAlvo:
        movea.l #$FF4694,a2
        addi.w  #WIDE_B,2(a2)
        subi.w  #$141+WIDE_B,6(a2)
        rts

        fimnovo
