# Urban Strike (USA, Europe): technical notes

Translated from [NOTAS.md](NOTAS.md), which is the version kept up to date. Function and
variable names stay in Portuguese because the code uses them.

## Base ROM

- No-Intro file: `Urban Strike (USA, Europe).zip`
- CRC32: CF690A75   SHA-1: 897a8f6a08d6d7d6e5316f8047532b3e4603e705
- Size: 2 MiB ($000000-$1FFFFF)   Region: UEJ   Serial: GM T-50886 -00
- No public disassembly. Ghidra project in `ghidra/`, coverage in `cob.txt`.

## Goal of the mod (v1: 2 players)

P1 flies; P2 moves a crosshair fixed to the map (`PrendeMira`; the screen edge drags it along; until 2026-12-04
it was fixed to the screen) and fires all three weapons, which hit
exactly where the crosshair is. 2P is turned on by picking Steve in the co-pilot room (see
"New menu"). In 2P the on-foot campaigns are skipped. Campaign with more enemies: section 9, "NEW+".

## Protections (found when the first patch froze)

- **32-bit sum at boot** (`$1FF0D4`): adds the longs from $0 to $1FF0D4, skipping the long at
  $18C, and demands `$9A7C5424`; otherwise black screen and a loop at $1FF122. `mdpatch`
  compensates in the reserved vector `$0F0` (`[protecao]` in `projeto.ini`). Any change below
  $1FF0D4 needs this.
- **The ROM end in the header ($1A4) can't change**: the game uses that value; with $20FFFF it
  freezes. The ROM can grow past 2 MiB (Genesis Plus GX maps the whole file), but the header keeps
  saying $1FFFFF and the checksum at $18E only covers up to there (`fim_header = manter`).

## Campaigns

Names at $7C87E (table $7C950, index `v_campanha` $FF10C0). Loop in `FUN_6F4C`: `$6FE0` calls the
menu; `$7014` copies $FF10C0 to `v_campanhaAtual` $FF13E4; `$702E` loads the campaign (table $1A4B9E,
D1 = campaign×4); on a win, `$7490` adds 1 and returns to $702E; D1 = $28 → ending ($74A4).
The password writes $FF10C0 at $16E0.

| No. | Name | Character at start |
|---|---|---|
| 1 | Hawaii | Comanche ($06) |
| 2 | Baja Oil Rigs | Comanche |
| 3 | Main Rig | **on foot ($2E)** |
| 4 | Mexico | Comanche |
| 5 | San Francisco | Comanche |
| 6 | Alcatraz | **on foot** |
| 7 | New York | Comanche |
| 8 | Las Vegas | Comanche |
| 9 | Casino | **on foot** |
| 10 | Underground | Comanche |
| 11 | victory screen | |

(Measured by entering each campaign with $FF10C2 = n in the menu.) To the player, the on-foot parts
belong to the previous mission: you land at the end of 2, 5 and 8 and walk in. Internally they are
campaigns of their own, with briefing and objectives.

**Switching aircraft mid-mission exists** (state `$42`, `$60B4` → `AssumeControle` with the pair in
`$FF123C`): in Hawaii the player takes over another helicopter, type `$32`. Only found in a 60-minute
endurance run (static reading suggested it was unused). 2P works in it. The switch **zeroes the block
$FF13F0-$FF189F** (at least from $FF184A on), where the mod kept variables; they moved to $FFFB84.

## End of mission, lives and passwords

- `$FF12FE` = 1 when the objectives are done (`FUN_9984`); state `$FF12FC = $2E` ends the mission;
  `FUN_30FA` evaluates it: `v_resultado` $FF1112 = 2 win (if $FF12FE), 10 incomplete, 6 out of lives.
  With 2 the loop moves to the next campaign ($7490); otherwise it repeats the same one (game over
  reopens the campaign briefing, it does not go back to the menu).
- Lives: `$FF10DE` (taken at $5CE6 on each crash); continues: `$FF1310`; armor: controlled object +$2C.
  Controlled object: `$FF49B4`.
