# Changelog

Versions before 2.4.0 were shared privately for testing; their internal names are in brackets. The patcher recognises all of them and upgrades an image patched with any of them (keep the `.acejp-backup` file).

## 2.4.0 (October 2026), first public release

- **US *Animal Crossing* cards on the Japanese reader.** The reader flags US cards as foreign-region but still decodes them fully; letter, design and town tune cards are now passed to the US program instead of being saved as unknown cards. Tested in the emulator; not yet on hardware. [phase2.4-uscards]
- The patcher no longer contains any Nintendo code. It builds the patched e-Reader program from the copy on your disc and checks the result against the tested build. Disc images it produces are byte-identical to the private 2.4 build.
- Source, generators, tests, test harness and documentation published.

## 2.3

- **Deluxe: GBA island transfer fixed** on real hardware (the GBA boot handshake's data blocks are now 32-byte aligned). See [docs/deluxe-island-fix.md](docs/deluxe-island-fix.md). Hardware-tested on Deluxe 0.43.3.

## 2.2

- **Animal Crossing Deluxe support** (GADEXX). Hardware-tested on Deluxe 0.43.3.
- The reader-ID check is changed on the disc (`PSAE` → `PSAJ`), so the Gecko code is no longer needed.

## 2.1

- Romaji: quotes, `･･` as "...", a quotative `って` split off as "tte", a header ending in へ becomes a comma after your name.

## 2.0 [phase2-letters]

- **Villager cards → letters** in romaji, with the card's gift, sent by Pelly.
- **Design cards** and **town tune cards**.
- Hardware-tested on the US disc.

## 1.0 [phase1b]

- Readable text on the Japanese e-Reader+ (ASCII → Shift-JIS).
- Unknown cards saved to the reader's flash memory, for studying their formats.
- Needed the Gecko code `040DAA5C 5053414A` for the reader check.
