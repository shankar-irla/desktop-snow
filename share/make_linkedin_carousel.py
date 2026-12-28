"""Build a four-page LinkedIn story carousel from the project screenshots."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "share" / "linkedin"
W, H = 1080, 1350
NAVY, TEXT, MUTED, ICE = "#0b1424", "#f3f7ff", "#aec1da", "#a4d3ff"
FONT = r"C:\Windows\Fonts\segoeui.ttf"
BOLD = r"C:\Windows\Fonts\segoeuib.ttf"


def font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else FONT, size)


def weather_image():
    image = Image.new("RGBA", (1040, 230), "#0d1523")
    d = ImageDraw.Draw(image)
    labels = ("Snow", "Autumn leaves", "Rain", "Cherry blossom")
    descriptions = ("Soft flakes and settling drifts", "Warm color with a gentle tumble",
                    "Slanted drops and window trails", "Petals drift and fade into the scene")
    colors = ("#b9dcff", "#f4aa55", "#9bd2ff", "#ffbfd4")
    for index, name in enumerate(labels):
        x = 14 + index * 256
        d.rounded_rectangle((x, 14, x + 244, 216), radius=16, fill="#17243a", outline="#2b3d58", width=2)
        d.rounded_rectangle((x + 18, 32, x + 226, 144), radius=10, fill="#1a2c45")
        for n in range(8):
            px = x + 42 + (n * 29) % 170
            py = 49 + (n * 31) % 76
            if index == 2:
                d.line((px, py, px - 5, py + 16), fill=colors[index], width=3)
            elif index == 1:
                d.ellipse((px - 4, py - 8, px + 5, py + 8), fill=colors[index])
            elif index == 3:
                d.ellipse((px - 6, py - 10, px + 6, py + 10), fill=colors[index])
            else:
                d.ellipse((px - 3, py - 3, px + 3, py + 3), fill=colors[index])
        ground = ("#e2f2ff", "#c78a53", "#7fa4bd", "#edb7ca")[index]
        d.rounded_rectangle((x + 28, 120, x + 216, 137), radius=7, fill=ground)
        d.text((x + 20, 158), name, font=font(17, True), fill="#f0f6ff")
        d.text((x + 20, 184), descriptions[index], font=font(10), fill="#9bacbf")
    return image


def code_image():
    image = Image.new("RGBA", (1080, 370), "#0e1624")
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((0, 0, 1079, 369), radius=18, fill="#0e1624", outline="#2b3a52", width=2)
    d.line((0, 55, 1080, 55), fill="#26364e", width=2)
    for x, color in ((24, "#ef7d84"), (42, "#e9b65f"), (60, "#72c7a0")):
        d.ellipse((x - 5, 23, x + 5, 33), fill=color)
    d.text((82, 18), "desktop_snow.py", font=font(13), fill="#a8b9cf")
    d.text((720, 18), "SURFACE-AWARE PHYSICS", font=font(12, True), fill="#7daee2")
    lines = (
        "def surface_at(self, x, old_y, new_y, use_pile=True):",
        "    for surface in self.surfaces:",
        "        key, pile, left, top, segs = surface",
        "        if not any(a <= x <= b for a, b in segs):",
        "            continue",
        "        i = min(max(int((x - left) // STEP), 0), len(pile) - 1)",
        "        edge = top - pile[i] if use_pile else top",
        "        if old_y <= edge <= new_y:",
        "            return surface",
    )
    code_font = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 16)
    for row, line in enumerate(lines):
        y = 77 + row * 31
        d.text((28, y), str(143 + row), font=code_font, fill="#65758c")
        d.text((86, y), line, font=code_font, fill="#d9e6f5")
    return image


def background(index):
    image = Image.new("RGB", (W, H), NAVY)
    draw = ImageDraw.Draw(image)
    top = (11, 20, 36)
    bottom = (20, 42, 67)
    for y in range(H):
        t = y / (H - 1)
        color = tuple(round(top[c] * (1 - t) + bottom[c] * t) for c in range(3))
        draw.line((0, y, W, y), fill=color)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((660, 80, 1260, 680), fill=(68, 148, 224, 54))
    gd.ellipse((-240, 760, 420, 1420), fill=(99, 171, 229, 28))
    image = Image.alpha_composite(image.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(100)))
    return image


def rounded_image(canvas, image, box, radius=26, contain=False, background_color="#14243a"):
    x, y, width, height = box
    if contain:
        source = ImageOps.contain(image.convert("RGBA"), (width - 28, height - 28))
        panel = Image.new("RGBA", (width, height), background_color)
        panel.alpha_composite(source, ((width - source.width) // 2, (height - source.height) // 2))
    else:
        panel = ImageOps.fit(image.convert("RGB"), (width, height), method=Image.Resampling.LANCZOS).convert("RGBA")
    mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, width - 1, height - 1), radius, fill=255)
    canvas.paste(panel, (x, y), mask)


def draw_header(image, page, label):
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((70, 60, 82, 72), radius=6, fill=ICE)
    d.text((100, 54), label.upper(), font=font(19, True), fill=ICE)
    d.text((930, 54), f"{page:02d} / 04", font=font(18, True), fill="#91a6c0")


def draw_footer(image, text="DESKTOP SNOW  ·  PYTHON + PYSIDE6"):
    d = ImageDraw.Draw(image)
    d.line((70, 1265, 1010, 1265), fill="#ffffff30", width=2)
    d.text((70, 1286), text, font=font(16, True), fill="#a9bbd1")


def paragraph(draw, text, xy, max_width, face, fill, leading=1.2):
    x, y = xy
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and face.getlength(trial) > max_width:
            lines.append(line)
            line = word
        else:
            line = trial
    if line:
        lines.append(line)
    step = int(face.size * leading)
    for row, value in enumerate(lines):
        draw.text((x, y + row * step), value, font=face, fill=fill)
    return y + len(lines) * step


def slide_one():
    image = background(1)
    draw_header(image, 1, "A small desktop experiment")
    d = ImageDraw.Draw(image)
    y = paragraph(d, "What if snow didn’t stop at the browser?", (70, 140), 920, font(76, True), TEXT, 1.08)
    paragraph(d, "I wanted that little seasonal moment to follow me across the whole desktop.", (74, y + 26), 880, font(29), MUTED, 1.3)
    photo = Image.open(ROOT / "assets" / "desktop-preview.jpg")
    photo = photo.crop((0, 0, photo.width, photo.height - 62))
    rounded_image(image, photo, (70, 535, 940, 540), 28)
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((98, 1010, 482, 1064), radius=27, fill="#0b1424d9", outline="#d6ebff55", width=1)
    d.text((122, 1024), "THE IDEA THAT STARTED IT ALL", font=font(17, True), fill="#e7f3ff")
    draw_footer(image)
    return image


def slide_two():
    image = background(2)
    draw_header(image, 2, "Then I made it interactive")
    d = ImageDraw.Draw(image)
    y = paragraph(d, "Snow that lands on windows. A cursor that can sweep it aside.", (70, 150), 910, font(62, True), TEXT, 1.1)
    paragraph(d, "And when winter isn’t the mood, the desktop can change with it.", (74, y + 20), 900, font(28), MUTED, 1.25)
    modes = weather_image()
    rounded_image(image, modes, (70, 555, 940, 360), 22, contain=True)
    d = ImageDraw.Draw(image)
    d.text((78, 970), "FOUR ATMOSPHERES. TWO CAN PLAY TOGETHER.", font=font(19, True), fill=ICE)
    paragraph(d, "Snow · Autumn leaves · Rain · Cherry blossom", (78, 1015), 900, font(33, True), TEXT, 1.15)
    draw_footer(image)
    return image


def slide_three():
    image = background(3)
    draw_header(image, 3, "A little more thoughtful")
    d = ImageDraw.Draw(image)
    paragraph(d, "The magic works best when it stays yours to tune.", (70, 150), 920, font(62, True), TEXT, 1.1)
    paragraph(d, "Intensity, wind, opacity, gentle melt, and controls for when the desktop needs to stay quiet.", (74, 320), 900, font(27), MUTED, 1.28)
    panel = Image.open(ROOT / "assets" / "preferences-preview.png")
    rounded_image(image, panel, (305, 485, 470, 670), 28, contain=True)
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((70, 1175, 1010, 1225), radius=24, fill="#13233a", outline="#7faedb55", width=1)
    d.text((104, 1189), "PAUSE IN FULL SCREEN     ·     HIDE IN SCREENSHOTS BY DEFAULT", font=font(17, True), fill="#d8eaff")
    draw_footer(image)
    return image


def slide_four():
    image = background(4)
    draw_header(image, 4, "The part I’m proud of")
    d = ImageDraw.Draw(image)
    paragraph(d, "A few hundred tiny motions, tuned to feel calm instead of noisy.", (70, 145), 910, font(58, True), TEXT, 1.1)
    code = code_image()
    rounded_image(image, code, (70, 525, 940, 322), 20, contain=True, background_color="#0e1624")
    d = ImageDraw.Draw(image)
    d.text((76, 905), "BUILT WITH PYTHON + PYSIDE6", font=font(18, True), fill=ICE)
    d.text((76, 958), "Open source. Made for the desktop.", font=font(31, True), fill=TEXT)
    d.rounded_rectangle((76, 1045, 650, 1115), radius=18, fill="#b9dcff")
    d.text((105, 1066), "github.com/shankar-irla/desktop-snow", font=font(23, True), fill="#132238")
    d.text((76, 1162), "What small bit of atmosphere would you add to your screen?", font=font(22), fill=MUTED)
    draw_footer(image)
    return image


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pages = [slide_one(), slide_two(), slide_three(), slide_four()]
    for number, page in enumerate(pages, 1):
        page.convert("RGB").save(OUT / f"desktop-snow-linkedin-{number:02d}.png", optimize=True)
    pages[0].convert("RGB").save(
        OUT / "desktop-snow-linkedin-carousel.pdf",
        save_all=True,
        append_images=[page.convert("RGB") for page in pages[1:]],
        resolution=150,
    )


if __name__ == "__main__":
    main()
