; Urban Strike - save em SRAM. Incluído pelo main.asm. Ver NOTAS.md, "Save".
;
; Dois saves por slot:
;  - início da fase (o mesmo que a senha guarda: campanha, vidas, pontos, copilotos);
;  - último pouso: a RAM do jogo ($FF0000-$FFFB83) comprimida em LZ4. Para voltar,
;    a fase começa normalmente (carrega VRAM e som), a RAM é trocada na primeira
;    volta do laço principal e o jogo redesenha tudo com a rotina da volta da pausa.
;
; SRAM em $300000: a ROM expandida ocupa $200000, o endereço usual da SRAM.

SNAP_INI        equ $FF0000
SNAP_FIM        equ $FFFB84         ; daqui em diante: RAM do mod e pilha
SR_BASE         equ $300000
SR_MAGICO       equ $55535631       ; "USV1"
SR_ULTIMO       equ SR_BASE+4       ; .b último slot usado
SR_REG          equ SR_BASE+$10     ; 3 registros de 32 bytes
SR_TAB          equ SR_BASE+$800    ; tabela do compressor (rascunho, 2 KiB)
SR_DADOS        equ SR_BASE+$1000   ; 3 áreas de SR_CAP bytes
SR_CAP          equ $5000
MAG_INICIO      equ $5A31
MAG_POUSO       equ $5A32

; registro do slot
R_MAG           equ 0               ; .w
R_JOG           equ 2               ; .b 0 = 1 jogador, 1 = 2
R_COP           equ 3               ; .b copiloto escolhido ($FF10A4)
R_CAMP          equ 4               ; .w campanha (0-9)
R_VIDAS         equ 6               ; .w $FF1028
R_PONTOS        equ 8               ; .l $FF1114
R_COPS          equ $C              ; .b copilotos indisponíveis ($FF10A5)
R_PLUS          equ $D              ; .b 1 = NEW+
R_SOMA          equ $E              ; .w soma das 7 palavras anteriores
R_PMAG          equ $10             ; .w
R_PCAMP         equ $12             ; .w
R_PTAM          equ $14             ; .w bytes comprimidos
R_PSOMA         equ $16             ; .l
R_PVER          equ $1A             ; .w NEW+: versão dos dados (o pouso aponta para eles)

        remendo $1B0, 12                    ; header: SRAM de 64 KiB, 16 bits
        dc.b    "RA",$E0,$20
        dc.l    SR_BASE, SR_BASE+$FFFF
        fimremendo

        hook    $6100, MarcaPouso, 8        ; estado $46: pousado, vai decolar
        hookjmp $5EFE, PousoBase, 8         ; pousou na base com a missão em curso
        ; landing zone sem ninguém para descer: o jogo desistia do pouso
        hookjmp $1079E, ZonaComum, 10       ; move.w ($FF555A).l,d0 / ble $10846
        hookjmp $10664, ZonaB, 10           ; tst.w ($FF5556).l / beq $10846
        hookjmp $106AC, Zona10, 10          ; tst.w ($FF5558).l / beq $10846
        hookjmp $106F4, ZonaTroca, 8        ; troca de aeronave: bset #3,($FF5072).l
        hookjmp $1072E, Zona7, 8            ; move.w #1,($FF1308).l
        hookjmp $5E60, BaseY, 8             ; pouso na base: bset #1,($FF12FB).l
        hook    $1184, MensagemNova, 10     ; barra de mensagem: move.l #-$78,($FF12E4).l
        hook    $6E7A, LacoPrincipal, 8     ; laço principal: bclr #5,($FF12FA).l
        hookjmp $747A, FimCampanha, 12      ; cmpi.w #2,($FF1112).l / bne $702E
        hookjmp $7386, EntradaFase, 8       ; começo da fase: bsr $9FC2 / bra $73A4

        novo

; ------------------------------------------------------------------- ganchos
MarcaPouso:
        move.w  #$46,($FF12FC).l
        move.b  #1,(v_salvar).l
        cmpi.w  #GUINCHO_PARADO,($FF5084).l
        bne     MarcaLugar
        jsr     ($F9F2).l                   ; pouso vazio: guincho volta ao normal
; Só volta a pousar vazio depois de sair de perto daqui.
MarcaLugar:
        move.l  ($FF509E).l,(v_pousoX).l
        move.b  #1,(v_pousou).l
        rts

; Estado $2A com a missão nem ganha nem perdida: o jogo só decola de novo ($59B8).
PousoBase:
        move.l  d4,$C(a0)
        movem.l d0-d7/a0-a6,-(sp)           ; enche tudo, como as caixas do mapa
        move.w  ($FF10E8).l,($FF10D6).l     ; combustível ($FB04)
        jsr     ($1194).l
        movea.l ($FF49B4).l,a1
        jsr     ($ECBA).l                   ; munição ($FB16)
        movea.l ($FF49B4).l,a1              ; blindagem ($FB24)
        move.w  ($FF1060).l,$2C(a1)
        movea.l 8(a1),a1
        move.w  ($FF1060).l,$C(a1)
        movem.l (sp)+,d0-d7/a0-a6
        move.b  #1,(v_salvar).l
        jmp     ($59B8).l

