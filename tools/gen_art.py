"""8K Arcade pixel-art scene, straight-on / top-down (Stardew-style 3/4 view), 480x270, two frames.

Floor point (x, y, z) -> screen (x, FLOOR_Y + y - z): walls face the viewer, floor seen from above.
Outputs arcade_a.png, arcade_b.png, hotspots.json (polygons in % of the image).
"""
import json, os, random, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
W, H = 480, 270
FLOOR_Y = 130          # where the back wall meets the floor
CAP = 6                # thickness of the cut-away wall tops

# fonts: npm pack @fontsource/press-start-2p @fontsource/silkscreen, extract, point FONT_DIR at them
FONT_DIR = os.environ.get('FONT_DIR', 'fonts/')
PS2P = ImageFont.truetype(FONT_DIR + 'fontsource-press-start-2p-5.3.1/files/press-start-2p-latin-400-normal.woff', 8)
SILK = ImageFont.truetype(FONT_DIR + 'fontsource-silkscreen-5.3.1/files/silkscreen-latin-400-normal.woff', 8)

INK = (11, 15, 21)
BG = (15, 20, 28)
SLATE = (62, 92, 118); SLATE_D = (44, 66, 87); SLATE_DD = (31, 42, 54); SLATE_L = (82, 115, 143)
BLUE = (167, 192, 206); BLUE_D = (110, 140, 158)
CREAM = (242, 228, 201); CREAM_D = (196, 178, 146)
BROWN = (107, 74, 50); BROWN_D = (78, 53, 36); BROWN_L = (140, 100, 70)
RED = (158, 43, 37); RED_L = (214, 70, 58); RED_D = (110, 30, 26)
YEL = (232, 196, 90); GRN = (120, 200, 150); PINK = (230, 120, 170)
NEON_CORE = (255, 236, 222); NEON = (255, 92, 74); NEON_GLOW = (122, 31, 27)
SCREEN = (9, 13, 19)
WALL = (40, 60, 78); WALL_D = (34, 51, 67); WAIN = (29, 43, 56)
FLOOR = (35, 43, 54)
GREY_F, GREY_T, GREY_D = (74, 84, 94), (92, 104, 114), (58, 66, 74)


def S(x, y, z=0):
    return (x, FLOOR_Y + y - z)


def rect(d, x0, y0, x1, y1, fill, outline=INK):
    d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=fill, outline=outline)


def box(d, x, y, z, w, dp, h, top, front, outline=INK):
    """Box on the floor: top face seen from above, front face seen straight on. Returns its screen rect."""
    tx, ty = S(x, y, z + h)
    rect(d, tx, ty, tx + w, ty + dp + 1, top, outline)
    fx, fy = S(x, y + dp, z + h)
    rect(d, fx, fy, fx + w, fy + h, front, outline)
    return (tx, ty, tx + w, fy + h)


def text_img(txt, font, color):
    im = Image.new('RGBA', (len(txt) * 9 + 4, 14), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im); dr.fontmode = '1'
    dr.text((0, 0), txt, font=font, fill=color)
    bb = im.getbbox()
    return im.crop(bb) if bb else im


def put_text(im, txt, font, color, x, y, center_w=None, shadow=None):
    t = text_img(txt, font, color)
    if center_w is not None:
        x = x + (center_w - t.width) // 2
    if shadow:
        s = text_img(txt, font, shadow)
        im.paste(s, (x + 1, y + 1), s)
    im.paste(t, (x, y), t)


EIGHT = ['.#####.', '##...##', '##...##', '.#####.', '##...##', '##...##', '.#####.']


def sign_mask(txt, font):
    """Text mask where a leading '8' is a hand-drawn bold 8 with open loops (the font's 8 fills in)."""
    if not txt.startswith('8'):
        return text_img(txt, font, (255, 255, 255))
    rest = text_img(txt[1:].lstrip(), font, (255, 255, 255))
    gap = 9 if txt[1:2] == ' ' else 1
    m = Image.new('RGBA', (7 + gap + rest.width, max(7, rest.height)), (0, 0, 0, 0))
    for y, row in enumerate(EIGHT):
        for x, ch in enumerate(row):
            if ch == '#':
                m.putpixel((x, y), (255, 255, 255, 255))
    m.alpha_composite(rest, (7 + gap, 0))
    return m


