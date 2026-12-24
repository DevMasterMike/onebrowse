#!/usr/bin/env python3
"""Cuts the pictures of the front page out of the captures the store's pictures are made of.

    python3 -I make_pictures.py [folder with the captures]      without one: marketing/raw

Run it when there are new captures, then build_site.py. The ring round "Reject all" is the only thing drawn into a picture:
the outline of a phone round some of them is a border in style.css. Needs Pillow."""
import os
import sys

from PIL import Image, ImageChops, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(HERE), "raw")
OUT = os.path.join(HERE, "pictures")


def cap(name):
    return Image.open(os.path.join(RAW, name + ".png")).convert("RGB")


def save(image, name, width):
    if image.width > width:
        image = image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)
    image.save(os.path.join(OUT, name + ".jpg"), quality=88, subsampling=0, optimize=True)
    print(f"{name}.jpg", *image.size)


def alike(image, colour, by):
    """White where the picture has this colour, black elsewhere."""
    r, g, b = ImageChops.difference(image, Image.new("RGB", image.size, colour)).split()
    return ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v <= by else 0)


def answered(page):
    """The box that asks, cut out of its page, with a ring round the button that the app presses."""
    x, y, right, low = alike(page.crop((0, 500, page.width, 1900)), (230, 230, 230), 1).getbbox()
    box = page.crop((x, y + 500, right, low + 500))
    left, _, end, _ = alike(box, (92, 92, 92), 6).getbbox()                                       # as wide as its two buttons
    dark = [box.getpixel((left + 40, y))[0] < 170 for y in range(box.height)]
    top, bottom = [y for y in range(1, box.height) if dark[y] and not dark[y - 1]][-2:]            # the two lines of "Reject all"
    ring = Image.new("L", (box.width * 4, box.height * 4))
    ImageDraw.Draw(ring).rounded_rectangle([4 * v for v in (left - 22, top - 22, end + 22, bottom + 22)], 4 * 26, outline=255, width=4 * 13)
    box.paste((255, 174, 66), (0, 0), ring.resize(box.size, Image.LANCZOS))
    return box


def main():
    os.makedirs(OUT, exist_ok=True)
    # The first screen, down to the line under the icons.
    apps = cap("iphone-apps")
    save(apps.crop((0, 0, apps.width, round(apps.height * .86))), "apps", 1000)
    # One page twice, side by side: with the blocking paused, and with it on.
    bad, good = cap("iphone-moon-cookies"), cap("iphone-moon")
    half, low = good.width // 2, round(good.height * .72)
    both = good.crop((0, 0, good.width, low)); both.paste(bad.crop((0, 0, half - 3, low)), (0, 0))
    both.paste((255, 255, 255), (half - 3, 0, half + 3, low))
    save(both, "adverts", 1000)
    # The film that waits, on the opened folding phone: its picture on one half, its name on the other.
    save(cap("duo-open-apps"), "films", 1500)
    # A film as one watches it.
    film = cap("iphone-film-moon")
    save(film.rotate(90, expand=True) if film.height > film.width else film, "film", 1600)
    save(cap("iphone-tabs").crop((0, 0, 1320, 2060)), "browser", 1000)
    save(answered(bad), "cookies", 1000)


if __name__ == "__main__":
    main()