; Pouso vazio. O jogo só chega aqui com o helicóptero parado perto da landing zone.
; Depois de PV_QUADROS parado, pousa como se houvesse passageiros, mas com 0 deles.
; $FF5084 fica num estado que não faz nada: o normal ($E) marcaria o objetivo do
; ponto como cumprido ($10826) e o de procura ($2) estragaria $FF509E na descida.
PV_QUADROS      equ 60
PV_LONGE        equ 128
GUINCHO_PARADO  equ $1084A-$1043E           ; jmp (pc,d1.w) de $1043C: cai no rts
ZonaComum:
        move.w  ($FF555A).l,d0
        ble     PousoVazio
        bsr     QuerPousar
        beq     NaoPousa
        move.w  ($FF555A).l,d0
        jmp     ($107A8).l
ZonaB:  tst.w   ($FF5556).l
        beq     PousoVazio
        bsr     QuerPousar
        beq     NaoPousa
        jmp     ($1066E).l
Zona10: tst.w   ($FF5558).l
        beq     PousoVazio
        bsr     QuerPousar
        beq     NaoPousa
        jmp     ($106B6).l
ZonaTroca:
        bsr     QuerPousar
        beq     NaoPousa
        bset    #3,($FF5072).l
        jmp     ($106FC).l
Zona7:  bsr     QuerPousar
        beq     NaoPousa
        move.w  #1,($FF1308).l
        jmp     ($10736).l
NaoPousa:
        jmp     ($10846).l
BaseY:  bsr     QuerPousar
        beq     .nao
        bset    #1,($FF12FB).l
        jmp     ($5E68).l
.nao:   jmp     ($5AA2).l

; NE = o pouso é com o Y: 6 botões, fora da demonstração e no helicóptero.
PousoComY:
        cmpi.w  #$2E,(v_modoJogo).l
        bne     Seis
        rts

; O jogo pousaria agora. NE = pousar. Com 6 botões espera o Y e mostra o aviso.
QuerPousar:
        bsr     PousoComY
        beq     .sim
        cmpi.w  #$A,($FF12FC).l             ; só voando
        blo     .nao
        cmpi.w  #$22,($FF12FC).l
        bhi     .nao
        btst    #0,(v_pad1).l               ; bit 8 = Y
        bne     .fim
        cmpi.l  #-1000,($FF12E4).l          ; barra escondida
        blt     .mostra
        tst.b   (v_msgPouso).l
        bne     .segura
        tst.l   ($FF1118).l                 ; missão perdida: o jogo repete a mensagem dele sem
        beq     .nao                        ; parar; senão, espera a mensagem de outro acabar
.mostra:
        move.l  d0,-(sp)
        move.l  #TxPouso,d0
        jsr     ($11B8).l
        move.l  (sp)+,d0
        move.b  #1,(v_msgPouso).l
.segura:
        move.l  #-20,($FF12E4).l            ; some logo depois de sair dali
.nao:   ori     #4,ccr
        rts
.sim:   andi    #$FB,ccr
.fim:   rts

MensagemNova:
        clr.b   (v_msgPouso).l
        move.l  #-$78,($FF12E4).l
        rts

PousoVazio:
        cmpi.w  #$A,($FF12FC).l             ; só voando ($A-$22); $26 em diante já é pouso
        blo     .nao
        cmpi.w  #$22,($FF12FC).l
        bhi     .nao
        tst.b   (v_pousou).l
        bne     .nao
        btst    #0,(v_demo).l
        bne     .nao
        tst.l   ($FF1118).l                 ; missão perdida: não salvaria
        bne     .nao
        bsr     PousoComY
        beq     .tempo
        bsr     QuerPousar
        beq     .nao
        bra     .pousa
.tempo: move.w  ($FF2EFA).l,d0
        move.w  d0,d1
        sub.w   (v_pzUlt).l,d1
        move.w  d0,(v_pzUlt).l
        cmpi.w  #12,d1                      ; saiu ou se mexeu: conta de novo
        bls     .conta
        move.w  d0,(v_pzIni).l
.conta: sub.w   (v_pzIni).l,d0
        cmpi.w  #PV_QUADROS,d0
        blo     .nao
.pousa: addq.w  #4,($FF50A0).l              ; como em $107D0-$10804
        clr.w   ($FF131A).l
        clr.l   ($FF5074).l
        bset    #1,($FF12FB).l
        move.w  #GUINCHO_PARADO,($FF5084).l
        move.w  #$32,($FF12FC).l
        moveq   #$E,d0
        jsr     ($54BA).l
        jmp     ($1084A).l
.nao:   jmp     ($10846).l

