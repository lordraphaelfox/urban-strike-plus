# Urban Strike Plus

**English** | [Português](README.pt-BR.md)

A mod for Urban Strike on the Mega Drive / Genesis, with 2 players, widescreen, saves and a campaign with more enemies. Version 0.9.4 beta.

![Title screen with PLUS next to STRIKE](imagens/abertura.png)

**[Download the mod (urban-strike-plus.bps)](../../raw/main/patches/urban-strike-plus.bps)**

The file is 25 KB and holds only the changes. To play, you need your own Urban Strike ROM.

My second mod, [Zero Tolerance Plus](https://github.com/lordraphaelfox/zero-tolerance-plus), adds split-screen co-op and widescreen to Zero Tolerance.

- [What changes](#what-changes)
- [How to apply the mod](#how-to-apply-the-mod)
- [How to play](#how-to-play)
- [What's missing and what can go wrong](#whats-missing-and-what-can-go-wrong)
- [How the mod was made](#how-the-mod-was-made)
- [The tools](#the-tools)
- [Building the mod from source](#building-the-mod-from-source)
- [Credits and license](#credits-and-license)

## What changes

- **2 players.** One flies the helicopter. The other moves a crosshair around the screen and fires all three weapons. The crosshair stays put on the map while the pilot dodges.
- **Widescreen.** The picture goes from 320 to 400 pixels wide. You see more of the map, and nothing is stretched.
- **Saves.** There are 3 slots. The game saves when you land at a landing zone or at the base, and passwords are gone.
- **Free landing.** You can land at a landing zone with nobody on board. Landing at the base refills everything.
- **6 buttons.** The 6-button controller is on from the start. With it, the helicopter only lands when you press Y.
- **Co-pilots.** You can start a new game with any of them. In the original, three are locked.
- **NEW+.** Hawaii and Baja Oil Rigs with extra enemies: 291 in Hawaii and 216 in Baja, counting the reinforcements who come out of destroyed buildings one at a time. Enemy helicopters in Baja have half their health, the same as the Hawaii boat, and the frigate where you start has no new enemies around it. To keep up, the helicopter carries 180 rockets instead of 60, 18 missiles instead of 9, and burns a third of the fuel.

![A beach in Hawaii on NEW+, with the second player's crosshair](imagens/praia.png)

## How to apply the mod

You'll combine two files: your ROM and the `.bps` from this repository. This is the ROM you need:

| | |
|---|---|
| Name | Urban Strike (USA, Europe) |
| Size | 2 MB (2,097,152 bytes) |
| CRC32 | `CF690A75` |
| SHA-1 | `897a8f6a08d6d7d6e5316f8047532b3e4603e705` |

Please don't ask for the ROM in the Issues. It isn't here and it won't be.

### In your browser

1. Download [urban-strike-plus.bps](../../raw/main/patches/urban-strike-plus.bps).
2. If your ROM is in a `.zip`, extract it first.
3. Open [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/).
4. Under **ROM file**, pick your ROM.
5. Under **Patch file**, pick the `.bps`.
6. Click **Apply patch** and keep the file it downloads. That's the modded game.

If you get a checksum error, your ROM is a different version. Compare its CRC32 with the one in the table.

### On Windows, with Flips

1. Download [Flips](https://github.com/Sir-Walrus/Flips) and open it.
2. Click **Apply Patch**, pick the `.bps`, then the ROM.
3. Save it under a new name so you keep the original ROM.

## How to play

I play on [RetroArch](https://www.retroarch.com/) with the **Genesis Plus GX Wide** core. The automated tests also run on the regular Genesis Plus GX. Other emulators and real hardware haven't been tested.

1. In RetroArch, go to **Online Updater > Core Downloader** and get Genesis Plus GX Wide.
2. Open the ROM with that core.
3. Under **Settings > Saving**, set **SaveRAM Autosave Interval** to 10 seconds. Without it, your save only reaches the disk when you close the game.

On the regular core the picture is 4:3, and the second player's crosshair can go up to 40 pixels off screen.

### The buttons

| | 6-button controller | 3-button controller |
|---|---|---|
| A | Hellfire | Hellfire (tap), strafe (hold) |
| B | Hydra | Hydra |
| C | machine gun | machine gun |
| X | strafe (hold) | |
| Y | land | |
| Z | drop the winch cargo | |

Stop the helicopter over the landing spot and wait for PRESS Y TO LAND. With 3 buttons it lands by itself, and tapping A drops the cargo.

### Turning on 2 players

In the menu, press **B** to enter the co-pilot room and pick Steve, to the right of the door. The on-foot stages are skipped in this mode.

![Steve in the co-pilot room](imagens/steve.png)

| | Player 1 | Player 2 |
|---|---|---|
| D-pad | flies | moves the crosshair |
| A | strafe (hold) | Hellfire |
| B | strafe (hold) | Hydra |
| C | strafe (hold) | machine gun |
| START | pause | pause |

With cargo on the winch, tapping A, B or C on player 1's controller drops it. On a 6-button controller, player 1's X, Y and Z work the same as in a 1-player game.

### Playing NEW+

In the menu, press **A** until you see **NEW+**.

![Menu showing the NEW+ option](imagens/menu.png)

## What's missing and what can go wrong

- NEW+ has Hawaii and Baja Oil Rigs. After Baja comes the original Main Rig, on foot, and then the game goes back to the menu. I want to bring NEW+ to the other flying stages, no date yet.
- If you played an earlier version, your saved NEW+ landing no longer works. The slot restarts from the beginning of Hawaii.
- The game can slow down in the big NEW+ fights. In RetroArch, setting the Genesis Plus GX Wide core's CPU Speed to 400% fixes it.
- I had one crash in Hawaii, with 2 players, after switching to the bigger helicopter. I never got it to happen again. That's why the mod has a diagnostic screen: if you see it, take a photo and open an [Issue](../../issues).
- In widescreen, a very wide object may pop in just inside the edge.

Found something else? Open an [Issue](../../issues) with your emulator, the stage, the number of players and what happened. If you want to change the code, send a pull request.

## How the mod was made

I'm not a programmer. This mod is an experiment to learn how to use AI, and I'm going to make more of them. I don't want to make money from it. I want to trade knowledge and share the fun with people who played these games.

Claude wrote the code, through Claude Code. I decided what the game should be, played it and said what was wrong.

[Episode 56](https://www.youtube.com/watch?v=panSL1LeIsY) of the [Primeira Fase](https://www.youtube.com/channel/UCKn3Cl7ErKVC5BNXsdqEW_w) podcast (in Portuguese) is about this mod. Watch it to see how it turned out.

### The numbers

| | |
|---|---|
| Time | 4 days, December 1 to 4, 2026 |
| Conversations with Claude | 6 |
| Messages I wrote | 52 |
| Questions it asked me | 160, in 61 rounds |
| Actions it took (commands, reads, edits) | 1,746 |
| Mod code | 2,771 lines of assembly |
| Automated tests | 13 |

That runs up to version 0.9 and includes an idea I dropped along the way: putting Desert, Jungle and Urban Strike into a single game.

### 1. The workshop came first

My first request didn't mention Urban Strike. I asked for research on everything people use to mod Mega Drive games, and a project set up for it.

Then I asked if it could test without opening the emulator on my screen. That's where the tool I'd most recommend copying came from: it runs the game with no window, at about 1,800 frames per second, presses buttons and reads the memory. A minute of play takes two seconds.

I only asked for the mod on the second day, with the workshop ready.

### 2. "Don't start, ask questions"

Almost every big request I make ends that way. Claude asks, I answer, and it only starts when I say so. The 2-player mode took nine rounds before the first line of code.

Some of the questions, and what I decided:

| Question | Decision |
|---|---|
| Which weapons does the second player get? | All three |
| So what do the pilot's buttons do? | Strafe, which the game already had |
| Does the crosshair stick to the screen or the ground? | The screen |
| Do shots fly toward the crosshair, or all the way to it? | They explode right on it, even the machine gun's |
| Does the game's auto-aim stay? | Not for the second player |
| Does 1-player mode change? | No, it stays like the original |
| Does the difficulty change with 2 players? | No |
| What about the on-foot stages? | Skipped with 2 players |
| Does it have to run on a real console? | Emulator only |

Each of those answers changes the code. If nobody asks, the AI picks for you and you only find out when you play.

Saves and NEW+ went the same way. "What if the game saves when you're almost dead?" became the option to go back to the start of the stage. "What if memory is full when reinforcements arrive?" became the rule that they wait.

When the questions run out, Claude writes a summary and I confirm it. If something's wrong, that's where it shows.

### 3. One thing at a time

The order was 2 players, widescreen, saves, the new menu with Steve, NEW+ and the title screen. Almost every big piece got its own conversation, and whatever we found out went into files that the next conversation reads.

Saves came from a problem. After that crash, I didn't want to restart the stage every time I went looking for another one. So I asked for a save on every landing.

### 4. How you change a game without its source code

This is the path Claude followed, if you want to repeat it.

1. **Find the data.** Run the game, press a button and see which memory address changed.
2. **Find the code.** Watch that address and note which instruction writes to it.
3. **Understand it.** Open that instruction in Ghidra, which turns machine code into something readable, and give it a name.
4. **Detour.** Swap one of the game's instructions for a jump to new code, placed after the end of the ROM.
5. **Test.** Run the whole set of tests on every change.

The first patch gave me a black screen. Urban Strike adds up its own ROM at boot and locks up if the total changes. The mod makes up the difference in a spot the game doesn't use.

### 5. What went wrong and what I learned

- **AI says wrong things with confidence.** It read the code and concluded the game never switches helicopters mid-mission. An hour of random play showed it happening. To say "this never happens", you have to run it.
- **Someone who played the game knows things the code won't tell you.** To the game, the on-foot stages are separate campaigns. To me, they're part of the mission. I had to explain that.
- **A passing test may have tested nothing.** One of them passed with zero samples. Zero now counts as a failure.
- **Half the bugs in the long tests were in the tests.** Before you fix the game, check the measurement.
- **Changing the balance wakes up old bugs.** Doubling the fire rate exposed a freeze that shipped with the game in 1994.
- **A bug you can't repeat needs a trap.** That's what the diagnostic screen is for.
- **Ask for the lessons in writing.** I had Claude write down each mistake for the next conversations. They're in [docs/lessons.en.md](docs/lessons.en.md).
- **Giving up is a decision too.** The three-game merge already had Desert Strike terrain running inside Urban. I chose to make NEW+ instead.

### 6. If you want to try it

1. Pick a game you know well. You're going to be the judge.
2. Ask for the tools and the tests before the mod.
3. Describe what you want to play and end with "don't start, ask questions".
4. Confirm the summary before you let the work begin.
5. Play each piece before you ask for the next.
6. Keep what you find in files. The AI doesn't remember the last conversation.

The instructions Claude reads in this project are in [CLAUDE.md](CLAUDE.md), in Portuguese. Copy them if you like.

## The tools

Made for this project, in the [ferramentas](ferramentas) folder.

| Tool | What it does |
|---|---|
| `mdtest.py` | Runs the game with no window, presses buttons, reads memory and saves the screen |
| `mdtrace.py` | Shows which code writes to an address and which parts run |
| `mdghidra.py` | Drives Ghidra from the command line |
| `mdpatch.py` | Assembles the new code, applies it to the ROM, makes the `.bps` and runs the tests |
| `mdis.py` | Shows the instructions in a stretch of the ROM |
| `mdpar.py` | Finds matching functions in two games |
| `mdtool.py` | Reads the ROM header, fixes the checksum, compares files and exports graphics |

Made by other people, and there'd be no mod without them.

- [Genesis Plus GX](https://github.com/libretro/Genesis-Plus-GX) and [Genesis Plus GX Wide](https://github.com/libretro/Genesis-Plus-GX-Wide): emulation
- [MAME](https://github.com/mamedev/mame): debugging
- [Ghidra](https://github.com/NationalSecurityAgency/ghidra) and [ghidra_sega_ldr](https://github.com/lab313ru/ghidra_sega_ldr): reverse engineering
- [AS](https://github.com/flamewing/asl-releases): assembler
- [Flips](https://github.com/Sir-Walrus/Flips) and [Rom Patcher JS](https://github.com/marcrobledo/RomPatcher.js): patches
- [Plutiedev](https://plutiedev.com/) and [Sega Retro](https://segaretro.org/): documentation

The full list is in [docs/ferramentas.md](docs/ferramentas.md), in Portuguese. What we found inside the game is in [NOTES.en.md](projetos/urban-strike/NOTES.en.md).

## Building the mod from source

You only need this to change the code. It takes Windows and Python 3.10 or newer. The code comments are in Portuguese.

1. Get the tools.

   ```powershell
   powershell -ExecutionPolicy Bypass -File ferramentas\setup.ps1 asl flips mame libretro
   pip install pillow numpy
   ```

2. Put your ROM at `roms\Urban Strike (USA, Europe).bin`.
3. Generate the data that comes from the ROM. It isn't in the repository because it contains parts of the game.

   ```powershell
   python projetos\urban-strike\patch\extrair_steve.py
   python projetos\urban-strike\patch\gerar_abertura.py
   python projetos\urban-strike\patch\gerar_newplus.py
   ```

4. Build and test.

   ```powershell
   python ferramentas\mdpatch.py projetos\urban-strike --testar
   ```

The game comes out at `projetos\urban-strike\build\mod.bin`.

## Credits and license

Mod by SteveMauCarater, 2026, with code written by Claude, from Anthropic.

- The mod, the text and the images that are mine are under [CC BY-NC-SA 4.0](LICENSE). You can modify and republish them, with credit and without selling.
- The tools in the `ferramentas` folder are under [MIT](ferramentas/LICENSE).

Urban Strike belongs to Electronic Arts. This project has no connection to EA or Sega.
