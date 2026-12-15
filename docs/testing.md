# Testing

The patch is tested in three layers: automated tests on a PC, scripted emulator runs of the real e-Reader+ software, and real hardware.

## Real hardware

**Setup:** Japanese Wii (RVL-001), softmodded, running GameCube games through Nintendont (via USB Loader GX) with Native Control on; GBA SP; official GameCube–GBA cable (DOL-011); Japanese Card e-Reader+ (`PSAJ`); Japanese Card-e+ cards.

**US disc (GAFE01), versions 2.x:**

| Card | Result | Gift ID in the card data |
|---|---|---|
| 06-C053 (villager) | letter + ? Block | `0x3318` |
| 06-C017 (villager) | letter + Harvest Lamp | `0x32D0` |
| 06-C032 (villager) | letter + Starman | `0x331C` |
| 06-C033 (villager) | letter + Mochi Pestle | not recorded |
| 06-K005 (town tune) | correct town tune | — |
| 06-D005 (design) | design, name "Samusu no suutsu" | — |

**Animal Crossing Deluxe 0.43.3:**

- 2.2: letters, presents and designs all work.
- 2.3: island transfer to the GBA works (it hung before the fix).

**2.4:** not tested on hardware yet. It adds three lines to 2.3's card handling: US *Animal Crossing* cards, which the Japanese reader flags as foreign-region, go to the US program instead of being saved as unknown cards. Everything else is the same code as 2.3. The patcher in this repository produces disc images byte-identical to the 2.4 build.

## Emulator

[`harness/`](../harness) runs the Japanese e-Reader+ ROM in mGBA and plays the GameCube's side of the link cable: it sends the program exactly as the game does, requests a card, feeds in a scan, and checks the bytes that come back. For every version:

- the program transfers, starts, and shows readable text
- each e+ card type (villager letters, designs, town tunes) returns the expected US-format data at the right game location and "Wrong card type." elsewhere
- unknown cards are saved to flash and numbered

For 2.4 and this release:

- US letter, design and town tune cards (built with the templates from HunterRDev's e-Reader Card Creator) arrive exactly as stored on the card
- the reader's flash memory: which sectors a program transfer erases and which survive (see [how-it-works.md](how-it-works.md#unknown-cards-and-the-e-readers-flash-memory))
- the documented harness flow in [`harness/README.md`](../harness/README.md), run end to end with a program built by this repository's patcher

## Automated tests

```sh
python -m unittest discover -s tests -v
```

Python 3.7+ and, for the C tests, `gcc`. No game data needed: every input is generated.

| Test | What it checks |
|---|---|
| `test_romaji.py` | readable examples; the C converter that runs on the e-Reader+ gives the same output as the Python reference on 35,000 generated texts (quotes, ellipses, particles, names) |
| `test_letter.py` | letter layout (name position, line wrapping, gift validation, sender) and C vs Python on 3,000 generated letters and 300 designs |
| `test_vpk0.py` | the patcher's compressor round-trips and is deterministic |
| `test_patcher.py` | whole patch runs on synthetic disc images: in-place and appended archives, the reader-ID change, the Deluxe island fix (16-byte, 8-byte and already-aligned cases), re-running, byte-exact undo, and refusals (wrong game, modified files, missing backup, older versions) |
| `test_tables.py` | `hook/romaji_tables.h` matches its generator |

The GitHub workflow also builds the hook with `arm-none-eabi-gcc` 13.2.1 and checks that it's byte-identical to the code embedded in the patcher (`python tools/build_patcher.py --check`).

**Before release** the patcher was also run on real disc images (Deluxe 0.43.3, and stand-in US images containing the real game archive) and compared byte for byte with the build tested on hardware; upgrades from every earlier version and undo were checked the same way. Those images aren't included, for legal reasons.

## Not tested

- US cards on a Japanese reader, on hardware
- Deluxe versions other than 0.43.3
- original GBA (only GBA SP), GameCube instead of Wii, other loaders than Nintendont, Dolphin