; Longe do último pouso: pode pousar vazio de novo.
SaiuDoPonto:
        movem.l d0/a0,-(sp)
        movea.l ($FF49B4).l,a0
        movea.l $22(a0),a0
        move.w  (a0),d0
        sub.w   (v_pousoX).l,d0
        bpl     .x
        neg.w   d0
.x:     cmpi.w  #PV_LONGE,d0
        bhi     .saiu
        move.w  4(a0),d0
        sub.w   (v_pousoY).l,d0
        bpl     .y
        neg.w   d0
.y:     cmpi.w  #PV_LONGE,d0
        bls     .fim
.saiu:  clr.b   (v_pousou).l
.fim:   movem.l (sp)+,d0/a0
        rts

; Voltando a um pouso, a fase fica preta até VoltaPouso: sem isto o início dela
; pisca na tela.
EntradaFase:
        cmpi.b  #1,(v_carrega).l
        beq     .preto
        jsr     ($9FC2).l
.preto: jmp     ($73A4).l

; Uma vez por volta do laço principal. O caminho normal só testa um byte de cada.
LacoPrincipal:
        bclr    #5,($FF12FA).l
        tst.b   (v_plus).l
        beq     .norm
        bsr     NpVolta
.norm:  tst.b   (v_pousou).l
        beq     .longe
        bsr     SaiuDoPonto
.longe: tst.b   (v_inicio).l
        bne     .algo
        tst.b   (v_salvar).l
        bne     .algo
        cmpi.b  #1,(v_carrega).l
        beq     .algo
        rts
.algo:  movem.l d0-d7/a0-a6,-(sp)
        cmpi.b  #1,(v_carrega).l
        bne     .grava
        clr.b   (v_carrega).l
        clr.b   (v_inicio).l
        clr.b   (v_salvar).l
        bsr     VoltaPouso
        bra     .fim
.grava: tst.b   (v_inicio).l
        beq     .pouso
        clr.b   (v_pousou).l
        clr.b   (v_inicio).l                ; copiloto já escolhido: refaz o registro
        clr.b   (v_salvar).l
        bsr     SalvaInicio
        bra     .fim
.pouso: clr.b   (v_salvar).l
        bsr     SalvaPouso
.fim:   movem.l (sp)+,d0-d7/a0-a6
        rts

; Fim de campanha. Vitória segue; derrota com pouso salvo pergunta de onde voltar.
; D1 = campanha*4, A1 = tabela de campanhas.
FimCampanha:
        cmpi.w  #2,($FF1112).l
        bne     .perdeu
        tst.b   (v_plus).l
        beq     .segue
        btst    #0,(v_demo).l
        bne     .segue
        move.w  (v_campanhaAtual).l,d0      ; a próxima (no 2P, pulando a pé)
        addq.w  #1,d0
        bsr     Modo2P
        beq     .prox
        lea     (CampanhasAPe).l,a0
.aPe:   move.b  (a0)+,d2
        bmi     .prox
        cmp.b   d0,d2
        bne     .aPe
        addq.w  #1,d0
.prox:  cmpi.w  #NP_ATE,d0                ; só na fronteira: dali em diante o jogo segue
        beq     .venceuPlus
.segue: jmp     ($7486).l
; O NEW+ por enquanto vai até a Main Rig: volta ao menu, e o slot fica no início da seguinte.
.venceuPlus:
        move.l  ($FF10E4).l,($FF1114).l     ; pontos, como em $7486
        move.w  d0,(v_campanhaAtual).l
        bsr     SalvaInicio
        bsr     Registro
        clr.w   R_PMAG(a0)
        move    #$2700,sr                   ; desfaz $6FF4
        move.l  (sp)+,($FF2F02).l
        move    (sp)+,sr
        jmp     ($6FB8).l
.perdeu:
        btst    #0,(v_demo).l
        bne     .repete
        movem.l d0-d7/a0-a6,-(sp)
        bsr     ValidaSlots
        moveq   #4,d0
        add.b   (v_slot).l,d0
        btst    d0,(v_valido).l
        beq     .sem
        move.l  #$FF55DE,($FF55D6).l        ; como em $6FB8, antes do menu
        move.l  #$FFFB56,($FF55DA).l
        jsr     ($A4CC).l
        jsr     ($A5BE).l
        move.b  #1,(v_modoTela).l
        jsr     (MenuPrincipal).l
        clr.b   (v_modoTela).l
        move.b  #0,($FF46EE).l              ; como em $6FE4, depois do menu
        bset    #0,($FF12FA).l
.sem:   movem.l (sp)+,d0-d7/a0-a6
.repete:
        jmp     ($702E).l

; -------------------------------------------------------------------- slots
; a0 = registro do slot v_slot
Registro:
        moveq   #0,d0
        move.b  (v_slot).l,d0
RegistroD0:
        lsl.w   #5,d0
        lea     (SR_REG).l,a0
        adda.w  d0,a0
        rts