- Password: buffer `$FF1094` (11 characters; up/down changes, right advances); decoded at `$1598`, which
  writes the campaign at $16E0. Built-in password: **9NHLQBW6SYL** = campaign 3 (Main Rig) with 5 lives.
- Tests force a win with $FF12FE = 1 + $FF12FC = $2E and a game over with $FF1112 = 6 + $FF12FC = $2E
  (`testes/teste_transicoes.py`).

## Terrain and projectiles

- `$CE40`: terrain height under a position (A2 = X/Y), written to +$2F of A0 (signed byte; $80 = water,
  explodes at Z ≤ 0). On screen, Y_screen = Y − Z − camera ($C36E).
- Bit 7 of `$FF1056` turns on terrain recalculation while the projectile flies ($E640); set on maps with
  steps (Baja: platforms and sea at −16/−31, Underground). Without it the projectile explodes at the
  height it inherited where it was fired.
- A projectile explodes when Z ≤ terrain ($C94E); locked shots have no gravity (bit 2 of +$39 clear;
  gravity = −$2000 per frame at $E612).

## Controls and screens

- **The 6-button controller is the mod's default** (`LePadsMod` and `Seis` in `main.asm`, test `teste_seis_botoes.py`). The
  game already had the option (OPTIONS, JOYSTICK), but the header only declared `J` (3 buttons): an emulator on automatic
  plugged in a 3-button pad and OPTIONS refused "6 BUTTON" (`$FF46EF` ≠ 0). The header now says `J6`, and with a 3-button pad
  the game reads 3 buttons by itself. **X = strafe, Z = drops the winch cargo, Y = lands**; A is only Hellfire. `LePadsMod` swaps
  Y and Z (in the original, Y dropped the cargo). `US_PAD=6` runs the tests with 6 buttons. The demo was recorded with 3 and is still read that way.
- A button only counts if held for **~6 frames** (START in the menu needs 4 in a row: loop at $20EA).
- Default mapping (set in OPTIONS): **A = Hellfire** (short tap, <16 frames) **and strafe** (held),
  **B = Hydra**, **C = machine gun**. A does both because `v_bitArma3` and `v_bitStrafe` point to the same bit.
- Main menu: routine `MenuPrincipal` $1F40; loop at $206A (reads `AtualizaPad`, A → campaign/password $193E,
  B → co-pilot $1B14, C → options $1CB6). Text comes from scripts `[font][column][row] "text" 00 ... FF`
  drawn by `DesenhaTexto` $1068 (menu script at $7CA2C, "Press Start" at $7CA8E). Font 0 = large (2 columns
  per letter), font 1 = small, uppercase only, no `/`. The first byte is the color (0 blue, 1 yellow,
  2 green); `$FF10A0` bit 0 = large font (menu title and values).
- Menu setup: background image `$1C9A0C` (`$4882` registers palette and tiles, `$83B8` draws on plane B,
  VRAM $E000); text on plane A (VRAM $C000). `$83B8` reserves the image tiles on every call; to redraw, release
  them first with `$8120` (A0 = `(6(image))`). Free tiles: `$FF498A` (long). `teste_menu.py` checks it.
  Frame wait: `bclr #0,$FF0420`, then wait for the bit to come back.
- **Co-pilot in 2P** = Steve, "PLAYER 2": see "New menu". A lost co-pilot (`$FF10A5`, bit = `$FF10A4`) comes
  back by himself; in 1P the game forces you to pick another at the start of the stage (`$71F4` → `$21CE`).

## RAM (68000, $FF0000–$FFFFFF)

