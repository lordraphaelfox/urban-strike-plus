# Lessons learned

Translated from [licoes.md](licoes.md). They come from the first mod (Urban Strike, December 2026). Each lesson
cost a real failure; the details about the game are in [NOTES.en.md](../projetos/urban-strike/NOTES.en.md).

## Reverse engineering

- **"Never used" has to come from running the game, not from reading code.** I found a mid-mission character switch
  "unused" because no code filled the pointer; 60 minutes of random play showed the aircraft switch happening. Before saying a
  path never runs, cover it with play (mdtrace coverage or an mdtest endurance run).
- **Screen variables mislead.** `$FF05D7` looked like "game mode" and was 13 in Baja; `$FF470A` = 1 holds for the menu *and* for the status
  screen. Pick markers by checking several screens and campaigns, and prefer what the routine itself writes on entry.
- **The game may already have the mechanic.** Auto-aim already worked out speed and duration to the target; P2's shot became a fake target fed into that
  path. Before writing new physics, look for the path that does almost the same.
- **Read an object's whole path to the end**, not just its birth: a projectile ends by terrain height, not by duration, and terrain is only
  recalculated in flight on some maps (bit 7 of `$FF1056`). That only showed up after measuring trajectories frame by frame.

## Patching

- **Black screen at boot after a patch = protection.** Urban Strike checks a 32-bit sum of the ROM and the "ROM end" in the header. `mdtrace --trace`
  on the frozen frame shows the loop; `[protecao] soma32` and `fim_header = manter` solve it without disabling the protection.
- **Hooking an instruction that isn't called**: `hookjmp` for stretches with no `rts` nearby; the `mdpatch` report shows what was covered. Always read it.
- **Hardware input needs a sanity check.** On some emulators an empty port 2 reads "everything pressed", which froze the new screen. Up+down or left+right
  together = no controller.
- **Give visibility some slack.** The crosshair vanished for 1 frame when the game lagged, because it required an update on the previous frame; an 8-frame
  tolerance fixed it.

## RAM for the mod

- **"It was never anything but zero" proves nothing**: the game writes zeros. Urban Strike clears blocks when a mission starts, another when you switch
  aircraft, and almost all RAM when the demo cycle restarts.
- **Procedure**: find the routines that clear RAM (`mdtrace --bp` on them, look at A1/D0); choose outside them and with no reference in the code (`mdghidra faixa`);
  measure how deep the stack goes on every stage (`mdtrace --minimo`); only then confirm with **sentinels** (free bytes filled with a pattern, checked over a
  long endurance run on every stage). The safest spot is usually next to the few bytes the game itself preserves.
- Initialize with a magic number; rebuild volatile variables when the menu opens.

## Tests

- **Suspect the measurement first.** Half the "bugs" in the long tests belonged to the test: sampling while the sprite table was being rebuilt, a reused projectile
  object joining two trajectories, objects that aren't projectiles pointing to the weapon, structure addresses that change per stage. Before fixing the mod,
  prove the measurement is right.
- **Drift isn't a bug.** Games that skip frames when the CPU is busy shift the simulation by one step with any extra cycle. Use a **control ROM** (same hooks, only
  the original instruction) and compare: if the control also drifts, it's timing.
- **Savestates don't cross ROMs** (the core froze). To start different ROMs from the same point, copy the RAM (`md.write`) and leave the stack alone.
- **RAM cheats instead of playing**: a win forced through the game's own path (objectives done + ending state), same for game over, a password typed in the
  interface, teleporting to the map edges. That covers transitions a bot wouldn't reach.
- **The test set that worked** (`projetos/urban-strike/testes/`): functional 1P/2P, 1P x original on every stage, transitions, edges, long endurance with sentinels
  and sprite chain, chaos from boot (half the seeds already inside the mode under test, or chaos never gets there).
