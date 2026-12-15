/* Card-e+ villager card -> US eTM letter, and JP design -> US design. Mirrors tools/letter_ref.py. */
#include "us_font.h"

#define LETTER_SENDER 0xD003   /* Pelly: the e+ villagers don't exist in the US game */
#define EP_LETTER_OFS 0x4E

static int us_w(u8 c) { return 12 - US_FONT_OFS[c]; }
static int us_width(const u8* b, int n) { int w = 0; for (int i = 0; i < n; ++i) w += us_w(b[i]); return w; }

static int us_item_ok(u16 i) {
    static const u16 r[][2] = {
        {0x2000,0x2103},{0x2200,0x225B},{0x2300,0x2327},{0x2400,0x2530},{0x2600,0x2646},{0x2700,0x2746},
        {0x2800,0x2807},{0x2900,0x290A},{0x2A00,0x2A36},{0x2B00,0x2B0F},{0x2C00,0x2C5F},{0x2D00,0x2D2C},
        {0x2E00,0x2E01},{0x2F00,0x2F03}};
    if (i == 0) return 1;
    if (i >= 0x1000 && i <= 0x1FFC) return (i & 3) == 0;
    if (i >= 0x3000 && i <= 0x33C0) return (i & 3) == 0;
    for (unsigned k = 0; k < sizeof(r) / sizeof(r[0]); ++k) if (i >= r[k][0] && i <= r[k][1]) return 1;
    return 0;
}

/* ---- word wrap into at most 6 lines of 192px, 192 bytes ---- */
#define WR_MAXW 160
typedef struct { short s, n; } wr_word;
static int wr_render(const u8* t, const wr_word* w, const short* lstart, int nl, int lastn, u8* out, int addDots) {
    /* lines 0..nl-1; line i uses words lstart[i]..lstart[i+1]-1, the last line uses lastn words */
    int o = 0;
    for (int i = 0; i < nl; ++i) {
        if (i) out[o++] = 0xCD;
        int a = lstart[i], b = (i == nl - 1) ? lstart[i] + lastn : lstart[i + 1];
        for (int k = a; k < b; ++k) {
            if (k > a) out[o++] = ' ';
            for (int j = 0; j < w[k].n; ++j) out[o++] = t[w[k].s + j];
        }
        if (i == nl - 1 && addDots) { out[o++] = '.'; out[o++] = '.'; out[o++] = '.'; }
    }
    return o;
}
static int wr_linewidth(const u8* t, const wr_word* w, int a, int cnt, int dots) {
    int x = 0;
    for (int k = a; k < a + cnt; ++k) { if (k > a) x += us_w(' '); x += us_width(t + w[k].s, w[k].n); }
    if (dots) x += 3 * us_w('.');
    return x;
}
static void wrap_body(const u8* t, int n, u8* body) {
    static wr_word w[WR_MAXW]; int nw = 0;
    for (int i = 0; i < n && nw < WR_MAXW; ) {
        while (i < n && t[i] == ' ') ++i;
        if (i >= n) break;
        int s = i; while (i < n && t[i] != ' ') ++i;
        /* hard-split words wider than a line */
        while (s < i && nw < WR_MAXW) {
            int k = s, acc = 0;
            if (us_width(t + s, i - s) <= 192) { w[nw].s = s; w[nw].n = i - s; ++nw; break; }
            while (k < i && acc + us_w(t[k]) <= 192) { acc += us_w(t[k]); ++k; }
            w[nw].s = s; w[nw].n = k - s; ++nw; s = k;
        }
    }
    static short ls[WR_MAXW + 1]; int nl = 0; int lw = 0;
    for (int k = 0; k < nw; ++k) {
        int ww = us_width(t + w[k].s, w[k].n);
        if (nl && lw + us_w(' ') + ww <= 192) lw += us_w(' ') + ww;
        else { ls[nl++] = k; lw = ww; }
    }
    ls[nl] = nw;
    static u8 tmp[512];
    int trunc = nl > 6;
    if (nl > 6) nl = 6;
    int lastn = nl ? ls[nl] - ls[nl - 1] : 0;
    if (nl > 6 - 0 && trunc) lastn = ls[6] - ls[5];
    int o = wr_render(t, w, ls, nl, lastn, tmp, 0);
    if (trunc || o > 192) {
        int ok = 0;
        while (nl > 0) {
            int a = ls[nl - 1];
            int full = wr_render(t, w, ls, nl, lastn, tmp, 1);
            if (wr_linewidth(t, w, a, lastn, 1) <= 192 && full <= 192) { o = full; ok = 1; break; }
            if (lastn > 0) --lastn;
            if (lastn == 0) { --nl; if (nl > 0) lastn = ls[nl] - ls[nl - 1]; }
        }
        if (!ok) { tmp[0] = '.'; tmp[1] = '.'; tmp[2] = '.'; o = 3; }
    }
    for (int i = 0; i < 192; ++i) body[i] = i < o ? tmp[i] : ' ';
}

