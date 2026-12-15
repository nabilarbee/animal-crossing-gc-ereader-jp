// Hook layer for the US Animal Crossing e-Reader program running on a Japanese e-Reader+ (PSAJ).
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32;
typedef int (*api_t)(int, int, int, int);

api_t g_orig_api;

#include "romaji.c"
#include "letter.c"

/* e-Reader+ (PSAJ) ROM routines (THUMB) */
#define ROM_FLASH_READ   ((void (*)(int, void*))0x0802b625)   /* read 4KB sector */
#define ROM_FLASH_WRITE  ((int (*)(int, const void*))0x0802b63d) /* write 4KB sector, 0=ok */

#define API_VECTOR (*(volatile u32*)0x030075FC)
extern void api_stub(void);

static u8 sjis_buf[160];
#define SECTOR_BUF ((u8*)0x0201E000)   /* below the e-Reader+ API heap (0x0201F800) */

/* message strings in the original program that we may substitute */
#ifndef REGION_POS
#define REGION_POS 0x0404
#endif
#ifndef TEXT_W
#define TEXT_W 196
#endif
#define STR_NOT_CHAR   0x02002b58
#define STR_NOT_DESIGN 0x02002b10
#define STR_NOT_TUNE   0x02002af8
#define STR_CARD_PLS   0x02002b40
#define STR_PROPER     0x02002b28

static int g_dump_slot;      /* 0 = none, else 1-based card number saved */
static int g_dump_fail;

void hook_init(void) {
    /* Only hook on the Japanese Card e-Reader+ (game code PSAJ); on any other
       e-Reader the original program runs unchanged. */
    if (*(volatile u32*)0x080000AC != 0x4A415350) return;
    g_orig_api = (api_t)API_VECTOR;
    API_VECTOR = (u32)api_stub;
}

static void put2(u8** p, int a, int b) { (*p)[0] = a; (*p)[1] = b; *p += 2; }

static const char* to_sjis(const char* s) {
    u8* o = sjis_buf; u8* end = sjis_buf + sizeof(sjis_buf) - 3;
    while (*s && o < end) {
        int c = (u8)*s++;
        if (c >= 'A' && c <= 'Z') put2(&o, 0x82, 0x60 + c - 'A');
        else if (c >= 'a' && c <= 'z') put2(&o, 0x82, 0x81 + c - 'a');
        else if (c >= '0' && c <= '9') put2(&o, 0x82, 0x4F + c - '0');
        else if (c >= 0x81) { o[0] = c; o[1] = (u8)*s; if (*s) s++; o += 2; } /* already SJIS */
        else {
            int t;
            switch (c) {
            case ' ': t = 0x40; break; case '.': t = 0x44; break; case ',': t = 0x43; break;
            case '-': t = 0x7C; break; case '!': t = 0x49; break; case '?': t = 0x48; break;
            case ':': t = 0x46; break; case '\'': t = 0x66; break; case '(': t = 0x69; break;
            case ')': t = 0x6A; break; case '/': t = 0x5E; break; case '#': t = 0x94; break;
            case '&': t = 0x95; break; case '+': t = 0x7B; break; case '"': t = 0x68; break;
            default: t = 0x45; break; /* middle dot */
            }
            put2(&o, 0x81, t);
        }
    }
    o[0] = 0; o[1] = 0;
    return (const char*)sjis_buf;
}

static char numbuf[24];
static const char* fmt_slot(const char* pre, int n) {
    char* o = numbuf; while (*pre) *o++ = *pre++;
    int t = 0; while (n >= 10) { n -= 10; ++t; }
    if (t) *o++ = '0' + t;
    *o++ = '0' + n; *o++ = '.'; *o = 0;
    return numbuf;
}

static const struct { u32 ptr; const char* txt; } rewrites[] = {
    { 0x02002c14, "Now standing by..." },
    { 0x02002b84, "Processing failed." },
    { 0x02002b58, "Wrong card type." },
    { 0x02002b10, "Wrong card type." },
    { 0x02002af8, "Wrong card type." },
    { 0x02002b40, "Please swipe a" },
};

