"""Cutest Dog Picture Showdown — Shiba in a teacup (winner of blind-vote tiebreak).

Deterministic, Python-stdlib only. Renders the 1024x1024 entry PNG to
/output/entry.png. Same bytes on every run.
"""
import math, os, struct, sys, zlib

W = H = 1024

def clamp(v, a=0, b=255):
    return a if v < a else (b if v > b else v)

def png_bytes(w, h, px):
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw += px[y*w*3:(y+1)*w*3]
    def chunk(t, data):
        c = t + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xffffffff)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + chunk(b"IEND", b""))

class C:
    def __init__(self):
        self.px = bytearray(W * H * 3)
    def set(self, x, y, col, a=1.0):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            if a >= 1.0:
                self.px[i], self.px[i+1], self.px[i+2] = col
            elif a > 0:
                self.px[i]   = clamp(int(self.px[i]   + (col[0]-self.px[i])   * a))
                self.px[i+1] = clamp(int(self.px[i+1] + (col[1]-self.px[i+1]) * a))
                self.px[i+2] = clamp(int(self.px[i+2] + (col[2]-self.px[i+2]) * a))
    def vgrad(self, top, bot):
        for y in range(H):
            t = y / (H - 1)
            col = (int(top[0]+(bot[0]-top[0])*t), int(top[1]+(bot[1]-top[1])*t),
                   int(top[2]+(bot[2]-top[2])*t))
            base = y * W * 3
            self.px[base:base+W*3] = bytes(col) * W
    def radial(self, cx, cy, inner, outer, power=1.6):
        maxd = math.hypot(max(cx, W-cx), max(cy, H-cy))
        for y in range(H):
            dy = y - cy
            base = y * W * 3
            for x in range(W):
                t = (math.hypot(x-cx, dy) / maxd) ** power
                if t > 1: t = 1
                i = base + x*3
                self.px[i]   = int(inner[0] + (outer[0]-inner[0]) * t)
                self.px[i+1] = int(inner[1] + (outer[1]-inner[1]) * t)
                self.px[i+2] = int(inner[2] + (outer[2]-inner[2]) * t)
    def ellipse(self, cx, cy, rx, ry, col, a=1.0, rot=0.0):
        cr, sr = math.cos(rot), math.sin(rot)
        x0, x1 = int(cx-rx-3), int(cx+rx+3)
        y0, y1 = int(cy-ry-3), int(cy+ry+3)
        for y in range(max(0, y0), min(H, y1+1)):
            for x in range(max(0, x0), min(W, x1+1)):
                dx, dy = x-cx, y-cy
                ex = dx*cr + dy*sr
                ey = -dx*sr + dy*cr
                d = (ex*ex)/(rx*rx) + (ey*ey)/(ry*ry)
                if d <= 1.0:
                    al = a if d < 0.92 else a * clamp((1.0-d)/0.08, 0, 1)
                    self.set(x, y, col, al)
    def disc(self, cx, cy, r, col, a=1.0):
        self.ellipse(cx, cy, r, r, col, a)
    def poly(self, pts, col, a=1.0):
        # scanline fill, simple
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(H, int(max(ys))+1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]; x2, y2 = pts[(i+1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for k in range(0, len(xs)-1, 2):
                for x in range(max(0, int(xs[k])), min(W, int(xs[k+1])+1)):
                    self.set(x, y, col, a)
    def ring(self, cx, cy, r, col, w=6, a=1.0):
        for ang in range(0, 360):
            t = math.radians(ang)
            for rr in range(r-w, r+1):
                self.set(int(cx+rr*math.cos(t)), int(cy+rr*math.sin(t)), col, a)
    def arc_pts(self, cx, cy, rx, ry, a0, a1, col, w=7):
        steps = int(abs(a1-a0) * max(rx, ry) / 6) + 4
        for i in range(steps+1):
            t = math.radians(a0 + (a1-a0) * i / steps)
            self.disc(int(cx + rx*math.cos(t)), int(cy + ry*math.sin(t)), w, col)
    def vignette(self, cx, cy, strength=0.20):
        for y in range(H):
            dy = (y-cy)/(H*0.60)
            base = y*W*3
            for x in range(W):
                dx = (x-cx)/(W*0.60)
                d = dx*dx + dy*dy
                if d > 0.75:
                    f = min(strength, (d-0.75)*0.5)
                    i = base + x*3
                    self.px[i] = int(self.px[i]*(1-f)); self.px[i+1] = int(self.px[i+1]*(1-f)); self.px[i+2] = int(self.px[i+2]*(1-f))

def eye(c, cx, cy, r, iris, big=True):
    c.disc(cx, cy, r, (255, 255, 255))
    c.disc(cx, cy, int(r*0.62), iris)
    c.disc(cx, cy, int(r*0.38), (20, 16, 14))
    c.disc(cx - int(r*0.22), cy - int(r*0.24), int(r*0.20), (255, 255, 255))
    c.disc(cx + int(r*0.18), cy + int(r*0.20), int(r*0.09), (255, 255, 255))

def face(c, cx, cy, s, fur, light, muzzle_c, ear_c, iris, ear="flop", nose_c=(52, 32, 28)):
    """s = head radius scale (~1.0). Draws head, ears, muzzle, eyes, nose, mouth."""
    # ears behind head
    if ear == "point":  # corgi: big upright triangles with rounded tips
        c.poly([(cx-150*s, cy-120*s), (cx-235*s, cy-330*s), (cx-95*s, cy-215*s)], ear_c)
        c.poly([(cx+150*s, cy-120*s), (cx+235*s, cy-330*s), (cx+95*s, cy-215*s)], ear_c)
        c.poly([(cx-148*s, cy-135*s), (cx-205*s, cy-285*s), (cx-115*s, cy-205*s)], (255, 190, 190))
        c.poly([(cx+148*s, cy-135*s), (cx+205*s, cy-285*s), (cx+115*s, cy-205*s)], (255, 190, 190))
    elif ear == "round":  # shiba: smaller upright rounded ears
        c.ellipse(cx-135*s, cy-205*s, 62*s, 95*s, ear_c, rot=-0.35)
        c.ellipse(cx+135*s, cy-205*s, 62*s, 95*s, ear_c, rot=0.35)
        c.ellipse(cx-135*s, cy-195*s, 32*s, 55*s, (255, 205, 200), rot=-0.35)
        c.ellipse(cx+135*s, cy-195*s, 32*s, 55*s, (255, 205, 200), rot=0.35)
    else:  # flop: husky-ish floppy ears
        c.ellipse(cx-185*s, cy-130*s, 78*s, 130*s, ear_c, rot=0.55)
        c.ellipse(cx+185*s, cy-130*s, 78*s, 130*s, ear_c, rot=-0.55)
        c.ellipse(cx-175*s, cy-110*s, 42*s, 85*s, light, rot=0.55)
        c.ellipse(cx+175*s, cy-110*s, 42*s, 85*s, light, rot=-0.55)
    # head
    c.ellipse(cx, cy, 225*s, 205*s, fur)
    # forehead blaze
    c.ellipse(cx, cy-95*s, 95*s, 110*s, light, a=0.85)
    # muzzle
    c.ellipse(cx, cy+78*s, 128*s, 88*s, muzzle_c)
    # nose
    c.ellipse(cx, cy+38*s, 46*s, 30*s, nose_c)
    c.disc(cx-14*s, cy+30*s, 9*s, (255, 255, 255), a=0.85)
    # mouth: smile curves + tongue
    c.arc_pts(cx-52*s, cy+78*s, 52*s, 34*s, 15, 165, (120, 70, 60), w=6)
    c.arc_pts(cx+52*s, cy+78*s, 52*s, 34*s, 15, 165, (120, 70, 60), w=6)
    c.ellipse(cx, cy+118*s, 34*s, 46*s, (244, 130, 150))
    c.ellipse(cx, cy+128*s, 34*s, 34*s, (244, 130, 150))
    c.ellipse(cx, cy+96*s, 34*s, 16*s, (244, 130, 150))
    # eyes: huge and glossy
    eye(c, cx-102*s, cy-38*s, 52*s, iris)
    eye(c, cx+102*s, cy-38*s, 52*s, iris)
    # happy eye arcs above eyes
    c.arc_pts(cx-102*s, cy-52*s, 58*s, 40*s, 200, 340, fur, w=8)
    c.arc_pts(cx+102*s, cy-52*s, 58*s, 40*s, 200, 340, fur, w=8)
    # blush
    c.ellipse(cx-168*s, cy+42*s, 40*s, 24*s, (255, 150, 150), a=0.55)
    c.ellipse(cx+168*s, cy+42*s, 40*s, 24*s, (255, 150, 150), a=0.55)
    # whisker dots
    for dx in (-1, 1):
        for dy, ox in ((62, 78), (82, 88), (100, 76)):
            c.disc(cx+dx*ox*s, cy+dy*s, 3.5*s, (150, 110, 90), a=0.6)

def paws(c, cx, cy, s, fur, light):
    c.ellipse(cx-150*s, cy, 95*s, 62*s, fur)
    c.ellipse(cx+150*s, cy, 95*s, 62*s, fur)
    c.ellipse(cx-150*s, cy-14*s, 95*s, 42*s, light, a=0.9)
    c.ellipse(cx+150*s, cy-14*s, 95*s, 42*s, light, a=0.9)
    for dx in (-150, 150):
        for ox in (-42, 0, 42):
            c.disc(cx+(dx+ox)*s, cy+34*s, 7*s, (190, 140, 110), a=0.7)

def daisy(c, cx, cy, r):
    for k in range(8):
        t = k * math.pi / 4
        c.ellipse(cx + int(r*0.75*math.cos(t)), cy + int(r*0.75*math.sin(t)), r*0.42, r*0.42, (255, 255, 255))
    c.disc(cx, cy, int(r*0.42), (255, 205, 60))


def cand_b():  # SHIBA in a teacup, pastel pink
    c = C()
    c.radial(512, 430, (255, 228, 236), (243, 178, 198), 1.4)
    # floating hearts
    def heart(cx, cy, s, col, a=1.0):
        c.disc(cx-9*s, cy-4*s, 11*s, col, a)
        c.disc(cx+9*s, cy-4*s, 11*s, col, a)
        c.poly([(cx-19*s, cy-2*s), (cx+19*s, cy-2*s), (cx, cy+18*s)], col, a)
    for (x, y, s, a) in ((150, 200, 1.6, 0.9), (880, 180, 1.3, 0.85), (920, 420, 1.0, 0.7),
                         (110, 450, 1.1, 0.7), (830, 700, 1.4, 0.8), (170, 720, 1.0, 0.65),
                         (512, 130, 1.2, 0.8), (700, 90, 0.9, 0.6)):
        heart(x, y, s, (255, 120, 160), a)
    # steam curls
    for k, (sx, sy) in enumerate(((420, 250), (600, 240))):
        for i in range(40):
            t = i / 39
            x = sx + int(26 * math.sin(t * 5.2 + k))
            y = int(sy - t * 90)
            c.disc(x, y, 9, (255, 255, 255), a=0.35 * (1 - t*0.5))
    # teacup
    c.ellipse(512, 800, 330, 150, (255, 255, 255))
    c.ellipse(512, 790, 330, 140, (250, 245, 250))
    c.poly([(200, 780), (824, 780), (760, 940), (264, 940)], (255, 255, 255))
    c.ellipse(512, 780, 312, 60, (255, 220, 232))
    c.ellipse(512, 778, 300, 52, (244, 160, 180))
    # cup pattern: dots + band
    for x in range(280, 750, 52):
        c.disc(x, 860, 12, (255, 150, 180), a=0.9)
    c.ellipse(512, 940, 250, 26, (255, 220, 232))
    # handle
    c.ring(838, 840, 62, (255, 255, 255), w=20)
    c.ring(838, 840, 62, (240, 200, 210), w=6)
    # saucer
    c.ellipse(512, 968, 330, 40, (255, 255, 255))
    c.ellipse(512, 962, 330, 34, (250, 225, 232))
    # shiba peeking out: head + paws on rim
    face(c, 512, 500, 0.98, (240, 170, 110), (255, 238, 220), (255, 238, 220), (222, 148, 88), (80, 52, 34), ear="round")
    paws(c, 512, 790, 0.85, (240, 170, 110), (255, 238, 220))
    c.vignette(512, 512, 0.12)
    return c


CANDS = {"b": cand_b}

if __name__ == "__main__":
    os.makedirs("/output", exist_ok=True)
    c = cand_b()
    data = png_bytes(W, H, c.px)
    open("/output/entry.png", "wb").write(data)
    print("/output/entry.png", len(data), "bytes")
