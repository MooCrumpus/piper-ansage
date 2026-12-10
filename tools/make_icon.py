#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Piper-Stimmen – App-Symbol erzeugen (runder Farbverlauf mit Schallwellen)
#   python3 tools/make_icon.py   -> icons/<n>x<n>/piper-ansage.png (86, 108, 128, 172)
# Braucht Pillow (pip install pillow). Teil von piper-ansage, © 2026 PinkChickPower, GPL-3.0-or-later.
import math
import os
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = 1024                                    # groß zeichnen, dann verkleinern


def verlauf(oben, unten):
    bild = Image.new("RGBA", (G, G))
    px = bild.load()
    for y in range(G):
        t = y / (G - 1)
        farbe = tuple(int(oben[i] + (unten[i] - oben[i]) * t) for i in range(3)) + (255,)
        for x in range(G):
            px[x, y] = farbe
    return bild


def zeichne():
    rand = int(G * 0.04)
    maske = Image.new("L", (G, G), 0)
    ImageDraw.Draw(maske).ellipse((rand, rand, G - rand, G - rand), fill=255)
    bild = Image.new("RGBA", (G, G), (0, 0, 0, 0))
    # leichter Schatten
    schatten = Image.new("RGBA", (G, G), (0, 0, 0, 0))
    ImageDraw.Draw(schatten).ellipse((rand, rand + 14, G - rand, G - rand + 14), fill=(0, 0, 0, 90))
    bild.alpha_composite(schatten.filter(ImageFilter.GaussianBlur(12)))
    bild.paste(verlauf((52, 211, 190), (40, 72, 160)), (0, 0), maske)

    d = ImageDraw.Draw(bild)
    # Schallwellen: senkrechte Balken, Höhe wie eine gesprochene Silbe
    hoehen = [0.16, 0.30, 0.52, 0.38, 0.62, 0.44, 0.26, 0.40, 0.20]
    breite = G * 0.052
    abstand = G * 0.083
    x0 = G / 2 - abstand * (len(hoehen) - 1) / 2
    for i, h in enumerate(hoehen):
        x = x0 + i * abstand
        hh = G * h / 2
        d.rounded_rectangle((x - breite / 2, G / 2 - hh, x + breite / 2, G / 2 + hh),
                            radius=breite / 2, fill=(255, 255, 255, 245))
    return bild


def main():
    gross = zeichne()
    for n in (86, 108, 128, 172):
        ziel = os.path.join(ROOT, "icons", "%dx%d" % (n, n))
        os.makedirs(ziel, exist_ok=True)
        gross.resize((n, n), Image.LANCZOS).save(os.path.join(ziel, "piper-ansage.png"), optimize=True)
    print("ok")


if __name__ == "__main__":
    main()
