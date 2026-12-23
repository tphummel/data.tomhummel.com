# FFTA save report

Everything decoded from one Final Fantasy Tactics Advance cartridge save.

Open `report.html` (or read `report.md`). The appendix at the foot of the report
lists every file here and explains how the values were obtained.

```
uv run decode.py input/ffta.sav --rom /path/to/ffta.gba   # -> data/save.json
uv run render.py                                          # -> report.html, report.md
uv run verify.py --rom /path/to/ffta.gba                  # consistency checks
```

The ROM is required by `decode.py` and `verify.py` and is deliberately not committed.