static const char* substitute(u32 s) {
    if (g_dump_slot || g_dump_fail) {
        if (s == STR_NOT_CHAR || s == STR_NOT_DESIGN || s == STR_NOT_TUNE)
            return "Unknown card.";
        if (s == STR_CARD_PLS)
            return g_dump_fail ? "Dump memory is full." : fmt_slot("Saved as dump #", g_dump_slot);
        if (s == STR_PROPER)
            return "";
    }
    if (s == STR_PROPER) {
        int t = *(volatile u8*)0x0200773c;   /* card type the GameCube asked for */
        return t == 0 ? "design card." : t == 1 ? "town tune card." : "character card.";
    }
    for (unsigned i = 0; i < sizeof(rewrites) / sizeof(rewrites[0]); ++i)
        if (rewrites[i].ptr == s) return rewrites[i].txt;
    return (const char*)s;
}

/* ---- card dumping to e-Reader+ flash ---- */
static const u8 dump_sectors[] = { 0x07,0x08,0x09,0x0A,0x0B,0x0C, 0x16,0x17,0x18,0x19,0x1A,0x1B,0x1C,0x1D,0x1E };   /* 0x10-0x15: the stored program */
#define NDUMP (sizeof(dump_sectors))
static const char MAGIC[8] = { 'A','C','E','D','U','M','P','1' };

static int is_dump(const u8* p) { for (int i = 0; i < 8; ++i) if (p[i] != (u8)MAGIC[i]) return 0; return 1; }

static int same(const u8* a, const u8* b, int n) { for (int i = 0; i < n; ++i) if (a[i] != b[i]) return 0; return 1; }

/* Save the scan buffer into a free dump sector. Returns the dump number (existing one if the
   same card was already saved), 0 if there is no free slot. */
static int dump_card(const u8* buf, int len) {
    u32 maxseq = 0; int freeidx = -1;
    for (unsigned i = 0; i < NDUMP; ++i) {
        ROM_FLASH_READ(dump_sectors[i], SECTOR_BUF);
        if (is_dump(SECTOR_BUF)) {
            u32 seq = *(u32*)(SECTOR_BUF + 8);
            if (*(u32*)(SECTOR_BUF + 0x10) == (u32)len && same(SECTOR_BUF + 0x20, buf, len)) return (int)seq;
            if (seq > maxseq) maxseq = seq;
        }
        else if (freeidx < 0) freeidx = i;
    }
    if (freeidx < 0) return 0;
    u8* s = SECTOR_BUF;
    for (int i = 0; i < 0x1000; ++i) s[i] = 0;
    for (int i = 0; i < 8; ++i) s[i] = MAGIC[i];
    *(u32*)(s + 8) = maxseq + 1;
    *(u32*)(s + 0x0C) = 0;
    *(u32*)(s + 0x10) = len;
    for (int i = 0; i < len && i < 0x1000 - 0x20; ++i) s[0x20 + i] = buf[i];
    if (ROM_FLASH_WRITE(dump_sectors[freeidx], s) != 0) return 0;
    return (int)(maxseq + 1);
}

#define SCAN_LEN 0x81C
#define REQ_TYPE (*(volatile u8*)0x0200773c)   /* 0 design, 1 town tune, 2 character */

static int data_off(const u8* buf) { return ((*(const u16*)(buf + 0x4e)) & 0x7fff) + 0x50; }

/* US card type at the data offset: 0 design, 1 town tune, 2 character, -1 none */
static int us_type(const u8* buf) {
    int off = data_off(buf);
    if (off + 2 > SCAN_LEN) return -1;
    u8 a = buf[off], b = buf[off + 1];
    if (a == 0x12 && b == 0x14) return 0;
    if (a == 0x04 && b == 0x20) return 1;
    if (a == 0x03 && b == 0x10) return 2;
    return -1;
}

/* Japanese town tune card (Card-e+ "K" cards): 0x0E followed by 16 notes (0-15).
   Rewritten in place into the US town tune layout the program expects. */
static int convert_jp_tune(u8* buf) {
    int off = data_off(buf);
    if (off + 17 > SCAN_LEN || buf[off] != 0x0E) return 0;
    u8 notes[16];
    for (int i = 0; i < 16; ++i) { notes[i] = buf[off + 1 + i]; if (notes[i] > 15) return 0; }
    *(u16*)(buf + 0x4e) = 0;
    buf[0x50] = 0x04; buf[0x51] = 0x20;
    for (int i = 0; i < 16; ++i) buf[0x52 + i] = notes[i];
    return 1;
}