| Address | Size | What it is | How it was found |
|---|---|---|---|
| $FF46E6 | w | `v_pad1`: processed controller 1 (bits 0-7 SACBRLDU, 9 = special action, 10 = strafe) | RAM diff with a button; mdtrace --watch |
| $FF46E7 | b | raw controller 1 (low byte of the above) | same |
| $FF46E4 | w | `v_pad1Ant`: previous frame | `AtualizaPad` $9BEE |
| $FF46EB | b | `v_toqueArma`: weapon 3 bit = short tap pending | `TrataBotoesEspeciais` $9C50 |
| $FF46FA | l | frames the weapon 3 button has been held | same |
| $FF1020/22/24/26 | w | button bit for weapons 1, 2, 3 and strafe (default 5, 4, 6, 6) | `ControlesVoo` $6554 |
| $FF10B4 | l | JOYSTICK option: 0 = 3, 1 = 6 buttons (mod default) | `AtualizaPad` |
| $FF46EF | b | 0 = 6-button pad detected on the last 6-button read | $9A32 |
| $FF1056 | b | `v_demo`: bit 0 = demo running | menu $20AE |
| $FF1328 | w | `v_modoJogo`: character type (6 = Comanche; $2E = on foot) | `ControlesVoo` moves differently with $2E |
| $FF1372 | w | `v_camY`: Y scroll (plane B) | `FUN_9376` writes to VSRAM |
| $FF1374 | w | `v_camX`: X scroll (plane B); screen = world − camera | same, checked against the helicopter |
| $FF13CA | l | plane A scroll (same value in flight) | same |
| $FF2EF8 | l | `v_quadros`: VBlank counter | VBlank $7D6A |
| $FF2EFC | l | VBlank DMA queue (len.w, src.l, dst.l ... 0) | VBlank |
| $FF2F00 | — | VBlank jumps here (code in RAM) | VBlank $7D72 |
| $FF470A | w | = 1 in the main menu (`TELA_MENU` in the tests) | menu $1F40 |
| $FF05D7 | b | screen transition state (0 in game) | diff between screens |
| $FF12FA | b | flags; bit 5 = flying (5 = status screen) | diff between screens |
| $FF49A8 | l | `v_listaObjetos`: head of the object linked list | `MontaSprites`, `DisparaArma` |
| $FF49FC | w | `v_numSprites`: sprites in the table (max. 80) | `MontaSprites` |
| $FF4A00 | $280 | `v_SAT`: sprite table in RAM, DMA to VRAM $0400 | search for links 1,2,3…; `DMA_SAT` $7504 |
| $FF5072 | b | bit 5: weapon 3 tap becomes the special action (D0 bit 9 → $101D0) | $9C8E |
| $FFAFB0 | obj | player. +$22 → position, +$26 → turret direction, +$34/$38/$3C → weapons 1/2/3 | bp at $64F6 |
| $FFB00A | — | helicopter position: +0 X.w, +4 Y.w, +8 Z.w (height, 0 = on the ground), +$C direction.l | RAM diff in flight |
| $FFB190/$FFB1D0/$FFB210 | $40 | weapons (machine gun/Hydra/Hellfire): +0 def, +8 lock, +$10 duration, +$12 ammo, +$22/$24 Y/X speed, +$26 ΔZ | `DisparaArma` |
| $FF55DE–$FFFB80, $FF0008–$FF0760, $FF4712–$FF4791 | | **zeroed at mission start** ($A1C8) | mdtrace --bp $A1C8 |
| $FF0000–$FFFB7B | | **zeroed when the cycle restarts** (after the demo; routine $7A62) | mdtrace --watch |
| $FFFB80 | b | demo campaign (survives the wipe) | `FUN_2F4E` |
| $FFFB84–$FFFBBF | | **mod RAM** (persistent $FFFB84-87: magic number, players, campaign; volatile up to $FFFBA9, save and landing up to $FFFBBF; the volatile part is rebuilt on each menu entry) | no game writes in any of the 10 campaigns (sentinels, 60 min each) |
| $FF13F0–$FF189F | | zeroed when switching aircraft mid-mission | sentinel + reproduction |
| stack | | deepest measured: $FFFC18 (Main Rig on foot); 2P flight $FFFC80; original $FFFC6C | `mdtrace --minimo` on the 10 campaigns |
| $FFFDFC | | top of the stack (grows down) | Reset |

## ROM: routines and data