; a1 = dados comprimidos do slot d0
DadosD0:
        mulu.w  #SR_CAP,d0
        lea     (SR_DADOS).l,a1
        adda.l  d0,a1
        rts

; d0.w = soma do registro de início em a0
SomaInicio:
        movem.l d1/a0,-(sp)
        move.w  #$A5A5,d0
        moveq   #6,d1
.s:     add.w   (a0)+,d0
        rol.w   #1,d0
        dbf     d1,.s
        movem.l (sp)+,d1/a0
        rts

; d0.l = soma de d1.w bytes em a1
SomaDados:
        movem.l d1/a1,-(sp)
        moveq   #1,d0
        addq.w  #3,d1
        lsr.w   #2,d1
        subq.w  #1,d1
.s:     add.l   (a1)+,d0
        rol.l   #1,d0
        dbf     d1,.s
        movem.l (sp)+,d1/a1
        rts

; v_valido: bits 0-2 = slot com início de fase, 4-6 = com pouso. Nada da SRAM é
; usado sem passar por aqui (SRAM vazia ou estragada = slot vazio).
ValidaSlots:
        movem.l d0-d4/a0-a1,-(sp)
        clr.b   (v_valido).l
        cmpi.l  #SR_MAGICO,(SR_BASE).l
        bne     .fim
        moveq   #0,d4
.slot:  move.w  d4,d0
        bsr     RegistroD0
        cmpi.w  #MAG_INICIO,R_MAG(a0)
        bne     .prox
        cmpi.w  #9,R_CAMP(a0)
        bhi     .prox
        bsr     SomaInicio
        cmp.w   R_SOMA(a0),d0
        bne     .prox
        bset    d4,(v_valido).l
        cmpi.w  #MAG_POUSO,R_PMAG(a0)
        bne     .prox
        move.w  R_PCAMP(a0),d0
        cmp.w   R_CAMP(a0),d0
        bne     .prox
        move.w  R_PTAM(a0),d1
        beq     .prox
        cmpi.w  #SR_CAP,d1
        bhi     .prox
        move.w  d4,d0
        bsr     DadosD0
        bsr     SomaDados
        cmp.l   R_PSOMA(a0),d0
        bne     .prox
        tst.b   R_PLUS(a0)
        beq     .pouso
        cmpi.w  #NP_VERSAO,R_PVER(a0)
        bne     .prox
.pouso:
        moveq   #4,d0
        add.w   d4,d0
        bset    d0,(v_valido).l
.prox:  addq.w  #1,d4
        cmpi.w  #3,d4
        blo     .slot
.fim:   movem.l (sp)+,d0-d4/a0-a1
        rts

; Início da fase. Jogo novo ou campanha diferente invalida o pouso guardado.
SalvaInicio:
        movem.l d0-d1/a0,-(sp)
        btst    #0,(v_demo).l
        bne     .fim
        cmpi.w  #9,(v_campanhaAtual).l
        bhi     .fim
        cmpi.l  #SR_MAGICO,(SR_BASE).l
        beq     .tem
        lea     (SR_BASE).l,a0              ; SRAM nova: limpa cabeçalho e registros
        moveq   #($70/4)-1,d0
.z:     clr.l   (a0)+
        dbf     d0,.z
        move.l  #SR_MAGICO,(SR_BASE).l
.tem:   move.b  (v_slot).l,(SR_ULTIMO).l
        bsr     Registro
        move.w  (v_campanhaAtual).l,d1
        tst.b   (v_novo).l
        bne     .apaga
        cmp.w   R_PCAMP(a0),d1
        beq     .mantem
.apaga: clr.w   R_PMAG(a0)
        clr.b   (v_novo).l
.mantem:
        move.w  #MAG_INICIO,R_MAG(a0)
        move.b  (v_2p).l,R_JOG(a0)
        move.b  ($FF10A4).l,R_COP(a0)
        move.w  d1,R_CAMP(a0)
        move.w  ($FF1028).l,R_VIDAS(a0)
        move.l  ($FF1114).l,R_PONTOS(a0)
        move.b  ($FF10A5).l,R_COPS(a0)
        move.b  (v_plus).l,R_PLUS(a0)
        bsr     SomaInicio
        move.w  d0,R_SOMA(a0)
.fim:   movem.l (sp)+,d0-d1/a0
        rts

; Pouso. Não grava na demonstração nem com a missão já perdida ($FF1118).
SalvaPouso:
        btst    #0,(v_demo).l
        bne     .fim
        tst.l   ($FF1118).l
        bne     .fim
        bsr     Registro
        cmpi.w  #MAG_INICIO,R_MAG(a0)
        bne     .fim
        move    sr,-(sp)
        move    #$2700,sr
        clr.w   R_PMAG(a0)                  ; inválido até terminar
        moveq   #0,d0
        move.b  (v_slot).l,d0
        bsr     DadosD0
        movem.l a0-a1,-(sp)
        movea.l a1,a3
        bsr     NpZeraLivre
        bsr     NpTiraPonteiros
        bsr     Comprime                    ; d0 = tamanho (0 = não coube)
        bsr     NpPoePonteiros
        movem.l (sp)+,a0-a1
        move.w  d0,d1
        beq     .nada
        move.w  d1,R_PTAM(a0)
        bsr     SomaDados
        move.l  d0,R_PSOMA(a0)
        move.w  (v_campanhaAtual).l,R_PCAMP(a0)
        move.w  #NP_VERSAO,R_PVER(a0)
        move.w  #MAG_POUSO,R_PMAG(a0)
        move    (sp)+,sr
        move.l  #TxSalvo,d0
        jmp     ($11B8).l                   ; barra de mensagem do jogo