- **A freeze detector watches the main loop, not just VBlank.** The CPU can go off the rails while the interrupt keeps counting frames. Use something only the main loop updates.
- **A crash you can't reproduce needs a diagnostic screen.** Games with empty exception vectors ($FFFFFFFF) stop without a trace; stubs in the free vectors showing vector, PC,
  registers and stack turn a player's report into a photo of the guilty instruction. Keep vectors that hold code, and the sum compensation.
- **Doubt the tool when an obvious path doesn't happen.** In `mdtrace`, two events for the same button in `--input` used to erase each other (fixed).

## Working with the person who asks for the mod

- They decide through rounds of questions until they say "start"; the closed spec becomes a summary to confirm before coding.
- Before stating something about the game (stage structure, what counts as a "mission"), check the data. They know the game as a player, and the internal structure can
  differ: the on-foot parts are internal "campaigns", but to a player they belong to the mission.
- Unattended work while they're away: tests through RAM and numbers, without making images or video.

## Widescreen (Genesis Plus GX Wide core)

- The core only shows what's already on the plane and in the sprite table. First find the terrain window the game keeps (origin + 512 px) and center the camera in it; in Urban
  Strike, shifting the limits was enough.
- The window layer (regs. 17/18) is drawn differently: use reg. 17 = 0 and a horizontal window. It starts 8 px before the 320.
- Fixed screens: measure the sides (40 px) by color instead of looking at each one; only a few are left (graphics preloaded off screen, a background that isn't black).
- An "identical to the original" regression test needs a build without widescreen.

## Saving mid-stage (SRAM)

- **Restoring the entire RAM works** if the game is already on the same stage and at the same point of the main loop, and a routine redraws everything: coming back from pause.
  Prove it before writing assembly: `md.write` the RAM in another process, pause, and compare screen and RAM.
- **ROM above 2 MiB:** SRAM at `$300000`, not `$200000`. Test with a tiny ROM on both cores.
- `md.load_sram(data)` (before the first `run`) simulates powering on with a save; `md.sram()` only returns up to the last byte other than $FF.
- **A new variable in the mod's RAM breaks the test sentinels**: they start at `v_fimSave`, the end of the used area.
- **A script that edits a file should work out the text before opening it to write.** `open(p, "w").write(f(...))` empties the file if `f` fails; that happened to a notes file that wasn't in git.

## Redrawing a game screen can leak VRAM

Urban Strike's image routine reserves tiles on every call. The mod called it a second time and the menu only released one: the next screen ran out of room and the game went black. When calling
a game's graphics routine, compare the free-tile counter before and after. The chaos test passed with "0 samples in flight": zero samples is a failure, not a pass.

## Changing the balance exposes the game's own bugs

Doubling the fire rate brought out a freeze that Urban Strike already had (pausing during the helicopter's explosion). After changing fire rate, speed or the number of objects, run several long random seeds,
not just the ones the tests already used: the winch test's "no cargo found" failure looked like bad luck, and the freeze turned up while looking for another seed.

## Teleporting in tests: wait for the camera to settle

In Urban Strike the camera takes up to ~20 s to settle after the helicopter's position changes, loading and unloading areas on the way. Memory, objects and lag measured before that belong to another place.
"The VBlank counter stopped" also happens while loading: run 300 more frames before calling it a freeze.

## More enemies: load only what's near the screen

Little more fits if everything stays in memory over a wide radius. Finding how the game already removes and restores objects (here, when the map chunk changes) and using the same over a smaller radius paid off more than
cutting enemies. Side effect: the heap fills with garbage and the compressed save grows; clear free memory before compressing. Budget by measuring, not by calculating.

## A test that looks for a state by playing at random breaks on every change

`teste_guincho` found cargo with fixed seeds; P2's crosshair limits changed, the runs took another course and it failed with no defect. Use randomness once to find out **where** the state happens, then take the game
straight there through RAM in the test (from several minutes to 1 s).

## A bug only the player sees: read the RAM from their emulator

With the game open, even paused, you can read the core's memory inside the RetroArch process, find the 68000 RAM and write it into the test bench
(`md.write`, up to the mod's own RAM) on the same stage. Hours of attempts had not reproduced the NEW+ map corruption. This did it in seconds, and
then I removed one item at a time from the game's lists until the bug went away.

When you copy a game record to another place in the ROM, check whether any code reads **before** it (a negative offset).

## A vblank counter doesn't measure slowdown (Urban Strike, 2026-12-05)

To measure slowdown, use a counter from the game's main loop, not the vblank one: the vblank counter goes up 60 per
second even when the game runs at 30. Find it by comparing two RAM snapshots 60 frames apart, idle and in combat: the
loop counter goes up 60 when the game is light and less when it's heavy. And a state forced into RAM right at stage entry
(mission end, for example) can be undone by the initialization: wait for the stage to start before writing.

## mdtest: a core option nobody asked for (2026-12-05)

Genesis Plus GX Wide reads the variable's `value` even when the frontend answers False. `mdtest` left the value from the
previous question in place: with `overclock = 400`, the next option (extra columns) also became 400 and the screen came
out 1472 px wide. Fixed (`value = None` when the option doesn't exist). Any core option passed to `MD` before this may
have leaked into others.

A test with a fixed frame ("at frame 1560 the N hasn't shown up yet") breaks with overclock: the game does more per
frame. Wait for the game's state (step counter, flag), not a frame number.

A height map isn't the drawing: in Baja the "ground" (height 0) includes the walls and legs of the platforms, and an
enemy placed there shows up in the water or on the side. To put someone "on top" of something, take the mask from the
screen itself (floor color, world = screen + camera) and check with a test. When teleporting the helicopter to take a
photo, the camera overshoots and comes back: wait for it to stand still (several frames with the same value) before the
screenshot; see `gerar_conves.py`.

## A test hook that reads RAM: RAM doesn't start at zero (2026-12-05)

An `ifdef NP_TESTE` that swapped the effect for an address read from `$FFFF18` "if not zero" crashed the game with an
address error on first use: the game leaves `$FFFFFFFF` there. In the test it looked like the loop had hung. Before
calling it a hang, read the vector and the exception frame (`$FFFF00` and the stack saved at `$FF0000+60` by `Diag`): the
PC and the accessed address point at the instruction right away. Test hooks only with a value the test itself writes,
and removed afterwards.

## A sprite or effect from another stage: its tiles aren't loaded (2026-12-05)

In Urban Strike each stage loads only its own sprites into VRAM. I picked as "dust" an effect that, tested in Hawaii,
looked like a beige column; it was the death animation of the Main Rig foot soldier, and in Baja it showed up as a giant
soldier dying. Before using an object or effect from the game, find where the game itself uses it (references to the
address) and check it belongs to the same stage; and test the visual **in the stage where the player will see it**, with
an image big enough to recognize. For the same reason, the position of a game object "next to the building" is measured
on screen: the rectangle stored in the record isn't the drawing.

## Wide screen photos: add the 40 px on the left (2026-12-05)

On the wide core the screen is 400 px and starts 40 px before the camera: screen X = world X − v_camX + 40. Marking
rectangles or positions on a photo without those 40 leads to wrong conclusions about where things are drawn (in Urban
Strike, the ruin seemed to be in the right half of the building, and the reinforcement soldiers ended up outside the
crater). Before drawing a conclusion from a marked photo, check the mark against a known object (the helicopter itself).

## A value the game keeps twice: change every copy, not just the one you see (2026-12-05)

The game can keep the same number in two places and use each for something different. In Urban Strike the object's
health (`$2C`) accepts or refuses a shot, but death is decided by the slot's health (`$C`). The mod only lowered the
object's: after half the damage the object sat at 0, refused shots, and the helicopter never died. When changing a game
value, look for whoever else reads it (a read watch in `mdtrace`, or the whole routine up to the death) and test the end
result (the enemy dies), not just the number written.