| Address | What it is | Notes |
|---|---|---|
| $9BE0 | `AtualizaPad` | previous ← current, reads controller 1, writes $FF46E7; returns D0 |
| $9B2A / $9B1E | `LePad1` / `LePad2` | 3-button read of ports 1 and 2 (SACBRLDU in D0) |
| $9A32 / $9A1E | 6-button read, ports 1 and 2 | |
| $9C50 | `TrataBotoesEspeciais` | weapon 3 short tap, strafe (bit 10) |
| $6494 | `EntradaJogo` | per-frame input in game; dispatches on `$FF12FC` |
| $6554 | `ControlesVoo` | weapons 1/2 while held, weapon 3 on tap, movement |
| $9CD2 | `MovimentoVoo` | d-pad → commands (bit 10 = strafe: left/right without turning) |
| $F8BC | `DisparaArma` | auto-aim: object list, range (def+$C), angle ±2; target → speed `(d<<8)/dist`, duration = dist |
| $F310 | `MedeAlvo` | A1 = shooter, A6 = target → D2/D3 = dx/dy, D5 = angle, D6 = distance (~\|dx\|+\|dy\|/2) |
| $F3BC | creates a projectile | A5 = object, A6 = position. With a lock (8,A3): doesn't inherit the helicopter's speed and works out the drop to the target's height; + spread from $F36C |
| $7EB4 | `VetorDirecao` | direction.l → D2 (scale 256) / D3 (scale 128): 24 directions, Y flattened 2:1 |
| $6D06 | `MontaSprites` | builds the SAT at $FF4A00 from the object list |
| $7504 | `DMA_SAT` | SAT DMA ($FF49FC × 8 bytes) |
| $A5F6 | `FilaDMA` | DMA: D0 = source, D1 = $40000000\|VRAM address, D2 = words |
| $A1C8 | zeroes RAM | A1 = start, D0 = bytes |
| $1FF0D4 | protection | 32-bit sum (see Protections) |
| $1A3814/$1A3898/$1A38C4 | weapon definitions | +4 fire rate, +6 max ammo, +$A speed shift (11), +$C range, +$10 default duration |

Projectiles: duration doesn't count down; the flight ends when height reaches 0. The step is the 16.16
speed per frame; N steps = duration/8.

## Graphics

- H40 screen (320×224). SAT in VRAM at $0400. VRAM unused in flight: $A400-$BFFF (224 tiles); the crosshair
  uses $BF80 (tile $5FC).
- Palette 3 in flight is gray (1 = white, 2-4 grays). CRAM read from the savestate.

## Free ROM space

The ROM is full up to $1FFFFF; new code goes at $200000+ (expansion). `$0F0` (reserved vector) holds the
sum compensation.

## Diary

- 2026-12-02: project created. Mapped controls, weapons, camera, sprites, protections. 2P mod v1: menu,
  crosshair, shots landing on it (0 px error measured), P1 strafe, P2 pause. `teste_1p.py` and `teste_2p.py` pass.
- 2026-12-02 (2): new players/campaign screen before the menu (hooks $1F40 and $1FFC; it leaves by itself after
  30 idle seconds so the demo can go on); on-foot campaigns skipped in 2P (hook $702E). The choice was lost in
  the cycle wipe ($7A62), so it moved to $FFFB84.
- 2026-12-02 (3): whole-game tests with RAM cheats. Found and fixed: shot drop rounded up (long shots passed one
  step beyond the target); target at the height of the terrain under the crosshair ($CE40), with a consistent search
  and the top edge of the map (in Baja shots went past the point). Result: 7 flying campaigns x 3 min, 2,663 shots,
  2,662 on the crosshair (<= 2 px; 1 at the edge of the Baja map), crosshair present in 99.9% of samples;
  transitions, game over and password correct.
- 2026-12-02 (4): bigger test set (60 min endurance x 10 campaigns with sentinels and sprite chain, stack, edges,
  chaos from boot, 1P x original on all 10 campaigns, ending). Fixed: mod variables zeroed by the aircraft switch
  (moved to $FFFB84); a missing controller 2 read as "everything pressed" froze the new screen (now ignored);
  crosshair blinked for 1 frame when the game lagged (8-frame tolerance). The full set passes in ~53 s.
- 6-button pad (2026-12-04): mod default, see the controls section. The 2026-12-02 note ("X/Y/Z do nothing") was for the 3 BUTTON option.

### 5. Winch and reported crash (2026-12-02, night)