.nada:  move    (sp)+,sr
.fim:   rts

; Restaura o pouso do slot atual. Chamada na primeira volta do laço principal da
; mesma campanha: a pilha e os registradores são os de sempre.
VoltaPouso:
        bsr     ValidaSlots
        moveq   #4,d0
        add.b   (v_slot).l,d0
        btst    d0,(v_valido).l
        bne     .tem
        jmp     ($9FC2).l                   ; sem pouso válido: fica no início da fase
.tem:
        move    sr,-(sp)
        move    #$2700,sr
        moveq   #0,d0
        move.b  (v_slot).l,d0
        bsr     DadosD0
        movea.l a1,a0
        move.l  ($FF10B4).l,-(sp)           ; 3/6 botões: vale a opção de agora, não a do save
        bsr     Descomprime
        move.l  (sp)+,($FF10B4).l
        bsr     NpPoePonteiros
        bsr     MarcaLugar
        move.l  ($FF2F02).l,-(sp)           ; daqui em diante, como $6DD8 (pausa), sem
        move.l  #$7D7A,($FF2F02).l          ; mostrar a tela de status
        move    #$2300,sr
        move.w  #1,($FF470A).l
        jsr     ($35F8).l                   ; (sem o $9F3A: a tela já está preta)
        jsr     ($3666).l
        move.w  #4,($FF470A).l
        move    #$2700,sr
        move.l  (sp)+,($FF2F02).l
        move    (sp)+,sr
.fim:   rts

; ------------------------------------------------------------------ LZ4
; Comprime a RAM do jogo em a3 (até SR_CAP bytes). d0.w = tamanho, 0 = não coube.
Comprime:
        lea     (SR_TAB).l,a4
        movea.l a4,a0
        move.w  #$200-1,d0
.z:     clr.l   (a0)+
        dbf     d0,.z
        move.l  a3,-(sp)
        movea.l a3,a5
        adda.l  #SR_CAP-320,a5              ; folga para os bytes de tamanho
        lea     (SNAP_INI).l,a0
        movea.l a0,a2                       ; início dos literais
        addq.l  #1,a0                       ; posição 0 = entrada vazia da tabela
        move.l  #SNAP_INI,d7
.rele:  move.b  (a0),d0                     ; d0 = os 4 bytes em a0
        lsl.w   #8,d0
        move.b  1(a0),d0
        swap    d0
        move.b  2(a0),d0
        lsl.w   #8,d0
        move.b  3(a0),d0
.prox:  cmpa.l  #SNAP_FIM-8,a0
        bhs     .ultimo
        tst.l   d0
        beq     .zeros
        move.l  d0,d1
        swap    d1
        lsl.w   #3,d1
        eor.w   d0,d1
        move.w  d1,d4
        lsr.w   #5,d4
        eor.w   d4,d1
        andi.w  #$7FE,d1
        move.w  (a4,d1.w),d7                ; d7 = candidato
        move.w  a0,(a4,d1.w)
        movea.l d7,a6
        movea.l a0,a1
        cmpm.b  (a6)+,(a1)+
        bne     .lit
        cmpm.b  (a6)+,(a1)+
        bne     .lit
        cmpm.b  (a6)+,(a1)+
        bne     .lit
        cmpm.b  (a6)+,(a1)+
        bne     .lit
        move.w  a1,d4                       ; mesma paridade: compara de 4 em 4
        move.w  a6,d5
        eor.w   d4,d5
        btst    #0,d5
        bne     .ext
        btst    #0,d4
        beq     .ext4
        cmpm.b  (a6)+,(a1)+
        bne     .fimExt
.ext4:  cmpm.l  (a6)+,(a1)+
        beq     .ext4
        subq.l  #4,a6
        subq.l  #4,a1
.ext:   cmpm.b  (a6)+,(a1)+
        beq     .ext
.fimExt:
        subq.l  #1,a1
        move.w  a0,d4
        sub.w   d7,d4                       ; distância
.igual: cmpa.l  #SNAP_FIM,a1                ; a comparação pode passar do fim
        bls     .dentro
        movea.l #SNAP_FIM,a1
.dentro:
        move.l  a1,d5
        sub.l   a0,d5                       ; tamanho da repetição
        move.l  a0,d6
        sub.l   a2,d6                       ; literais antes dela
        bsr     .emite
        bcs     .cheio
        movea.l a1,a0
        movea.l a1,a2
        bra     .rele
