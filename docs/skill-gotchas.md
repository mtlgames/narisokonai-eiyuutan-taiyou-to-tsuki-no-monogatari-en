# Skill gotchas

- references/platform-psp.md: capstone (`disasm.py`) stops silently at Allegrex-only instructions; disassemble with `md.skipdata = True`.
- references/platform-psp.md: run-time tables in `.bss` are quickest read with `psp.Run(...).ws.mem(addr, n)` after a route (this repo's `tools/memdump.py`).
- references/platform-psp.md: `pyeboot.decrypt` takes input and output paths, not bytes.