- **Winch in 2P:** with cargo hanging (`$FF5072` bit 5), P1 tapping A/B/C drops it (D0 bit 9, the same special
  action as the weapon 3 tap); holding is still strafe. P2's missile also drops it. `v_p1ant` keeps P1's A/B/C from
  the previous frame. Test: `testes/teste_guincho.py` (puts the helicopter over two Hawaii cargos:
  X/Y 2201,1637 and 1472,2001).
- **Crash reported in play (never reproduced):** Hawaii in 2P, landed, the pilot switched to the 2nd helicopter
  (type $32), flew for a few seconds, the machine gun fired and the screen turned into colored pixels. Switch
  sequence in `$FF12FC`: $12 → $32 → $36 → $3A → $3E → $42 (type becomes $32) → $46 → $12. Tried without a freeze:
  fuzzing every button on both controllers (3 and 6 buttons) from each stage of the switch, bursts until ammo ran
  out, endurance in Hawaii with the RetroArch core in use (February 2026 version, older than ours). The game's exception
  vectors are $FFFFFFFF (the original too): address error = CPU stopped. Freeze detector: VBlank counter stopped
  **or** crosshair not updating in flight (the main loop can die while VBlank keeps running).
- Details from the report: normal play (no save state/rewind), no cargo, went south with the big helicopter, P2 fired
  the machine gun and it froze; **sound stuck on one note** (the 68000 loop died). A 10x10 grid of the map with
  helicopter $32 and all three weapons didn't freeze either.
- **Diagnostic screen** (in the mod, 1P and 2P): the free vectors ($08-$5F, $84-$EF, $F4-$FF; interrupts, the code at
  $80 and the compensation at $0F0 are left out) point to stubs that write the vector to `$FFFF00`, the registers to
  `$FF0000` (SP at +60) and show vector, PC, SR, access address, D0-D7/A0-A7, `$FF12FC`/`$FF1328`/v_2p/campaign and
  120 bytes of stack. Own font (`patch/gerar_diag.py`). Test: `teste_diag.py` (odd helicopter routine pointer →
  vector 3, PC $68BA). A photo of the screen is enough to find the instruction that broke.

### 6. Widescreen (2026-12-03)

Code in `patch/wide.asm`; always on. `mdpatch ... -D SEM_WIDE=1` builds without it (that's what `teste_1p` compares
with the original). Core: **Genesis Plus GX Wide**, 10 extra columns (default) = 400 px, 40 on each side. Decisions:
P2's crosshair over the whole screen (`MIRA_B`; changed on 2026-12-04, before that only the middle 320; on a 4:3 core it
goes up to 40 px off screen), enemies shoot as in the original, the camera stops 40 px before the map edge (on 4:3 those
40 px never show), black bars on fixed screens.

- **Camera/terrain:** two equal structures, plane B at `$FF1382` and A at `$FF132A`: +$18/+$1A origin of the 512 px window
  already drawn, +$38..$3E range the camera moves without redrawing, +$30..$36 map limits, +$40..$46 visible-object
  rectangle, +$48/+$4A camera Y/X. `$9592` moves with the camera and the window, `$8F46` sets the window, `$93D0` starts the
  stage, `$8F04` works out the camera target.
- **Objects:** `$C36E` sets bit 2 of +$20 (visible) inside the rectangle; an enemy only shoots with it set (`$F6A8`).
  Rectangle widened by 24 px, shooting still tied to the original one.
- **Message bar** (`$108C`): window layer with reg. 17 = $94, which the Wide core turns into a vertical strip; 0 is right.
  The core draws 42 window cells (x 32-367).
- **Title:** the "U" is pre-drawn at column 41 (script at `$91258`); moved to 46.
- **Status:** green background on the sides; covered with a black tile (`$BFE0`) on plane A.
- A sprite with X = 0 (or $200 on the regular core) masks the ones after it; changed to +1.
- Remaining flaw: very wide sprites can still pop in up to ~8 px inside the edge (rare). Test: `testes/teste_wide.py`.

### 7. SRAM saves (2026-12-03)

Code in `patch/save.asm`; slot screen in `TelaSlots` (`menu.asm`). Test: `testes/teste_save.py`.

