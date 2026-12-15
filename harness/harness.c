// e-Reader test harness on libmgba: scripted input, screenshots, GameCube-side JOY bus emulation.
#include <mgba/core/core.h>
#include <mgba/core/config.h>
#include <mgba/core/serialize.h>
#include <mgba/core/log.h>
#include <mgba/gba/core.h>
#include <mgba/gba/interface.h>
#include <mgba/internal/gba/gba.h>
#include <mgba/internal/gba/sio.h>
#include <mgba/internal/gba/cart/ereader.h>
#include <mgba/internal/arm/arm.h>
#include <mgba-util/vfs.h>
#include <mgba-util/image/png-io.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <stdarg.h>

static struct mCore* core;
static struct GBA* gba;
static mColor vbuf[256 * 160];
static uint32_t keys = 0;
static int verbose = 0;
static unsigned long frameCount = 0;

static bool joyHandles(struct GBASIODriver* d, enum GBASIOMode m) { (void) d; return m == GBA_SIO_JOYBUS; }
static struct GBASIODriver joydrv;

static void logger_log(struct mLogger* l, int cat, enum mLogLevel level, const char* fmt, va_list args) {
	(void) l;
	if (!verbose && level > mLOG_WARN) return;
	if (!verbose && level == mLOG_STUB) return;
	const char* cn = mLogCategoryName(cat);
	if (cn && strstr(cn, "Pak Hardware") && !verbose) return;
	if (verbose < 2 && cn && !strcmp(cn, "GBA SIO") && level >= mLOG_DEBUG) return;
	fprintf(stderr, "[%s %d] ", cn ? cn : "?", level);
	vfprintf(stderr, fmt, args);
	fprintf(stderr, "\n");
}
static struct mLogger logger = { .log = logger_log };

static void trace_frames(int frames);
static int nTraceGlobal = 0;
static void run_frames(int n) {
	if (nTraceGlobal) { trace_frames(n); return; }
	for (int i = 0; i < n; ++i) { core->setKeys(core, keys); core->runFrame(core); ++frameCount; }
}
static void run_steps(int n) { for (int i = 0; i < n; ++i) core->step(core); }

static void shot(const char* path) {
	struct VFile* vf = VFileOpen(path, O_CREAT | O_TRUNC | O_WRONLY);
	if (!vf) { fprintf(stderr, "cannot open %s\n", path); return; }
	png_structp png = PNGWriteOpen(vf);
	png_infop info = PNGWriteHeader(png, 240, 160, mCOLOR_NATIVE);
	PNGWritePixels(png, 240, 160, 256, vbuf, mCOLOR_NATIVE);
	PNGWriteClose(png, info);
	vf->close(vf);
}

/* ---- GameCube side of the JOY bus ---- */
static uint8_t gc_status(void) { uint8_t d[5] = {0}; GBASIOJOYSendCommand(&joydrv, JOY_POLL, d); return d[2]; }
static uint8_t gc_reset(void) { uint8_t d[5] = {0}; GBASIOJOYSendCommand(&joydrv, JOY_RESET, d); return d[2]; }
static uint32_t gc_read(uint8_t* st) { uint8_t d[5] = {0}; GBASIOJOYSendCommand(&joydrv, JOY_TRANS, d); if (st) *st = d[4]; return d[0] | (d[1] << 8) | (d[2] << 16) | ((uint32_t) d[3] << 24); }
static uint8_t gc_write(uint32_t v) { uint8_t d[5] = { v, v >> 8, v >> 16, v >> 24, 0 }; GBASIOJOYSendCommand(&joydrv, JOY_RECV, d); return d[0]; }
#define JSTAT_RECV 0x02
#define JSTAT_SEND 0x08
#define JSTAT_PSF0 0x10
#define JSTAT_PSF1 0x20
#define LE4(s) ((uint32_t)(s)[0] | ((uint32_t)(s)[1] << 8) | ((uint32_t)(s)[2] << 16) | ((uint32_t)(s)[3] << 24))

