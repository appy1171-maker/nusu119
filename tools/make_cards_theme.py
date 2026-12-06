#!/usr/bin/env python3
"""카드뉴스 시안 생성기 (테마판). make_cards.py 와 같은 spec.json 을 쓰고 테마만 바꾼다.
사용법: python3 make_cards_theme.py apple|bmw spec.json 출력폴더
"""
import json, os, re, sys
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

W, H = 1080, 1350
M = 72
HERE = os.path.dirname(os.path.abspath(__file__))
FD = "/usr/share/fonts/opentype/noto/"


PRET = {"apple": {"light": "Light", "reg": "Regular", "med": "Medium", "bold": "SemiBold", "black": "Bold"},
        "bmw": {"light": "Light", "reg": "Regular", "med": "Medium", "bold": "Bold", "black": "ExtraBold"}}
MODE = {"theme": "apple", "font": "pretendard"}


def F(weight, size):
    if MODE["font"] == "pretendard":
        n = PRET[MODE["theme"]][weight]
        return ImageFont.truetype(os.path.join(HERE, "fonts", f"Pretendard-{n}.otf"), size)
    n = {"light": "Light", "reg": "Regular", "med": "Medium", "bold": "Bold", "black": "Black"}[weight]
    return ImageFont.truetype(f"{FD}NotoSansCJK-{n}.ttc", size, index=1)


def parse(line):
    out = []
    for p in re.split(r"(\[\[.*?\]\])", line):
        if p:
            out.append((p[2:-2], True) if p.startswith("[[") else (p, False))
    return out


def tw(d, s, f, track=0):
    return d.textlength(s, font=f) + track * max(len(s) - 1, 0)


def tracked(d, x, y, s, f, fill, track=0, anchor="ls"):
    """자간이 있는 글자 (BMW 라벨용)"""
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill, anchor=anchor)
        x += d.textlength(ch, font=f) + track
    return x


def rich(im, x, y, text, f, color, hl, gap=1.25, align="left"):
    d = ImageDraw.Draw(im)
    lh = int(f.size * gap)
    for line in text.split("\n"):
        w = sum(d.textlength(t, font=f) for t, _ in parse(line))
        px = x if align == "left" else (W - w) / 2
        for t, h in parse(line):
            d.text((px, y), t, font=f, fill=hl if h else color)
            px += d.textlength(t, font=f)
        y += lh
    return y


