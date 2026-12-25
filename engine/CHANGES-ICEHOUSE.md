# Changes in this build

This is HajDEO's nhl24pc v0.9.5 (https://github.com/HajDEO/nhl24pc, GPL-2.0-or-later) with changes made for NHL 24 Icehouse,
December 2026, by Puck Peak. The changes are under the same licence.

- DLSS Super Resolution for the finished picture (`GPU.upscaler`: `off`, `fsr1`, `dlss`; empty follows `fsr_enabled`).
- DLSS Frame Generation through NVIDIA Streamline (`GPU.frame_gen`: `off`, `dlss`; `GPU.frame_gen_frames`: 1 to 3).
- DLSS 5, NVIDIA's neural rendering of the finished picture (`GPU.dlss_nr`; `GPU.dlss_nr_dll` names the player's model file).
  `nvngx.dll_dlssnr.dll` beside the program is a small part of this build that starts the model.
- Motion vectors for all three, taken from the game's own vertices (`GPU.motion_debug` shows them).
- Built without Discord status, the updater and HajDEO's launcher.
- A crash at the start of some matches is fixed: where a guessed jump target made two readings of the same code overlap, the static
  patcher (`src/core/cpu_patches.cpp`) could write into the middle of a real instruction. It now leaves such places alone.

- Online play by B5nny (Ice House Live): off unless `user/icehouse_online.json` is there and enabled. Then the game signs in to the
  server named in it. Without that file nothing in the network and sign-in code behaves differently from v0.9.5.
  Our part: B5nny's changes, made for v0.9.3a, moved to v0.9.5 and limited to online play.

With none of these switched on, the picture goes the same way as in v0.9.5. NVIDIA's own files are not part of this source or of
the build; the player's launcher places them beside the program. The code came from the Overtime project's shadPS4 fork.