static const int GAP = 4000; // CPU steps between GC bus commands

// Mirrors mGcgba_send_eAppri() from ac-decomp (JoyBoot.c), with the load magic configurable.
static int send_eappli(const uint8_t* prog, uint32_t size, const char* magic, int maxFrames) {
	int stage = 0; uint32_t ofs = 0; int frames = 0;
	uint32_t mg = LE4((const uint8_t*) magic);
	while (frames < maxFrames) {
		uint8_t st = gc_status();
		switch (stage) {
		case 0:
			if ((st & JSTAT_SEND) && (st & JSTAT_PSF1)) {
				uint32_t r = gc_read(&st);
				if (r == mg) { stage = 1; fprintf(stderr, "eappli: got magic after %d frames\n", frames); }
				else fprintf(stderr, "eappli: got %08x\n", r);
			} else gc_reset();
			break;
		case 1: gc_write(mg); stage = 3; break;
		case 3:
			if ((st & JSTAT_PSF0) && (st & JSTAT_PSF1)) { gc_write(size); stage = 4; fprintf(stderr, "eappli: sent size %u\n", size); }
			break;
		case 4:
			if (st & JSTAT_SEND) { uint32_t r = gc_read(&st); if (r == size) { stage = 5; ofs = 0; fprintf(stderr, "eappli: size echoed\n"); } else fprintf(stderr, "eappli: size echo mismatch %08x\n", r); }
			break;
		case 5:
			if (ofs >= size / 4) { stage = 6; fprintf(stderr, "eappli: data sent (%u words) at frame %d\n", ofs, frames); break; }
			if ((st & 0x30) != 0x30) { fprintf(stderr, "eappli: lost flags during data (st=%02x ofs=%u)\n", st, ofs); return 1; }
			if (!(st & JSTAT_RECV)) { gc_write(LE4(prog + ofs * 4)); ++ofs; }
			run_steps(GAP);
			continue;
		case 6:
			fprintf(stderr, "eappli: transfer complete\n");
			return 0;
		}
		run_frames(1); ++frames;
	}
	fprintf(stderr, "eappli: timeout at stage %d\n", stage);
	return 2;
}

/* ---- PC tracing ---- */
static uint32_t tracePCs[64]; static int nTrace = 0;
static int traceStr = 0;
static uint32_t curPC(void) {
	struct ARMCore* cpu = core->cpu;
	int thumb = cpu->executionMode == MODE_THUMB;
	return cpu->gprs[ARM_PC] - (thumb ? 4 : 8);
}
static void printstr(uint32_t a) {
	fprintf(stderr, " \"");
	for (int i = 0; i < 64; ++i) { uint8_t c = core->rawRead8(core, a + i, -1); if (!c) break; if (c >= 32 && c < 127) fputc(c, stderr); else fprintf(stderr, "\\x%02x", c); }
	fprintf(stderr, "\"");
}
static void trace_frames(int frames) {
	struct ARMCore* cpu = core->cpu;
	unsigned long target = frameCount + frames;
	uint32_t lastFrame = core->frameCounter(core);
	while (frameCount < target) {
		uint32_t pc = curPC();
		for (int i = 0; i < nTrace; ++i) if (pc == tracePCs[i]) {
			fprintf(stderr, "[f%lu] hit %08x r0=%08x r1=%08x r2=%08x r3=%08x lr=%08x sp=%08x [sp]=%08x %08x %08x %08x",
				frameCount, pc, cpu->gprs[0], cpu->gprs[1], cpu->gprs[2], cpu->gprs[3], cpu->gprs[14], cpu->gprs[13],
				core->rawRead32(core, cpu->gprs[13], -1), core->rawRead32(core, cpu->gprs[13] + 4, -1), core->rawRead32(core, cpu->gprs[13] + 8, -1), core->rawRead32(core, cpu->gprs[13] + 12, -1));
			if (traceStr) { for (int r = 1; r <= 3; ++r) { uint32_t v = cpu->gprs[r]; if ((v >> 24) == 2 || (v >> 24) == 3 || (v >> 24) == 8) printstr(v); } }
			fprintf(stderr, "\n");
		}
		core->setKeys(core, keys);
		core->step(core);
		uint32_t fc = core->frameCounter(core);
		if (fc != lastFrame) { lastFrame = fc; ++frameCount; }
	}
}

