# Animal Crossing Deluxe: the GBA island transfer bug

**Symptom.** On real hardware, Deluxe 0.43.3 detects a connected GBA but never finishes sending the island program to it; the transfer screen waits forever. In Dolphin it works. The Deluxe developer has acknowledged the bug ("it'll be fixed in the next patch").

**Cause.** A data block used by the GBA boot handshake isn't aligned to 32 bytes in Deluxe's build, and on a real GameCube the CPU cache then throws away part of it.

This page is written for the Deluxe developers as much as for players. `ac_ereader_jp_patch.py` applies the fix automatically to a Deluxe ISO, whether or not you use an e-Reader.

## Details

The Dolphin SDK's GBA library keeps one `GBASecParam` block per controller port:

```c
static GBASecParam SecParams[4];          // GBA.c; 4 x 0x40 bytes
// GBAInit():  __GBA[chan].param = &SecParams[chan];
```

During the boot handshake, `__GBAX02` fills in the block and hands it to the DSP, which computes the encryption keys:

```c
param->out = &param->keyA;                // field at offset 0x10
DCInvalidateRange(&param->keyA, 32);      // keyA is at offset 0x20
DCFlushRange(param, 32);                  // write bytes 0x00-0x1F to memory for the DSP
```

This assumes the block starts on a 32-byte cache-line boundary. If the block sits 16 bytes off a boundary:

1. `&param->keyA` is no longer line-aligned, so `DCInvalidateRange(&param->keyA, 32)` invalidates the cache line that also holds `param->out`. The pointer that was just written, still only in the cache, is thrown away.
2. `DCFlushRange` then writes the stale `out` from memory, and the DSP writes the keys to the wrong address.
3. The handshake check fails and `mGcgba_Boot` retries forever.

Dolphin doesn't emulate the CPU's data cache, so the writes are never lost there, which is why the bug only shows on hardware.

## Which Deluxe versions are affected

Checked by rebuilding each Deluxe release from its patch files and reading `GBAInit`:

| Deluxe version | `SecParams` alignment |
|---|---|
| 0.38.x | aligned (same as the US game) |
| 0.39.0 – 0.41.2 | 8 bytes off |
| 0.42.0 and later | 16 bytes off (at `0x801FD190` in 0.43.3) |

## The fix

**In source:** align the array.

```c
static GBASecParam SecParams[4] ATTRIBUTE_ALIGN(32);
```

**What the patcher does on a built ISO:** it finds `GBAInit` by its instruction pattern (`stw r28,0xF8(r29)` followed by `addi r29,r29,0x100` and `addi r28,r28,0x40`, with the array address loaded by `lis`/`addi` just before) and changes two instructions so the four blocks start on aligned addresses inside the same array:

| Address (0.43.3) | ISO offset | Before | After |
|---|---|---|---|
| `0x800437A4` | `0x5E704` | `addi r28,r3,-0x2E70` (start `0x801FD190`) | `addi r28,r3,-0x2E60` (start `0x801FD1A0`) |
| `0x800437CC` | `0x5E72C` | `addi r28,r28,0x40` (stride 0x40) | `addi r28,r28,0x20` (stride 0x20) |

The start is rounded up to the next 32-byte boundary, and the stride shrinks so the four blocks still fit inside the original 0x100-byte array without touching whatever follows it. The blocks then overlap by 32 bytes. That's harmless here because only one GBA is booted at a time and each boot rewrites its own block; the source fix above has no such trade-off.

The patcher computes the change from the instructions it finds, so it also handles the 8-byte offset of 0.39–0.41. If a future Deluxe release aligns the array, it detects that and changes nothing. `--undo` restores the original instructions.

**Tested:** island transfer on Deluxe 0.43.3, on a Wii running Nintendont with a GBA SP and the official cable.
