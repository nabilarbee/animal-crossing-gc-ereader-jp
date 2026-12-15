# tools/

| Tool | What it's for |
|---|---|
| `build_patcher.py` | compile `hook/` and embed it in `ac_ereader_jp_patch.py` (`--check` verifies, `--original <iso>` recomputes the expected output hash) |
| `gen_romaji_tables.py` | generate `hook/romaji_tables.h` from `charmaps.json` (`--check` verifies) |
| `romaji_ref.py` | reference romaji converter; try it: `python tools/romaji_ref.py "きょうは いい てんきだね。"` |
| `letter_ref.py` | reference letter and design converter; `python tools/letter_ref.py <scan buffer>` previews the letter a villager card becomes |
| `extract_dumps.py` | pull the patch's unknown-card dumps out of a backup of the e-Reader+'s flash memory |
| `ecard.py` | build and check raw e-Reader card data (header checksums, scan buffer ↔ raw card) |
| `eprog.py` | the e-Reader program container: CRC and the form the game sends |
| `make_send.py` | write the program as the game sends it, for the test harness |
| `charmaps.json` | US *Animal Crossing* and *Doubutsu no Mori e+* character sets (based on ACSE) |
| `us_font_offset.json` | US font character widths (from ac-decomp) |
