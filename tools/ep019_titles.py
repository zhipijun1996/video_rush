"""Original trailer lettering. Both backgrounds are actual sunrise frames."""

import hashlib
import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "build/ep19"
FONTS = {
    "brush": (
        "mashanzheng/MaShanZheng-Regular.ttf",
        "6d2546bb189c732a8ca29af9e22457b152387d158aa459e4ac2ce1e51788b7fb",
    ),
    "serif": (
        "zcoolxiaowei/ZCOOLXiaoWei-Regular.ttf",
        "a42b620140f493db42f741351dfbf343c0936d58588ee8004b8b2a218d997ff1",
    ),
}
INK = "#1a2937"
CREAM = "#ffe8af"


def fonts():
    out = CACHE / "fonts"
    out.mkdir(parents=True, exist_ok=True)
    for path, digest in FONTS.values():
        family, filename = path.split("/")
        for src, dst in [(path, out / filename), (family + "/OFL.txt", out / (family + ".OFL"))]:
            if not dst.exists():
                subprocess.run(
                    [
                        "curl",
                        "-fLsS",
                        "--max-time",
                        "90",
                        "--retry",
                        "2",
                        "https://raw.githubusercontent.com/google/fonts/main/ofl/" + src,
                        "-o",
                        dst,
                    ],
                    check=True,
                )
        if hashlib.sha256((out / filename).read_bytes()).hexdigest() != digest:
            raise ValueError("Review changed font: " + path)


def face(name, size):
    return ImageFont.truetype(str(CACHE / "fonts" / Path(FONTS[name][0]).name), size)


def label(layer, text, xy, size, spacing, color, font="serif", stroke=0, edge=None):
    f = face(font, size)
    draw = ImageDraw.Draw(layer)
    for i, c in enumerate(text):
        x = xy[0] + (size + spacing) * (i - (len(text) - 1) / 2)
        x0, y0, x1, y1 = f.getbbox(c)
        draw.text(
            (round(x - (x0 + x1) / 2), round(xy[1] - (y0 + y1) / 2)),
            c,
            font=f,
            fill=color,
            stroke_width=stroke,
            stroke_fill=edge or color,
        )


def flourish(layer, x, y, half, gap, fill, weight=3):
    d = ImageDraw.Draw(layer)
    for sign in (-1, 1):

        def p(u, v=0, sign=sign):
            return (round(x + sign * u), round(y + v))

        d.polygon([p(gap), p(gap + 18, -weight), p(half - 22), p(gap + 18, weight)], fill)
        d.polygon([p(half - 18), p(half - 9, -weight * 2), p(half), p(half - 9, weight * 2)], fill)


def brush(layer, c, x, y, size, angle, dark=True):
    # Two-tone, inset lettering, composited independently of the captured scene.
    f = face("brush", size)
    m = Image.new("L", (size + 160, size + 160))
    ImageDraw.Draw(m).text((size / 2 + 80, size / 2 + 80), c, font=f, fill=255, anchor="mm")
    m = m.rotate(angle, resample=Image.Resampling.BICUBIC)
    m = m.crop(m.getbbox())
    w, h = m.size
    xy = (int(x - w / 2), int(y - h / 2))
    tone = ImageOps.colorize(
        Image.linear_gradient("L").resize(m.size),
        "#173846" if dark else "#fffce1",
        "#251931" if dark else "#efbb66",
    )
    shadow = Image.new("L", (w + 80, h + 80))
    shadow.paste(m, (40, 40))
    x0, y0 = xy[0] - 40, xy[1] - 40
    layer.paste(
        (49, 21, 21, 255),
        (x0 + 3, y0 + 10),
        shadow.filter(ImageFilter.GaussianBlur(8)).point(lambda u: u * 0.5),
    )
    layer.paste("#ffd491" if dark else "#592d23", (x0, y0 + 5), shadow.filter(ImageFilter.MaxFilter(7)))
    if dark:
        layer.paste("#fff5c6", (x0, y0), shadow.filter(ImageFilter.MaxFilter(5)))
    layer.paste(tone, xy, m)


def clock(layer, x, y, radius, color, phase=0.0, progress=1.0):
    """The centre of the clock stays clear of the hero and the gun barrel."""
    d = ImageDraw.Draw(layer)
    width = max(2, round(radius / 85))
    for i in range(round(60 * progress)):
        angle = math.tau * (i / 60 + phase - 0.25)
        a, b = math.cos(angle), math.sin(angle)

        def dot(r, a=a, b=b):
            return x + a * r * radius, y + b * r * radius

        d.line(
            [dot(0.86 if i % 5 == 0 else 0.91), dot(0.97)], fill=color, width=width * (2 if not i % 5 else 1)
        )
    if progress:
        d.arc(
            (x - radius, y - radius, x + radius, y + radius),
            -90,
            -90 + 360 * progress,
            fill=color,
            width=width,
        )


def shade(im, top=720, opacity=0.84):
    alpha = np.clip((np.arange(im.height) - top) / (im.height - top), 0, 1) ** 1.6
    mask = Image.fromarray((255 * opacity * alpha[:, None]).astype("uint8")).resize(im.size)
    return Image.composite(Image.new("RGB", im.size, "#121a2a"), im, mask)


