"""Cinq pictogrammes schématiques du pipeline V-PCC pour la diapositive 2 (PNG transparents, 520 x 200 px, affichés à 260 x 100 px).

    python sources/presentation/generer_pictogrammes.py [dossier de sortie]

Ce sont des dessins schématiques : la silhouette en points colorés illustre ce qu'est un nuage de points, ce n'est pas l'une des quatre séquences
mesurées. Le flux binaire utilise la police Consolas gras (Windows) ; sans elle, PIL prend sa police par défaut et le dessin change un peu.
"""
import pathlib
import random
import sys

from PIL import Image, ImageDraw, ImageFont

OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).parent / "images" / "pictogrammes"
OUT.mkdir(exist_ok=True)
S = 4                                   # suréchantillonnage
W, H = 520, 200
CX, CY = W // 2, H // 2
INK, SOFT, EDGE, PALE = "#0B1020", "#4B5570", "#C9CFE3", "#EEF1FA"
VIOLET, TEAL, BLUE, ORANGE, GREEN, PINK, AMBER = "#4F46E5", "#0F766E", "#2A78D6", "#EB6834", "#1BAF7A", "#E87BA4", "#EDA100"


def canvas():
    return Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))


def save(img, name):
    img.resize((W, H), Image.LANCZOS).save(OUT / name)
    print("écrit", name)


def px(v):
    return int(round(v * S))


def rrect(d, x0, y0, x1, y1, r, fill=None, outline=None, width=2):
    d.rounded_rectangle([px(x0), px(y0), px(x1), px(y1)], radius=px(r), fill=fill, outline=outline, width=px(width))


# 1 · nuage de points : une silhouette humaine faite de points colorés (les séquences 8i sont des personnes)
img = canvas(); d = ImageDraw.Draw(img)
rnd = random.Random(7)
zones = [  # (cx, cy, rx, ry, couleurs)
    (CX, CY - 66, 17, 18, ["#E8B88A", "#D9A074"]),                     # tête
    (CX, CY - 8, 30, 42, [ORANGE, "#F08A5D", "#D9552A"]),              # buste et robe
    (CX - 13, CY + 56, 11, 34, [BLUE, "#4C93E6"]),                     # jambe gauche
    (CX + 13, CY + 56, 11, 34, [BLUE, "#2467B8"]),                     # jambe droite
    (CX - 38, CY - 8, 8, 34, ["#E8B88A", ORANGE]),                     # bras gauche
    (CX + 38, CY - 8, 8, 34, ["#E8B88A", ORANGE]),                     # bras droit
]
for cx, cy, rx, ry, cols in zones:
    n = int(rx * ry / 5.5)
    for _ in range(n):
        while True:
            u, v = rnd.uniform(-1, 1), rnd.uniform(-1, 1)
            if u * u + v * v <= 1:
                break
        x, y = cx + u * rx, cy + v * ry
        r = rnd.uniform(2.2, 3.4)
        d.ellipse([px(x - r), px(y - r), px(x + r), px(y + r)], fill=rnd.choice(cols))
save(img, "etape1_nuage.png")

# 2 · patches 2D : des tuiles de couleur rangées dans un cadre
img = canvas(); d = ImageDraw.Draw(img)
fx0, fy0, fx1, fy1 = CX - 86, CY - 62, CX + 86, CY + 62
rrect(d, fx0, fy0, fx1, fy1, 10, fill="white", outline=EDGE, width=2.5)
tiles = [(-76, -52, 52, 40, BLUE), (-20, -52, 44, 26, ORANGE), (30, -52, 46, 58, GREEN), (-76, -6, 36, 46, PINK),
         (-36, -8, 50, 44, VIOLET), (22, 10, 54, 40, TEAL)]
for x, y, w, h, c in tiles:
    rrect(d, CX + x, CY + y, CX + x + w, CY + y + h, 5, fill=c)
save(img, "etape2_patches.png")

# 3 · trois images 2D : occupation, attributs, géométrie
img = canvas(); d = ImageDraw.Draw(img)
size = 78
pos = [(CX - 92, CY - 36), (CX - 39, CY - 42), (CX + 14, CY - 30)]
# occupation : noir et blanc
rrect(d, pos[0][0], pos[0][1], pos[0][0] + size, pos[0][1] + size, 6, fill=INK, outline=EDGE, width=2)
for bx, by, bw, bh in [(8, 10, 26, 22), (40, 14, 22, 30), (14, 44, 30, 22), (46, 52, 18, 14)]:
    rrect(d, pos[0][0] + bx, pos[0][1] + by, pos[0][0] + bx + bw, pos[0][1] + by + bh, 3, fill="white")
# attributs : couleurs
x0, y0 = pos[1]
rrect(d, x0, y0, x0 + size, y0 + size, 6, fill="white", outline=EDGE, width=2)
for bx, by, bw, bh, c in [(8, 10, 28, 24, ORANGE), (40, 14, 24, 32, BLUE), (14, 46, 32, 20, GREEN), (50, 52, 14, 14, PINK)]:
    rrect(d, x0 + bx, y0 + by, x0 + bx + bw, y0 + by + bh, 3, fill=c)
# géométrie : niveaux de gris
x0, y0 = pos[2]
rrect(d, x0, y0, x0 + size, y0 + size, 6, fill="white", outline=EDGE, width=2)
for bx, by, bw, bh, g in [(8, 10, 28, 24, "#5B6478"), (40, 14, 24, 32, "#8F97A8"), (14, 46, 32, 20, "#3C4458"), (50, 52, 14, 14, "#B7BDCB")]:
    rrect(d, x0 + bx, y0 + by, x0 + bx + bw, y0 + by + bh, 3, fill=g)
save(img, "etape3_images.png")

# 4 · encodeur vidéo : une pellicule avec un triangle de lecture
img = canvas(); d = ImageDraw.Draw(img)
fx0, fy0, fx1, fy1 = CX - 78, CY - 48, CX + 78, CY + 48
rrect(d, fx0, fy0, fx1, fy1, 10, fill=PALE, outline=TEAL, width=3)
for i in range(7):
    xx = fx0 + 10 + i * 21.5
    rrect(d, xx, fy0 + 7, xx + 12, fy0 + 17, 2, fill=TEAL)
    rrect(d, xx, fy1 - 17, xx + 12, fy1 - 7, 2, fill=TEAL)
d.polygon([(px(CX - 14), px(CY - 22)), (px(CX - 14), px(CY + 22)), (px(CX + 24), px(CY))], fill=VIOLET)
save(img, "etape4_video.png")

# 5 · flux binaire : des 0 et des 1
img = canvas(); d = ImageDraw.Draw(img)
rrect(d, CX - 80, CY - 46, CX + 80, CY + 46, 10, fill=PALE, outline=EDGE, width=2.5)
try:
    font = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", px(16))
except OSError:
    font = ImageFont.load_default()
rows = ["0110 1001 1100", "1011 0010 0111", "0101 1110 0001"]
for i, t in enumerate(rows):
    d.text((px(CX - 68), px(CY - 36 + i * 26)), t, font=font, fill=VIOLET if i != 1 else TEAL)
save(img, "etape5_flux.png")
