# Card and data formats

Reference for the formats the patch reads and writes. Multi-byte values are little-endian on the GBA side unless marked "big-endian". "e+" means *Doubutsu no Mori e+* Card-e+ cards.

## Raw card (dot code data)

A long-strip card holds 0x840 bytes once decoded: a 0x30-byte header and 0x810 bytes of data. Byte `0x0D` of the header is the region:

| Region byte | Cards |
|---|---|
| `0x41` | North American cards |
| `0x62` | Japanese Card-e+ cards |

## Scan buffer (what the e-Reader+ returns)

The e-Reader+ system call `0x2C2` (scan) fills a 0x81C-byte buffer: 12 bytes taken from the header (the first is the region byte), then the 0x810 data bytes. Offsets below are into this buffer.

| Scan status | Meaning |
|---|---|
| 0 | card for this region |
| 5 | card from the other region; the buffer is still filled completely |
| 6 | "GameCube card" (e.g. e+ villager cards) |

## US *Animal Crossing* cards

`data_off = (u16 at 0x4E & 0x7FFF) + 0x50`. The two bytes at `data_off` give the type:

| Type bytes | Card | Followed by |
|---|---|---|
| `03 10` | letter (character card) | size, then a VPK0 block that unpacks to the 256-byte letter |
| `12 14` | design | size, then a VPK0 block; the US program reads the design from 2 bytes into the unpacked data, and copies at most 0x220 bytes of compressed data |
| `04 20` | town tune | 16 notes |

### US letter (256 bytes)

| Offset | Size | Field |
|---|---|---|
| 0 | 24 | header |
| 24 | 192 | body: up to 6 lines of 192 pixels, `0xCD` = line break |
| 216 | 32 | footer |
| 248 | 1 | paper |
| 249 | 2 | present (item ID, big-endian) |
| 251 | 2 | sender NPC ID (big-endian); must be a special NPC (`0xD…`/`0xE…`); Pelly is `0xD003` |
| 253 | 1 | position in the header where the game inserts the player's name |
| 254 | 2 | card number (big-endian); the game accepts each card number once per day |

Text uses the US *Animal Crossing* character set (`tools/charmaps.json`, `us`).

### US design (0x220 bytes)

| Offset | Size | Field |
|---|---|---|
| 0x00 | 16 | name |
| 0x10 | 1 | palette |
| 0x20 | 0x200 | 32×32 pixels, 4 bits each |

## e+ villager card (C)

A "GameCube card" (scan status 6). A letter block at `0x4E`, then Yaz0-compressed villager data (`"Yaz0"` at `0x4E + 147`). The letter block:

| Offset | Size | Field |
|---|---|---|
| +0 | 6 | sender's name |
| +6 | 1 | paper |
| +7 | 1 | position in the header where the player's name goes (≤ 10) |
| +8 | 10 | header |
| +18 | 96 | body |
| +114 | 16 | footer |
| +130 | 2 | gift (item ID, big-endian; uses the same IDs as the US game) |
| +132 | 1 | card number |

Text uses the e+ character set (`tools/charmaps.json`, `eplus`): hiragana, katakana, digits, Latin letters and symbols, one byte per character.

## e+ design card (D)

Type `12 14` like a US design card. The VPK0 block unpacks to 0x220 bytes:

| Offset | Size | Field |
|---|---|---|
| 0x00 | 10 | name (e+ character set) |
| 0x0A | 1 | palette |
| 0x20 | 0x200 | 32×32 pixels, 4 bits each |

## e+ town tune card (K)

At `data_off`: the byte `0x0E`, then 16 notes, each 0–15.

## Unknown-card dump (flash sector, 4 KB)

| Offset | Size | Field |
|---|---|---|
| 0x00 | 8 | `ACEDUMP1` |
| 0x08 | 4 | dump number |
| 0x10 | 4 | length (0x81C) |
| 0x20 | 0x81C | the scan buffer |

`tools/extract_dumps.py <e-Reader+ save> <folder>` writes each dump both as the scan buffer (`dumpNN_reduced.raw`, 2076 bytes) and rebuilt as a raw card (`dumpNN.bin`, 2112 bytes). mGBA can scan either.

## e-Reader program container (`my_original.bin`)

| Offset | Size | Field |
|---|---|---|
| 0x000 | 0x800 | texture data used by the game (not sent) |
| 0x800 | 4 | CRC-32 (filled in by the game before sending) |
| 0x804 | 0x24 | title, "Animal Crossing" |
| 0x828 | 4 | flags |
| 0x82C | 4 | size of what follows the header (filled in by the game) |
| 0x830 | 4 | second size (0) |
| 0x834 | 2 | length of the VPK0 data |
| 0x836 | … | VPK0-compressed program image, loaded at `0x02000000` |

The CRC is CRC-32 with the reflected polynomial `0xEDB88320`, initial value `0xAA478422` and no final XOR, over everything after the CRC field (`tools/eprog.py`).