- **What is saved:** the start of each stage (same data as the password: `$FF10C0`, `$FF1028` lives, `$FF1114` score,
  `$FF10A5`/`$FF10A4` co-pilots, plus 1P/2P) and each landing on a landing zone (the game's RAM, `$FF0000-$FFFB83`, in LZ4,
  12 to 16 KB; ~0.5 s pause). 3 slots. Winning the stage or starting a new game invalidates the landing.
- **SRAM at `$300000-$30FFFF`** (header `$1B0`). The usual address, `$200000`, holds the mod's code, and there SRAM only
  appears with `$A130F1` on. At `$300000` it works with no register, on both the regular and Wide cores. The core only gives 64 KiB.
- **Back to the landing:** the stage starts normally (VRAM, sound and stack are right), the RAM is swapped on the first lap of
  the main loop (`$6E7A`) and `$35F8` + `$3666` (into and out of pause) redraw everything. Checked on the 10 campaigns against the
  real run: screen and RAM identical after the pause; after 60 s of play, 4 stay identical and the others drift (counters 1 frame off).
- **Landing:** states `$32` → `$36` → `$3E` (they get off) → **`$46` (`$6100`, about to take off)** → `$12`. The helicopter switch goes
  through `$3A` and `$42` and also ends in `$46`. The game **only lands with the right kind of passenger on board** (`$5556`, `$5558`,
  `$555A`), for the lost co-pilot, or to switch aircraft.
- **Landing without hostages** (`PousoVazio`, from the mod): 1 s still over the landing zone (`$FF5072` bit 0 = still), once per visit
  (128 units to rearm; `LacoPrincipal` checks). It replaces the give-ups at `$1079E`, `$10664` and `$106AC`, with `$FF131A` = 0. The winch
  (`$FF5084`) stays at `$40C`, an inert state: the normal `$E` would call `$4FB2`, which completes the point's objective with nobody
  getting off. Doesn't apply in the demo or with the mission lost.
- **Landing with Y** (6 buttons; `QuerPousar` in `save.asm`, test `teste_pouso_y.py`): where the game would land by itself
  (helicopter still and in range), the bar shows PRESS Y TO LAND and it only goes down with Y. Entry points: base `$5E60`;
  landing zones `$1079E`/`$10664`/`$106AC`, helicopter switch `$106F4`, type 7 `$1072E`. Still automatic with 3 buttons, in the
  demo and on foot. The bar (`$11B8`) lasts while `$FF12E4` < 0; `v_msgPouso` shares its byte with `v_ocioso` (mod RAM is full).
- **Landing at the base** (states `$26`/`$2A`) also saves: with the mission neither won (`$FF12FE`) nor lost (`$FF1118`), the game returns to
  state `$6`, landed until the player takes off (`$5EFE`, hook `PousoBase`). The mod fills fuel, ammo (`$ECBA`) and armor before
  saving, like the crates (`$FB04`-`$FB3E`).
- Landing zones per campaign (definition byte 15, `& $E0 = $80`): 1: 4, 2: 6, 4: 4, 5: 1, 7: 4, 8: 2, 10: 1; the on-foot ones have none
  (only the start of the stage is saved).
