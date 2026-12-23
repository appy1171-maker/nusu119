#!/usr/bin/env python3
"""릴스(1080x1920, 30fps, 무음) 생성: python3 make_reel.py spec.json out.mp4 [글꼴폴더]"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
W, H, FPS = 1080, 1920, 30
spec = json.load(open(sys.argv[1], encoding="utf-8")); out = sys.argv[2]
FD = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
BG, WHITE, SKY, BLUE, CARD = (39,39,41), (255,255,255), (92,172,255), (0,102,204), (58,58,62)
def F(w, s): return ImageFont.truetype(os.path.join(FD, f"Pretendard-{w}.otf"), s)
def lines(d, y, text, f, fill=WHITE, gap=1.25):
    for ln in text.split("\n"):
        parts, hl = [], False
        for i, seg in enumerate(ln.replace("]]", "[[").split("[[")):
            if seg: parts.append((seg, i % 2 == 1))
        width = sum(d.textlength(t, font=f) for t, _ in parts)
        assert width <= W - 120, f"줄이 너무 김: {ln}"
        x = (W - width) / 2
        for t, h in parts:
            d.text((x, y), t, font=f, fill=SKY if h else fill); x += d.textlength(t, font=f)
        y += int(f.size * gap)
    return y
def bubble(d, y, who, text):
    f = F("SemiBold", 48); rows = text.split("\n")
    w = max(d.textlength(r, font=f) for r in rows) + 80; h = len(rows) * 66 + 60
    d.text((90, y), who, font=F("Medium", 34), fill=(190,190,196)); y += 52
    d.rounded_rectangle([90, y, 90 + w, y + h], radius=36, fill=(233,233,235))
    for i, r in enumerate(rows): d.text((130, y + 32 + i * 66), r, font=f, fill=(29,29,31))
def scene(s, stage):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    d.text((W/2, 230), spec["series"], font=F("SemiBold", 34), fill=SKY, anchor="mm")
    if s["type"] == "hook":
        bubble(d, 420, s["who"], s["say"])
        if stage: lines(d, 850, s["title"], F("Bold", 92), gap=1.22)
    elif s["type"] == "point":
        d.ellipse([W/2-64, 520, W/2+64, 648], fill=BLUE)
        d.text((W/2, 584), s["num"], font=F("Bold", 64), fill=WHITE, anchor="mm")
        y = lines(d, 730, s["title"], F("Bold", 80))
        if stage:
            rows = s["body"].split("\n"); y += 60
            d.rounded_rectangle([70, y, W-70, y + len(rows)*66 + 76], radius=28, fill=CARD)
            lines(d, y + 40, s["body"], F("Medium", 44), gap=1.5)
    else:
        y = lines(d, 560, "다음 편", F("SemiBold", 44), SKY)
        y = lines(d, y + 30, s["next"], F("Bold", 76))
        if stage:
            lines(d, y + 110, s["why"], F("Medium", 46), gap=1.5)
            d.rounded_rectangle([W/2-190, 1360, W/2+190, 1470], radius=55, fill=BLUE)
            d.text((W/2, 1415), "팔로우", font=F("Bold", 48), fill=WHITE, anchor="mm")
    return im
p = subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
    "-f","lavfi","-i","anullsrc=r=48000:cl=stereo","-shortest","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",
    "-c:a","aac","-b:a","96k","-movflags","+faststart",out], stdin=subprocess.PIPE)
prev = None
for s in spec["scenes"]:
    a, b = scene(s, 0), scene(s, 1)
    n = int(s["sec"] * FPS); reveal = int(s.get("reveal", 0.6) * FPS)
    for i in range(n):
        t = min(max((i - reveal) / 8, 0), 1)
        fr = a if t == 0 else b if t == 1 else Image.blend(a, b, t)
        if prev is not None and i < 6: fr = Image.blend(prev, fr, (i + 1) / 7)
        p.stdin.write(fr.tobytes())
    prev = b
p.stdin.close(); assert p.wait() == 0