/* drop words from the end (optionally keeping the final word) until it fits */
static int fit_words(u8* b, int n, int max_len, int max_w, int keep_last) {
    if (n <= max_len && us_width(b, n) <= max_w) return n;
    /* word boundaries */
    int st[48], en[48], nw = 0;
    for (int i = 0; i <= n && nw < 48; ) {
        int s = i; while (i < n && b[i] != ' ') ++i;
        st[nw] = s; en[nw] = i; ++nw; ++i;
        if (i > n) break;
    }
    int last = (keep_last && nw > 1) ? nw - 1 : -1;
    int cnt = (last >= 0) ? nw - 1 : nw;
    static u8 c[64];
    while (cnt > 0) {
        int o = 0;
        for (int k = 0; k < cnt; ++k) { if (k) c[o++] = ' '; for (int j = st[k]; j < en[k]; ++j) c[o++] = b[j]; }
        if (last >= 0) { if (o) c[o++] = ' '; for (int j = st[last]; j < en[last]; ++j) c[o++] = b[j]; }
        if (o <= max_len && us_width(c, o) <= max_w) { for (int j = 0; j < o; ++j) b[j] = c[j]; return o; }
        --cnt;
    }
    int o = 0;
    if (last >= 0) for (int j = st[last]; j < en[last]; ++j) c[o++] = b[j];
    while (o > 0 && (o > max_len || us_width(c, o) > max_w)) --o;
    for (int j = 0; j < o; ++j) b[j] = c[j];
    return o;
}

static int is_alpha_us(u8 c) { return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z'); }

static void build_letter(const u8* buf, u8* out) {
    const u8* L = buf + EP_LETTER_OFS;
    const u8* name = L; int hbs = L[7] > 10 ? 10 : L[7];
    const u8* header = L + 8; const u8* body = L + 18; const u8* footer = L + 114;
    u16 gift = (u16)((L[130] << 8) | L[131]); u8 cardno = L[132];
    static u8 before[64], after[64], t[400], f[96], nm[48];
    int bn = rj_convert(header, hbs, before, 60, 1, 0, 0);
    int ae = 10 - hbs, k = ae;
    while (k > 0 && (header[hbs + k - 1] == 0x20 || header[hbs + k - 1] == 0x80 || header[hbs + k - 1] == 0xCD)) --k;
    int comma = k > 0 && header[hbs + k - 1] == K_HE;     /* trailing へ ("to ...") -> "<name>-chan," */
    if (comma) ae = k - 1;
    int an = rj_convert(header + hbs, ae, after + 1, 60, 0, 0, 0);
    if (comma) after[1 + an++] = ',';
    u8* ap = after + 1;
    if (bn) before[bn++] = ' ';
    if (an && is_alpha_us(ap[0])) { after[0] = '-'; ap = after; ++an; }
    if (bn + an > 24) {
        int lim = 23 - an; if (lim < 0) lim = 0;
        bn = fit_words(before, bn - 1, lim, 1000000, 0);
        if (bn) before[bn++] = ' ';
        if (bn + an > 24) an = 24 - bn;
    }
    for (int i = 0; i < 256; ++i) out[i] = ' ';
    for (int i = 0; i < bn; ++i) out[i] = before[i];
    for (int i = 0; i < an; ++i) out[bn + i] = ap[i];
    int tn = rj_convert(body, 96, t, sizeof(t), 1, name, 6);
    wrap_body(t, tn, out + 24);
    int fn = rj_convert(footer, 16, f, sizeof(f), 1, name, 6);
    int nn = rj_convert(name, 6, nm, sizeof(nm), 1, 0, 0);
    int keep = 0;
    {   /* is the footer's final word the sender's name? */
        int s = fn; while (s > 0 && f[s - 1] != ' ') --s;
        if (fn - s == nn) { keep = 1; for (int i = 0; i < nn; ++i) if (f[s + i] != nm[i]) keep = 0; }
        if (nn == 0 && fn - s == 0) keep = 1;
    }
    fn = fit_words(f, fn, 32, 192, keep);
    for (int i = 0; i < fn; ++i) out[216 + i] = f[i];
    out[248] = L[6] & 63;
    if (!us_item_ok(gift)) gift = 0;
    out[249] = gift >> 8; out[250] = gift & 0xFF;
    out[251] = LETTER_SENDER >> 8; out[252] = LETTER_SENDER & 0xFF;
    out[253] = (u8)bn;
    out[254] = 0; out[255] = cardno;
}

static void convert_design(const u8* jp, u8* us) {
    static u8 nm[48];
    int n = rj_convert(jp, 10, nm, sizeof(nm), 1, 0, 0);
    n = fit_words(nm, n, 16, 1000000, 0);
    for (int i = 0; i < 0x220; ++i) us[i] = 0;
    for (int i = 0; i < 16; ++i) us[i] = i < n ? nm[i] : ' ';
    us[0x10] = jp[0x0A] & 15;
    for (int i = 0x20; i < 0x220; ++i) us[i] = jp[i];
}
