"""Generate the 8K Arcade isometric pixel-art scene (480x270) in two animation frames.

Outputs: arcade_a.png, arcade_b.png, hotspots.json (polygons in % of the image).
"""
import json, os, random, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
W, H = 480, 270
WX, WY, WH = 232, 96, 100          # room size: along right wall, along left wall, wall height
OX, OY = 172, 103                   # screen position of the back floor corner

# fonts: npm pack @fontsource/press-start-2p @fontsource/silkscreen, extract, point FONT_DIR at them
FONT_DIR = os.environ.get('FONT_DIR', 'fonts/')
PS2P = ImageFont.truetype(FONT_DIR + 'fontsource-press-start-2p-5.3.1/files/press-start-2p-latin-400-normal.woff', 8)
SILK = ImageFont.truetype(FONT_DIR + 'fontsource-silkscreen-5.3.1/files/silkscreen-latin-400-normal.woff', 8)

# palette: the user's five colours plus night shades of them
INK = (11, 15, 21)
BG = (15, 20, 28)
SLATE = (62, 92, 118); SLATE_D = (44, 66, 87); SLATE_DD = (31, 42, 54); SLATE_L = (82, 115, 143)
BLUE = (167, 192, 206); BLUE_D = (110, 140, 158)
CREAM = (242, 228, 201); CREAM_D = (196, 178, 146)
BROWN = (107, 74, 50); BROWN_D = (78, 53, 36); BROWN_L = (140, 100, 70)
RED = (158, 43, 37); RED_L = (214, 70, 58); RED_D = (110, 30, 26)
NEON_CORE = (255, 236, 222); NEON = (255, 92, 74); NEON_GLOW = (122, 31, 27)
SCREEN = (9, 13, 19)
WALL_R = (47, 70, 89); WALL_L = (38, 58, 75); WAIN_R = (34, 50, 63); WAIN_L = (28, 42, 54)
FLOOR = (35, 43, 54)


