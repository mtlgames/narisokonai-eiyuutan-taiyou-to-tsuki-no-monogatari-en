# Skill gotchas

- references/platform-psp.md: capstone (`disasm.py`) stops silently at Allegrex-only instructions; disassemble with `md.skipdata = True`.
- references/platform-psp.md: run-time tables in `.bss` are quickest read with `psp.Run(...).ws.mem(addr, n)` after a route (this repo's `tools/memdump.py`).
- references/platform-psp.md: `pyeboot.decrypt` takes input and output paths, not bytes.
- scripts/psp.py: `game.state.load` failed ("Failed to load state") for this game even after running frames, so there is no scene state library; `scene_states.py` has no PSP path, this repo has `tools/debug/regen.py`.
- scripts/psp.py: `Run.run_to` resumes past breakpoints silently; to use a breakpoint as a scene proof, drive `cpu.runUntilTime` yourself and read `cpu.status` pc (`tools/debug/warp.py` `Game.executes`).
- scripts/psp.py: the socket's 30 s timeout and a `MemoryError` in `recv` both hit on a machine loaded with other emulators: raise the timeout and retry the run once.
