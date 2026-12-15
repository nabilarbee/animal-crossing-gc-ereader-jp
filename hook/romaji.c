/* e+ (Doubutsu no Mori e+) kana text -> romaji in the US Animal Crossing charset.
   Mirrors tools/romaji_ref.py (the reference). Included by hook.c and by the host tests in tests/host/. */
#include "romaji_tables.h"
#define K_KN 0xBD /* katakana ン */
#define K_STSU 0xCC /* っ */
#define K_TE 0x12   /* て */
#define E_DQUOTE 0x22
#define E_DOT 0x2E
#define E_QOPEN 0x82  /* ｢ */
#define E_QCLOSE 0x83 /* ｣ */
#define E_NAKA 0x85   /* ･ */
#define Q_OPEN 0xFE   /* quote markers in the output until capitalisation (never produced otherwise) */
#define Q_CLOSE 0xFD

#define RJ_MAXRUNS 160
#define RJ_MERGED 7

typedef struct { u8* p; int n; int max; int pend; } rj_out;

static int rj_isv(char c) { return c == 'a' || c == 'i' || c == 'u' || c == 'e' || c == 'o'; }
static int rj_cls(u8 c) { return EP_CLS[c] & 7; }
static int rj_flags(u8 c) { return EP_CLS[c] & 0x78; }

/* ---------- romaji of one kana sequence ---------- */
typedef struct { char s[96]; int n; } rj_str;
static void rs_add(rj_str* r, const char* t) { while (*t && r->n < (int)sizeof(r->s) - 1) r->s[r->n++] = *t++; r->s[r->n] = 0; }
static void rs_addc(rj_str* r, char c) { if (r->n < (int)sizeof(r->s) - 1) { r->s[r->n++] = c; r->s[r->n] = 0; } }
static int rs_ends(const rj_str* r, const char* t) {
    int l = 0; while (t[l]) ++l;
    if (r->n < l) return 0;
    for (int i = 0; i < l; ++i) if (r->s[r->n - l + i] != t[i]) return 0;
    return 1;
}
static void rs_chop(rj_str* r, int k) { r->n -= k; if (r->n < 0) r->n = 0; r->s[r->n] = 0; }

static void rj_roma(const u8* s, int n, rj_str* out) {
    char lastv = 0; int sok = 0;
    out->n = 0; out->s[0] = 0;
    for (int i = 0; i < n; ++i) {
        u8 c = s[i]; int f = rj_flags(c);
        if (f & RJ_SOKUON) { sok = 1; continue; }
        if (f & RJ_CHOON) { rs_addc(out, lastv ? lastv : '-'); continue; }
        if (f & RJ_SMALLY) {
            char v = EP_RJ[c][0];
            if (rs_ends(out, "sh") || rs_ends(out, "ch") || rs_ends(out, "j")) rs_addc(out, v);
            else if (rs_ends(out, "shi") || rs_ends(out, "chi") || rs_ends(out, "ji")) { rs_chop(out, 1); rs_addc(out, v); }
            else if (out->n >= 2 && out->s[out->n - 1] == 'i' && !rj_isv(out->s[out->n - 2])) { rs_chop(out, 1); rs_addc(out, 'y'); rs_addc(out, v); }
            else { rs_addc(out, 'y'); rs_addc(out, v); }
            lastv = v; continue;
        }
        if (f & RJ_SMALLV) {
            char v = EP_RJ[c][0];
            if ((rs_ends(out, "shi") || rs_ends(out, "chi") || rs_ends(out, "ji")) && v == 'e') { rs_chop(out, 1); rs_addc(out, v); }
            else if (out->n >= 1 && out->s[out->n - 1] == 'u' && (out->n == 1 || rj_isv(out->s[out->n - 2]))) { rs_chop(out, 1); rs_addc(out, 'w'); rs_addc(out, v); }
            else if (rs_ends(out, "fu") || rs_ends(out, "vu")) { rs_chop(out, 1); rs_addc(out, v); }
            else if ((rs_ends(out, "te") || rs_ends(out, "de")) && v == 'i') { rs_chop(out, 1); rs_addc(out, v); }
            else if ((rs_ends(out, "to") || rs_ends(out, "do")) && v == 'u') { rs_chop(out, 1); rs_addc(out, v); }
            else if (out->n >= 2 && rj_isv(out->s[out->n - 1]) && !rj_isv(out->s[out->n - 2])) { rs_chop(out, 1); rs_addc(out, v); }
            else rs_addc(out, v);
            lastv = v; continue;
        }
        const char* r = EP_RJ[c];
        char base[4]; int bn = 0;
        if ((c == K_N || c == K_KN) && i + 1 < n && rj_vowel_or_y(s[i + 1])) { base[bn++] = 'n'; base[bn++] = '\''; }
        else for (int k = 0; r[k] && bn < 3; ++k) base[bn++] = r[k];
        base[bn] = 0;
        char tmp[6]; int tn = 0;
        if (sok && bn) {
            if (base[0] == 'c' && base[1] == 'h') tmp[tn++] = 't';
            else if (!rj_isv(base[0])) tmp[tn++] = base[0];
        }
        for (int k = 0; k < bn; ++k) tmp[tn++] = base[k];
        sok = 0;
        tmp[tn] = 0;
        if (!tn) { rs_addc(out, '?'); continue; }
        rs_add(out, tmp);
        lastv = rj_isv(tmp[tn - 1]) ? tmp[tn - 1] : 0;
    }
}

