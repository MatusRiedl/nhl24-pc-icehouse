# Changes in this build

This is HajDEO's nhl24pc v0.9.5 (https://github.com/HajDEO/nhl24pc, GPL-2.0-or-later) with changes made for NHL 24 Icehouse,
December 2026, by Puck Peak. The changes are under the same licence.

- DLSS Super Resolution for the finished picture (`GPU.upscaler`: `off`, `fsr1`, `dlss`; empty follows `fsr_enabled`).
- DLSS Frame Generation through NVIDIA Streamline (`GPU.frame_gen`: `off`, `dlss`; `GPU.frame_gen_frames`: 1 to 3).
- DLSS 5, NVIDIA's neural rendering of the finished picture (`GPU.dlss_nr`; `GPU.dlss_nr_dll` names the player's model file).
  `nvngx.dll_dlssnr.dll` beside the program is a small part of this build that starts the model.
- Motion vectors for all three, taken from the game's own vertices (`GPU.motion_debug` shows them).
- Built without Discord status, the updater and HajDEO's launcher.

With none of these switched on, the picture goes the same way as in v0.9.5. NVIDIA's own files are not part of this source or of
the build; the player's launcher places them beside the program. The code came from the Overtime project's shadPS4 fork.