def poster(path, output):
    fonts()
    # The aiming ray is in the real frame. The clock and lettering are cover art only.
    with Image.open(path) as original:
        im = original.crop((189, 94, 1541, 855)).resize((1920, 1080), Image.Resampling.LANCZOS)
    ink = Image.new("RGBA", im.size)
    x = 960
    clock(ink, x, 480, 177, (129, 74, 31, 172))
    for c, (dx, y, z, deg) in zip(
        "风铃平原", [(-657, 433, 343, 7), (-338, 481, 305, 3), (338, 479, 307, -2), (656, 425, 350, -5)]
    ):
        brush(ink, c, x + dx, y, z, deg)
    label(ink, "失序之钟", (x, 146), 82, 34, INK, stroke=1)
    flourish(ink, x, 146, 478, 249, INK)
    label(ink, "实机预告", (x, 942), 62, 25, "#fff2c7", stroke=1)
    flourish(ink, x, 942, 385, 196, "#fff2c7")
    Image.alpha_composite(shade(im).convert("RGBA"), ink).convert("RGB").save(output)


def ease(x):
    t = min(1.0, max(0.0, x))
    return t * t * (3 - 2 * t)


def lay(im, overlay, alpha=1.0, x=0, y=0):
    if alpha <= 0:
        return
    if alpha < 1:
        overlay = overlay.copy()
        overlay.putalpha(overlay.getchannel("A").point(lambda u: u * alpha))
    im.paste(overlay, (x, y), overlay)


class EndTitle:
    """Animate a small clock face and the game's Chinese name on the live horizon."""

    def __init__(self, center=(573, 398)):
        self.center = center
        self.name = []
        for i, c in enumerate("失序之钟"):
            tile = Image.new("RGBA", (316, 352))
            brush(tile, c, 158, 176, [278, 238, 232, 279][i], [6, 4, 5, 2][i])
            self.name.append(tile)
        self.little = Image.new("RGBA", (1080, 146))
        label(self.little, "风铃平原", (540, 73), 78, 30, INK, stroke=1)
        flourish(self.little, 540, 73, 412, 241, INK)

    def __call__(self, im, t):
        x, y = self.center
        rose = Image.new("RGBA", (690, 690))
        clock(rose, 345, 345, 318, (138, 76, 28, 122), phase=t * 0.009, progress=ease((t - 0.14) / 1.05))
        lay(im, rose, 1, x - 345, y - 345)
        for i, tile in enumerate(self.name):
            p = ease((t - 0.19 - i * 0.105) / 0.49)
            lay(
                im,
                tile,
                p,
                round(x - 158 + (i - 1.5) * (238 + 24 * (1 - p))),
                round(y - 176 - i * 13 + 24 * (1 - p)),
            )
        a = ease((t - 0.78) / 0.47)
        lay(im, self.little, a, x - 540, round(y + 122 + 20 * (1 - a)))
        return im


def boss_poster(path, output):
    """Main cover, player vaulting over the Windkeeper. One captured frame."""
    fonts()
    with Image.open(path) as source:
        im = source.crop((88, 148, 1640, 1021)).resize((1920, 1080), Image.Resampling.LANCZOS)
    u = 1 - np.clip((np.arange(1920) / 1920 - 0.065) / 0.56, 0, 1)
    mask = Image.fromarray(np.uint8(224 * (u * u * (3 - 2 * u))[None, :])).resize(im.size)
    im = Image.composite(Image.new("RGB", im.size, "#0c1827"), im, mask)
    x = 477
    layer = Image.new("RGBA", im.size)
    label(layer, "失序之钟", (x, 160), 73, 32, "#ffdb94", stroke=1)
    flourish(layer, x, 160, 348, 215, "#ffdb94")
    for c, (dx, y, z, r) in zip(
        "风铃平原", [(-155, 398, 316, 7), (133, 350, 284, 4), (-139, 667, 289, 3), (154, 632, 317, 1)]
    ):
        brush(layer, c, x + dx, y, z, r, False)
    label(layer, "实机预告", (x, 880), 59, 22, "#ffe3a1", stroke=1)
    flourish(layer, x, 880, 300, 176, "#ffe3a1")
    Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB").save(output)


def portrait(path, output):
    """A 3:4 mobile key visual. This single frame includes the hero and the Windkeeper."""
    fonts()
    with Image.open(path) as source:
        im = source.crop((748, 0, 1558, 1080)).resize((1080, 1440), Image.Resampling.LANCZOS)
    im = shade(im, top=922, opacity=1)
    layer = Image.new("RGBA", im.size)
    x = 540
    for c, (dx, y, z, r) in zip(
        "失序之钟", [(-305, 183, 240, 7), (-100, 168, 211, 4), (98, 156, 201, 5), (296, 157, 225, 2)]
    ):
        brush(layer, c, x + dx, y, z, r)
    label(layer, "风铃平原", (x, 1244), 104, 44, "#ffdfa0", stroke=2, edge="#502b25")
    flourish(layer, x, 1244, 467, 307, "#ffdfa0", weight=4)
    label(layer, "实机预告", (x, 1352), 41, 19, "#fff5d9", stroke=1)
    Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB").save(
        output, quality=95, subsampling=0, optimize=True
    )