/* ---------- particles ---------- */
typedef struct { u8 k[3]; u8 n; const char* r; } rj_pat;
static const rj_pat CASE_HEAD[] = {
    {{K_NI, K_HA}, 2, "ni wa"}, {{K_DE, K_HA}, 2, "de wa"}, {{K_TO, K_HA}, 2, "to wa"}, {{K_NI, K_MO}, 2, "ni mo"},
    {{K_DE, K_MO}, 2, "demo"}, {{K_GA}, 1, "ga"}, {{K_WO}, 1, "o"}, {{K_NO}, 1, "no"}, {{K_NI}, 1, "ni"},
    {{K_HA}, 1, "wa"}, {{K_DE}, 1, "de"}, {{K_TO}, 1, "to"}, {{K_MO}, 1, "mo"}, {{K_HE}, 1, "e"}, {{K_YA}, 1, "ya"},
};
static const rj_pat SENT_FINAL[] = {
    {{K_NO, K_YO, K_NE}, 3, "no yo ne"}, {{K_NO, K_YO}, 2, "no yo"}, {{K_NO, K_NE}, 2, "no ne"}, {{K_NO, K_SA}, 2, "no sa"},
    {{K_YO, K_NE}, 2, "yo ne"}, {{K_DA, K_YO}, 2, "da yo"}, {{K_DA, K_NE}, 2, "da ne"}, {{K_KA, K_NA}, 2, "kana"},
    {{K_YO}, 1, "yo"}, {{K_NE}, 1, "ne"}, {{K_SA}, 1, "sa"}, {{K_WA}, 1, "wa"}, {{K_ZO}, 1, "zo"}, {{K_ZE}, 1, "ze"},
};
static const rj_pat CASE_FINAL[] = {
    {{K_NI, K_HA}, 2, "ni wa"}, {{K_DE, K_HA}, 2, "de wa"}, {{K_TO, K_HA}, 2, "to wa"}, {{K_NI, K_MO}, 2, "ni mo"},
    {{K_KA, K_RA}, 2, "kara"}, {{K_HA}, 1, "wa"}, {{K_HE}, 1, "e"}, {{K_GA}, 1, "ga"}, {{K_NO}, 1, "no"},
    {{K_NI}, 1, "ni"}, {{K_DE}, 1, "de"}, {{K_MO}, 1, "mo"},
};
#define NPAT(a) ((int)(sizeof(a) / sizeof(a[0])))