static void force_unknown(u8* buf) { *(u16*)(buf + 0x4e) = 0; buf[0x50] = 0xFF; buf[0x51] = 0xFF; }
static void set_type(u8* buf, u8 a, u8 b) { *(u16*)(buf + 0x4e) = 0; buf[0x50] = a; buf[0x51] = b; }

/* Card-e+ villager card (GameCube-only): letter block at 0x4E followed by Yaz0 villager data */
static int is_eplus_villager(const u8* buf) {
    const u8* y = buf + EP_LETTER_OFS + 147;
    return y[0] == 'Y' && y[1] == 'a' && y[2] == 'z' && y[3] == '0' && buf[EP_LETTER_OFS + 7] <= 10;
}

static u8 g_letter[256];
static int g_letter_ready;     /* next decompress call returns g_letter instead */
static int g_design_pending;   /* next decompress call is a Japanese design: convert it */

int hook_api(int code, int a1, int a2, int a3) {
    switch (code) {
    case 0x299: {
        const char* s = substitute((u32)a3);
        int n = 0; while (s[n]) ++n;
        int x = (TEXT_W - n * 8) / 2; if (x < 0) x = 0;
        return g_orig_api(code, a1, (x << 8) | (a2 & 0xff), (int)to_sjis(s));
    }
    case 0x290:
        return g_orig_api(code, a1, REGION_POS, a3);
    case 0x29a:
        return g_orig_api(code, a1 & ~0xff, a2, a3);   /* font 0: 8px, fits 24 full-width chars */
    case 0x2c2: {
        g_dump_slot = 0; g_dump_fail = 0; g_letter_ready = 0; g_design_pending = 0;
        u8* buf = (u8*)a1;
        int st = g_orig_api(code, a1, a2, a3);
        if (st != 0 && st != 5 && st != 6) return st;      /* buffer only filled for 0/5/6 */
        /* 5 = card from another region. A US Animal Crossing card (letter, design or town tune)
           is read in full, so hand it to the original US code untouched. */
        if (st == 5 && us_type(buf) >= 0) return 0;
        if (st == 6 && is_eplus_villager(buf)) {
            /* villager card: becomes a letter at the post office, "wrong card" elsewhere */
            if (REQ_TYPE == 2) { build_letter(buf, g_letter); g_letter_ready = 1; }
            set_type(buf, 0x03, 0x10);
            return 0;
        }
        if (st == 0) {
            int t = us_type(buf);
            if (t < 0 && convert_jp_tune(buf)) t = 1;
            if (t == 0) { if (REQ_TYPE == 0) g_design_pending = 1; return 0; }   /* design card */
            if (t == 1) return 0;                                                /* town tune card */
            /* t == 2 (character card with a GBA program) or unknown: layout not known yet */
        }
        /* unknown card: save it for analysis */
        int n = dump_card(buf, SCAN_LEN);
        if (n) g_dump_slot = n; else g_dump_fail = 1;
        force_unknown(buf);
        return 0;
    }
    case 0x2dd: {   /* vpk decompress (src, dst) */
        if (g_letter_ready) {
            u8* d = (u8*)a2;
            for (int i = 0; i < 256; ++i) d[i] = g_letter[i];
            g_letter_ready = 0;
            return 0;
        }
        int r = g_orig_api(code, a1, a2, a3);
        if (g_design_pending) {
            const u8* s = (const u8*)a1;
            u32 size = ((u32)s[6] << 24) | ((u32)s[7] << 16) | ((u32)s[8] << 8) | s[9];
            if (s[2] == 'v' && s[3] == 'p' && s[4] == 'k' && s[5] == '0' && size == 0x220) {
                static u8 tmp[0x220];
                convert_design((const u8*)a2, tmp);
                u8* d = (u8*)a2 + 2;          /* the program reads the design from dst+2 */
                for (int i = 0; i < 0x220; ++i) d[i] = tmp[i];
            }
            g_design_pending = 0;
        }
        return r;
    }
    default:
        return g_orig_api(code, a1, a2, a3);
    }
}
