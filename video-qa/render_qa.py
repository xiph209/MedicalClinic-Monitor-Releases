#!/usr/bin/env python3
"""
Montaj Q&A vertical (1080x1920) peste un video HeyGen (avatar vorbitor).

Elemente grafice:
  - etichetă brand (sus-stânga) + bară de progres pe segmente
  - card „întrebare” (stil sticker Q&A) care intră animat la fiecare întrebare
  - chip cu cifra-cheie (fact) sub card
  - subtitrări mari, 2-4 cuvinte, cuvinte-cheie evidențiate în culoarea brandului
  - disclaimer medical permanent, discret, jos

Utilizare:
  python3 render_qa.py script_qa.json heygen.mp4 out.mp4 [--srt heygen.srt] [--preview]

Fără --srt, sincronizarea se estimează din numărul de cuvinte și se scalează
la durata reală a video-ului HeyGen. Cu --srt (exportat din HeyGen sau transcris),
fiecare segment primește intervalul real.
"""
import argparse, json, math, os, re, shutil, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
FD = "/usr/share/fonts/opentype/inter/"
F = lambda w, s: ImageFont.truetype(FD + f"Inter-{w}.otf", s)


def hex2rgb(h, a=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def ease_out_back(x):
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def ease_out(x):
    return 1 - (1 - x) ** 3


def wrap(draw, text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def norm(w):
    return re.sub(r"[^\wăâîșțşţ]", "", w.lower())


# ---------------------------------------------------------------- timing
def media_duration(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "csv=p=0", path]).decode().strip()
    return float(out)


def parse_srt(path):
    cues = []
    txt = open(path, encoding="utf-8").read()
    for m in re.finditer(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", txt):
        g = list(map(int, m.groups()))
        cues.append((g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000, g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000))
    return cues


def build_timeline(cfg, total):
    """Returnează segmente cu start/end și chunk-uri de subtitrare cu start/end."""
    segs = cfg["segments"]
    wps = cfg.get("words_per_second", 2.4)
    gap = 0.35
    est = [len(s["text"].split()) / wps for s in segs]
    raw_total = sum(est) + gap * (len(segs) - 1)
    k = total / raw_total if total else 1.0
    t = 0.0
    out = []
    for s, d in zip(segs, est):
        d *= k
        seg = dict(s, start=t, end=t + d)
        words = s["text"].split()
        # chunk-uri de 2-4 cuvinte, rupte la punctuație
        chunks, cur = [], []
        for w in words:
            cur.append(w)
            if len(cur) >= 3 or re.search(r"[,.:;?!]$", w):
                chunks.append(cur); cur = []
        if cur:
            if chunks and len(cur) == 1 and not re.search(r"[.?!:]$", chunks[-1][-1]):
                chunks[-1] += cur
            else:
                chunks.append(cur)
        weights = [sum(len(w) for w in c) + 2 for c in chunks]
        tot_w = sum(weights)
        ct = t
        seg["chunks"] = []
        for c, wgt in zip(chunks, weights):
            cd = d * wgt / tot_w
            seg["chunks"].append({"words": c, "start": ct, "end": ct + cd})
            ct += cd
        out.append(seg)
        t += d + gap * k
    return out


# ---------------------------------------------------------------- drawing
class Painter:
    def __init__(self, cfg):
        self.cfg = cfg
        self.acc = hex2rgb(cfg.get("accent", "#C2185B"))
        self.acc2 = hex2rgb(cfg.get("accent2", "#7B1FA2"))
        self.f_brand = F("Bold", 34)
        self.f_role = F("Medium", 26)
        self.f_label = F("ExtraBold", 30)
        self.f_q = F("ExtraBold", 58)
        self.f_fact = F("Bold", 40)
        self.f_cap = F("Black", 80)
        self.f_disc = F("Medium", 24)
        self.hlc = hex2rgb(cfg.get("highlight", "#FFD23F"))
        self.hl = {norm(w) for s in cfg["segments"] for w in s.get("highlight", [])}

    def gradient(self, w, h):
        g = Image.new("RGBA", (w, h))
        px = g.load()
        for x in range(w):
            r = x / max(1, w - 1)
            c = tuple(int(self.acc[i] * (1 - r) + self.acc2[i] * r) for i in range(3)) + (255,)
            for y in range(h):
                px[x, y] = c
        return g

    def shadowed(self, base, layer, pos, blur=18, alpha=110, off=(0, 10)):
        sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        sh.paste((0, 0, 0, alpha), mask=layer.split()[3])
        pad = blur * 3
        big = Image.new("RGBA", (layer.width + 2 * pad, layer.height + 2 * pad), (0, 0, 0, 0))
        big.paste(sh, (pad, pad))
        big = big.filter(ImageFilter.GaussianBlur(blur))
        base.alpha_composite(big, (pos[0] - pad + off[0], pos[1] - pad + off[1]))
        base.alpha_composite(layer, pos)

    # --- static chrome (brand + disclaimer + progress)
    def chrome(self, im, seg_idx, seg_prog, nsegs):
        d = ImageDraw.Draw(im)
        # brand pill
        name, role = self.cfg["brand_name"], self.cfg["brand_role"]
        tw = max(d.textlength(name, font=self.f_brand), d.textlength(role, font=self.f_role))
        pw, ph = int(tw) + 110, 104
        pill = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pill)
        pd.rounded_rectangle((0, 0, pw - 1, ph - 1), 52, fill=(255, 255, 255, 235))
        pd.ellipse((14, 14, 90, 90), fill=self.acc)
        pd.text((52, 52), "+", font=F("Black", 54), fill="white", anchor="mm")
        pd.text((100, 22), name, font=self.f_brand, fill=(25, 25, 35, 255))
        pd.text((100, 60), role, font=self.f_role, fill=self.acc)
        self.shadowed(im, pill, (48, 110), blur=12, alpha=70, off=(0, 6))
        # progress bar (segmentată)
        x0, x1, y = 48, W - 48, 70
        gapx = 10
        sw = (x1 - x0 - gapx * (nsegs - 1)) / nsegs
        for i in range(nsegs):
            a = x0 + i * (sw + gapx)
            d.rounded_rectangle((a, y, a + sw, y + 8), 4, fill=(255, 255, 255, 110))
            fill = 1 if i < seg_idx else (seg_prog if i == seg_idx else 0)
            if fill > 0:
                d.rounded_rectangle((a, y, a + sw * fill, y + 8), 4, fill=(255, 255, 255, 255))
        # etichetă transparență AI (AI Act, art. 50)
        ai = self.cfg.get("ai_label")
        if ai:
            fa = F("Bold", 24)
            aw = int(d.textlength(ai, font=fa)) + 36
            d.rounded_rectangle((W - 48 - aw, 136, W - 48, 186), 25, fill=(0, 0, 0, 120))
            d.text((W - 48 - aw // 2, 161), ai, font=fa, fill=(255, 255, 255, 235), anchor="mm")
        # disclaimer
        disc = self.cfg.get("disclaimer", "")
        if disc:
            d.text((W // 2, H - 70), disc, font=self.f_disc, fill=(255, 255, 255, 210), anchor="mm",
                   stroke_width=2, stroke_fill=(0, 0, 0, 160))

    # --- card întrebare
    def card(self, seg):
        label = seg.get("label") or f"ÎNTREBAREA #{seg['n']}"
        cw = 900
        tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        lines = wrap(tmp, seg["question"], self.f_q, cw - 100)
        head_h, lh = 78, 70
        ch = head_h + 44 + lh * len(lines) + 40
        card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        mask = Image.new("L", (cw, ch), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, cw - 1, ch - 1), 44, fill=255)
        body = Image.new("RGBA", (cw, ch), (255, 255, 255, 255))
        body.paste(self.gradient(cw, head_h), (0, 0))
        bd = ImageDraw.Draw(body)
        bd.text((cw // 2, head_h // 2), label, font=self.f_label, fill="white", anchor="mm")
        yy = head_h + 44
        for ln in lines:
            bd.text((cw // 2, yy + lh // 2), ln, font=self.f_q, fill=(20, 20, 30, 255), anchor="mm")
            yy += lh
        card.paste(body, (0, 0), mask)
        return card

    def fact(self, seg):
        txt = seg.get("fact")
        if not txt:
            return None
        tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        tw = int(tmp.textlength(txt, font=self.f_fact))
        im = Image.new("RGBA", (tw + 80, 84), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, im.width - 1, 83), 42, fill=self.hlc)
        d.text((im.width // 2, 42), txt, font=self.f_fact, fill=(30, 20, 40, 255), anchor="mm")
        return im

    # --- subtitrare
    def caption(self, words, pop):
        tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        maxw = W - 140
        # rupe pe max 2 rânduri
        lines = [l.lower() for l in wrap(tmp, " ".join(words).upper(), self.f_cap, maxw)]
        lh = 100
        im = Image.new("RGBA", (W, lh * len(lines) + 40), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        y = 20
        for ln in lines:
            ws = ln.split()
            space = tmp.textlength(" ", font=self.f_cap)
            total = sum(tmp.textlength(w.upper(), font=self.f_cap) for w in ws) + space * (len(ws) - 1)
            x = (W - total) / 2
            for w in ws:
                up = w.upper()
                col = self.hlc if norm(w) in self.hl else (255, 255, 255, 255)
                d.text((x, y), up, font=self.f_cap, fill=col, stroke_width=8, stroke_fill=(0, 0, 0, 255))
                x += tmp.textlength(up, font=self.f_cap) + space
            y += lh
        if pop < 1:
            s = 0.85 + 0.15 * ease_out_back(pop)
            nw, nh = int(im.width * s), int(im.height * s)
            sc = im.resize((nw, nh), Image.LANCZOS)
            im2 = Image.new("RGBA", im.size, (0, 0, 0, 0))
            im2.alpha_composite(sc, ((im.width - nw) // 2, (im.height - nh) // 2))
            im = im2
        return im


def render_frame(p, tl, t, nsegs, cache):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # segment curent
    idx, seg = 0, tl[0]
    for i, s in enumerate(tl):
        if t >= s["start"] - 0.2:
            idx, seg = i, s
    prog = min(1, max(0, (t - seg["start"]) / max(0.01, seg["end"] - seg["start"])))
    p.chrome(im, idx, prog, nsegs)

    # card
    key = ("card", idx)
    if key not in cache:
        cache[key] = p.card(seg)
    card = cache[key]
    a = min(1, max(0, (t - seg["start"] + 0.2) / 0.45))
    e = ease_out(a)
    y_target = 280
    y = int(y_target - 80 * (1 - e))
    if a > 0:
        c = card if a >= 1 else card.copy()
        if a < 1:
            al = c.split()[3].point(lambda v: int(v * e))
            c.putalpha(al)
        p.shadowed(im, c, ((W - card.width) // 2, y), blur=20, alpha=int(120 * e))
    # fact chip (apare la ~45% din răspuns)
    fk = ("fact", idx)
    if fk not in cache:
        cache[fk] = p.fact(seg)
    fct = cache[fk]
    if fct is not None:
        t0 = seg["start"] + 0.45 * (seg["end"] - seg["start"])
        fa = min(1, max(0, (t - t0) / 0.3))
        if fa > 0:
            s = 0.6 + 0.4 * ease_out_back(fa)
            fw, fh = int(fct.width * s), int(fct.height * s)
            f2 = fct.resize((fw, fh), Image.LANCZOS)
            p.shadowed(im, f2, ((W - fw) // 2, y_target + card.height + 34 + (84 - fh) // 2),
                       blur=10, alpha=80, off=(0, 5))
    # subtitrare
    for ci, ch in enumerate(seg["chunks"]):
        if ch["start"] <= t < ch["end"] or (ci == len(seg["chunks"]) - 1 and ch["end"] <= t < ch["end"] + 0.25):
            pop = min(1, (t - ch["start"]) / 0.15)
            cap = p.caption(ch["words"], pop)
            im.alpha_composite(cap, (0, H - 560))
            break
    return im


_W = None
_P = {}


def _render_one(f):
    cfg, tl, tmp = _W
    if "p" not in _P:
        _P["p"], _P["cache"] = Painter(cfg), {}
    im = render_frame(_P["p"], tl, f / FPS, len(tl), _P["cache"])
    im.save(os.path.join(tmp, f"o_{f:05d}.png"), compress_level=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("video")
    ap.add_argument("out")
    ap.add_argument("--srt", help="SRT din HeyGen: folosește capetele reale ale segmentelor (o replică = un cue)")
    ap.add_argument("--preview", action="store_true", help="randare rapidă 540x960")
    args = ap.parse_args()

    cfg = json.load(open(args.config, encoding="utf-8"))
    total = media_duration(args.video)
    tl = build_timeline(cfg, total)
    if args.srt:
        cues = parse_srt(args.srt)
        if len(cues) == len(tl):
            for s, (a, b) in zip(tl, cues):
                k = (b - a) / (s["end"] - s["start"])
                for c in s["chunks"]:
                    c["start"] = a + (c["start"] - s["start"]) * k
                    c["end"] = a + (c["end"] - s["start"]) * k
                s["start"], s["end"] = a, b
        else:
            print(f"[avertisment] SRT are {len(cues)} cue-uri, scriptul {len(tl)} segmente; folosesc estimarea.")

    tmp = tempfile.mkdtemp(prefix="qa_ov_")
    nframes = int(math.ceil(total * FPS))
    global _W
    _W = (cfg, tl, tmp)
    from multiprocessing import Pool
    with Pool(os.cpu_count()) as pool:
        for i, _ in enumerate(pool.imap_unordered(_render_one, range(nframes), chunksize=30)):
            if i % 300 == 0:
                print(f"  overlay {i}/{nframes}", flush=True)

    scale = "540:960" if args.preview else f"{W}:{H}"
    flt = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,"
           f"eq=contrast=1.04:saturation=1.06[bg];"
           f"[bg][1:v]overlay=0:0:format=auto,scale={scale},format=yuv420p[v]")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", args.video,
           "-framerate", str(FPS), "-i", os.path.join(tmp, "o_%05d.png"),
           "-filter_complex", flt, "-map", "[v]", "-map", "0:a?",
           "-c:v", "libx264", "-preset", "veryfast" if args.preview else "medium", "-crf", "20",
           "-c:a", "aac", "-b:a", "160k", "-r", str(FPS), "-shortest", "-movflags", "+faststart", args.out]
    subprocess.run(cmd, check=True)
    shutil.rmtree(tmp)
    json.dump([{k: v for k, v in s.items() if k != "chunks"} for s in tl],
              open(os.path.splitext(args.out)[0] + "_timeline.json", "w"), ensure_ascii=False, indent=1)
    print("gata:", args.out)


if __name__ == "__main__":
    main()
