"""Draws the six project illustrations. Run: python evidence/art/make_art.py [--sheet out.png] [id ...]"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from pixelkit import (Art, Plane, BAYER, CORAL, EMBER, H, HEART, PEACH, W, X, Y, blob, curve, disc, edge, grow, mix, poly,
                      ramp, rgb, seams, shift, spine)

OUT = Path(__file__).resolve().parents[2] / 'assets' / 'work'


# ---------------------------------------------------------------- Lampkey
HUES = ['#ff4d5e', '#ff7a3c', '#ffb524', '#e8ee3a', '#7bf04a', '#22eb9a', '#1fdcf0', '#2f9bff', '#6b66ff', '#ad4dff',
        '#f044e8', '#ff458f']


def hue(t):
    """Position on the colour wave to a ramp: night, deep, body, light, tint."""
    t = t % len(HUES)
    i = int(t)
    c = mix(HUES[i], HUES[(i + 1) % len(HUES)], round((t - i) * 2) / 2)
    return [mix(c, '#12022c', .8), mix(c, '#2a0650', .5), c, mix(c, '#fff3c4', .45), mix(c, '#ffffff', .8)]


def lampkey():
    art = Art()
    p = Plane((61, 28), (12, 3), (-7, 7))
    cols, rows = 10, 4
    wave = lambda u, v: u * 1.08 + v * .75 + .1

    # Aurora: a curtain of key light behind the board, fading into the dark.
    au = (X - p.at(0, 0)[0]) / 12
    base = p.at(0, 0, 8)[1] + au * 3
    tall = 27 + 6 * np.sin(au * 1.7 + .5) + 4 * np.sin(au * 4.1)
    fold = .1 * np.sin(au * 6.3) + .07 * np.sin(au * 11 + 1)
    side = np.clip(np.minimum(au + 1.2, cols + 1.4 - au) / 2.2, 0, 1)
    v = np.where(Y < base + 6, (.86 + fold) * (1 - (base - Y) / tall) * side, 0)
    band = np.floor(wave(np.clip(au, 0, cols), -.6) * 2 + BAYER - .5) % 24
    for i in range(24):
        c = rgb(hue(i / 2)[2])
        art.glow(np.where(band == i, v, 0), [c * k for k in (.11, .23, .39, .6)], 1)
    # Light on the desk under the board.
    u, v = p.top(-9)
    out = np.hypot(np.maximum(np.maximum(-u, u - cols), 0), np.maximum(np.maximum(-v, v - rows), 0) * .8)
    for i in range(12):
        c = rgb(HUES[i])
        near = np.floor(wave(np.clip(u, 0, cols), np.clip(v, 0, rows))) % 12 == i
        art.glow(np.where(near, .95 - out * .6, 0), [c * k for k in (.1, .2, .34, .52)], 1)

    # Case.
    top, front, side = p.box(-.32, cols + .32, -.32, rows + .36, -9, 0)
    art.fill(grow(top | front | side), '#05030c')
    art.fill(front, '#1c1838')
    art.fill(side, '#100c24')
    art.fill(top, '#2b2650')
    art.fill(edge(top, 0, -1), '#5a5490')
    fu, fz = p.front(rows + .36)
    art.fill(front & (fz >= -1.2), '#4b457c')
    bar = front & (fz < -4) & (fz >= -7) & (fu > .1) & (fu < cols - .1)
    sv, sz = p.side(cols + .32)
    barside = side & (sz < -4) & (sz >= -7) & (sv > .05) & (sv < rows)
    for i in range(12):
        c = hue(i)
        a = np.floor(wave(fu, rows)) % 12 == i
        art.fill(bar & a, c[2])
        art.fill(bar & a & (fz >= -5), c[3])
        b = np.floor(wave(cols, sv)) % 12 == i
        art.fill(barside & b, mix(c[1], c[2], .5))

    # Deck: light leaking between the caps.
    du, dv = p.top(0)
    deck = (du > -.05) & (du < cols + .05) & (dv > -.05) & (dv < rows + .05)
    for i in range(24):
        c = hue(i / 2)
        art.fill(deck & (np.floor((wave(du, dv) % 12) * 2) == i), mix(c[0], c[1], .55))

    layout = [[1, 1, 1, 1, 1, 1, 1, 1, 1, 1], [1.5, 1, 1, 1, 1, 1, 1, 1, 1.5], [1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
              [1.25, 1.25, 5, 1.25, 1.25]]
    hero = (1, 5)
    socket = None
    for r, widths in enumerate(layout):
        u0 = 0
        for k, w in enumerate(widths):
            mid = u0 + w / 2
            c = hue(wave(mid, r + .5))
            if (r, k) == hero:
                socket = (u0, u0 + w, r)
                hu0, hu1, hv0, hv1 = u0 + .08, u0 + w - .08, r + .08, r + .92
                t, _, _ = p.box(hu0, hu1, hv0, hv1, 0, 0)
                uu, vv = p.top(0)
                hole = (uu > hu0) & (uu < hu1) & (vv > hv0) & (vv < hv1)
                art.fill(hole, '#5c1638')
                # A turquoise switch: the housing Lampkey corrects for.
                hb = p.box(mid - .34, mid + .34, r + .2, r + .8, 0, 3)
                for m, col in zip(hb, ('#4ff2e2', '#16b0b8', '#0c6c86')):
                    art.fill(m, col)
                sx, sy = p.at(mid, r + .5, 3)
                art.fill((np.abs(X - sx) < 2.6) & (np.abs(Y - sy) < .8) | (np.abs(X - sx) < .8) & (np.abs(Y - sy) < 1.8), '#ffffff')
                u0 += w
                continue
            dist = np.hypot(mid - 5.9, (r - 1) * 1.2)
            h = 6 + 1.6 * np.cos(dist * 1.5)
            h = round(h)
            # Tapered cap: skirt, then the smaller lit top.
            q = lambda a, b, z: p.at(a, b, z)
            b0, b1, v0, v1 = u0 + .07, u0 + w - .07, r + .07, r + .93
            t0, t1, w0, w1 = u0 + .15, u0 + w - .15, r + .12, r + .84
            frontm = poly([q(b0, v1, 0), q(b1, v1, 0), q(t1, w1, h), q(t0, w1, h)])
            sidem = poly([q(b1, v1, 0), q(b1, v0, 0), q(t1, w0, h), q(t1, w1, h)])
            topm = poly([q(t0, w0, h), q(t1, w0, h), q(t1, w1, h), q(t0, w1, h)])
            back = poly([q(b0, v1, 0), q(t0, w1, h), q(t0, w0, h), q(b0, v0, 0)])
            art.fill(back, c[1])
            art.fill(sidem, mix(c[1], c[2], .25))
            art.fill(frontm, mix(c[1], c[2], .75))
            art.fill(edge(frontm, 0, 1) & frontm, c[1])
            art.fill(topm, c[3])
            art.fill(topm & ~shift(topm, 0, 1), c[4])
            art.fill(topm & ~shift(topm, 1, 0), c[4])
            uu, vv = p.top(h)
            dish = topm & (uu > t0 + .2) & (uu < t1 - .06) & (vv > w0 + .24)
            art.fill(dish, mix(c[2], c[3], .45))
            if w < 4:
                lx, ly = p.at(mid, r + .44, h)
                for ox, oy in (((0, 0), (1, 0), (0, 1)), ((0, 0), (1, 1), (1, 0)), ((0, 0), (0, 1), (1, 1)))[(r * 3 + k) % 3]:
                    art.px(lx + ox - .5, ly + oy - .5, '#ffffff')
            u0 += w

    # The loose cap: the site's heart, floating over its own light.
    a, b, r = socket
    sx, sy = p.at((a + b) / 2, r + .5, 3)
    cx, cy = np.floor(sx) + .5, 29
    halo = 1 - np.hypot((X - cx) / 30, (Y - cy + 3) / 22)
    art.glow(halo, [rgb(CORAL) * k for k in (.09, .18, .3, .44)], 1)
    lift = np.clip((sy - Y) / (sy - cy), 0, 1)
    beam = (np.abs(X - sx) < 3.5 + lift * 9) & (Y < sy) & (Y > cy)
    art.tint(beam & (BAYER < .92 - lift * .75) & (lift < .45), '#6ff6ea', .55)
    art.tint(beam & (BAYER < .92 - lift * .7) & (lift >= .45), '#ff9a68', .5)
    art.tint(beam & (np.abs(X - sx) < 1.5 + lift * 4) & (BAYER < .8 - lift * .7), '#fff0c8', .75)
    stem = (Y > cy + 12) & (Y < cy + 18)
    art.fill(stem & (np.abs(X - cx) < 3), '#2a0620')
    art.fill(stem & (np.abs(X - cx) < 2) & (Y < cy + 17), '#ffd9b0')
    def heart(x, y, k=1.):
        return blob((x, y - 6 * k), (x + 6.5 * k, y - 10.5 * k), (x + 13.2 * k, y - 7 * k), (x + 13.2 * k, y), (x + 7 * k, y + 7 * k),
                    (x, y + 13.2 * k, 1), (x - 7 * k, y + 7 * k), (x - 13.2 * k, y), (x - 13.2 * k, y - 7 * k), (x - 6.5 * k, y - 10.5 * k))
    face = heart(cx, cy - 3)
    body = face.copy()
    for d in range(1, 6):
        body |= shift(face, 0, d)
    art.fill(grow(body), '#2a0620')
    art.fill(body, '#b02a4c')
    art.fill(body & ~shift(face, 0, 3), '#d8404c')
    art.fill(body & (X > cx + 5), '#8c1c48')
    art.fill(face, CORAL)
    art.fill(face & ~shift(face, -3, -3), EMBER)
    art.fill(face & ~shift(face, 0, 1), '#ffd9b0')
    art.fill(face & ~shift(face, 1, 0) & (Y < cy), '#ffd9b0')
    art.fill(disc(cx - 6.5, cy - 8, 3.6, 2.4, -25) & face, PEACH)
    art.fill(disc(cx - 7, cy - 8.4, 2.2, 1.3, -25) & face, '#fff6e2')
    for x, y, i, r in ((47, 24, 1, 2), (66, 15, 3, 1), (80, 22, 4, 2), (138, 18, 8, 2), (151, 29, 9, 1), (164, 37, 10, 2), (147, 14, 9, 1), (55, 36, 2, 1), (160, 21, 10, 1)):
        art.spark(x, y, hue(i)[2], hue(i)[4], r)
    art.feather(18, 14, 8, 8)
    return art


# ---------------------------------------------------------------- Minecraft Weapons
RIFLE = ['..............cccccccc..............',
         '.............cCCCCCCCge.............',
         '.............cCCCCCCCge.............',
         '..............ccddddcc..............',
         '.......LLLLLLLLLLLLLLLLLLLL.........',
         'www...dMMMMMMMMMMMMMMMMMMMMLLLLLLLLr',
         'wWWWwwdMMMMMMMMMooooMMMMMMMmmmmmmmmr',
         'wWWWWWdmmmmmmmmmooooMMMMMMMddddd....',
         'wWWWWWdmmmmmmmmmmmmmmmmmmmm.........',
         'vWWWv..dddddddddddddddddd...........',
         'vWWv....wWWv..kKKk....LL............',
         'vvv.....vWWv..kKKKk...dL............',
         '.........vWWv..kKKKk..d.L...........',
         '.........vWWv...kKKkk.d..L..........',
         '..........vv.....kkk.d...dL.........',
         '....................dd....dd........']


def cube(art, x, y, top, left, right, speck=None, seed=0, overhang=None):
    """One 12 x 12 block whose top corner is at x, y."""
    dx, dy = X - x, Y - y
    t = np.abs(dx) / 6 + np.abs(dy - 3) / 3 <= 1
    low = 3 + (6 - np.abs(dx)) / 2
    s = (np.abs(dx) < 6) & (dy > low) & (dy <= low + 6)
    art.fill(t, top)
    art.fill(s & (dx < 0), left)
    art.fill(s & (dx > 0), right)
    rng = np.random.default_rng(seed)
    if speck is not None:
        for _ in range(2):
            k = rng.integers(-3, 3)
            m = t & (np.abs(dx - k) < 1.2) & (np.abs(dy - 3 - rng.integers(-1, 2)) < .6)
            art.fill(m, speck)
        k = rng.integers(2, 5)
        art.fill(s & (np.abs(dx + k) < 1.1) & (np.abs(dy - low - 4) < .6), mix(left, right, .6))
    if overhang is not None:
        hang = 1.6 + (np.floor(np.abs(dx) + seed) % 3 == 0)
        art.fill(s & (dx < 0) & (dy <= low + hang), overhang[0])
        art.fill(s & (dx > 0) & (dy <= low + hang), overhang[1])


def weapons():
    art = Art()
    # Evening sky and a square-cornered sun.
    d = np.hypot((X - 116) / 92, (Y - 47) / 50)
    art.glow(1.02 - d, ramp('#16051f', '#2c0a35', '#501346', '#85204c', '#bf3a4c'), 1.)
    sx, sy = 112, 43
    r2 = np.floor((X - sx) / 4)**2 + np.floor((Y - sy) / 4)**2 + np.floor((X - sx) / 4) + np.floor((Y - sy) / 4)
    sun = r2 < 28
    art.shade(sun, (Y - 22) / 40, ramp('#ffe79a', '#ffc860', '#ffb050', '#ff8250', '#f0584f'), .5)
    for y, x0, x1, c in ((41, 86, 101, 1), (30, 119, 134, 1), (28, 125, 141, 0)):
        art.fill((Y > y) & (Y < y + 2) & (X > x0) & (X < x1), ('#ffcf9a', '#b43a5c')[c])

    # Island: p runs right, q runs toward the viewer.
    cells = []
    for a in range(-14, 15):
        for b in range(-14, 15):
            u, v = a - b, a + b
            if (u / 10.9)**2 + ((v - 1) / 5.2)**2 > 1:
                continue
            h = 1
            if u <= -4: h = 2
            if u <= -6 and v < 4: h = 3
            if u >= 5: h = 2
            if u >= 7 and v < 3: h = 3
            pond = abs(u + (v - 1) * .6) <= 2.2
            if pond: h = 0
            cells.append((v, u, h, pond, a, b))
    ox, oy = 104, 56
    def at(u, v, z):
        return ox + u * 6, oy + v * 3 - z * 6
    trees = {(5, 3), (-5, 5)}
    front = {}
    for v, u, h, pond, a, b in cells:
        front[u] = max(front.get(u, -99), v)
    for v, u, h, pond, a, b in sorted(cells):
        x, y0 = at(u, v, 0)
        seed = (u * 31 + v * 17) % 97
        # Rock hanging under the island gets darker as it falls away.
        depth = max(0, int(4.2 - abs(u) * .34 - max(0, 3 - v) * .4 + (seed % 3) - 1))
        for z in range(-depth, h + 1):
            yy = y0 - z * 6
            k = min(1, max(0, -z) * .27)
            if z == h and not pond:
                far = v < -2
                cube(art, x, yy, '#7fe34f' if not far else '#5fce58', '#c4553f', '#7c2c4a', '#b9fb68' if not far else '#86e868', seed,
                     ('#43b254', '#1f7a5c'))
            elif z == h:
                cube(art, x, yy + 2, '#35d5ee', '#1f9ad0', '#1668b0', '#a6fbff', seed)
            else:
                cube(art, x, yy, '#c4553f', mix('#b04a42' if z >= 0 else '#74365a', '#0c0418', k), mix('#6d2748' if z >= 0 else '#43204e', '#08020f', k), None, seed)
        if pond and front[u] == v:
            _, yy = at(u, v, 0)
            fall = (np.abs(X - x) < 6) & (Y > yy + 8 - np.abs(X - x) / 2) & (Y < 92)
            art.shade(fall, 1 - (Y - yy - 6) / 26 + (np.floor(X) % 3 == 0) * .14, ramp('#050a26', '#0b2a5e', '#1770b8', '#2fc4ea', '#a4f7ff'), .9)
        if (u, v) in trees:
            x, yy = at(u, v, h + 1)
            cube(art, x, yy, '#8a4a52', '#7c3f50', '#4c2146')
            for dz, ring in ((1, ((-1, 0), (0, -1), (0, 0), (1, 0), (0, 1))), (2, ((0, 0),))):
                for da, db in sorted(ring, key=lambda q: q[0] + q[1]):
                    cube(art, x + (da - db) * 6, yy + (da + db) * 3 - dz * 6, '#ffb3bd', '#f2607e', '#a82e6c', '#ffe0d8', seed + da * 3 + db)

    # Target: the heart on a board, turned to face the shot.
    q = Plane((153, 23), (1, .5), (-1, .5))
    for u0 in (2, 11):
        for m, c in zip(q.box(u0, u0 + 2, 0, 2, -21, -14), ('#8a4a52', '#7c3f50', '#4c2146')):
            art.fill(m, c)
    bt, bf, bs = q.box(0, 15, 0, 4, -15, 0)
    art.fill(grow(bt | bf | bs), '#1c0826')
    art.fill(bt, '#fff6e0')
    art.fill(bf, '#ffe2b8')
    art.fill(bs, '#b86a5c')
    fu, fz = q.front(4)
    art.fill(bf & ((fu < 1) | (fu > 14) | (fz > -1) | (fz < -14)), '#ff9a62')
    for j, row in enumerate(HEART):
        for i, ch in enumerate(row):
            if ch in 'ohd':
                art.fill(bf & (np.floor(fu - 2) == i) & (np.floor(-fz - 3) == j), dict(o='#f8485a', h='#ff9a80', d='#b8244e')[ch])
    tx, ty = q.at(-1, 4, -6)

    # Rifle on the near ridge.
    key = dict(c='#2c3870', C='#5a78c8', g='#7ffaff', e='#e4ffff', d='#141230', L='#a9c4ec', M='#5f7dbe', m='#384a88', o=CORAL,
               w='#ffb072', W='#e0703c', v='#8c3440', k='#2a2a5c', K='#4f62a8', r='#ffe9a0')
    gx, gy = 45, 24
    shape = np.zeros((H, W), bool)
    for j, row in enumerate(RIFLE):
        for i, ch in enumerate(row):
            if ch != '.':
                shape[gy + j, gx + i] = True
    art.fill(grow(shape) & ~shape, '#12061e')
    art.sprite(gx, gy, RIFLE, key)

    # The shot: it climbs, slows and drops onto the target.
    mx, my = gx + 36, gy + 5
    pts = []
    for t in np.linspace(0, 1, 70):
        x = 1 - (1 - t)**1.45  # it slows down, so the fall is steeper than the climb
        pts.append((mx + (tx - mx) * x, my + (ty - my) * t - 60 * t * (1 - t)))
    art.line([(x, y + 2) for x, y in pts], '#5a1444')
    art.line([(x, y + 1) for x, y in pts], lambda t: mix('#a82a54', '#ffa040', t))
    art.line(pts, lambda t: mix('#ff8a5a', '#fffbe0', t))
    for t in (.17, .34, .51, .68, .85):
        x, y = pts[int(t * 69)]
        ball = disc(np.floor(x) + .5, np.floor(y) + 1, 2.4)
        art.fill(grow(ball) & ~ball, '#5a1444')
        art.fill(ball, '#ffc84a')
        art.fill(ball & disc(np.floor(x), np.floor(y) + .5, 1.6), '#fffbe0')
    # Impact: a burst of light and torn-off blocks.
    ix, iy = np.floor(tx), np.floor(ty)
    ax, ay = np.abs(X - ix - .5), np.abs(Y - iy - .5)
    for reach, c in ((9, '#ff7a3c'), (7, '#ffc84a'), (4.6, '#fffbe0')):
        art.fill((ax + ay * 4 < reach) | (ay + ax * 4 < reach) | (np.maximum(ax, ay) + np.abs(ax - ay) * 3 < reach * .55), c)
    for x, y, c in ((139, 21, '#ffe2b8'), (140, 42, '#ff9a62'), (134, 26, '#f8485a'), (150, 16, '#ff9a62')):
        art.fill((X > x) & (X < x + 3) & (Y > y) & (Y < y + 3), c)
        art.fill((X > x + 2) & (X < x + 4) & (Y > y + 1) & (Y < y + 4) | (X > x + 1) & (X < x + 4) & (Y > y + 2) & (Y < y + 4), mix(c, '#3a0a3c', .6))
    # Muzzle flash.
    art.fill(disc(mx + 2, my + .5, 3.4, 2.2), '#ffb050')
    art.fill(disc(mx + 2, my + .5, 2, 1.2), '#fffbe0')
    art.feather(18, 14, 8, 12)
    return art


# ---------------------------------------------------------------- Procon Bridge
def procon():
    art = Art()
    cx, cy = 102, 46
    art.glow(.95 - np.hypot((X - cx + 30) / 60, (Y - cy) / 46), ramp('#070a2a', '#0e1650', '#182a80'), 1.)
    art.glow(.95 - np.hypot((X - cx - 34) / 58, (Y - cy) / 46), ramp('#22061c', '#4a0d2c', '#7c1c3c'), 1.)

    # Gyro ring: far half first, near half at the end.
    ring_pts = []
    for a in np.linspace(0, 360, 181):
        c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
        x, y = c * 77, s * 15
        k = np.radians(-13)
        ring_pts.append((cx + x * np.cos(k) - y * np.sin(k), cy + 3 + x * np.sin(k) + y * np.cos(k)))
    art.line(ring_pts[90:181], lambda t: mix('#1c4a9c', '#a03470', t), 2)

    cool = ramp('#120f46', '#23247c', '#3346b8', '#4a78ee', '#7db4ff', '#d2ecff')
    warm = ramp('#46103e', '#8a1f4c', '#d03c50', '#ff6f5a', '#ffa67c', '#ffe3c0')

    def half(sign, c):
        ang = np.radians(5 * sign)
        def tr(x, y):
            x, y = x + 7, y
            return (cx + sign * -(x * np.cos(ang * -sign) - y * np.sin(ang * -sign)) , cy + x * np.sin(ang * -sign) * 1 + y * np.cos(ang))
        path = lambda *pts: poly(curve([(*tr(q[0], q[1]), *q[2:]) for q in pts]))
        # x grows outward from the seam in these local coordinates.
        trig = path((20, -24, 1), (27, -28), (39, -26), (44, -18, 1), (18, -16, 1))
        art.fill(grow(trig), '#07051a')
        art.fill(trig, c[1])
        art.fill(edge(trig, 0, -1), c[3])
        body = path((7, -18, 1), (22, -21), (37, -20), (47, -12), (53, 3), (58, 19), (57, 31), (50, 34), (42, 27), (34, 17), (24, 14), (7, 14, 1))
        art.fill(grow(body), '#07051a')
        art.fill(body, c[2])
        low = body & ~shift(body, 0, -5)
        art.fill(low, c[1])
        art.fill(edge(body, 0, 1), c[0])
        lit = body & path((9, -16), (22, -18.5), (36, -17), (44, -10), (47, 2), (38, 8), (22, 4), (9, 4))
        art.fill(lit, c[3])
        art.fill(edge(body, 0, -1), c[4])
        art.fill(edge(body, 0, -1) & (np.abs(X - cx) > 14) & (np.abs(X - cx) < 34), c[5])
        # Light from the seam.
        for reach, t in ((20, .28), (17, .4)):
            art.tint(body & (np.abs(X - cx) < reach), '#8ff4ff' if sign > 0 else '#fff0a0', t)
        art.fill(body & ~shift(body, sign * -1, 0) & (np.abs(X - cx) < 20) & (Y > cy - 17) & (Y < cy + 13), '#fffbe0')
        # Grip texture.
        dots = body & (Y > cy + 14) & (Y < cy + 27) & (np.floor(X) % 3 == 0) & (np.floor(Y) % 3 == 0) & shift(body, 5, 0) & shift(body, -5, 0)
        art.fill(dots, c[1])
        return tr

    def stick(x, y, c):
        art.fill(disc(x, y + 1, 9.4, 8.6), c[0])
        art.fill(disc(x, y, 8.6, 7.6), '#0a0820')
        art.fill(disc(x, y - 1.6, 7, 6), '#2b2a56')
        art.fill(disc(x, y - 2, 7, 5.6) & ~disc(x, y - 1.2, 7, 5.6), '#8f94d0')
        art.fill(disc(x, y - 1.8, 4.6, 3.8), '#17163a')
        art.fill(disc(x, y - 1, 4.4, 3.4), '#3c3d74')
        art.fill(disc(x, y - 1.8, 4.6, 3.8) & ~disc(x, y - .9, 4.8, 3.8), '#0e0c28')

    tl = half(1, cool)
    tr = half(-1, warm)
    x, y = tl(37, -5)
    x, y = round(x), round(y)
    for g, c in ((1, '#0a0a34'), (0, '#e6f2ff')):
        art.fill(((np.abs(X - x) < 8 + g) & (np.abs(Y - y) < 2.6 + g)) | ((np.abs(X - x) < 2.6 + g) & (np.abs(Y - y) < 8 + g)), c)
    pad = ((np.abs(X - x) < 8) & (np.abs(Y - y) < 2.6)) | ((np.abs(X - x) < 2.6) & (np.abs(Y - y) < 8))
    art.fill(edge(pad, 0, 1), '#8fa6e0')
    art.fill(disc(x, y, 1.6), '#9db2ea')
    x, y = tr(37, -5)
    for ox, oy, c, l in ((0, -7, '#ffe066', '#fffbd0'), (7, 0, '#61f0b4', '#d8ffe8'), (0, 7, '#58c8ff', '#d4f4ff'), (-7, 0, '#d98cff', '#f6dcff')):
        art.fill(disc(x + ox, y + oy + .6, 4.4), '#5c1240')
        art.fill(disc(x + ox, y + oy, 3.4), c)
        art.fill(disc(x + ox - .8, y + oy - 1, 1.2), l)
    for f, c in ((tl, cool), (tr, warm)):
        x, y = f(22, 8)
        stick(round(x), round(y), c)

    # ESP32-style board: aerial, metal can, gold legs, and the light that joins both halves.
    x0, x1, y0, y1 = cx - 9, cx + 9, cy - 24, cy + 14
    for k in range(5):
        yy = cy - 14 + k * 6 + 1.5
        for side, c in ((-1, '#4aa0ff'), (1, '#ff7a5a')):
            span = (side * (X - cx) > 9) & (side * (X - cx) < 17)
            art.fill(span & (np.abs(Y - yy) < 1.6), c)
            art.fill(span & (np.abs(Y - yy) < .6), '#fffbe0')
    board = (X > x0) & (X < x1) & (Y > y0) & (Y < y1)
    art.fill(grow(board), '#05040f')
    art.fill(board, '#123a52')
    art.fill(edge(board, 0, -1) | edge(board, -1, 0), '#2f7c8c')
    for k in range(5):
        yy = cy - 14 + k * 6
        for s in (0, 1):
            xx = x0 if s == 0 else x1 - 2
            art.fill((X > xx) & (X < xx + 2) & (Y > yy) & (Y < yy + 3), '#ffcf5a')
    art.line([(cx - 6, y0 + 7), (cx - 6, y0 + 2), (cx - 3, y0 + 2), (cx - 3, y0 + 5), (cx, y0 + 5), (cx, y0 + 2), (cx + 3, y0 + 2), (cx + 3, y0 + 5), (cx + 5, y0 + 5), (cx + 5, y0 + 2)], '#ffd772')
    can = (X > cx - 7) & (X < cx + 7) & (Y > cy - 15) & (Y < cy + 11)
    art.shade(can, 1 - (Y - cy + 15) / 26, ramp('#7884a8', '#a4b0cc', '#ccd6e8'), .4)
    art.fill(edge(can, 0, -1) | edge(can, -1, 0), '#ffffff')
    art.fill(edge(can, 0, 1) | edge(can, 1, 0), '#4c5680')
    art.fill((np.abs(X - cx) < 6) & (Y > cy - 9) & (Y < cy + 4), '#2a1238')
    art.heart(cx - 6, cy - 7, '#ff6a5a', '#ffd0a8', '#e03a58')

    art.line(ring_pts[0:91], lambda t: mix('#ffb08a', '#7ff0ff', t), 1)
    art.line([(x, y + 1) for x, y in ring_pts[8:84]], lambda t: mix('#d8486c', '#2f7cf0', t), 1)
    x, y = ring_pts[62]
    art.fill(disc(x, y + .5, 4.2), '#0b2a6c')
    art.fill(disc(x, y + .5, 3.2), '#7ff0ff')
    art.fill(disc(x - .8, y - .4, 1.3), '#ffffff')
    art.feather(16, 12, 8, 9)
    return art


# ---------------------------------------------------------------- FihSpot
def fihspot():
    art = Art()
    art.glow(.95 - np.hypot((X - 106) / 88, (Y - 50) / 48), ramp('#02101c', '#04233a', '#07405a', '#0b6274'), 1.)
    cx, cy = 106, 65

    # A folded paper map in shallow perspective; the pond on it is real water.
    k = 1 + (Y - cy) * .008
    for it in range(2):
        u = (X - cx) / (66 * k)
        fold = np.abs(((u + 1) * 2) % 2 - 1)
        yy = Y - (fold - .5) * 7
        k = 1 + (yy - cy) * .008
    v = (yy - cy) / 17
    sheet = (np.abs(u) < 1) & (np.abs(v) < 1)
    thick = shift(sheet, 0, 2) | shift(sheet, 0, 1)
    art.fill(grow(sheet | thick), '#02060e')
    art.fill(thick, '#8c5a58')
    panel = np.floor((u + 1) * 2).astype(int) % 2
    n = np.sin(u * 7 + 1) * .5 + np.sin(v * 3.4 + u * 4) * .5 + np.sin(u * 13 - v * 5) * .22
    art.fill(sheet, '#ffeccb')
    land = sheet & (np.abs(u) < .955) & (np.abs(v) < .87)
    art.fill(land, '#5fc873')
    art.fill(land & (n > .35), '#93e07a')
    art.fill(land & (n < -.45), '#2f9d72')
    for lvl in (.62, -.72):
        art.fill(land & (np.abs(n - lvl) < .06), '#d6f59a' if lvl > 0 else '#1f7f68')
    road = np.abs(v - .62 * np.sin(u * 3.1 + 2.2) + .1)
    art.fill(land & (road < .13), '#ffe3a4')
    pond = ((u - .06) / .46)**2 + ((v - .06) / .66)**2 + .16 * np.sin(np.arctan2(v, u) * 3 + 1)
    art.fill(land & (pond < 1.28), '#ffeccb')
    water = land & (pond < 1.05)
    art.shade(water, 1 - pond, ramp('#26c6dc', '#149fce', '#0f74b8', '#0c4f98'), .7)
    rip = np.hypot((X - 112) / 1., (Y - 66) / .36)
    art.fill(water & (np.abs(rip - 11) < 1.4), '#c8fbff')
    art.fill(water & (np.abs(rip - 19) < 1.3) & (np.sin(X * .7) > -.4), '#6fe8f2')
    art.fill(water & (np.abs(rip - 27) < 1.2) & (np.sin(X * .5 + 1) > .2), '#48cfe6')
    art.tint(sheet & (panel == 1), '#0a2a5c', .3)
    crease = sheet & (np.floor((u + 1) * 2) != np.floor((shift_u(u) + 1) * 2))
    art.tint(crease, '#ffffff', .45)

    # The spot: a map pin holding the heart.
    px, py = 157, 36
    art.fill(disc(px, 63.5, 7, 2.2) & sheet, '#17605e')
    pin = disc(px, py, 10.6) | poly([(px - 9.6, py + 4.5), (px + 9.6, py + 4.5), (px, py + 27)])
    art.fill(grow(pin), '#1c0618')
    art.fill(pin, EMBER)
    art.fill(pin & ~shift(pin, -3, -1), '#b82c4c')
    art.fill(pin & ~shift(pin, 2, 1), CORAL)
    art.fill(edge(pin, 0, -1) | (edge(pin, -1, 0) & (Y < py + 6)), PEACH)
    art.fill(disc(px, py, 7.4), '#fff4dc')
    art.fill(disc(px, py, 7.4) & ~disc(px, py + 1, 7.4), '#d8a898')
    art.heart(px - 6, py - 4, '#ff6a5a', '#ffb090', '#d83a54')

    # Fish, mid leap. Its tail is a heart too.
    body = [(67, 46), (76, 34), (93, 26.5), (110, 29), (122, 38)]
    m, t, s = spine(body, [3.5, 10.5, 13, 12.4, 8.5, 4.2])
    tail = blob((119, 35, 1), (127, 27), (137, 25), (143, 31), (140, 39), (134, 43, 1), (135, 50), (129, 55), (122, 52), (118, 43))
    dorsal = blob((80, 24, 1), (88, 14), (101, 11.5), (113, 16), (117, 26, 1), (104, 22), (92, 21))
    lowfin = blob((106, 39, 1), (113, 43), (114, 50), (108, 54), (103, 48), (100, 41, 1))
    fish = m | tail | dorsal | lowfin
    art.fill(grow(fish), '#1a0720')
    fin = ramp('#a8284e', '#e84c50', '#ff7e58', '#ffb070')
    for f, ang in ((tail, .5), (dorsal, -1.1), (lowfin, 1.2)):
        art.fill(f, fin[2])
        art.fill(f & ~shift(f, -2, -2), fin[1])
        ray = np.sin((X * np.sin(ang) - Y * np.cos(ang)) * 1.7) > .45
        art.fill(f & ray, fin[1])
        art.fill(edge(f, 0, -1) | edge(f, -1, 0), fin[3])
    art.fill(edge(tail, 0, 1) | edge(tail, 1, 0), fin[0])
    # s: -1 is the belly side of this left-to-right curve... the back is up.
    back = -s
    cream = ramp('#c98aa4', '#f2c8bc', '#fff0dc', '#ffffff')
    orange = ramp('#b02c4c', '#ea4e48', '#ff8050', '#ffb468')
    lum = .5 + .5 * back - .1
    art.shade(m, lum, cream)
    patch = (np.sin(t * 14 + .6) + .75 * back + .3 * np.sin(back * 5 + t * 9)) > .28
    patch |= (t < .2) & (back > .05)
    art.shade(m & patch, lum + .08, orange)
    # Scales in staggered rows.
    a = t * 74
    row = np.floor((s + 1) * 4.2)
    sc = (a + (row % 2) * 2.6) % 5.2
    scale = m & (t > .27) & (t < .93) & (sc < 1) & (np.abs(s) < .82)
    art.shade(scale & patch, lum - .18, orange)
    art.shade(scale & ~patch, lum - .2, cream)
    art.fill(m & (np.abs(t - .245 - .03 * (1 - s**2)) < .012) & (s > -.75), '#a82c4e')
    art.fill(m & ~shift(m, 0, 1), '#ffd8a0')
    art.fill(m & ~shift(m, 0, -1), '#8a3c6c')
    ex, ey = 75, 36.5
    art.fill(disc(ex, ey, 4.4), '#fff8e8')
    art.fill(disc(ex - .4, ey, 3.2), '#1b0c34')
    art.fill(disc(ex - 1.4, ey - 1.4, 1.3), '#ffffff')
    art.px(ex + 1, ey + 1, '#6c7cf0')
    art.line([(65, 46), (68, 48), (71, 48)], '#6c1c44')
    pec = blob((86, 41, 1), (93, 43), (96, 50), (92, 56), (86, 52), (84, 45))
    art.fill(grow(pec) & m, '#b03050')
    art.fill(pec, fin[2])
    art.fill(pec & (np.sin(X * 1.6 - Y * .5) > .4), fin[1])
    art.fill(edge(pec, -1, 0) | edge(pec, 0, -1), fin[3])

    # Splash crown and flying drops.
    for x, y, r in ((99, 61, 2.2), (103, 57, 1.6), (124, 60, 2.3), (119, 62, 1.8), (131, 60, 1.6), (93, 62, 1.5), (116, 58, 1.7), (109, 62, 1.8)):
        dr = disc(x, y, r) | poly([(x - r * .8, y - .4), (x + r * .8, y - .4), (x, y - r * 2.4)])
        art.fill(grow(dr), '#0a3f70')
        art.fill(dr, '#7fefff')
        art.px(x - 1, y - 1, '#ffffff')
        art.fill(edge(dr, 0, 1), '#2aa8dc')
    foam = disc(112, 66, 13, 4) & ~disc(112, 66.6, 10, 2.6)
    art.fill(foam, '#e8feff')
    art.fill(foam & (np.sin(X * 1.1) < -.55), '#7fefff')
    for x, y, c, r in ((52, 30, '#58e0e8', 1), (61, 21, '#ffcf7a', 1), (139, 17, '#58e0e8', 2), (168, 21, '#ffcf7a', 1)):
        art.spark(x, y, c, '#ffffff', r)
    art.feather(16, 12, 6, 10)
    return art


def shift_u(u):
    out = np.empty_like(u)
    out[:, 1:] = u[:, :-1]
    out[:, 0] = u[:, 0]
    return out


# ---------------------------------------------------------------- Fluid Fabric
def fluid():
    art = Art()
    art.glow(.98 - np.hypot((X - 108) / 84, (Y - 48) / 48), ramp('#0e0320', '#200640', '#3a0b5c', '#5c1474'), 1.)
    night = '#080318'
    jade = ramp('#073040', '#0c5a60', '#159072', '#34c784', '#86ee98', '#e0ffc4')
    belly = ramp('#2c6a74', '#6cae8e', '#c4e09a', '#f6f6c4')
    ink = ramp('#2a0660', '#7a18c0', '#d626c8', '#ff56b4', '#ffa4d6', '#fff0fb')

    # Wing: darker than the head so it frames it.
    wing = blob((132, 62, 1), (138, 40), (149, 23), (163, 14, 1), (166, 28), (177, 42, 1), (168, 46), (171, 62, 1), (161, 60), (158, 76, 1), (146, 70))
    art.fill(grow(wing), night)
    art.shade(wing, .1 + np.hypot((X - 136) / 52, (Y - 66) / 60) * .9, ramp('#32106a', '#4c1a92', '#6c2abe', '#9040e0'), .5)
    for end in ((176, 42), (170, 61), (157, 74)):
        rib = curve([(163, 15), ((163 + end[0]) / 2 - 5, (15 + end[1]) / 2), end], False)
        art.line([(x + 1, y) for x, y in rib], '#280a58')
        art.line(rib, '#b874ff')
    arm = spine([(133, 62), (139, 40), (150, 24), (163, 15)], [3, 2.4, 2, 1.4])[0]
    art.fill(arm, '#a45cf0')
    art.fill(edge(arm, -1, 0), '#e0b0ff')

    # Neck and chest.
    path, radii = [(103, 44), (119, 46), (130, 59), (128, 78), (119, 101)], [9, 12, 14, 16, 18.5, 21]
    neck, t, s = spine(path, radii)
    long = t * 95
    line = curve(path, False, 20)
    for tt in (.2, .33, .46, .59, .72):
        k = int(tt * (len(line) - 1))
        a, b = np.array(line[k]), np.array(line[k + 1])
        d = (b - a) / np.hypot(*(b - a))
        n = np.array([d[1], -d[0]])
        base = a + n * (np.interp(tt, np.linspace(0, 1, 6), radii) - 2)
        fin = poly([base - d * 5, base + n * 9 + d * 4, base + d * 5])
        art.fill(grow(fin), night)
        art.fill(fin, '#ff8a5c')
        art.fill(edge(fin, 0, -1), '#ffe0a8')
        art.fill(fin & ~shift(fin, 1, -2), '#c84464')
    art.fill(grow(neck), night)
    art.shade(neck, .4 - .5 * s, [mix(c, '#0a1c3c', .22) for c in jade[:4]])
    art.fill(edge(neck, 1, 0) | edge(neck, 0, -1), jade[4])
    chest = neck & (s > .36)
    art.shade(chest, .98 - (s - .36) * 1.05, belly)
    art.fill(chest & (long % 8 < 1.1), '#4a8c84')
    art.fill(chest & (np.abs(s - .39) < .045), jade[0])

    # Where the ink lands and runs.
    pour, _, ps = spine([(108, -4), (107, 8), (104, 18), (101, 27)], [4.6, 3.8, 3.6, 5.5])
    splash = blob((88, 29), (93, 25.5), (100, 24), (108, 25), (115, 29), (119, 36), (117, 42), (112, 40), (108, 41), (105, 46), (102, 43), (99, 36), (95, 35), (92, 39), (89, 36))
    runs = [spine(q, w)[0] for q, w in (([(105, 42), (109, 54), (108, 67)], [3, 2, 2, 4.2]),
                                        ([(117, 35), (128, 43), (131, 56), (128, 69)], [4, 3, 2.4, 2.4, 4.4]))]
    flow = runs[0] | runs[1]
    soak = flow | splash
    for k in range(5):
        soak = grow(soak, k % 2 == 0)
        if k in (2, 4):
            art.tint(soak & neck, '#6c14a8', .42)

    # Fishnet: a lattice laid along and around the neck, so it wraps the form.
    around = np.arcsin(np.clip(s, -1, 1)) * 19
    hem = .735 + .02 * np.cos(around / 6.5 * np.pi)
    ids = np.floor((long + around) / 10) * 100 + np.floor((long - around) / 10)
    on = neck & (t > .1) & (t < hem)
    ids[~on] = 9999
    net = seams(ids) & grow(on)
    near = splash | flow
    for k in range(6):
        near = grow(near, k % 2 == 0)
    art.tint((shift(net, 0, 1) | shift(net, 1, 0)) & on & ~net, night, .5)
    art.fill(net, '#fdf6ff')
    art.fill(net & near, '#ff8ed4')
    for k in range(-2, 3):
        m = on & (np.abs(around - k * 13) < 1.2) & (np.abs(t - hem) < .02)
        if m.any():
            x, y = X[m].mean(), Y[m].mean()
            art.fill(disc(x, y + 1, 2.9), night)
            art.fill(disc(x, y + 1, 2), '#ffc84a')
            art.px(x - .6, y, '#fffbe0')

    # Horns sweep back over the wing.
    for pts, w in (([(108, 38), (120, 33), (131, 32), (142, 25)], [4, 3.6, 2.5, .8]), ([(98, 33), (112, 26), (128, 21), (144, 12)], [6.2, 5.4, 3.6, .9])):
        h, ht, hs = spine(pts, w)
        h &= shift(h, 1, 0).astype(int) + shift(h, -1, 0) + shift(h, 0, 1) + shift(h, 0, -1) > 1
        art.fill(grow(h), night)
        art.shade(h, .52 - .52 * hs, ramp('#a04458', '#ee946c', '#ffd090', '#fff4cc'))
        art.fill(h & ((ht * 44) % 7 < 1.1), '#c0605c')

    # Lower jaw, then the head.
    jaw = blob((66, 53, 1), (75, 57.5), (90, 58.5), (103, 51, 1), (98, 44), (72, 50))
    art.fill(grow(jaw), night)
    art.fill(jaw, jade[2])
    art.fill(jaw & ~shift(jaw, 0, -2), jade[1])
    art.fill(poly([(68, 52), (96, 50), (92, 53), (72, 54)]), '#5c1040')
    head = blob((54, 43), (58, 36.5), (67, 35), (76, 33), (83, 26), (94, 23.5), (105, 28), (111, 39), (106, 49), (95, 52), (84, 50), (72, 51), (60, 52), (54, 48.5))
    art.fill(grow(head), night)
    art.fill(head, jade[3])
    art.fill(head & ~blob((50, 40), (60, 32), (78, 28), (86, 20), (106, 22), (108, 38), (94, 45), (76, 44), (58, 46.5)), jade[2])
    art.fill(head & ~shift(head, 0, -2), jade[1])
    art.fill(head & blob((59, 38), (69, 36), (81, 31.5), (86, 27), (92, 26), (88, 32), (78, 38), (66, 40.5)), jade[4])
    art.fill(edge(head, 0, -1), jade[5])
    art.fill(disc(59.5, 41, 2.2, 1.4, -20), jade[0])
    art.line([(56, 50), (66, 50), (80, 49), (92, 50), (99, 46)], jade[0])
    for x, d in ((61, 5), (68, 4), (75, 4)):
        art.fill(poly([(x - 2, 50.5), (x + 2, 50.5), (x, 50.5 + d)]), '#fff6dc')
    for x, y in ((99, 40), (95, 44), (100, 45), (72, 44), (68, 46)):
        art.fill((np.abs(X - x) < 1.1) & (np.abs(Y - y) < .6), jade[1])
    ear = blob((103, 42, 1), (114, 43), (124, 51, 1), (115, 52), (117, 58, 1), (107, 54), (101, 50, 1))
    art.fill(grow(ear), night)
    art.fill(ear, '#ff8a62')
    art.fill(ear & (np.sin((X * .55 - Y) * 1.5) > .55), '#d04462')
    art.fill(edge(ear, 0, -1), '#ffe0a8')
    eye = blob((77, 38.5, 1), (82, 34), (89, 34.5), (92, 39, 1), (84, 42.5))
    art.fill(grow(eye), jade[0])
    art.fill(eye, '#ffce3a')
    art.fill(eye & (Y < 37), '#fff2a0')
    art.fill((np.abs(X - 84.5) < 1.6) & eye, '#200830')
    art.px(83, 36, '#ffffff')
    art.line([(75, 35), (81, 31), (90, 32)], jade[0], 2)

    # The ink itself, glossy and heavy.
    wet = pour | splash | flow
    art.fill(grow(wet), '#220448')
    art.fill(wet, ink[2])
    art.fill(wet & ~shift(wet, -2, -1), ink[1])
    art.fill(wet & ~shift(wet, 1, 1), ink[3])
    art.fill(pour & (np.abs(ps + .3) < .22), ink[5])
    art.fill(pour & (np.abs(ps - .1) < .2), ink[4])
    art.fill(splash & blob((91, 29), (97, 26.5), (106, 27.5), (100, 30), (94, 32)), ink[5])
    art.fill(splash & blob((106, 31), (112, 31), (116, 36), (113, 36)), ink[4])
    for r in runs:
        art.fill(shift(edge(r, -1, 0), 1, 0) & (np.floor(Y) % 9 < 5), ink[4])
    for x, y, r in ((108, 79, 2), (128, 83, 1.8), (92, 47, 1.7), (89, 19, 1.8), (118, 18, 1.9), (82, 24, 1.3)):
        dr = disc(x, y, r) | poly([(x - r * .8, y - .4), (x + r * .8, y - .4), (x, y - r * 2.4)])
        art.fill(grow(dr), '#220448')
        art.fill(dr, ink[3])
        art.px(x - 1, y - 1, ink[5])
    # It breathes the site's heart.
    art.heart(39, 24)
    for x, y, c in ((52, 36, EMBER), (50, 34, CORAL), (36, 38, EMBER), (55, 22, PEACH)):
        art.fill((X > x) & (X < x + 2) & (Y > y) & (Y < y + 2), c)
    art.feather(14, 12, 4, 12)
    return art


# ---------------------------------------------------------------- Machine Queue
def machine(art, o, pal, size=(34, 30, 40), lip=17):
    p = Plane(o, (1, .5), (-1, .25))
    w, d, h = size
    top, front, side = p.box(0, w, 0, d, 0, h)
    art.fill(grow(top | front | side), pal['line'])
    art.fill(top, pal['top'])
    art.fill(front, pal['front'])
    art.fill(side, pal['side'])
    fu, fz = p.front(d)
    sv, sz = p.side(w)
    tu, tv = p.top(h)
    # Bevels and a darker plinth.
    art.fill(front & (fz >= h - 1.2), pal['edge'])
    art.fill(front & (fu < 1.2), pal['edge'])
    art.fill(edge(top, 0, -1), pal['edge'])
    art.fill(front & (fz < 4), pal['plinth'])
    art.fill(side & (sz < 4), pal['line'])
    # Vents on the side and on the lid.
    art.fill(side & (sz > 9) & (sz < 31) & (sv > 5) & (sv < d - 7) & (np.floor(sz) % 4 < 2), pal['vent'])
    art.fill(top & (tu > 6) & (tu < w - 6) & (tv > 6) & (tv < d - 6) & (np.floor(tu) % 5 < 2), pal['vent'])
    # Screen.
    sc = front & (fu > 3.5) & (fu < w - 3) & (fz > lip) & (fz < h - 3)
    art.fill(grow(sc) & front, pal['line'])
    art.fill(sc, pal['screen'])
    return p, front, fu, fz, sc, top, side


def queue():
    art = Art()
    art.glow(.98 - np.hypot((X - 108) / 86, (Y - 52) / 48), ramp('#041410', '#06281f', '#0a4634', '#106a48'), 1.)
    dim = dict(line='#04040e', top='#2e3a6c', front='#222a56', side='#161a3c', edge='#4c5c98', plinth='#141836', vent='#0c0e26', screen='#0a1430')
    for o, load in (((70, 38), 12), ((164, 42), 7)):
        q, front, fu, fz, sc, *_ = machine(art, o, dim, (26, 22, 26))
        art.fill(sc & (fz > 18.5) & (fz < 20.6) & (fu > 5) & (fu < 21), '#1c2c58')
        art.fill(sc & (fz > 18.5) & (fz < 20.6) & (fu > 5) & (fu < 5 + load), '#ff8a4a')
        for k, c in ((5, '#ff5a4a'), (9, '#33406e'), (13, '#33406e')):
            art.fill(front & (np.abs(fu - k) < 1.1) & (np.abs(fz - 10) < 1.1), c)
    lit = dict(line='#140a1c', top='#fff0cc', front='#f0cfa0', side='#a8685c', edge='#fffbe8', plinth='#c08a70', vent='#6c3a48', screen='#052a26')

    # Belt first: it runs into the mouth of the machine.
    o = (119, 56)
    p = Plane(o, (1, .5), (-1, .25))
    z = 9
    b0, b1 = 5, 28
    top, front, side = p.box(b0, b1, 29, 128, z - 5, z)
    p2, mfront, fu, fz, sc, mtop, mside = machine(art, o, lit, (34, 30, 44), 21.5)
    mouth = mfront & (fu > 4) & (fu < 30) & (fz > 4) & (fz < 19)
    art.fill(mouth, '#1a0c20')
    art.fill(mouth & (fz > 17.4), '#7c4450')
    art.fill(mouth & (fu > 27.5), '#5c2c40')
    art.fill(mfront & (fz > 19) & (fz < 21) & (fu > 4) & (fu < 30), '#ffb050')
    art.fill(grow(top | front | side), '#080612')
    tu, tv = p.top(z)
    art.fill(top, '#3a3658')
    art.fill(top & (np.floor(tv) % 6 < 1), '#6a6690')
    art.fill(top & ((tu < b0 + 2) | (tu > b1 - 2)), '#ffb84a')
    art.fill(top & ((tu < b0 + 2) | (tu > b1 - 2)) & (np.floor(tv / 4) % 2 < 1), '#3a2030')
    sv, sz = p.side(b1)
    art.fill(side, '#1c1834')
    ux, uz = p.side(b1)
    art.fill(side & (np.abs(uz - z + 2.5) < 1.2) & (np.floor(ux) % 8 < 3), '#58f0a0')

    # Parcels waiting their turn, one already half inside.
    def crate(v0, c, s=15, hh=10, inside=0):
        t, f, sd = p.box(b0 + 4, b0 + 4 + s, v0 + inside, v0 + s, z, z + hh)
        art.fill(grow(t | f | sd), '#080612')
        art.fill(t, c[3])
        art.fill(f, c[2])
        art.fill(sd, c[1])
        u, zz = p.front(v0 + s)
        u -= b0 + 4
        zz -= z
        art.fill(f & ((u < 2) | (u > s - 2) | (zz < 2) | (zz > hh - 2)), c[3])
        art.fill(f & (np.abs(u - s / 2) < 3) & (np.abs(zz - hh / 2) < 2.6), c[4])
        a, b = p.top(z + hh)
        art.fill(t & (np.abs(a - b0 - 4 - s / 2) < 1.6), c[4])
        art.fill(edge(t, 0, -1), c[4])
        b, zz = p.side(b0 + 4 + s)
        art.fill(sd & (np.abs(b - v0 - s / 2) < 1.6), c[2])
    crate(24, ramp('#052a3c', '#0c6c84', '#18b0c8', '#5ce8ee', '#e0ffff'), inside=6.2)
    crate(49, ramp('#3a0a3c', '#8a1f64', '#d83c80', '#ff80a0', '#ffe0d8'))
    crate(74, ramp('#2a1460', '#5430b0', '#8058ee', '#b498ff', '#f0e6ff'))
    crate(99, ramp('#3a2008', '#a05a18', '#f0a030', '#ffd060', '#fff4c0'))

    # Screen light on the parcel going in, and the lamp that says this one is free.
    lx, ly = 121.5, 27
    art.fill(disc(lx, ly + 2, 6, 3), '#8a4c4c')
    art.fill(disc(lx, ly + 1, 6, 3), '#ffb872')
    dome = (disc(lx, ly - 3, 4.5, 5) | ((np.abs(X - lx) < 4.5) & (Y > ly - 3) & (Y < ly))) | disc(lx, ly, 4.5, 2)
    art.fill(grow(dome) & (Y < ly + 1), '#0c3a34')
    art.fill(dome, '#22d486')
    art.fill(dome & (X < lx + 2), '#5cffa0')
    art.fill(disc(lx - 1.5, ly - 4, 1.4, 2.4), '#f0fff0')
    art.glow(.8 - np.hypot((X - lx) / 17, (Y - ly + 3) / 13), [rgb('#5cffa0') * k for k in (.14, .26, .4)], 1)

    # The free machine's screen: the heart and a progress bar.
    bx, by = fu - 3.5, 41 - fz
    art.fill(sc & (np.floor(by) % 3 == 2), '#08382f')
    cols = dict(o='#ff7a62', h='#ffd0a8', d='#e8485a')
    for j, row in enumerate(HEART):
        for i, ch in enumerate(row):
            if ch in cols:
                art.fill(sc & (np.floor(bx - 8) == i) & (np.floor(by - 3) == j), cols[ch])
    bar = sc & (by > 14) & (by < 17)
    art.fill(bar & (bx > 3) & (bx < 24), '#0f6a50')
    art.fill(bar & (bx > 3) & (bx < 18), '#5cffa0')
    art.fill(sc & (bx < 3) & (by < 2.6), '#2f8c74')
    art.feather(14, 12, 6, 10)
    return art


ALL = {'lampkey': lampkey, 'minecraft-weapons': weapons, 'esp32-procon-bridge': procon, 'fihspot': fihspot,
       'fluid-fabric': fluid, 'machine-queue': queue}


def cover(im, w, h, k=1):
    """What the page shows: object-fit cover, centred."""
    s = max(w * k / im.width, h * k / im.height)
    r = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (r.width - w * k) // 2, (r.height - h * k) // 2
    return r.crop((x, y, x + w * k, y + h * k))


def sheet(images, path):
    """Each work large, then as the page crops and masks it, then as the list thumbnail."""
    out = Image.new('RGB', (1212, 3 * 440 + 12), '#000')
    for i, im in enumerate(images):
        x, y = 12 + (i % 2) * 600, 12 + (i // 2) * 440
        out.paste(im, (x, y))
        c = np.asarray(cover(im, 307, 118)).astype(float)
        gx = np.clip(np.linspace(0, 1, 307) / .48, 0, 1)
        gy = np.clip(np.linspace(1, 0, 118) / .22, 0, 1)
        out.paste(Image.fromarray((c * gx[None, :, None] * gy[:, None, None]).astype(np.uint8)), (x, y + 298))
        out.paste(cover(im, 58, 42), (x + 330, y + 298))
        out.paste(cover(im, 58, 42).resize((174, 126), Image.NEAREST), (x + 400, y + 298))
    out.save(path)


if __name__ == '__main__':
    args = sys.argv[1:]
    target = args.pop(args.index('--sheet') + 1) if '--sheet' in args else None
    names = [a for a in args if a in ALL] or list(ALL)
    OUT.mkdir(parents=True, exist_ok=True)
    done = []
    for name in names:
        art = ALL[name]()
        done.append(art.save(OUT / f'{name}.webp'))
        colours = len(np.unique(np.asarray(art.image()).reshape(-1, 3), axis=0))
        print(f'{name}: {(OUT / (name + ".webp")).stat().st_size} bytes, {colours} colours')
    if target:
        sheet(done, target)