def P(x, y, z=0):
    return (OX + x - y, OY + (x + y) // 2 - z)


def poly(d, pts, fill, outline=None):
    d.polygon([P(*p) for p in pts], fill=fill, outline=outline)


def box(d, x, y, z, w, dp, h, top, front, side, outline=INK):
    """Iso box. front = +y face (lower-left), side = +x face (lower-right)."""
    poly(d, [(x, y + dp, z), (x + w, y + dp, z), (x + w, y + dp, z + h), (x, y + dp, z + h)], front, outline)
    poly(d, [(x + w, y, z), (x + w, y + dp, z), (x + w, y + dp, z + h), (x + w, y, z + h)], side, outline)
    poly(d, [(x, y, z + h), (x + w, y, z + h), (x + w, y + dp, z + h), (x, y + dp, z + h)], top, outline)


def text_img(txt, font, color, shadow=None):
    im = Image.new('RGBA', (len(txt) * 9 + 4, 14), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im); dr.fontmode = '1'
    if shadow:
        dr.text((1, 1), txt, font=font, fill=shadow)
    dr.text((0, 0), txt, font=font, fill=color)
    bb = im.getbbox()
    return im.crop((bb[0], bb[1], bb[2], bb[3])) if bb else im


def decal(px, img, face, a, b, u0, vtop):
    """Paint an RGBA image onto a wall plane, one pixel per unit.
    face 'Y': plane y=a, u runs +x from u0.   face 'X': plane x=a, u runs -y from b (b = y at u=0)."""
    w, h = img.size
    src = img.load()
    for ty in range(h):
        for tx in range(w):
            c = src[tx, ty]
            if c[3] < 128:
                continue
            u, v = u0 + tx, vtop - ty
            sx, sy = P(u, a, v) if face == 'Y' else P(a, b - u, v)
            if 0 <= sx < W and 0 <= sy < H:
                px[sx, sy] = c[:3]


def rect_img(w, h, fill, border=None):
    im = Image.new('RGBA', (w, h), fill + (255,))
    if border:
        ImageDraw.Draw(im).rectangle((0, 0, w - 1, h - 1), outline=border + (255,))
    return im


def paste_text(im, txt, font, color, x, y, center_w=None, shadow=None):
    t = text_img(txt, font, color, shadow)
    if center_w:
        x = x + (center_w - t.width) // 2
    im.alpha_composite(t, (x, y))


def neon_sign(txt, font, scale, glow_px):
    m = text_img(txt, font, (255, 255, 255))
    m = m.resize((m.width * scale, m.height * scale), Image.NEAREST)
    pad = glow_px + 2
    canvas = Image.new('RGBA', (m.width + pad * 2, m.height + pad * 2), (0, 0, 0, 0))
    canvas.alpha_composite(m, (pad, pad))
    alpha = canvas.getchannel('A')
    glow = alpha.filter(ImageFilter.MaxFilter(glow_px * 2 + 1))
    mid = alpha.filter(ImageFilter.MaxFilter(3))
    out = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
    out.paste(NEON_GLOW + (255,), mask=glow)
    out.paste(NEON + (255,), mask=mid)
    inner = alpha.filter(ImageFilter.MinFilter(3)) if scale >= 3 else alpha
    out.paste(NEON_CORE + (255,), mask=inner)
    return out


def hull(points):
    pts = sorted(set(points))
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def box_corners(x, y, z, w, dp, h):
    return [P(x + i * w, y + j * dp, z + k * h) for i in (0, 1) for j in (0, 1) for k in (0, 1)]


GAMES = [
    ('FALLING', 'EGGS', 'https://mrbowes.github.io/fallingeggs/', CREAM, 'eggs'),
    ('VOX', 'RUNNER', 'https://mrbowes.github.io/voxrunner/', BLUE, 'vox'),
    ('DEAD', 'ON', 'https://mrbowes.github.io/deadon/', RED, 'dead'),
    ('ASH', 'RING', '', BROWN, 'soon'),
    ('RIPLINE', 'RACER', 'https://mrbowes.github.io/riplineracer/', CREAM, 'race'),
]
CAB_W, CAB_D, CAB_H, GAP, CAB_X0 = 42, 16, 60, 1, 14
DECK_D, DECK_H = 8, 24


def screen_art(kind, frame):
    s = Image.new('RGBA', (28, 18), SCREEN + (255,))
    d = ImageDraw.Draw(s)
    if kind == 'eggs':
        d.line([(2, 4), (10, 9), (18, 5), (26, 11)], fill=BLUE_D)
        d.rectangle((21, 13, 26, 15), fill=BROWN_L)
        ex = 8 if frame == 0 else 15
        d.ellipse((ex, 3 + (0 if frame == 0 else 1), ex + 3, 8 + (0 if frame == 0 else 1)), fill=CREAM)
    elif kind == 'vox':
        d.line([(0, 15), (27, 15)], fill=BLUE_D)
        rx, ry = (6, 10) if frame == 0 else (9, 6)
        d.rectangle((rx, ry, rx + 2, ry + 4), fill=RED_L)
        for i, nx in enumerate((14, 19, 24)):
            ny = 4 + (i % 2) * 3 + (frame * 2 if i == 1 else 0)
            d.rectangle((nx, ny, nx + 1, ny + 1), fill=CREAM); d.line([(nx + 1, ny - 3), (nx + 1, ny)], fill=CREAM)
    elif kind == 'dead':
        cx, cy = (13, 9) if frame == 0 else (16, 8)
        d.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), outline=RED_L)
        d.line([(cx - 7, cy), (cx + 7, cy)], fill=RED_L); d.line([(cx, cy - 7), (cx, cy + 7)], fill=RED_L)
        d.rectangle((5, 12, 7, 15), fill=CREAM); d.rectangle((21, 3, 23, 6), fill=CREAM)
    elif kind == 'race':
        d.rounded_rectangle((3, 3, 24, 14), radius=5, outline=BLUE_D)
        pos = [(12, 2), (24, 8)][frame]
        d.rectangle((pos[0] - 1, pos[1], pos[0] + 2, pos[1] + 2), fill=RED_L)
        d.line([(13, 9), (24, 9)], fill=CREAM)
    else:
        paste_text(s, 'SOON', SILK, CREAM_D, 0, 6, center_w=28)
        if frame:
            for i in range(14):
                s.putpixel((random.randrange(28), random.randrange(18)), BLUE_D + (255,))
    return s