.lit:   addq.l  #1,a0
        lsl.l   #8,d0
        move.b  3(a0),d0
        bra     .prox
; Trecho de zeros (metade da RAM): repetição à distância 1, sem tabela. Para
; sozinho no número mágico do mod, que fica em SNAP_FIM e nunca é zero.
.zeros: tst.b   -1(a0)
        bne     .lit
        move.l  a0,d1
        addq.l  #1,d1
        andi.b  #$FE,d1
        movea.l d1,a1
.z4:    tst.l   (a1)+
        beq     .z4
        subq.l  #4,a1
.z1:    tst.b   (a1)+
        beq     .z1
        subq.l  #1,a1
        moveq   #1,d4
        bra     .igual
.ultimo:
        move.l  #SNAP_FIM,d6
        sub.l   a2,d6
        moveq   #0,d5
        bsr     .emite
        bcs     .cheio
        move.l  a3,d0
        sub.l   (sp)+,d0
        rts
.cheio: addq.l  #4,sp
        moveq   #0,d0
        rts
; d6 literais de a2, repetição d5 (0 = nenhuma) à distância d4. C = não cabe.
.emite: move.l  a3,d0
        add.l   d6,d0
        cmp.l   a5,d0
        bhi     .nao
        moveq   #15,d1
        cmp.l   d1,d6
        bhs     .t1
        move.w  d6,d1
.t1:    lsl.w   #4,d1
        tst.l   d5
        beq     .tok
        moveq   #15,d2
        move.l  d5,d3
        subq.l  #4,d3
        cmp.l   d2,d3
        bhs     .t2
        move.w  d3,d2
.t2:    or.b    d2,d1
.tok:   move.b  d1,(a3)+
        move.l  d6,d1
        subi.l  #15,d1
        blt     .copia
        bsr     .tam
.copia: move.w  d6,d1
        beq     .rep
        subq.w  #1,d1
.c:     move.b  (a2)+,(a3)+
        dbf     d1,.c
.rep:   tst.l   d5
        beq     .ok
        move.b  d4,(a3)+
        lsr.w   #8,d4
        move.b  d4,(a3)+
        move.l  d5,d1
        subi.l  #19,d1
        blt     .ok
        bsr     .tam
.ok:    andi    #$FE,ccr
        rts
.nao:   ori     #1,ccr
        rts
.tam:   cmpi.l  #255,d1
        blo     .tu
        move.b  #$FF,(a3)+
        subi.l  #255,d1
        bra     .tam
.tu:    move.b  d1,(a3)+
        rts

; a0 = dados. Interrupções desligadas.
Descomprime:
        lea     (SNAP_INI).l,a1
.tok:   moveq   #0,d0
        move.b  (a0)+,d0
        move.w  d0,d1
        lsr.w   #4,d0
        andi.w  #15,d1
        cmpi.w  #15,d0
        bne     .lit
.le:    moveq   #0,d2
        move.b  (a0)+,d2
        add.w   d2,d0
        cmpi.b  #$FF,d2
        beq     .le
.lit:   subq.w  #1,d0
        bcs     .rep
.lc:    move.b  (a0)+,(a1)+
        dbf     d0,.lc
.rep:   cmpa.l  #SNAP_FIM,a1
        bhs     .fim
        moveq   #0,d2
        move.b  1(a0),d2
        lsl.w   #8,d2
        move.b  (a0),d2
        addq.l  #2,a0
        movea.l a1,a2
        suba.l  d2,a2
        cmpi.w  #15,d1
        bne     .rt
.re:    moveq   #0,d2
        move.b  (a0)+,d2
        add.w   d2,d1
        cmpi.b  #$FF,d2
        beq     .re
.rt:    addq.w  #3,d1
.rc:    move.b  (a2)+,(a1)+
        dbf     d1,.rc
        bra     .tok
.fim:   rts

; ------------------------------------------------------- slots na tela (menu.asm)
; v_opcao+slot: 0 = LAST LANDING, 1 = MISSION START, 2 = nada (vazio)
OP_POUSO        equ 0
OP_INICIO       equ 1
OP_VAZIO        equ 2

; Opção de cada slot e o selecionado ao abrir a tela. CONTINUE: o último usado; NEW: o
; primeiro vazio, ou o último usado se não houver.
PreparaSlots:
        clr.b   (v_conf).l
        bsr     ValidaSlots
        lea     (v_opcao).l,a0
        moveq   #0,d4
.s:     moveq   #OP_VAZIO,d1
        btst    d4,(v_valido).l
        beq     .p
        moveq   #OP_INICIO,d1
        moveq   #4,d0
        add.w   d4,d0
        btst    d0,(v_valido).l
        beq     .p
        moveq   #OP_POUSO,d1