static int rj_starts(const u8* s, int n, const rj_pat* p) {
    if (n < p->n) return 0;
    for (int i = 0; i < p->n; ++i) if (s[i] != p->k[i]) return 0;
    return 1;
}
static int rj_endsw(const u8* s, int n, const rj_pat* p) {
    if (n < p->n) return 0;
    for (int i = 0; i < p->n; ++i) if (s[n - p->n + i] != p->k[i]) return 0;
    return 1;
}
static int rj_stemlen(const u8* s, int n) {
    int c = 0;
    for (int i = 0; i < n; ++i) if (!(rj_flags(s[i]) & (RJ_SMALLV | RJ_SMALLY | RJ_SOKUON | RJ_CHOON))) ++c;
    return c;
}

/* ---------- output with the reference join rules ---------- */
static void ob_put(rj_out* o, u8 c) { if (o->n < o->max) o->p[o->n++] = c; }
static u8 ob_last(const rj_out* o) { return o->n ? o->p[o->n - 1] : 0; }
static void tok_space(rj_out* o) { if (o->n) o->pend = 1; }
static void tok_punct(rj_out* o, u8 code) {
    /* code is already a US charset code */
    if (code == '.' || code == ',' || code == '!' || code == '?' || code == 0x2A /* ~ */) {
        o->pend = 0; ob_put(o, code);
        if (code != 0x2A) o->pend = 1;
        return;
    }
    if (o->pend) { ob_put(o, ' '); o->pend = 0; }
    ob_put(o, code);
}
static int rj_alpha(u8 c) { return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z'); }
static int rj_digit(u8 c) { return c >= '0' && c <= '9'; }
static void tok_word(rj_out* o, const char* w, int n) {
    if (n <= 0) return;
    if (o->pend) { ob_put(o, ' '); o->pend = 0; }
    else if (o->n && rj_digit(ob_last(o)) && rj_alpha((u8)w[0])) ob_put(o, '-');
    else if (o->n && ob_last(o) != ' ' && ob_last(o) != '"' && ob_last(o) != '(' && ob_last(o) != Q_OPEN) ob_put(o, ' ');
    for (int i = 0; i < n; ++i) ob_put(o, (u8)w[i]);
}
/* opening quote: space before, none after; closing quote: attached, space after */
static void tok_qopen(rj_out* o) {
    if (o->pend) { ob_put(o, ' '); o->pend = 0; }
    else if (o->n && ob_last(o) != ' ' && ob_last(o) != '(' && ob_last(o) != Q_OPEN) ob_put(o, ' ');
    ob_put(o, Q_OPEN);
}
static void tok_qclose(rj_out* o) { o->pend = 0; ob_put(o, Q_CLOSE); o->pend = 1; }
/* ･ or . ; two or more in a row become one "..." */
static void tok_dot(rj_out* o, int* dots) {
    if (*dots == 2) return;
    if (*dots == 1) { o->pend = 0; ob_put(o, '.'); ob_put(o, '.'); o->pend = 1; *dots = 2; return; }
    tok_punct(o, '.'); *dots = 1;
}
static void tok_wordz(rj_out* o, const char* w) { int n = 0; while (w[n]) ++n; tok_word(o, w, n); }
static void tok_roma(rj_out* o, const u8* s, int n) { rj_str r; rj_roma(s, n, &r); tok_word(o, r.s, r.n); }

/* one script run -> words (reference: split_run for hiragana) */
static void rj_split_hira(rj_out* o, const u8* s, int n, int after_kata, int phrase_end) {
    const char* head = 0;
    if (n > 2 && s[0] == K_STSU && s[1] == K_TE && rj_stemlen(s + 2, n - 2) >= 2) { head = "tte"; s += 2; n -= 2; }   /* quotative って */
    else if (after_kata) {
        for (int i = 0; i < NPAT(CASE_HEAD); ++i)
            if (rj_starts(s, n, &CASE_HEAD[i])) { head = CASE_HEAD[i].r; s += CASE_HEAD[i].n; n -= CASE_HEAD[i].n; break; }
    }
    if (head) tok_wordz(o, head);
    /* parts: split around を and mid-run には/では/とは */
    int ps[24], pe[24], pk[24]; int np = 0;     /* pk: 0 normal, 1 = "o", 2.. = mid "Xwa" with X code in ps */
    int cur = -1;
    for (int i = 0; i < n && np < 22; ) {
        u8 c = s[i];
        if (c == K_WO) {
            if (cur >= 0) { ps[np] = cur; pe[np] = i; pk[np] = 0; ++np; cur = -1; }
            ps[np] = i; pe[np] = i + 1; pk[np] = 1; ++np; ++i; continue;
        }
        if (i > 0 && i + 2 < n && s[i + 1] == K_HA && (c == K_NI || c == K_DE || c == K_TO)) {
            if (cur >= 0) { ps[np] = cur; pe[np] = i; pk[np] = 0; ++np; cur = -1; }
            ps[np] = i; pe[np] = i + 2; pk[np] = 2; ++np; i += 2; continue;
        }
        if (cur < 0) cur = i;
        ++i;
    }
    if (cur >= 0) { ps[np] = cur; pe[np] = n; pk[np] = 0; ++np; }
    const char* t1 = 0; const char* t2 = 0;
    if (phrase_end && np && pk[np - 1] == 0) {
        int a = ps[np - 1], b = pe[np - 1];
        for (int i = 0; i < NPAT(SENT_FINAL); ++i)
            if (rj_endsw(s + a, b - a, &SENT_FINAL[i]) && rj_stemlen(s + a, b - a - SENT_FINAL[i].n) >= 2) { t2 = SENT_FINAL[i].r; b -= SENT_FINAL[i].n; break; }
        for (int i = 0; i < NPAT(CASE_FINAL); ++i)
            if (rj_endsw(s + a, b - a, &CASE_FINAL[i]) && rj_stemlen(s + a, b - a - CASE_FINAL[i].n) >= 2) { t1 = CASE_FINAL[i].r; b -= CASE_FINAL[i].n; break; }
        pe[np - 1] = b;
    }
    for (int i = 0; i < np; ++i) {
        if (pk[i] == 1) tok_wordz(o, "o");
        else if (pk[i] == 2) { rj_str r; rj_roma(s + ps[i], 1, &r); rs_add(&r, " wa"); tok_word(o, r.s, r.n); }
        else if (pe[i] > ps[i]) tok_roma(o, s + ps[i], pe[i] - ps[i]);
    }
    if (t1) tok_wordz(o, t1);
    if (t2) tok_wordz(o, t2);
}

/* src: e+ codes; returns number of US bytes written to dst */
static int rj_convert(const u8* src, int n, u8* dst, int max, int cap_first, const u8* name, int name_n) {
    static short rs[RJ_MAXRUNS], re[RJ_MAXRUNS], rc[RJ_MAXRUNS]; int nr = 0;   /* static: keep the GBA stack small */
    for (int i = 0; i < n; ++i) {
        u8 c = src[i]; int k = rj_cls(c);
        if ((rj_flags(c) & (RJ_CHOON | RJ_SOKUON)) && nr && (rc[nr - 1] == RJ_HIRA || rc[nr - 1] == RJ_KATA)) k = rc[nr - 1];
        if (nr && rc[nr - 1] == k && (k == RJ_HIRA || k == RJ_KATA || k == RJ_ALNUM)) { re[nr - 1] = i + 1; continue; }
        if (nr >= RJ_MAXRUNS) break;
        rs[nr] = i; re[nr] = i + 1; rc[nr] = k; ++nr;
    }
    rj_out o; o.p = dst; o.n = 0; o.max = max; o.pend = 0;
    int qopen = 0, last_qc = 0, dots = 0;
    for (int idx = 0; idx < nr; ++idx) {
        int k = rc[idx];
        const u8* s = src + rs[idx]; int len = re[idx] - rs[idx];
        int after_q = last_qc; last_qc = 0;
        if (k != RJ_PUNCT) dots = 0;
        if (k == RJ_SP) { tok_space(&o); continue; }
        if (k == RJ_PUNCT) {
            for (int i = 0; i < len; ++i) {
                u8 c = s[i];
                if (c == E_NAKA || c == E_DOT) { tok_dot(&o, &dots); last_qc = 0; continue; }
                dots = 0; last_qc = 0;
                if (c == E_QOPEN || (c == E_DQUOTE && !qopen)) { tok_qopen(&o); qopen = 1; }
                else if (c == E_QCLOSE || c == E_DQUOTE) { tok_qclose(&o); qopen = 0; last_qc = 1; }
                else if (EP_RJ[c][0]) tok_punct(&o, (u8)EP_RJ[c][0]);
            }
            continue;
        }
        if (k == RJ_ALNUM) { tok_word(&o, (const char*)s, len); continue; }
        if (k == RJ_MERGED || k == RJ_OTHER) continue;
        int prev = idx > 0 ? rc[idx - 1] : -1;
        int nxt = idx + 1 < nr ? rc[idx + 1] : -1;
        int phrase_end = nxt == -1 || nxt == RJ_SP || nxt == RJ_PUNCT || nxt == RJ_KATA || nxt == RJ_ALNUM;
        if (k == RJ_KATA && nxt == RJ_HIRA) {
            const u8* h = src + rs[idx + 1]; int hn = re[idx + 1] - rs[idx + 1];
            int has_head = 0;
            for (int i = 0; i < NPAT(CASE_HEAD); ++i) if (rj_starts(h, hn, &CASE_HEAD[i])) { has_head = 1; break; }
            if (!has_head) {
                int cn = hn, done = 0;
                for (int i = 0; i < NPAT(SENT_FINAL) && !done; ++i) if (rj_endsw(h, cn, &SENT_FINAL[i]) && cn > SENT_FINAL[i].n) { cn -= SENT_FINAL[i].n; done = 1; }
                for (int i = 0; i < NPAT(CASE_FINAL) && !done; ++i) if (rj_endsw(h, cn, &CASE_FINAL[i]) && cn > CASE_FINAL[i].n) { cn -= CASE_FINAL[i].n; done = 1; }
                if (rj_stemlen(h, cn) <= 2) {
                    int nn = idx + 2 < nr ? rc[idx + 2] : -1;
                    rc[idx + 1] = RJ_MERGED;
                    rj_split_hira(&o, s, re[idx + 1] - rs[idx], 0, nn == -1 || nn == RJ_SP || nn == RJ_PUNCT || nn == RJ_KATA || nn == RJ_ALNUM);
                    continue;
                }
            }
        }
        if (k == RJ_KATA) { tok_roma(&o, s, len); continue; }
        rj_split_hira(&o, s, len, prev == RJ_KATA || prev == RJ_ALNUM || after_q, phrase_end);
    }
    /* capitalisation: sentence starts */
    int cap = cap_first;
    for (int i = 0; i < o.n; ++i) {
        u8 c = dst[i];
        if (c == Q_OPEN) { dst[i] = '"'; cap = 1; continue; }     /* capital inside a quote */
        if (c == Q_CLOSE) { dst[i] = '"'; cap = 0; continue; }    /* "...?" tte: no capital */
        if (cap && rj_alpha(c)) { if (c >= 'a' && c <= 'z') dst[i] = c - 32; cap = 0; continue; }
        if (c == '!' || c == '?') cap = 1;
        else if (c == '.') { if (!((i + 1 < o.n && dst[i + 1] == '.') || (i > 0 && dst[i - 1] == '.'))) cap = 1; }   /* not after "..." */
        else if (rj_alpha(c) || rj_digit(c)) cap = 0;
    }
    /* capitalise the sender's name wherever it appears */
    if (name && name_n > 0) {
        u8 nm[48]; int nl = rj_convert(name, name_n, nm, sizeof(nm), 1, 0, 0);
        if (nl > 0) {
            for (int i = 0; i + nl <= o.n; ++i) {
                int m = 1;
                for (int j = 0; j < nl && m; ++j) {
                    u8 a = dst[i + j], b = nm[j];
                    if (a >= 'A' && a <= 'Z') a += 32;
                    if (b >= 'A' && b <= 'Z') b += 32;
                    if (a != b) m = 0;
                }
                if (m) {
                    for (int j = 0; j < nl; ++j) dst[i + j] = nm[j];
                    if (dst[i] >= 'a' && dst[i] <= 'z') dst[i] -= 32;
                }
            }
        }
    }
    return o.n;
}