def neon_sign(txt, font, scale, glow_px, pal=(NEON_GLOW, NEON, NEON_CORE)):
    m = sign_mask(txt, font)
    m = m.resize((m.width * scale, m.height * scale), Image.NEAREST)
    pad = glow_px + 2
    c = Image.new('RGBA', (m.width + pad * 2, m.height + pad * 2), (0, 0, 0, 0))
    c.alpha_composite(m, (pad, pad))
    a = c.getchannel('A')
    out = Image.new('RGBA', c.size, (0, 0, 0, 0))
    out.paste(pal[0] + (255,), mask=a.filter(ImageFilter.MaxFilter(glow_px * 2 + 1)))
    out.paste(pal[1] + (255,), mask=a)
    if scale >= 3:
        out.paste(pal[2] + (255,), mask=a.filter(ImageFilter.MinFilter(3)))
    return out


def dither(px, x0, y0, x1, y1, color, only=None, phase=0):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            if (x + y + phase) % 2 == 0 and (only is None or px[x, y] in only):
                px[x, y] = color


GAMES = [
    ('FALLING', 'EGGS', 'https://mrbowes.github.io/fallingeggs/', CREAM, 'eggs'),
    ('VOX', 'RUNNER', 'https://mrbowes.github.io/voxrunner/', BLUE, 'vox'),
    ('DEAD ON', '', 'https://mrbowes.github.io/deadon/', RED, 'dead'),
    ('ASH', 'RING', '', BROWN, 'soon'),
    ('RIPLINE', 'RACER', 'https://mrbowes.github.io/riplineracer/', CREAM, 'race'),
]
CAB_W, CAB_D, CAB_H, CAB_GAP, CAB_X0 = 54, 14, 84, 4, 176
DECK_D, DECK_H = 10, 30


def screen_art(kind, frame, w=42, h=26):
    s = Image.new('RGBA', (w, h), SCREEN + (255,))
    d = ImageDraw.Draw(s)
    if kind == 'eggs':
        d.line([(3, 6), (14, 13), (26, 7), (38, 16)], fill=BLUE_D)
        d.rectangle((31, 19, 38, 22), fill=BROWN_L); d.line([(31, 19), (38, 19)], fill=YEL)
        ex, ey = [(10, 3), (22, 6)][frame]
        d.ellipse((ex, ey, ex + 4, ey + 6), fill=CREAM)
    elif kind == 'vox':
        d.line([(0, 22), (w, 22)], fill=BLUE_D)
        for bx in (16, 30):
            d.rectangle((bx, 18, bx + 2, 21), fill=BROWN_L)
        rx, ry = [(8, 15), (12, 9)][frame]
        d.rectangle((rx, ry, rx + 2, ry + 1), fill=CREAM); d.rectangle((rx, ry + 2, rx + 2, ry + 5), fill=RED_L)
        for i, nx in enumerate((20, 27, 34)):
            ny = 4 + (i % 2) * 4 + (2 if (i == 1 and frame) else 0)
            d.rectangle((nx, ny + 3, nx + 1, ny + 4), fill=CREAM); d.line([(nx + 1, ny), (nx + 1, ny + 3)], fill=CREAM)
    elif kind == 'dead':
        cx, cy = [(20, 13), (24, 11)][frame]
        d.ellipse((cx - 7, cy - 7, cx + 7, cy + 7), outline=RED_L)
        d.line([(cx - 10, cy), (cx + 10, cy)], fill=RED_L); d.line([(cx, cy - 10), (cx, cy + 10)], fill=RED_L)
        for tx, ty in ((7, 18), (33, 5), (30, 19)):
            d.rectangle((tx, ty, tx + 2, ty + 3), fill=CREAM)
    elif kind == 'race':
        d.rounded_rectangle((4, 4, 37, 21), radius=7, outline=BLUE_D)
        d.rounded_rectangle((10, 9, 31, 16), radius=3, outline=SLATE_D)
        cx, cy = [(18, 3), (35, 11)][frame]
        d.rectangle((cx - 2, cy, cx + 2, cy + 2), fill=RED_L)
        d.line([(cx, cy + 1), (24, 12)], fill=CREAM)
    else:
        put_text(s, 'SOON', SILK, CREAM_D, 0, 10, center_w=w)
        if frame:
            r = random.Random(2)
            for _ in range(22):
                s.putpixel((r.randrange(w), r.randrange(h)), BLUE_D + (255,))
    return s


def poster(w, h, bg, title, title_bg, lines, line_color, foot=None):
    p = Image.new('RGBA', (w, h), bg + (255,))
    d = ImageDraw.Draw(p)
    d.rectangle((0, 0, w - 1, h - 1), outline=INK + (255,))
    if title:
        d.rectangle((1, 1, w - 2, 9), fill=title_bg + (255,))
        put_text(p, title, SILK, CREAM, 0, 3, center_w=w)
    y = 13
    for ln in lines:
        if ln:
            put_text(p, ln, SILK, line_color, 0, y, center_w=w)
        y += 7
    if foot:
        for i, ln in enumerate(foot):
            put_text(p, ln, SILK, RED, 0, h - 8 - (len(foot) - 1 - i) * 7, center_w=w)
    return p