.p:     move.b  d1,(a0)+
        addq.w  #1,d4
        cmpi.w  #3,d4
        blo     .s
        moveq   #0,d1
        cmpi.l  #SR_MAGICO,(SR_BASE).l
        bne     .ok
        move.b  (SR_ULTIMO).l,d1
        cmpi.b  #2,d1
        bls     .ult
        moveq   #0,d1
.ult:   move.b  (v_valido).l,d0
        tst.b   (v_menuCont).l
        bne     .cont
        not.b   d0                          ; NEW procura um vazio
        bra     .acha
.cont:  btst    d1,d0
        bne     .ok
.acha:  moveq   #0,d4
.b:     btst    d4,d0
        bne     .achou
        addq.w  #1,d4
        cmpi.w  #3,d4
        blo     .b
        bra     .ok
.achou: move.w  d4,d1
.ok:    move.b  d1,(v_slot).l
        rts

; d0 = opção do slot selecionado
OpcaoAtual:
        lea     (v_opcao).l,a0
        moveq   #0,d0
        move.b  (v_slot).l,d0
        move.b  (a0,d0.w),d0
        rts

; Cima/baixo (d2, bit 0 = cima). Em CONTINUE pula os vazios.
TrocaSlot:
        moveq   #0,d3
        move.b  (v_slot).l,d3
.o:     btst    #0,d2
        beq     .desce
        subq.w  #1,d3
        bcc     .ve
        moveq   #2,d3
        bra     .ve
.desce: addq.w  #1,d3
        cmpi.w  #3,d3
        blo     .ve
        moveq   #0,d3
.ve:    tst.b   (v_menuCont).l
        beq     .ok
        btst    d3,(v_valido).l
        beq     .o
.ok:    move.b  d3,(v_slot).l
        rts

; Esquerda/direita em CONTINUE: LAST LANDING ou MISSION START.
TrocaOpcao:
        tst.b   (v_menuCont).l
        beq     .fim
        moveq   #4,d0
        add.b   (v_slot).l,d0
        btst    d0,(v_valido).l
        beq     .fim
        lea     (v_opcao).l,a0
        moveq   #0,d0
        move.b  (v_slot).l,d0
        eori.b  #1,(a0,d0.w)
.fim:   rts

; START na tela. Z = pedir confirmação (fica na tela); NE = sair.
; Em CONTINUE deixa v_carrega e as variáveis da senha prontas.
ConfirmaSlot:
        clr.b   (v_carrega).l
        clr.b   (v_novo).l
        tst.b   (v_menuCont).l
        bne     .continua
        moveq   #0,d1
        move.b  (v_slot).l,d1
        btst    d1,(v_valido).l
        beq     .novo
        tst.b   (v_conf).l
        bne     .novo
        move.b  #1,(v_conf).l
        moveq   #0,d0
        rts
.novo:  move.b  #1,(v_novo).l
        clr.b   ($FF10A5).l                 ; todos os copilotos disponíveis
        move.b  (v_menuPlus).l,(v_plus).l
        bra     .sai
.continua:
        bsr     OpcaoAtual
        addq.b  #1,d0
        move.b  d0,(v_carrega).l            ; 1 = pouso, 2 = início da fase
        bsr     Registro
        move.b  R_JOG(a0),(v_2p).l
        andi.b  #1,(v_2p).l
        move.b  R_PLUS(a0),(v_plus).l
        moveq   #0,d0
        move.w  R_CAMP(a0),d0
        move.l  d0,(v_campanha).l
        move.w  R_VIDAS(a0),($FF1028).l
        move.l  R_PONTOS(a0),($FF1114).l
        move.b  R_COPS(a0),($FF10A5).l
        move.b  R_COP(a0),($FF10A4).l
.sai:   clr.b   (v_conf).l
        moveq   #1,d0
        rts

; Texto a2 (até 0) na coluna/linha d1 = coluna*2+linha*128, cor d0.
Escreve:
        movem.l d0-d4/a0-a2,-(sp)
        andi.l  #$FFFF,d1
        move.l  #$40000003,d2
        jsr     ($FD4).l
        movem.l (sp)+,d0-d4/a0-a2
        rts

; As 3 linhas de slot: "1  HAWAII         2P  LAST LANDING"
DesenhaSlots:
        movem.l d0-d7/a0-a3,-(sp)
        moveq   #0,d7
.slot:  moveq   #2,d6                       ; cor: 1 (amarelo) na linha selecionada
        move.b  (v_slot).l,d0
        cmp.b   d7,d0
        bne     .cor
        moveq   #1,d6
