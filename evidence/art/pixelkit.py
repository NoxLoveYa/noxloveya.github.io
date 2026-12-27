"""Small pixel-art toolkit: everything is placed on one 192 x 96 grid, no antialiasing."""
import numpy as np
from PIL import Image

W, H, SCALE = 192, 96, 3
X, Y = np.meshgrid(np.arange(W) + .5, np.arange(H) + .5)
B4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32
BAYER = np.tile(B4, (H // 4, W // 4))

# The site's heart: assets/heart.svg, pixel for pixel. o = body, h = light, d = shade.
HEART = ['.ooo...ooo.', 'ohhoo.oooood', 'ohooooooood', 'ooooooooodd', '.oooooooddd.',
         '..oooooddd..', '...ooodd...', '....odd....', '.....d.....']
CORAL, PEACH, EMBER = '#ff8964', '#ffbc96', '#f36448'


def rgb(c):
    if isinstance(c, str):
        c = c.lstrip('#')
        return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float)
    return np.asarray(c, float)


def mix(a, b, t):
    return rgb(a) * (1 - t) + rgb(b) * t


def ramp(*cs):
    return [rgb(c) for c in cs]


def shift(m, dx, dy):
    """Move a mask without wrapping."""
    out = np.zeros_like(m)
    h, w = m.shape
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = \
        m[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


def grow(m, diag=False):
    out = m | shift(m, 1, 0) | shift(m, -1, 0) | shift(m, 0, 1) | shift(m, 0, -1)
    if diag:
        out |= shift(m, 1, 1) | shift(m, -1, 1) | shift(m, 1, -1) | shift(m, -1, -1)
    return out


def edge(m, dx, dy):
    """Pixels of m whose neighbour in direction (dx, dy) is outside m."""
    return m & ~shift(m, -dx, -dy)


def poly(pts):
    """Even-odd fill sampled at pixel centres."""
    inside = np.zeros((H, W), bool)
    n = len(pts)
    for i in range(n):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
        if y1 == y2:
            continue
        cross = (y1 > Y) != (y2 > Y)
        inside ^= cross & (X < (x2 - x1) * (Y - y1) / (y2 - y1) + x1)
    return inside


def curve(pts, closed=True, steps=10):
    """Catmull-Rom through pts; a point with a third value is a sharp corner."""
    n = len(pts)
    p = [np.array(q[:2], float) for q in pts]
    corner = [len(q) > 2 for q in pts]
    out = []
    for i in range(n if closed else n - 1):
        a, b = p[i], p[(i + 1) % n]
        prev = p[i - 1] if closed or i else a
        nxt = p[(i + 2) % n] if closed or i + 2 < n else b
        ta = (b - a) if corner[i] else (b - prev) / 2
        tb = (b - a) if corner[(i + 1) % n] else (nxt - a) / 2
        for k in range(steps):
            t = k / steps
            out.append(tuple((2 * t**3 - 3 * t**2 + 1) * a + (t**3 - 2 * t**2 + t) * ta
                             + (-2 * t**3 + 3 * t**2) * b + (t**3 - t**2) * tb))
    if not closed:
        out.append(tuple(p[-1]))
    return out


def blob(*pts):
    return poly(curve(pts))


def disc(cx, cy, rx, ry=None, rot=0):
    ry = ry or rx
    c, s = np.cos(np.radians(rot)), np.sin(np.radians(rot))
    dx, dy = X - cx, Y - cy
    return ((dx * c + dy * s) / rx)**2 + ((dy * c - dx * s) / ry)**2 <= 1


def spine(pts, radii, steps=26):
    """A tube around a curve. Returns mask, t along it (0-1) and s across it (-1 is the left-hand side)."""
    line = np.array(curve(pts, False, steps))
    seg = np.hypot(*np.diff(line, axis=0).T)
    at = np.r_[0, np.cumsum(seg)]
    at /= at[-1]
    r = np.interp(at, np.linspace(0, 1, len(radii)), radii)
    tangent = np.gradient(line, axis=0)
    tangent /= np.hypot(*tangent.T)[:, None] + 1e-9
    dx, dy = X[..., None] - line[:, 0], Y[..., None] - line[:, 1]
    k = np.argmin(np.hypot(dx, dy) - r, axis=-1)
    dx = np.take_along_axis(dx, k[..., None], -1)[..., 0]
    dy = np.take_along_axis(dy, k[..., None], -1)[..., 0]
    side = (tangent[k, 0] * dy - tangent[k, 1] * dx) / np.maximum(r[k], .01)
    return np.hypot(dx, dy) <= r[k], at[k], side


def seams(ids):
    """One-pixel lines where a cell index changes, with doubled corners removed."""
    m = np.zeros((H, W), bool)
    m[:, 1:] |= ids[:, 1:] != ids[:, :-1]
    m[1:] |= ids[1:] != ids[:-1]
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if m[y, x]:
                a, b, c, d = m[y - 1, x], m[y + 1, x], m[y, x - 1], m[y, x + 1]
                if a + b == 1 and c + d == 1:
                    m[y, x] = False
    return m


class Plane:
    """Parallel projection. One unit of u, v moves by eu, ev pixels; z is up."""
    def __init__(self, o, eu, ev):
        self.o, self.eu, self.ev = o, eu, ev

    def at(self, u, v, z=0):
        return (self.o[0] + u * self.eu[0] + v * self.ev[0], self.o[1] + u * self.eu[1] + v * self.ev[1] - z)

    def top(self, z=0):
        dx, dy = X - self.o[0], Y - self.o[1] + z
        det = self.eu[0] * self.ev[1] - self.eu[1] * self.ev[0]
        return (dx * self.ev[1] - dy * self.ev[0]) / det, (dy * self.eu[0] - dx * self.eu[1]) / det

    def front(self, v):
        u = (X - self.o[0] - v * self.ev[0]) / self.eu[0]
        return u, self.o[1] + u * self.eu[1] + v * self.ev[1] - Y

    def side(self, u):
        v = (X - self.o[0] - u * self.eu[0]) / self.ev[0]
        return v, self.o[1] + u * self.eu[1] + v * self.ev[1] - Y

    def box(self, u0, u1, v0, v1, z0, z1):
        """Masks of the three visible faces."""
        u, v = self.top(z1)
        top = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
        u, z = self.front(v1)
        front = (u >= u0) & (u < u1) & (z >= z0) & (z < z1 + .01) & ~top
        v, z = self.side(u1)
        side = (v >= v0) & (v < v1) & (z >= z0) & (z < z1 + .01) & ~top & ~front
        return top, front, side


class Art:
    def __init__(self):
        self.a = np.zeros((H, W, 3))

    def fill(self, m, c):
        self.a[m] = rgb(c)

    def tint(self, m, c, t):
        self.a[m] = self.a[m] * (1 - t) + rgb(c) * t

    def shade(self, m, value, colours, dither=0):
        """value 0-1 picks a step of the ramp, optionally dithered between steps."""
        n = len(colours)
        v = np.broadcast_to(value, (H, W)) * n + (BAYER - .5) * dither
        k = np.clip(np.floor(v), 0, n - 1).astype(int)
        self.a[m] = np.array([rgb(c) for c in colours])[k[m]]

    def glow(self, value, colours, dither=1., where=None):
        """Light on the background: ordered dither from black up the ramp, only ever brighter."""
        n = len(colours)
        k = np.clip(np.floor(np.clip(value, 0, 1) * n + BAYER * min(dither, 1)), 0, n).astype(int)
        lut = np.array([(0, 0, 0)] + [rgb(c) for c in colours])
        new = lut[k]
        m = new.sum(-1) > self.a.sum(-1)
        if where is not None:
            m &= where
        self.a[m] = new[m]

    def px(self, x, y, c):
        if 0 <= int(x) < W and 0 <= int(y) < H:
            self.a[int(y), int(x)] = rgb(c)

    def line(self, pts, c, thick=1):
        """Thin stepped line; c is a colour or a function of t."""
        done = set()
        total = len(pts) - 1
        for i in range(total):
            (x1, y1), (x2, y2) = pts[i], pts[i + 1]
            n = max(int(max(abs(x2 - x1), abs(y2 - y1)) * 2), 1)
            for k in range(n + 1):
                t = k / n
                x, y = int(np.floor(x1 + (x2 - x1) * t)), int(np.floor(y1 + (y2 - y1) * t))
                if (x, y) in done:
                    continue
                done.add((x, y))
                col = c(np.floor((i + t) / total * 8) / 8) if callable(c) else c
                for ox in range(thick):
                    for oy in range(thick):
                        self.px(x + ox, y + oy, col)

    def sprite(self, x, y, rows, key, flip=False):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row[::-1] if flip else row):
                if ch in key and key[ch] is not None:
                    self.px(x + i, y + j, key[ch])

    def heart(self, x, y, o=CORAL, h=PEACH, d=EMBER):
        self.sprite(x, y, HEART, dict(o=o, h=h, d=d))

    def spark(self, x, y, c, core='#ffffff', r=1):
        for k in range(1, r + 1):
            col = mix(c, '#000000', (k - 1) * .4)
            for dx, dy in ((k, 0), (-k, 0), (0, k), (0, -k)):
                self.px(x + dx, y + dy, col)
        self.px(x, y, core)

    def feather(self, left=20, right=20, top=9, bottom=12):
        """Step the borders down to true black through the same dither."""
        f = np.minimum(np.minimum(X / left, (W - X) / right), np.minimum(Y / top, (H - Y) / bottom))
        f = np.clip(f, 0, 1)
        f = np.floor(f * f * (3 - 2 * f) * 5 + BAYER * .98) / 5
        f[0] = f[-1] = f[:, 0] = f[:, -1] = 0
        self.a *= np.clip(f, 0, 1)[..., None]

    def image(self):
        return Image.fromarray(np.clip(np.round(self.a), 0, 255).astype(np.uint8))

    def save(self, path):
        im = self.image().resize((W * SCALE, H * SCALE), Image.NEAREST)
        im.save(path, lossless=True, quality=100, method=6)
        return im