def draw(frame):
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    px = im.load()

    # ---------- back wall ----------
    rect(d, 0, 0, W, FLOOR_Y, WALL, None)
    for x in range(0, W, 24):                       # panel seams
        d.line([(x, CAP), (x, FLOOR_Y - 26)], fill=WALL_D)
    dither(px, 0, CAP, W, CAP + 14, WALL_D, only={WALL})   # shadow under the ceiling
    rect(d, 0, FLOOR_Y - 26, W, FLOOR_Y, WAIN, None)
    d.line([(0, FLOOR_Y - 26), (W, FLOOR_Y - 26)], fill=RED)
    d.line([(0, FLOOR_Y - 25), (W, FLOOR_Y - 25)], fill=RED_D)
    rect(d, 0, 0, W, CAP, SLATE_L, None)               # wall top cap
    d.line([(0, CAP), (W, CAP)], fill=INK)

    # chase lights over the cabinets
    for k, x in enumerate(range(CAB_X0 + 2, W - 10, 10)):
        on = (k + frame) % 2 == 0
        rect(d, x, CAP + 4, x + 3, CAP + 7, (255, 226, 150) if on else (92, 78, 52), None)

    # 8K ARCADE neon
    sign = neon_sign('8K ARCADE', PS2P, 3, 2 if frame == 0 else 3)
    sx = CAB_X0 + (5 * CAB_W + 4 * CAB_GAP - sign.width) // 2
    im.paste(sign, (sx, CAP + 8), sign)

    # ---------- prize corner (left of the back wall) ----------
    prizes = neon_sign('PRIZES', PS2P, 2, 1 if frame == 0 else 2, pal=((34, 76, 92), (120, 220, 235), (235, 255, 255)))
    im.paste(prizes, (14 + (150 - prizes.width) // 2, CAP + 8), prizes)

    about = poster(46, 62, CREAM, 'ABOUT', RED, ['RETRO', 'GAMES', 'BY AN', '80S KID'], SLATE_DD, foot=['FREE TO', 'PLAY!'])
    im.paste(about, (12, 40), about)

    peg = Image.new('RGBA', (56, 44), BROWN_D + (255,))
    pd = ImageDraw.Draw(peg)
    for yy in range(2, 44, 4):
        for xx in range(2, 56, 4):
            peg.putpixel((xx, yy), BROWN + (255,))
    pd.rectangle((0, 0, 55, 43), outline=INK + (255,))
    toys = [(4, 4, RED_L), (16, 6, BLUE), (28, 3, YEL), (40, 6, GRN), (8, 22, CREAM), (22, 24, PINK), (36, 22, BLUE), (46, 26, RED_L)]
    for tx, ty, col in toys:
        pd.rectangle((tx, ty + 2, tx + 7, ty + 11), fill=col + (255,), outline=INK + (255,))
        pd.rectangle((tx + 1, ty, tx + 2, ty + 2), fill=col + (255,)); pd.rectangle((tx + 5, ty, tx + 6, ty + 2), fill=col + (255,))
        pd.point([(tx + 2, ty + 5), (tx + 5, ty + 5)], fill=INK + (255,))
    im.paste(peg, (62, 40), peg)

    mail = poster(40, 40, BLUE, None, None, [], SLATE_DD)
    md = ImageDraw.Draw(mail)
    md.rectangle((10, 5, 29, 18), fill=CREAM + (255,), outline=INK + (255,))
    md.line([(10, 5), (19, 12), (20, 12), (29, 5)], fill=INK + (255,))
    put_text(mail, 'SAY HI!', SILK, SLATE_DD, 0, 23, center_w=40)
    put_text(mail, 'EMAIL', SILK, RED, 0, 31, center_w=40)
    im.paste(mail, (122, 44), mail)
    contact_rect = (122, 44, 162, 84)

    # ---------- floor ----------
    rect(d, 0, FLOOR_Y, W, H, FLOOR, None)
    r = random.Random(11)
    for _ in range(1600):
        x, y = r.randrange(W), r.randrange(FLOOR_Y, H)
        px[x, y] = r.choice([SLATE_D, SLATE_D, SLATE_D, SLATE, BLUE_D, RED_D, RED, BROWN_D, CREAM_D])
    dither(px, 0, FLOOR_Y, W, FLOOR_Y + 4, SLATE_DD)    # contact shadow along the wall
    for i, g in enumerate(GAMES):
        x0 = CAB_X0 + i * (CAB_W + CAB_GAP)
        if g[4] != 'soon':
            dither(px, x0 - 6, FLOOR_Y + CAB_D + DECK_D, x0 + CAB_W + 6, FLOOR_Y + CAB_D + DECK_D + 26, (44, 56, 70), only={FLOOR})

    # ---------- prize counter ----------
    cx0, cw, cy, cd, chh = 14, 140, 14, 26, 30
    box(d, cx0, cy, 0, cw, cd, chh, top=(70, 92, 108), front=BROWN)
    tx, ty = S(cx0, cy, chh)
    rnd = random.Random(9 + frame)
    for k in range(70):                                   # candy under the glass
        px[tx + rnd.randrange(3, cw - 3), ty + rnd.randrange(3, cd - 2)] = rnd.choice([RED_L, CREAM, BLUE, YEL, GRN, PINK])
    for gx in range(tx + 4, tx + cw - 8, 18):                # glass shine
        d.line([(gx, ty + 3), (gx + 5, ty + 3)], fill=(220, 238, 245))
    fx, fy = S(cx0, cy + cd, chh)
    rect(d, fx + 4, fy + 4, fx + cw - 4, fy + 18, (70, 92, 108))
    for k in range(40):
        px[fx + 6 + rnd.randrange(cw - 12), fy + 6 + rnd.randrange(10)] = rnd.choice([RED_L, CREAM, BLUE, YEL, GRN, PINK])
    rect(d, fx, fy + chh - 10, fx + cw, fy + chh, RED)
    banner = text_img('TICKETS  &  PRIZES', SILK, CREAM)
    im.paste(banner, (fx + (cw - banner.width) // 2, fy + chh - 8), banner)
    # register + gumball machine
    box(d, cx0 + 92, cy + 4, chh, 22, 12, 12, top=SLATE_L, front=SLATE)
    rect(d, cx0 + 96, S(0, cy + 16, chh + 12)[1] + 3, cx0 + 110, S(0, cy + 16, chh + 12)[1] + 7, (120, 220, 235) if frame else (60, 120, 130))
    gx, gy = S(cx0 + 24, cy + 10, chh)
    rect(d, gx - 5, gy - 6, gx + 6, gy, RED)
    d.ellipse((gx - 7, gy - 20, gx + 7, gy - 6), fill=(200, 225, 235), outline=INK)
    gr = random.Random(1)
    for _ in range(12):
        px[gx - 4 + gr.randrange(9), gy - 17 + gr.randrange(9)] = gr.choice([RED_L, CREAM, BLUE, YEL, GRN])

    # ---------- cabinets ----------
    hot = []
    for i, (l1, l2, url, mcol, kind) in enumerate(GAMES):
        x0 = CAB_X0 + i * (CAB_W + CAB_GAP)
        live = kind != 'soon'
        top_c, front_c = (SLATE_L, SLATE) if live else (GREY_T, GREY_F)
        r0 = box(d, x0, 0, 0, CAB_W, CAB_D, CAB_H, top=top_c, front=front_c)
        fx, fy = S(x0, CAB_D, CAB_H)
        # side trim in the game colour
        rect(d, fx, fy, fx + 3, fy + CAB_H, mcol if live else GREY_D, None)
        rect(d, fx + CAB_W - 3, fy, fx + CAB_W, fy + CAB_H, mcol if live else GREY_D, None)
        d.rectangle((fx, fy, fx + CAB_W - 1, fy + CAB_H - 1), outline=INK)
        # marquee
        mq_col = mcol if live else (96, 84, 72)
        rect(d, fx + 3, fy + 3, fx + CAB_W - 3, fy + 18, mq_col)
        tc = SLATE_DD if mcol in (CREAM, BLUE) else CREAM
        if not live:
            tc = CREAM_D
        if l2:
            put_text(im, l1, SILK, tc, fx, fy + 5, center_w=CAB_W)
            put_text(im, l2, SILK, tc, fx, fy + 11, center_w=CAB_W)
        else:
            put_text(im, l1, SILK, tc, fx, fy + 8, center_w=CAB_W)
        if live and frame:   # marquee shimmer
            d.line([(fx + 5, fy + 4), (fx + 9, fy + 4)], fill=(255, 250, 235))
        # screen
        rect(d, fx + 5, fy + 20, fx + CAB_W - 5, fy + 50, SLATE_DD)
        sc = screen_art(kind, frame, CAB_W - 14, 26)
        im.paste(sc, (fx + 7, fy + 22), sc)
        # control deck
        r1 = box(d, x0 - 2, CAB_D, 0, CAB_W + 4, DECK_D, DECK_H, top=SLATE_DD if live else GREY_D, front=front_c)
        tx, ty = S(x0, CAB_D, DECK_H)
        jx = tx + 12
        d.line([(jx, ty + 6), (jx, ty + 2)], fill=INK)
        rect(d, jx - 2, ty, jx + 3, ty + 4, RED_L if live else (120, 110, 104))
        for k, col in enumerate((RED_L, BLUE, CREAM)):
            bx = tx + 26 + k * 7
            rect(d, bx, ty + 3, bx + 4, ty + 7, col if live else (120, 126, 132))
        dx, dy = S(x0, CAB_D + DECK_D, DECK_H)
        door_x = dx + (CAB_W - 16) // 2
        rect(d, door_x, dy + 6, door_x + 16, dy + 24, SLATE_DD)
        for k in range(2):
            lit = live and frame == k
            rect(d, door_x + 5, dy + 9 + k * 6, door_x + 11, dy + 12 + k * 6, RED_L if lit else RED_D, None)
        if live:
            x_a, y_a = r0[0] - 2, r0[1]
            x_b, y_b = r1[2], r1[3]
            hot.append((url, (l1 + ' ' + l2).strip(), (x_a, y_a, x_b, y_b)))

    # ---------- floor props ----------
    def stool(x, y):
        sx_, sy_ = S(x, y, 0)
        d.line([(sx_ + 4, sy_ - 1), (sx_ + 4, sy_ - 10)], fill=SLATE_DD, width=2)
        rect(d, sx_ - 1, sy_ - 1, sx_ + 10, sy_ + 1, SLATE_DD, None)
        box(d, x, y - 6, 10, 10, 6, 4, top=RED_L, front=RED)

    def table(x, y):
        box(d, x, y, 0, 46, 28, 20, top=SLATE_D, front=SLATE_DD)
        tx_, ty_ = S(x, y, 20)
        rect(d, tx_ + 5, ty_ + 4, tx_ + 41, ty_ + 25, SCREEN, BLUE_D)
        q = text_img('? ? ?', SILK, BLUE if frame == 0 else CREAM)
        im.paste(q, (tx_ + (46 - q.width) // 2, ty_ + 10), q)
        rect(d, tx_ + 4, S(x, y + 28, 20)[1] + 4, tx_ + 42, S(x, y + 28, 20)[1] + 7, RED, None)

    def plant(x, y):
        box(d, x, y, 0, 14, 8, 12, top=BROWN_D, front=BROWN)
        cx_, cy_ = S(x + 7, y + 2, 12)
        pr = random.Random(4)
        for _ in range(140):
            dx, dy = pr.randint(-10, 10), pr.randint(-18, 0)
            if dx * dx / 100 + (dy + 8) ** 2 / 90 <= 1:
                px[cx_ + dx, cy_ + dy] = pr.choice([(70, 140, 90), (96, 170, 110), (50, 104, 70)])

    table(200, 84)
    stool(184, 108)
    stool(252, 108)
    table(314, 96)
    stool(298, 120)
    stool(366, 120)
    plant(160, 8)
    plant(10, 100)
    plant(W - 28, 100)

    # front cut-away edge and side caps (frame the scene)
    rect(d, 0, H - CAP, W, H, SLATE_L, None)
    d.line([(0, H - CAP - 1), (W, H - CAP - 1)], fill=INK)
    for x0 in (0, W - CAP):
        rect(d, x0, 0, x0 + CAP, H, SLATE_L, None)
    d.line([(CAP, CAP), (CAP, H - CAP)], fill=INK)
    d.line([(W - CAP - 1, CAP), (W - CAP - 1, H - CAP)], fill=INK)

    def pct(rc):
        x0, y0, x1, y1 = rc
        return [[round(x / W * 100, 2), round(y / H * 100, 2)] for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    hs = [{'url': u, 'name': n.title(), 'poly': pct(rc)} for u, n, rc in hot]
    hs.append({'url': 'mailto:[YOUR EMAIL]', 'name': 'Contact', 'poly': pct(contact_rect)})
    return im, hs


if __name__ == '__main__':
    a, hs = draw(0)
    b, _ = draw(1)
    a.save(f'{OUT}/arcade_a.png'); b.save(f'{OUT}/arcade_b.png')
    json.dump(hs, open(f'{OUT}/hotspots.json', 'w'), indent=1)
    a.resize((W * 3, H * 3), Image.NEAREST).save(f'{OUT}/preview_a.png')
    print('ok', len(hs), 'hotspots')