- **No briefing:** from `$702E` straight to `$70B2` (the demo's path).
- **Defeat** (`$747A`): with a saved landing, calls `MenuPrincipal` with `v_modoTela` = 1.
- With the mission already lost (`$FF1118` ≠ 0) landing doesn't save. Checksums are verified before any SRAM data is used.

### 8. New menu and Steve (2026-12-03)

Code in `patch/menu.asm`. Test: `testes/teste_menu.py`. No STRIKE screen and no password.

- **A** toggles NEW/CONTINUE (`v_menuCont`; CONTINUE only exists with a save, and comes pre-selected). **START** opens the slots: NEW on the
  first empty one (a full one asks OVERWRITE?), CONTINUE skips the empty ones. **B** there returns to the menu; so do 30 idle seconds.
  Adding an option (NEW+): `TextoModo`, `BotaoA` and the `v_menuCont` tests in `save.asm`.
- **Co-pilot room** (`$1B14`; `$1A82` draws it): cursor in `$FF10A4`, which is 8 (Steve) only in there. Confirming Steve turns on `v_2p` and
  puts 0 back in `$FF10A4`; any other turns it off. In the forced mid-campaign choice (`v_semSteve`) he isn't accepted.
- **Graphics:** 8x9 portrait (`$7D712`), 38x13 strip with everyone and one selected (`$7D732`). Tile set `$1E3EAC` has 1007; the size reserved in
  VRAM (`$1E3ECE`) was raised and Steve's are copied right after. To change the drawing, edit `patch/steve_corpo.png` and `steve_retrato.png` (not published)
  (same palette) and run `patch/gerar_steve.py`. Up to 240 more tiles.
- **Image structure:** +0 width, +2 height, +6 → → tile set, +$10 compression (0/2 = raw words), +$12 bytes, +$16 data, +$1A VDP command. `$8272`
  draws (A0, D0/D1 = column/row, D2 = plane); `$83B8` also loads the tiles.
- **Skills** (`$3092`): `$FF10A6` aim, `$FF10A8` winch, `$FF10AA` shift of the firing interval. Steve = 0, 0, 2.
- **Password:** the `$193E` entry is no longer called; on victory (`$3D46`) the text isn't written and "PASSWORD", part of the image, is erased from plane B.
- Cancelling a screen with B means waiting for release: the menu reads the held button, not the edge.
- **Freeze when pausing during the explosion** (a bug in the game, 2026-12-03): at `$5CA4` control moves to object `$FF4F74`; if it couldn't be created,
  `$FF49B4` stays 0 for ~2 s and pausing (`$3666` → `$BE9E`) reads address 0. Hook `Pausa` (`$6E98`) ignores START in that case. Found with
  `teste_campanhas.campanha(rom, 0, 80000, semente=5)`.

### 9. NEW+ (2026-12-04)

Hawaii with 251 more enemies in the field and 40 reinforcements (strongpoints, clearings and posts in the empty stretches). Code in `patch/newplus.asm`; data in `newplus.bin`/`newplus.inc`, generated by
`patch/gerar_newplus.py` (groups by place, with a memory budget). After changing a group, run `gerar_newplus.py` and `mdpatch.py --testar`.
`--mapa BACKGROUND OUTPUT` draws the positions.

- **Entry:** `PulaAPe` puts `NP_BASE` ($220000) in `$FF4542` if `v_plus` is on and the campaign is 0, outside the demo.
- **Stage descriptor** (`$1A4B9E`[campaign]): +0 number of chunks, +20 helicopter unit index, +26 number of units, +3E vehicle slots, +42/+46 structures/units
  per chunk, +50 index → slot offset from `$FFFB56`, +54 slot bytes, **+70 one entry per chunk** (copying only up to +$80 freezes at `$8FEC`).
- **Slots** are chained downwards by the size of the current one: mobile ones ($2A) must come before stationary ones ($E).
- **Trigger:** `[event][size][target][action][count][indexes]`; target 06 unit, 0A structure; action 02 activates; event $32 destroyed. The index is a
  byte, so reinforcements take the first new indexes.
- **Only near the camera:** stationary soldiers, SAMs and shelters (original and new) only become objects within 265x175 px of the screen center and leave past
  285x190 (`NpCria` at `$B1B0`, `NpVolta` in the main loop). It's the game's own mechanism when the map chunk changes (`bset #3,$20(object)`): life in
  the slot, the dead don't return. Frees ~4 KB of heap. New ones don't spawn with less than 2304 bytes free.
  `NpVolta` checks 80 per main loop pass: with 20, flying fast, 14% of the soldiers didn't show up in time (now ~2%).
- **Limit:** each new unit costs 14 bytes of RAM across the whole map and 400 near the camera. `PREVISTOS` must be >= the new ones in the
  field; `SEMENTE` is the seed that left the fewest empty screens out of 150 tried.
- **`newplus_heap.json`:** free memory measured without the new ones. Redo it with `gerar_newplus.py --vazio`, `mdpatch`, `medir_newplus.py ROM patch/newplus_heap.json`,
  `gerar_newplus.py`.
- **Save:** `R_PLUS` in the record; `R_PVER` invalidates only the landing when the data changes. To fit in SRAM, `NpZeraLivre` clears the free heap (bitmap `$FF48C2`)
  and `NpTiraPonteiros` removes from RAM what the ROM already says.
- **Victory:** back to the menu ($6FB8, unwinding the stack of `$6FF4`); the slot stays at the start of Hawaii.
- **Ruins (map filling with garbage, fixed in 0.9.3):** when a building with bit 2 of `$19(node)` is destroyed, `$A8FC` does `8(node) -= 16`.
  The ruins piece sits in the 16 bytes BEFORE the record. The generator copied 6 records without them, and the building at (572, 728) filled
  both planes with a single tile. The right copies go at the end of the data, and `NP_VERSAO` is computed before they are added, so landings
  saved earlier still load. The "ruínas" case in `teste_newplus.py` checks this.
- **Death animation:** `$F0BC` creates the effect from the enemy's table (+$32 of its definition). +0 is a pool (`$FF4F20` + 8n, sizes in
  `$1A2956`); if it is 0, +4 is a separate object. The common soldier (P and L) uses pool `$FF4F48`, which holds **one** object, so in NEW+ 40% of
  them vanished with no animation. `NpMorte` creates a separate object when the pool is empty and 1 KB of heap is free.