/* ---- GameCube side of mGcgba_Read() (eTM / town tune / needlework), ported from ac-decomp JoyBoot.c ---- */
static int gc_read_letter(uint32_t scanCmd, uint8_t* out, int outSize, int maxFrames, const char* cardPath) {
	int stage = 0, awaiting = 0, scanState = 0, recvState = 0, ofs = 0, pk = 0, cardQueued = 0;
	uint32_t blk = 0, tot = 0; int ckValid = 0, ckInvalid = 0;
	for (int f = 0; f < maxFrames; ++f) {
		if (stage == 0) {
			uint8_t st = gc_status();
			if (awaiting) { gc_write(LE4((const uint8_t*) "JFAG")); stage = 1; fprintf(stderr, "read: connected (frame %d)\n", f); }
			else { if (st & JSTAT_SEND) { uint32_t r = gc_read(&st); if (r == LE4((const uint8_t*) "AAFJ")) awaiting = 1; } if (!awaiting) gc_reset(); }
		} else if (stage == 1) {
			uint8_t st = gc_status();
			if (scanState == 1) {
				if (st & JSTAT_SEND) {
					uint32_t r = gc_read(&st);
					if (r == 0xFFFE0208) { stage = 2; fprintf(stderr, "read: scan finished (frame %d)\n", f); }
					else if (r == 0xFFFE020A) { }
					else { fprintf(stderr, "read: scan error reply %08x (frame %d)\n", r, f); return 1; }
				} else { gc_write(0xFFFE0109); gc_reset(); }
			} else if (st & JSTAT_SEND) {
				uint32_t r = gc_read(&st);
				if (r == 0xFFFE0208) { scanState = 1; fprintf(stderr, "read: scan acknowledged (frame %d)\n", f); }
				else if (r == 0xFFFE020A) { }
				else { fprintf(stderr, "read: bad ack %08x\n", r); return 1; }
			} else { gc_write(scanCmd); gc_reset(); }
			if (getenv("SHOTEVERY") && f % atoi(getenv("SHOTEVERY")) == 0) { char fn[64]; snprintf(fn, sizeof(fn), "scan_%04d.png", f); shot(fn); }
			if (scanState == 1 && !cardQueued && cardPath && f > (getenv("CARDDELAY") ? atoi(getenv("CARDDELAY")) : 30)) {
				size_t sz; FILE* cf = fopen(cardPath, "rb");
				if (cf) { uint8_t cb[4096]; sz = fread(cb, 1, sizeof(cb), cf); fclose(cf); GBACartEReaderQueueCard(gba, cb, sz); fprintf(stderr, "read: queued %s (%zu)\n", cardPath, sz); }
				cardQueued = 1;
			}
		} else {
			for (int a = 0; a < 24; ++a) {
				uint8_t st = gc_status();
				if (st & JSTAT_SEND) {
					uint32_t d = gc_read(&st);
					if (recvState == 0) { if (d == 0xFFFE0204) { recvState = 1; ofs = 0; pk = 0; blk = 0; tot = 0; } }
					else if (recvState == 1) {
						if (ofs == outSize / 4) { tot += d; if (tot == 0xFFFFFFFF) ckValid = 1; else ckInvalid = 1; recvState = 2; }
						else if ((pk & 0xFF) == 0xFF) { blk += d; if (blk != 0xFFFFFFFF) { fprintf(stderr, "read: block checksum error\n"); return 2; } blk = 0; }
						else { memcpy(out + ofs * 4, &d, 4); blk += d; tot += d; ofs++; }
						pk++;
					} else {
						if (d == 0xFFFE0208) { fprintf(stderr, "read: SUCCESS, %d bytes, checksum %s (frame %d)\n", ofs * 4, ckValid ? "ok" : "BAD", f); return ckValid ? 0 : 3; }
						if (d == 0xFFFE0209) { fprintf(stderr, "read: GBA reported error\n"); return 4; }
					}
				}
				uint32_t cmd = ckValid ? 0xFFFE0106 : ckInvalid ? 0xFFFE0107 : 0xFFFE010A;
				gc_write(cmd);
				run_steps(GAP);
			}
		}
		run_frames(1);
	}
	fprintf(stderr, "read: timeout at stage %d\n", stage);
	return 5;
}

