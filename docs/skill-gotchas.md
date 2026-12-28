# Skill gotchas

- references/platform-psp.md: capstone (`disasm.py`) stops silently at Allegrex-only instructions; disassemble with `md.skipdata = True`.
- references/platform-psp.md: run-time tables in `.bss` are quickest read with `psp.Run(...).ws.mem(addr, n)` after a route (this repo's `tools/memdump.py`).
- references/platform-psp.md: `pyeboot.decrypt` takes input and output paths, not bytes.
- references/platform-psp.md: re-signing an unchanged ELF gave a different wrapper here. Compare the decoded ELF separately and keep the disc wrapper for the byte-exact identity test.
- references/pipeline.md: this game's RLE lacks an end marker. Strip the per-entry padding first or the decoder silently appends spurious bytes.
- scripts/psp.py: `game.state.load` failed ("Failed to load state") for this game even after running frames, so there is no scene state library; `scene_states.py` has no PSP path, this repo has `tools/debug/regen.py`.
- scripts/psp.py: `Run.run_to` resumes past breakpoints silently; to use a breakpoint as a scene proof, drive `cpu.runUntilTime` yourself and read `cpu.status` pc (`tools/debug/warp.py` `Game.executes`).
- scripts/psp.py: the socket's 30 s timeout and a `MemoryError` in `recv` both hit on a machine loaded with other emulators: raise the timeout and retry the run once.
- references/pipeline.md: PSP GCC pooled suffixes across unrelated uses. A bestiary string's final %K is also an interpreter constant. Check interior references before issuing markers.
- references/pipeline.md: a byte-exact round trip left two relocation bugs invisible. Check for nested absolute links after ID bytes in data tables and relative branches inside scripts, even when the main event index is correct.
- scripts/emu.py: a nonblank logo passed --smoke here. Check the selected menu item in the final frame too.
- references/platform-psp.md: changing the OSK input mask alone missed a second language setting. Check MIPS delay slots and both the initial text and result buffers when extending the name limit.
- references/translation.md: one script row per printed line made translators work on sentence fragments; joining rows into message units (`tools/units.py`) with automatic wrapping before splitting batches cut entries by 40% and lets English reflow. Worth doing in the adapter of any game that stores one row per line.
- references/translation.md: speaker labels from portrait opcodes need every byte: here the second operand of 0x8125 picks hero or NPC table, and ignoring it labelled 1,139 receptionist lines as a hero. Let story readers report wrong labels before the first batch.
- assets/batches.py: a short glossary term inside a longer one (世界樹 in 世界樹の祠) gives false complaints: match longest first and mask. Tables the glossary was made from must be exempt.