- **Patrol:** a script of (frames, buttons) pairs. A soldier walks 0.3 px/frame, turns 180° in 64 frames, and stops when he sees the player.
- The original game's crates already refill completely ($FB04/$FB16/$FB24) and score gives no lives: nothing to do.
- The game's font has no "+": own tiles (`MaisPequeno`, `MaisGrande`).
- `mdpatch -D NP_TESTE=1`: writing a structure's slot to `$FFFFFF10` destroys it (to test reinforcements).

### 10. Title screen with PLUS and "MOD BY" (2026-12-04)

Code in `patch/abertura.asm`; graphics by `patch/gerar_abertura.py` from `patch/plus.jpeg` (it reads STRIKE and the font from VRAM by running the original ROM).
Decisions: PLUS behind the blades, the same fade as STRIKE, text fixed from the first credit to the end.

- **Script:** the list at `$912A6` points to screen `$911E4`, played by `$493C` (`$FF0408` = current screen, `$FF05AA` = step, one per frame). Commands from +$20:
  time.w (negative = relative to the previous), type.b, flags.b, data. Types: $02 image on plane A (X, Y, pointer), $06 sound, $1A sprite animation, $1E scroll,
  $22 credits, $12 palette. The N in URBAN appears at step 549; credits at 609.
- **STRIKE's fade:** one palette per animation frame (`$FF043E`), 4 steps of 8 frames. After step 241 nothing else rewrites the CRAM.
- **Free colors in the title:** 1, 2 and 4 of palette 0 (also written to `$FF4714` and `$FF471A`, the copy used to darken the screen on exit).
- **Free VRAM in the title:** tiles `$4ED` to `$5FF`.
- **Sprites:** the game copies the table to `$FF0208` and sends it to VRAM `$0400`; the text uses entries 60 to 67, joined by the last one's link (`$40FC`).
- The credits font has only uppercase letters and no hyphen. Test: `testes/teste_abertura.py`.

### 11. Ammo, fuel and co-pilots (2026-12-04)

`patch/recursos.asm`, **NEW+ only** (NEW stays as the original): machine gun 999 (was 1000), Hydra 180 (was 60), Hellfire 18 (was 9), fuel burns at 1/3.
Test: `testes/teste_recursos.py`.

- Maximum ammo: +6 of the weapon definition, read when the weapon is created (`$EFA6`) and on refills (`$ECBA`). Other units use the same Hydra
  definition, so `MunCria` only changes the weapon lists `$1A0998`-`$1A0C42`.
- Fuel: `$5B44` takes `$FF105E` (2) from `$FF10D6` every 256 frames (`$FF12C0` with low byte 0).
- Co-pilots: in the original `$FF10A5` starts at `$8A` (1, 3 and 7 locked). A new game (NEW and NEW+) clears it (`ConfirmaSlot`) and the room accepts
  everyone; only the forced choice in mid-campaign still refuses the lost ones.