.cor:   move.w  d7,d5
        mulu.w  #3,d5
        addi.w  #11,d5                      ; linhas 11, 14 e 17
        lsl.w   #7,d5
        lea     (TxNum).l,a2
        move.w  d7,d0
        add.w   d0,d0
        adda.w  d0,a2
        move.w  d5,d1
        addq.w  #3*2,d1
        move.w  d6,d0
        bsr     Escreve
        lea     (TxVazio).l,a2
        lea     (TxSemJog).l,a3
        btst    d7,(v_valido).l
        beq     .nome
        move.w  d7,d0
        bsr     RegistroD0
        move.w  R_CAMP(a0),d0
        lsl.w   #4,d0
        lea     (TxCampanhas).l,a2
        adda.w  d0,a2
        lea     (TxJog).l,a3
        tst.b   R_JOG(a0)
        beq     .nome
        addq.l  #4,a3
.nome:  move.w  d5,d1
        addi.w  #6*2,d1
        move.w  d6,d0
        bsr     Escreve
        btst    d7,(v_valido).l             ; "+" depois do nome
        beq     .jog
        move.w  d7,d0
        bsr     RegistroD0
        tst.b   R_PLUS(a0)
        beq     .jog
.letra: addq.w  #2,d1                       ; primeiro espaço depois do nome
        cmpi.b  #' ',(a2)+
        bne     .letra
        subq.w  #2,d1
        move.w  d6,d0
        ror.w   #3,d0                       ; cor -> paleta da célula
        ori.w   #$8000,d0
        bsr     MaisPequeno
.jog:
        movea.l a3,a2
        move.w  d5,d1
        addi.w  #21*2,d1
        move.w  d6,d0
        bsr     Escreve
        moveq   #OP_VAZIO,d0
        tst.b   (v_menuCont).l
        beq     .conf
        lea     (v_opcao).l,a0
        move.b  (a0,d7.w),d0
.conf:  tst.b   (v_conf).l
        beq     .op
        cmp.b   (v_slot).l,d7
        bne     .op
        moveq   #3,d0                       ; OVERWRITE?
.op:    lsl.w   #4,d0
        lea     (TxOpcoes).l,a2
        adda.w  d0,a2
        move.w  d5,d1
        addi.w  #25*2,d1
        move.w  d6,d0
        bsr     Escreve
        addq.w  #1,d7
        cmpi.w  #3,d7
        blo     .slot
        movem.l (sp)+,d0-d7/a0-a3
        rts

; Depois de perder: LAST LANDING ou MISSION START. Na volta, v_carrega = 1 ou 0.
TelaPerdeu:
        move.l  #PLANO_B,d0
        bsr     LimpaPlano
        move.l  #PLANO_A,d0
        bsr     LimpaPlano
        bset    #0,($FF10A0).l
        lea     (TxContinua).l,a2
        jsr     (DesenhaTexto).l
        bclr    #0,($FF10A0).l
        lea     (TxtStart).l,a2
        jsr     (DesenhaTexto).l
        clr.b   (v_linha).l
.des:   moveq   #1,d0
        add.b   (v_linha).l,d0
        move.w  #13*2+13*128,d1
        lea     (TxOpcoes).l,a2
        bsr     Escreve
        moveq   #2,d0
        sub.b   (v_linha).l,d0
        move.w  #13*2+16*128,d1
        lea     (TxOpcoes+16).l,a2
        bsr     Escreve
.laco:  bsr     EsperaTecla
        btst    #7,d1
        bne     .sai
        andi.b  #$03,d1
        beq     .laco
        eori.b  #1,(v_linha).l
        move.w  #$55,d0
        jsr     ($7CDC).l
        bra     .des
.sai:   moveq   #1,d0
        sub.b   (v_linha).l,d0
        move.b  d0,(v_carrega).l
        rts

; Espera o VBlank e lê o controle. d1 = botões apertados agora (borda).
EsperaTecla:
        bclr    #0,($FF0420).l
.vb:    btst    #0,($FF0420).l
        beq     .vb
        jsr     (AtualizaPad).l
        move.b  (v_pad1Ant+1).l,d1
        not.b   d1
        and.b   d0,d1
        rts

TxSalvo:    dc.b "GAME SAVED", 0
TxPouso:    dc.b "PRESS Y TO LAND", 0
TxNum:      dc.b "1",0,"2",0,"3",0
TxJog:      dc.b "1P ",0,"2P ",0
TxSemJog:   dc.b "   ",0
TxVazio:    dc.b "EMPTY          ",0
; 16 bytes cada
TxCampanhas:
        dc.b    "HAWAII         ",0
        dc.b    "BAJA OIL RIGS  ",0
        dc.b    "MAIN RIG       ",0
        dc.b    "MEXICO         ",0
        dc.b    "SAN FRANCISCO  ",0
        dc.b    "ALCATRAZ       ",0
        dc.b    "NEW YORK       ",0
        dc.b    "LAS VEGAS      ",0
        dc.b    "CASINO         ",0
        dc.b    "UNDERGROUND    ",0
TxOpcoes:
        dc.b    "LAST LANDING   ",0
        dc.b    "MISSION START  ",0
        dc.b    "               ",0
        dc.b    "OVERWRITE?     ",0
TxContinua: dc.b 2, 12, 5, "CONTINUE", 0, $FF
        align   2

        fimnovo