def photo_fit(path, w, h, bg=(27, 27, 29)):
    """사진을 자르지 않고 박스 안에 통째로 보이게 (여백은 bg색으로 채움)"""
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    scale = min(w / im.width, h / im.height)
    nw, nh = max(1, round(im.width * scale)), max(1, round(im.height * scale))
    im = im.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new("RGB", (w, h), bg)
    canvas.paste(im, ((w - nw) // 2, (h - nh) // 2))
    return canvas


def logo(im, x, y, size, dark_bg, label_color):
    mk = Image.open(os.path.join(HERE, "logo_mark_white.png" if dark_bg else "logo_mark_blue.png")).convert("RGBA")
    mk = mk.resize((size, int(size * mk.height / mk.width)), Image.LANCZOS)
    im.alpha_composite(mk, (x, y))
    ImageDraw.Draw(im).text((x + size + 14, y + size * 0.5), "우리집누수설비119", font=F("black", int(size * 0.62)),
                            fill=label_color, anchor="lm")


# ============================== APPLE ==============================
class Apple:
    DARK, PARCH, WHITE = (39, 39, 41), (245, 245, 247), (255, 255, 255)
    INK, MUTED, DMUTED = (29, 29, 31), (72, 72, 76), (236, 236, 240)
    BLUE, SKY, HAIR = (0, 102, 204), (92, 172, 255), (224, 224, 224)

    def bg(self, c):
        return Image.new("RGBA", (W, H), c + (255,))

    def head(self, im, sl, y, dark):
        d = ImageDraw.Draw(im)
        if sl.get("num"):
            d.text((M, y), sl["num"], font=F("bold", 34), fill=self.SKY if dark else self.BLUE)
            y += 62
        return rich(im, M, y, sl["title"], F("bold", 76), self.WHITE if dark else self.INK,
                    self.SKY if dark else self.BLUE, 1.14)

    def foot(self, im, page, dark):
        d = ImageDraw.Draw(im)
        c = (200, 200, 205) if dark else self.MUTED
        if not os.environ.get("NO_CONTACT"):
            d.text((M, H - 60), "010-7181-1330", font=F("reg", 26), fill=c, anchor="lm")
        if page:
            d.text((W - M, H - 60), page, font=F("reg", 26), fill=c, anchor="rm")

    def pill(self, im, x, y, label, primary, dark, f=None, h=62):
        d = ImageDraw.Draw(im)
        f = f or F("med", 30)
        w = d.textlength(label, font=f) + 56
        if primary:
            d.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=self.BLUE)
            d.text((x + 28, y + h / 2), label, font=f, fill=self.WHITE, anchor="lm")
        else:
            c = self.SKY if dark else self.BLUE
            d.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, outline=c, width=2)
            d.text((x + 28, y + h / 2), label, font=f, fill=c, anchor="lm")
        return x + w + 14

    def cover_text(self, sl):
        im = self.bg(self.DARK)
        logo(im, M, 64, 40, True, self.WHITE)
        n = len(sl["title"].split("\n"))
        block = int(96 * 1.12) * n + 120
        y = (H - block) // 2 - 20
        y = rich(im, 0, y, sl["title"], F("bold", 96), self.WHITE, self.SKY, 1.12, "center")
        ImageDraw.Draw(im).text((W / 2, y + 64), sl["sub"], font=F("med", 42), fill=self.SKY, anchor="mm")
        return im

    def list_slide(self, sl, rows=None, title=None):
        light = sl.get("_dark") is not True
        im = self.bg(self.PARCH if light else self.DARK)
        dark = not light
        logo(im, M, 64, 40, dark, self.WHITE if dark else self.INK)
        y = self.head(im, {"title": title or sl["title"], "num": sl.get("num")}, 170, dark) + 44
        d = ImageDraw.Draw(im)
        for i, r in enumerate(rows or sl["rows"]):
            label, val = r[0], (r[1] if len(r) > 1 else "")
            h = 112
            if light:
                d.rounded_rectangle([M, y, W - M, y + h], radius=18, fill=self.WHITE, outline=self.HAIR, width=2)
                tc, nc = self.INK, self.BLUE
            else:
                d.rounded_rectangle([M, y, W - M, y + h], radius=18, fill=(58, 58, 62))
                tc, nc = self.WHITE, self.SKY
            d.text((M + 36, y + h / 2), f"{i + 1:02d}", font=F("bold", 30), fill=nc, anchor="lm")
            d.text((M + 110, y + h / 2), label, font=F("bold", 40), fill=tc, anchor="lm")
            if val:
                d.text((W - M - 36, y + h / 2), val, font=F("bold", 40), fill=tc, anchor="rm")
            y += h + 18
        if sl.get("text"):
            rich(im, M, y + 24, sl["text"], F("reg", 38), self.MUTED if light else self.DMUTED, self.BLUE, 1.5)
        self.foot(im, sl.get("page"), dark)
        return im

    def photo_slide(self, sl):
        im = self.bg(self.DARK)
        logo(im, M, 64, 40, True, self.WHITE)
        y = self.head(im, sl, 170, True) + 40
        body = sl.get("text", "")
        bh = int(40 * 1.5) * len(body.split("\n")) if body else 0
        ph_h = H - 110 - y - bh - 150
        ph = photo_fit(sl["photo"], W - 2 * M, ph_h, self.DARK)
        # 제품 사진용 그림자 (애플 규칙: 사진에만 그림자)
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([M + 3, y + 5, W - M + 3, y + ph_h + 5], radius=18, fill=(0, 0, 0, 120))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)))
        mask = Image.new("L", ph.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, ph.size[0] - 1, ph.size[1] - 1], radius=18, fill=255)
        im.paste(ph, (M, y), mask)
        y += ph_h + 36
        if body:
            y = rich(im, M, y, body, F("reg", 38), self.DMUTED, self.SKY, 1.5)
        x = M
        for i, c in enumerate(sl.get("chips", [])):
            x = self.pill(im, x, y + 16, c, i == 0, True)
        self.foot(im, sl.get("page"), True)
        return im

    def cta(self, sl):
        if os.environ.get("NO_CONTACT"):
            return self.cover_text({"title": sl.get("title", "[[저장]]해 두고\n필요한 분께 보내 주세요"),
                                    "sub": sl.get("sub", "도움이 됐다면 팔로우하고 다음 글도 받아보세요")})
        rows = [["누수 탐지비", "30만원"], ["공사비", "원인 확인 후 안내"],
                ["원인 못 찾으면", "탐지비 0원"], ["출장 지역", "경기·서울·인천"]]
        im = self.list_slide({"title": sl.get("title", "누수, [[원인부터]]\n찾아드릴게요"), "_dark": True,
                              "page": sl.get("page")}, rows)
        d = ImageDraw.Draw(im)
        y = H - 330
        if sl.get("ask"):
            d.text((W / 2, y - 52), sl["ask"], font=F("bold", 40), fill=self.SKY, anchor="mm")
        d.rounded_rectangle([M, y, W - M, y + 112], radius=56, fill=self.BLUE)
        d.text((W / 2, y + 56), "문의 010-7181-1330", font=F("bold", 50), fill=self.WHITE, anchor="mm")
        d.text((W / 2, y + 162), sl.get("note", "젖은 곳 사진이랑 동네 이름을 문자로 보내주세요"),
               font=F("med", 32), fill=self.DMUTED, anchor="mm")
        return im

    def cover_photo(self, sl):
        im = self.bg(self.DARK)
        ph_h = 820
        im.paste(photo_fit(sl["photo"], W, ph_h, self.DARK), (0, 0))
        grad = Image.new("RGBA", (W, 260), (0, 0, 0, 0))
        gd = ImageDraw.Draw(grad)
        for i in range(260):
            gd.line([(0, i), (W, i)], fill=self.DARK + (int(255 * i / 259),))
        im.alpha_composite(grad, (0, ph_h - 260))
        lg = Image.new("RGBA", (W, 150), (0, 0, 0, 0))
        ImageDraw.Draw(lg).rectangle([0, 0, W, 150], fill=(0, 0, 0, 90))
        im.alpha_composite(lg.filter(ImageFilter.GaussianBlur(30)), (0, 0))
        logo(im, M, 64, 40, True, self.WHITE)
        y = rich(im, M, ph_h - 10, sl["title"], F("bold", 86), self.WHITE, self.SKY, 1.14)
        if sl.get("sub"):
            ImageDraw.Draw(im).text((M, y + 30), sl["sub"], font=F("med", 40), fill=self.SKY)
        return im

    def text_slide(self, sl):
        im = self.bg(self.PARCH)
        logo(im, M, 64, 40, False, self.INK)
        y = self.head(im, sl, 170, False) + 48
        rich(im, M, y, sl.get("text", ""), F("med", 44), self.INK, self.BLUE, 1.55)
        self.foot(im, sl.get("page"), False)
        return im