static void dumpmem(uint32_t addr, uint32_t len, const char* path) {
	FILE* f = fopen(path, "wb");
	for (uint32_t i = 0; i < len; ++i) { uint8_t b = core->rawRead8(core, addr + i, -1); fputc(b, f); }
	fclose(f);
}

static int keybit(const char* k) {
	static const char* names[] = { "A", "B", "SELECT", "START", "RIGHT", "LEFT", "UP", "DOWN", "R", "L" };
	for (int i = 0; i < 10; ++i) if (!strcasecmp(k, names[i])) return 1 << i;
	return 0;
}

static uint8_t* loadfile(const char* p, size_t* sz) {
	FILE* f = fopen(p, "rb"); if (!f) { fprintf(stderr, "cannot read %s\n", p); return NULL; }
	fseek(f, 0, SEEK_END); *sz = ftell(f); fseek(f, 0, SEEK_SET);
	uint8_t* b = malloc(*sz + 4); if (fread(b, 1, *sz, f) != *sz) fprintf(stderr, "short read\n"); fclose(f); return b;
}

int main(int argc, char** argv) {
	if (argc < 4) { fprintf(stderr, "usage: %s rom bios script\n", argv[0]); return 1; }
	mLogSetDefaultLogger(&logger);
	core = mCoreFind(argv[1]);
	if (!core || !core->init(core)) { fprintf(stderr, "core init failed\n"); return 1; }
	mCoreInitConfig(core, NULL);
	mCoreConfigSetValue(&core->config, "useBios", "1");
	mCoreConfigSetValue(&core->config, "skipBios", "1");
	core->setVideoBuffer(core, vbuf, 256);
	if (!mCoreLoadFile(core, argv[1])) { fprintf(stderr, "rom load failed\n"); return 1; }
	struct VFile* bios = VFileOpen(argv[2], O_RDONLY);
	core->loadBIOS(core, bios, 0);
	const char* savePath = getenv("SAVE");
	if (savePath) { struct VFile* sv = VFileOpen(savePath, O_CREAT | O_RDWR); core->loadSave(core, sv); }
	mCoreLoadConfig(core);
	core->reset(core);
	gba = core->board;
	memset(&joydrv, 0, sizeof(joydrv));
	joydrv.handlesMode = joyHandles;
	GBASIOSetDriver(&gba->sio, &joydrv);

	FILE* sc = !strcmp(argv[3], "-") ? stdin : fopen(argv[3], "r");
	char line[512];
	while (fgets(line, sizeof(line), sc)) {
		char cmd[64] = {0}, a1[256] = {0}, a2[256] = {0}, a3[256] = {0};
		if (line[0] == '#' || sscanf(line, "%63s %255s %255s %255s", cmd, a1, a2, a3) < 1) continue;
		if (!strcmp(cmd, "frames")) run_frames(atoi(a1));
		else if (!strcmp(cmd, "trace")) { nTrace = 0; char* t = strtok(line + 6, " ,\n"); while (t && nTrace < 64) { tracePCs[nTrace++] = strtoul(t, 0, 16); t = strtok(NULL, " ,\n"); } fprintf(stderr, "tracing %d pcs\n", nTrace); }
		else if (!strcmp(cmd, "tracestr")) traceStr = atoi(a1);
		else if (!strcmp(cmd, "traceall")) nTraceGlobal = atoi(a1);
		else if (!strcmp(cmd, "tframes")) trace_frames(atoi(a1));
		else if (!strcmp(cmd, "steps")) { int n = atoi(a1); for (int i = 0; i < n; ++i) { fprintf(stderr, "%08x ", curPC()); core->step(core); } fprintf(stderr, "\n"); }
		else if (!strcmp(cmd, "readletter")) { uint8_t buf[2048]; memset(buf, 0, sizeof(buf)); int rs = getenv("READSIZE") ? atoi(getenv("READSIZE")) : 256; int r = gc_read_letter(strtoul(a1, 0, 16), buf, rs, 3000, a3[0] ? a3 : NULL); fprintf(stderr, "readletter result %d\n", r); if (r == 0) { FILE* o = fopen(a2, "wb"); fwrite(buf, 1, rs, o); fclose(o); } }
		else if (!strcmp(cmd, "press")) { int b = keybit(a1); int n = a2[0] ? atoi(a2) : 6; keys |= b; run_frames(n); keys &= ~b; run_frames(a3[0] ? atoi(a3) : 10); }
		else if (!strcmp(cmd, "hold")) keys |= keybit(a1);
		else if (!strcmp(cmd, "release")) keys &= ~keybit(a1);
		else if (!strcmp(cmd, "shot")) shot(a1);
		else if (!strcmp(cmd, "verbose")) verbose = atoi(a1);
		else if (!strcmp(cmd, "save")) { struct VFile* vf = VFileOpen(a1, O_CREAT | O_TRUNC | O_RDWR); mCoreSaveStateNamed(core, vf, SAVESTATE_ALL); vf->close(vf); }
		else if (!strcmp(cmd, "load")) { struct VFile* vf = VFileOpen(a1, O_RDONLY); if (vf) { mCoreLoadStateNamed(core, vf, SAVESTATE_ALL); vf->close(vf); } else fprintf(stderr, "no state %s\n", a1); }
		else if (!strcmp(cmd, "dump")) dumpmem(strtoul(a1, 0, 16), strtoul(a2, 0, 16), a3);
		else if (!strcmp(cmd, "poke8")) core->rawWrite8(core, strtoul(a1, 0, 16), -1, strtoul(a2, 0, 16));
		else if (!strcmp(cmd, "poke32")) core->rawWrite32(core, strtoul(a1, 0, 16), -1, strtoul(a2, 0, 16));
		else if (!strcmp(cmd, "pc")) { struct ARMCore* cpu = core->cpu; fprintf(stderr, "frame %lu PC=%08x LR=%08x SP=%08x CPSR=%08x\n", frameCount, cpu->gprs[15], cpu->gprs[14], cpu->gprs[13], cpu->cpsr.packed); }
		else if (!strcmp(cmd, "sendprog")) { size_t sz; uint8_t* p = loadfile(a1, &sz); if (p) { int r = send_eappli(p, sz, a2[0] ? a2 : "PSAJ", a3[0] ? atoi(a3) : 3000); fprintf(stderr, "sendprog result %d\n", r); free(p); } }
		else if (!strcmp(cmd, "gcwrite")) { uint8_t s = gc_write(strtoul(a1, 0, 16)); fprintf(stderr, "gcwrite %s st=%02x\n", a1, s); }
		else if (!strcmp(cmd, "gcread")) { uint8_t s; uint32_t v = gc_read(&s); fprintf(stderr, "gcread %08x st=%02x\n", v, s); }
		else if (!strcmp(cmd, "gcstatus")) fprintf(stderr, "gcstatus %02x\n", gc_status());
		else if (!strcmp(cmd, "card")) { size_t sz; uint8_t* p = loadfile(a1, &sz); if (p) { GBACartEReaderQueueCard(gba, p, sz); fprintf(stderr, "queued card %s (%zu bytes)\n", a1, sz); free(p); } }
		else if (!strcmp(cmd, "echo")) fprintf(stderr, "%s", line + 5);
		else fprintf(stderr, "unknown command %s\n", cmd);
		fflush(stderr);
	}
	core->deinit(core);
	return 0;
}