def draw(frame):
    random.seed(7 + frame)
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    px = im.load()

    # night sky dither behind the cut-away room
    rnd = random.Random(3)
    for _ in range(260):
        x, y = rnd.randrange(W), rnd.randrange(H)
        px[x, y] = (24, 31, 42) if rnd.random() < 0.8 else SLATE_DD

    # floor slab + carpet
    poly(d, [(0, WY, -6), (WX, WY, -6), (WX, WY, 0), (0, WY, 0)], (18, 23, 31))
    poly(d, [(WX, 0, -6), (WX, WY, -6), (WX, WY, 0), (WX, 0, 0)], (14, 18, 25))
    poly(d, [(0, 0, 0), (WX, 0, 0), (WX, WY, 0), (0, WY, 0)], FLOOR)
    rnd = random.Random(11)
    for _ in range(900):
        x, y = rnd.randrange(WX), rnd.randrange(WY)
        sx, sy = P(x, y)
        c = rnd.choice([SLATE_D, SLATE_D, SLATE_D, SLATE, BLUE_D, RED_D, RED, BROWN_D, CREAM_D])
        px[sx, sy] = c
    # pools of light in front of each cabinet (checker dither)
    for i in range(len(GAMES)):
        x0 = CAB_X0 + i * (CAB_W + GAP)
        glow = (54, 70, 88) if GAMES[i][4] != 'soon' else (42, 52, 64)
        for x in range(x0 - 4, x0 + CAB_W + 4):
            for y in range(CAB_D + DECK_D, CAB_D + DECK_D + 22):
                sx, sy = P(x, y)
                if (sx + sy) % 2 == 0 and px[sx, sy] == FLOOR:
                    px[sx, sy] = glow

    # walls
    poly(d, [(0, 0, 0), (0, WY, 0), (0, WY, WH), (0, 0, WH)], WALL_L)
    poly(d, [(0, 0, 0), (0, WY, 0), (0, WY, 22), (0, 0, 22)], WAIN_L)
    poly(d, [(0, 0, 0), (WX, 0, 0), (WX, 0, WH), (0, 0, WH)], WALL_R)
    poly(d, [(0, 0, 0), (WX, 0, 0), (WX, 0, 22), (0, 0, 22)], WAIN_R)
    d.line([P(0, 0, 22), P(WX, 0, 22)], fill=RED)
    d.line([P(0, 0, 22), P(0, WY, 22)], fill=RED)
    # wall caps and ends (cut-away look)
    poly(d, [(-5, -5, WH), (WX, -5, WH), (WX, 0, WH), (0, 0, WH)], SLATE_L)
    poly(d, [(-5, -5, WH), (-5, WY, WH), (0, WY, WH), (0, 0, WH)], SLATE_L)
    poly(d, [(WX, -5, -6), (WX, 0, -6), (WX, 0, WH), (WX, -5, WH)], SLATE_DD)
    poly(d, [(-5, WY, -6), (0, WY, -6), (0, WY, WH), (-5, WY, WH)], (24, 34, 44))
    d.line([P(0, 0, 0), P(0, 0, WH)], fill=(30, 46, 60))

    # chase-light bulbs along the top of the right wall
    for k, u in enumerate(range(6, WX - 2, 8)):
        on = (k + frame) % 2 == 0
        c = (255, 226, 150) if on else (92, 78, 52)
        for du in (0, 1):
            for dv in (0, 1):
                sx, sy = P(u + du, 0, WH - 4 - dv)
                px[sx, sy] = c

    # big neon sign on the right wall
    sign = neon_sign('8K ARCADE', PS2P, 3, 2 if frame == 0 else 3)
    u0 = (WX - sign.width) // 2
    decal(px, sign, 'Y', 0, 0, u0, WH - 6)

    # ---------- left wall: PRIZES, shelves, posters ----------
    prizes = neon_sign('PRIZES', PS2P, 1, 1 if frame == 0 else 2)
    tint = Image.new('RGBA', prizes.size, (0, 0, 0, 0))
    for yy in range(prizes.height):
        for xx in range(prizes.width):
            c = prizes.getpixel((xx, yy))
            if c[3]:
                tint.putpixel((xx, yy), {NEON_GLOW: (40, 80, 96), NEON: (120, 220, 235), NEON_CORE: (235, 255, 255)}.get(c[:3], c[:3]) + (255,))
    decal(px, tint, 'X', 0, 97, 0, 92)

    # pegboard of prizes behind the counter
    peg = Image.new('RGBA', (20, 26), BROWN_D + (255,))
    pd = ImageDraw.Draw(peg)
    for yy in range(1, 26, 3):
        for xx in range(1, 20, 3):
            peg.putpixel((xx, yy), BROWN + (255,))
    prng = random.Random(5)
    for k in range(3):
        cx, cy = 2 + k * 6, 3 + (k % 2) * 11
        col = prng.choice([RED_L, BLUE, CREAM, (232, 196, 90), (120, 200, 150)])
        pd.rectangle((cx, cy, cx + 4, cy + 6), fill=col + (255,))
        pd.point([(cx + 1, cy + 2), (cx + 3, cy + 2)], fill=INK + (255,))
    pd.rectangle((0, 0, 19, 25), outline=INK + (255,))
    decal(px, peg, 'X', 0, 94, 0, 74)

    # info poster (about)
    about = rect_img(42, 52, CREAM, INK)
    ImageDraw.Draw(about).rectangle((1, 1, 40, 8), fill=RED + (255,))
    paste_text(about, 'ABOUT', SILK, CREAM, 0, 2, center_w=42)
    for i, line in enumerate(['RETRO', 'GAMES', 'BY AN', '80S KID']):
        paste_text(about, line, SILK, SLATE_DD, 0, 12 + i * 6, center_w=42)
    paste_text(about, 'FREE', SILK, RED, 0, 38, center_w=42)
    paste_text(about, 'TO PLAY', SILK, RED, 0, 44, center_w=42)
    decal(px, about, 'X', 0, 44, 0, 97)

    # contact poster (envelope)
    mail = rect_img(20, 26, BLUE, INK)
    md = ImageDraw.Draw(mail)
    md.rectangle((3, 3, 16, 12), fill=CREAM + (255,), outline=INK + (255,))
    md.line([(3, 3), (9, 8), (10, 8), (16, 3)], fill=INK + (255,))
    paste_text(mail, 'SAY', SILK, SLATE_DD, 0, 13, center_w=20)
    paste_text(mail, 'HI!', SILK, RED, 0, 19, center_w=20)
    decal(px, mail, 'X', 0, 74, 0, 74)

    # prize counter (against the left wall)
    cy0, cy1 = 52, 94
    box(d, 0, cy0, 0, 18, cy1 - cy0, 20, top=BLUE_D, front=BROWN_D, side=BROWN)
    front = Image.new('RGBA', (cy1 - cy0, 20), BROWN + (255,))
    fd = ImageDraw.Draw(front)
    fd.rectangle((2, 2, cy1 - cy0 - 3, 13), fill=(70, 92, 108, 255), outline=INK + (255,))
    crng = random.Random(9 + frame)
    for k in range(34):
        fd.point((crng.randrange(3, cy1 - cy0 - 4), crng.randrange(6, 13)),
                 fill=crng.choice([RED_L, CREAM, BLUE, (232, 196, 90), (120, 200, 150), (230, 120, 170)]) + (255,))
    for k in range(4, cy1 - cy0 - 4, 9):
        fd.rectangle((k, 3, k + 6, 4), fill=BLUE + (255,))
    fd.rectangle((0, 15, cy1 - cy0 - 1, 19), fill=RED + (255,))
    paste_text(front, 'TICKETS', SILK, CREAM, 0, 14, center_w=cy1 - cy0)
    # +x face of the counter: u runs -y from cy1
    decal(px, front, 'X', 18, cy1, 0, 19)
    # glass top shine
    for y in range(cy0 + 2, cy1 - 2, 6):
        sx, sy = P(9, y, 20); px[sx, sy] = (220, 238, 245)
    # cash register + gumball machine on the counter
    box(d, 3, 52, 20, 9, 10, 7, top=SLATE_L, front=SLATE, side=SLATE_D)
    box(d, 4, 80, 20, 8, 8, 4, top=RED_L, front=RED, side=RED_D)
    gx, gy = P(8, 84, 30)
    d.ellipse((gx - 4, gy - 4, gx + 4, gy + 4), fill=(200, 225, 235), outline=INK)
    for k in range(6):
        px[gx - 2 + (k % 3) * 2, gy - 1 + (k // 3) * 2] = [RED_L, CREAM, BLUE, (232, 196, 90), RED_L, CREAM][k]

    # ---------- cabinets along the right wall ----------
    hot = []
    for i, (l1, l2, url, mcol, kind) in enumerate(GAMES):
        x0 = CAB_X0 + i * (CAB_W + GAP)
        live = kind != 'soon'
        body_f, body_s, body_t = (SLATE, SLATE_D, SLATE_L) if live else ((74, 84, 94), (58, 66, 74), (92, 104, 114))
        box(d, x0, 0, 0, CAB_W, CAB_D, CAB_H, top=body_t, front=body_f, side=body_s)
        # side art stripe on the +x face
        stripe = Image.new('RGBA', (CAB_D, CAB_H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(stripe)
        sd.polygon([(0, 10), (CAB_D, 4), (CAB_D, 8), (0, 14)], fill=(mcol if live else body_s) + (255,))
        stripe_m = stripe.transpose(Image.FLIP_LEFT_RIGHT)
        decal(px, stripe_m, 'X', x0 + CAB_W, CAB_D, 0, CAB_H - 1)
        # marquee
        mq = rect_img(CAB_W - 2, 14, mcol if live else (96, 84, 72), INK)
        tc = SLATE_DD if mcol in (CREAM, BLUE) else CREAM
        if not live:
            tc = CREAM_D
        paste_text(mq, l1, SILK, tc, 0, 1, center_w=CAB_W - 2)
        paste_text(mq, l2, SILK, tc, 0, 8, center_w=CAB_W - 2)
        decal(px, mq, 'Y', CAB_D, 0, x0 + 1, CAB_H - 2)
        # screen bezel + screen
        bez = rect_img(CAB_W - 4, 22, SLATE_DD, INK)
        bez.alpha_composite(screen_art(kind, frame), (2 if CAB_W - 4 > 30 else 1, 2))
        decal(px, bez, 'Y', CAB_D, 0, x0 + 2, 44)
        if live:
            hot.append((url, l1 + ' ' + l2, box_corners(x0, 0, 0, CAB_W, CAB_D, CAB_H) + box_corners(x0 - 1, CAB_D, 0, CAB_W + 2, DECK_D, DECK_H)))

    for i, (l1, l2, url, mcol, kind) in enumerate(GAMES):
        x0 = CAB_X0 + i * (CAB_W + GAP)
        live = kind != 'soon'
        f, s, t = (SLATE, SLATE_D, SLATE_DD) if live else ((74, 84, 94), (58, 66, 74), (52, 60, 68))
        box(d, x0 - 1, CAB_D, 0, CAB_W + 2, DECK_D, DECK_H, top=t, front=f, side=s)
        # controls on the deck top
        jx, jy = P(x0 + 8, CAB_D + 4, DECK_H)
        d.line([(jx, jy), (jx, jy - 3)], fill=INK)
        d.rectangle((jx - 1, jy - 5, jx + 1, jy - 3), fill=RED_L if live else (110, 100, 96))
        for k, c in enumerate([RED_L, BLUE, CREAM]):
            bx, by = P(x0 + 18 + k * 5, CAB_D + 4, DECK_H)
            if not live:
                c = (110, 116, 122)
            d.rectangle((bx, by - 1, bx + 1, by), fill=c)
        # coin door on the deck front
        door = rect_img(10, 12, SLATE_DD, INK)
        dd = ImageDraw.Draw(door)
        dd.rectangle((3, 3, 6, 4), fill=(RED_L if (live and frame == 0) else RED_D) + (255,))
        dd.rectangle((3, 7, 6, 8), fill=(RED_L if (live and frame == 1) else RED_D) + (255,))
        decal(px, door, 'Y', CAB_D + DECK_D, 0, x0 + (CAB_W - 10) // 2, 17)

    # ---------- floor props ----------
    def table(x, y):
        box(d, x, y, 0, 26, 20, 14, top=SLATE_DD, front=SLATE_D, side=SLATE)
        poly(d, [(x + 4, y + 4, 14), (x + 22, y + 4, 14), (x + 22, y + 16, 14), (x + 4, y + 16, 14)], SCREEN, BLUE_D)
        cx, cy = P(x + 13, y + 10, 14)
        q = text_img('???', SILK, BLUE if frame == 0 else CREAM)
        im.paste(q.convert('RGB'), (cx - q.width // 2, cy - 2), q)

    def stool(x, y):
        box(d, x + 2, y + 2, 0, 2, 2, 8, top=SLATE_DD, front=SLATE_DD, side=SLATE_DD, outline=None)
        box(d, x, y, 8, 6, 6, 3, top=RED_L, front=RED, side=RED_D)

    def plant(x, y):
        box(d, x, y, 0, 10, 10, 8, top=BROWN_D, front=BROWN, side=BROWN_L)
        cx, cy = P(x + 5, y + 5, 10)
        prng = random.Random(4)
        for _ in range(70):
            dx, dy = prng.randint(-8, 8), prng.randint(-12, 2)
            if dx * dx / 64 + (dy + 5) ** 2 / 60 <= 1:
                px[cx + dx, cy + dy] = prng.choice([(70, 140, 90), (96, 170, 110), (50, 104, 70)])

    stool(64, 48)
    table(58, 54)
    stool(96, 84)
    table(140, 58)
    stool(178, 64)
    plant(WX - 14, WY - 14)

    # hotspot polygons -> percentages
    hs = []
    for url, name, pts in hot:
        hs.append({'url': url, 'name': name.title(), 'poly': [[round(x / W * 100, 2), round(y / H * 100, 2)] for x, y in hull(pts)]})
    # contact poster region on the left wall (u 0..26 from y=WY-2, v 33..62)
    cp = [P(0, 74, 74), P(0, 54, 74), P(0, 54, 49), P(0, 74, 49)]
    hs.append({'url': 'mailto:[YOUR EMAIL]', 'name': 'Contact', 'poly': [[round(x / W * 100, 2), round(y / H * 100, 2)] for x, y in cp]})
    return im, hs


if __name__ == '__main__':
    a, hs = draw(0)
    b, _ = draw(1)
    a.save(f'{OUT}/arcade_a.png'); b.save(f'{OUT}/arcade_b.png')
    json.dump(hs, open(f'{OUT}/hotspots.json', 'w'), indent=1)
    a.resize((W * 3, H * 3), Image.NEAREST).save(f'{OUT}/preview_a.png')
    print('ok', len(hs), 'hotspots')