# ============================== BMW ==============================
class BMW:
    NAVY, WHITE, SOFT = (26, 33, 41), (255, 255, 255), (247, 247, 247)
    INK, BODY, MUTED = (38, 38, 38), (60, 60, 60), (107, 107, 107)
    BLUE, BLUE_D, HAIR, HAIR2 = (28, 105, 212), (74, 143, 231), (230, 230, 230), (204, 204, 204)
    ONDK = (187, 187, 187)

    def bg(self, c):
        return Image.new("RGBA", (W, H), c + (255,))

    def label(self, im, x, y, s, dark, color=None):
        tracked(ImageDraw.Draw(im), x, y, s, F("bold", 26), color or (self.ONDK if dark else self.MUTED), 4)

    def head(self, im, sl, y, dark):
        if sl.get("num"):
            self.label(im, M, y + 26, sl["num"], dark, self.BLUE_D if dark else self.BLUE)
            y += 56
        return rich(im, M, y, sl["title"], F("bold", 74), self.WHITE if dark else self.INK,
                    self.BLUE_D if dark else self.BLUE, 1.16)

    def foot(self, im, page, dark):
        d = ImageDraw.Draw(im)
        c = self.ONDK if dark else self.MUTED
        tracked(d, M, H - 52, "010-7181-1330", F("reg", 24), c, 2)
        if page:
            d.text((W - M, H - 60), page, font=F("reg", 24), fill=c, anchor="rm")

    def btn(self, im, x, y, w, h, label, kind, dark=False):
        d = ImageDraw.Draw(im)
        if kind == "primary":
            d.rectangle([x, y, x + w, y + h], fill=self.BLUE)
            c = self.WHITE
        else:
            c = self.WHITE if dark else self.INK
            d.rectangle([x, y, x + w, y + h], outline=c, width=2)
        f = F("bold", 32)
        total = tw(d, label, f, 2)
        tracked(d, x + (w - total) / 2, y + h / 2 + 11, label, f, c, 2)

    def cover_text(self, sl):
        im = self.bg(self.NAVY)
        logo(im, M, 64, 40, True, self.WHITE)
        n = len(sl["title"].split("\n"))
        block = int(92 * 1.1) * n + 170
        y = (H - block) // 2
        self.label(im, M, y - 6, sl["sub"].upper(), True)
        y = rich(im, M, y + 40, sl["title"], F("bold", 92), self.WHITE, self.BLUE_D, 1.12)
        return im

    def list_slide(self, sl, rows=None, title=None, soft=False, dark=False):
        im = self.bg(self.NAVY if dark else (self.SOFT if soft else self.WHITE))
        logo(im, M, 64, 40, dark, self.WHITE if dark else self.INK)
        y = self.head(im, {"title": title or sl["title"], "num": sl.get("num")}, 170, dark) + 46
        d = ImageDraw.Draw(im)
        line = (70, 78, 90) if dark else self.HAIR2
        tc = self.WHITE if dark else self.INK
        for i, r in enumerate(rows or sl["rows"]):
            label, val = r[0], (r[1] if len(r) > 1 else "")
            h = 116
            d.line([(M, y), (W - M, y)], fill=line, width=2)
            d.text((M, y + h / 2), f"{i + 1:02d}", font=F("bold", 28), fill=self.BLUE_D if dark else self.BLUE, anchor="lm")
            d.text((M + 84, y + h / 2), label, font=F("bold", 40), fill=tc, anchor="lm")
            if val:
                d.text((W - M, y + h / 2), val, font=F("bold", 40), fill=tc, anchor="rm")
            y += h
        d.line([(M, y), (W - M, y)], fill=line, width=2)
        if sl.get("text"):
            rich(im, M, y + 44, sl["text"], F("light", 38), self.ONDK if dark else self.BODY, self.BLUE, 1.55)
        self.foot(im, sl.get("page"), dark)
        return im

    def photo_slide(self, sl):
        im = self.bg(self.SOFT)
        logo(im, M, 64, 40, False, self.INK)
        y = self.head(im, sl, 170, False) + 36
        body = sl.get("text", "")
        bh = int(38 * 1.55) * len(body.split("\n")) if body else 0
        ph_h = H - 110 - y - bh - 150
        im.paste(photo_fit(sl["photo"], W, ph_h, self.SOFT), (0, y))  # 좌우 끝까지, 모서리 0
        y += ph_h + 40
        if body:
            y = rich(im, M, y, body, F("light", 38), self.BODY, self.BLUE, 1.55)
        x = M
        d = ImageDraw.Draw(im)
        for i, c in enumerate(sl.get("chips", [])):
            f = F("bold", 24)
            w = tw(d, c, f, 2) + 44
            if i == 0:
                d.rectangle([x, y + 18, x + w, y + 70], fill=self.INK)
                tracked(d, x + 22, y + 52, c, f, self.WHITE, 2)
            else:
                d.rectangle([x, y + 18, x + w, y + 70], outline=self.HAIR2, width=2)
                tracked(d, x + 22, y + 52, c, f, self.INK, 2)
            x += w + 14
        self.foot(im, sl.get("page"), False)
        return im

    def cta(self, sl):
        rows = [["누수 탐지비", "30만원"], ["공사비", "원인 확인 후 안내"],
                ["원인 못 찾으면", "탐지비 0원"], ["출장 지역", "경기·서울·인천"]]
        im = self.list_slide({"title": "누수, [[원인부터]]\n찾아드릴게요"}, rows, dark=True)
        d = ImageDraw.Draw(im)
        y = H - 300
        self.btn(im, M, y, W - 2 * M, 100, "문의  010-7181-1330", "primary")
        d.text((M, y + 150), "젖은 곳 사진이랑 동네 이름을 문자로 보내주세요", font=F("light", 32), fill=self.ONDK, anchor="lm")
        return im


def build(theme, sl, i):
    T = Apple() if theme == "apple" else BMW()
    t = sl["type"]
    if t == "cover_text":
        return T.cover_text(sl)
    if t == "photo":
        return T.photo_slide(sl)
    if t == "cta":
        return T.cta(sl)
    if t == "cover_photo":
        return T.cover_photo(sl)
    if t == "text":
        return T.text_slide(sl)
    if t == "list":
        if theme == "apple":
            return T.list_slide(sl)
        return T.list_slide(sl, soft=False)
    raise SystemExit("지원 안 하는 종류: " + t)


if __name__ == "__main__":
    theme, spec, out = sys.argv[1:4]
    MODE['theme'] = theme
    if len(sys.argv) > 4:
        MODE['font'] = sys.argv[4]
    os.makedirs(out, exist_ok=True)
    for i, sl in enumerate(json.load(open(spec, encoding="utf-8"))["slides"], 1):
        build(theme, sl, i).convert("RGB").save(os.path.join(out, f"card{i:02d}.jpg"), quality=92)
    print("done", theme)
