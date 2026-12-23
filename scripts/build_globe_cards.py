#!/usr/bin/env python3
"""오작교 카드 지구본을 도시마다 미리 그려 assets/globe/ 에 저장한다.

앱(ojakgyo-ios)의 DistanceGlobeView·OrthographicGlobe·DistanceGlobeZoom 수식과 색을 그대로 옮긴 것.
land 데이터는 앱 Resources/globe-land-50m.txt (Natural Earth 50m, public domain) + 독도 수동 링.

  python3 scripts/build_globe_cards.py --land <ojakgyo-ios>/Ojakgyo/Resources/globe-land-50m.txt [--out DIR]
"""
import argparse
import json
import math
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, PathPatch
from matplotlib.path import Path as MPath
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
HOME_JS = ROOT / "assets" / "home.js"
OUT = ROOT / "assets" / "globe"

EARTH_KM = 6371.0088
ASPECT = 252.0 / 150.0
REF_W = 400.0  # 앱 카드 최대 폭(pt). 핀·선 굵기는 이 폭 기준 비율로 옮긴다
IMG_W, IMG_H = 756, 450  # 3x of 252x150

SPAN_RATIO, COAST_CORE, MIN_KM, MAX_KM = 0.7, 0.6, 300.0, 4000.0
HALO_RATIO, HALO_STOP, HALO_COLOR, HALO_OPACITY = 1 / 0.88, 0.88, (0x7F, 0xB2, 0xFF), 0.38
OCEAN_CENTER, OCEAN_RADIUS, OCEAN_MID_STOP = (0.4, 0.34), 0.72, 0.7
OCEAN = [(0, (0x3E, 0x78, 0xB5)), (OCEAN_MID_STOP, (0x24, 0x54, 0x85)), (1, (0x17, 0x3B, 0x63))]
LAND, LAND_SHADOW, LAND_SHADOW_OPACITY = (0xE4, 0xDF, 0xD2), (0x00, 0x08, 0x14), 0.13
SHADE_CENTER, SHADE_RADIUS, SHADE_STOP, SHADE_OPACITY = (0.4, 0.32), 0.7, 0.6, 0.35
ROUTE_STEPS, ROUTE_WIDTH, ROUTE_DASH = 64, 1.6, (3, 4)
PIN = 34.0
LABEL_GAP = 4.0
LABEL_H = 20.0
# 13pt bold 이름표 폭(글자 + 좌우 8pt). Korean glyph = 1em
LABEL_W = {"jiknyeo": 13 * 2 + 16, "gyeonu": 13 * 2 + 16, "couple": 13 * 4 + 4 + 16}

SEOUL = (37.5665, 126.978)

MANUAL_RINGS = [
    [(37.2422, 131.8676), (37.2420, 131.8705), (37.2410, 131.8716), (37.2398, 131.8707), (37.2397, 131.8682), (37.2407, 131.8671)],
    [(37.2442, 131.8636), (37.2440, 131.8662), (37.2428, 131.8670), (37.2414, 131.8660), (37.2413, 131.8635), (37.2426, 131.8626)],
]


def densified(ring, step=2.0):
    out = []
    n = len(ring)
    for i, (la, lo) in enumerate(ring):
        la2, lo2 = ring[(i + 1) % n]
        span = max(abs(la2 - la), abs(lo2 - lo))
        steps = max(1, math.ceil(span / step))
        for s in range(steps):
            t = s / steps
            out.append((la + (la2 - la) * t, lo + (lo2 - lo) * t))
    return out


def load_rings(path):
    rings = []
    for line in Path(path).read_text().splitlines():
        if line.startswith("#"):
            continue
        v = [int(x) for x in line.split()]
        if len(v) < 6 or len(v) % 2:
            continue
        rings.append(densified([(v[i + 1] / 100.0, v[i] / 100.0) for i in range(0, len(v), 2)]))
    return rings + [list(r) for r in MANUAL_RINGS]


def norm_lon(d):
    d = math.fmod(d, 360)
    if d > 180:
        d -= 360
    if d < -180:
        d += 360
    return d


def midpoint(a, b):
    la1, la2, lo1 = map(math.radians, (a[0], b[0], a[1]))
    dl = math.radians(b[1] - a[1])
    bx, by = math.cos(la2) * math.cos(dl), math.cos(la2) * math.sin(dl)
    lat = math.atan2(math.sin(la1) + math.sin(la2), math.hypot(math.cos(la1) + bx, by))
    lon = lo1 + math.atan2(by, math.cos(la1) + bx)
    return (math.degrees(lat), norm_lon(math.degrees(lon)))


def distance_km(a, b):
    la1, la2 = math.radians(a[0]), math.radians(b[0])
    dl = math.radians(b[1] - a[1])
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_KM * math.asin(min(1, math.sqrt(h)))


class Globe:
    def __init__(self, center):
        self.lat0 = math.radians(center[0])
        self.lon0 = center[1]

    def vec(self, lat, lon):
        """(x, y, z) arrays for degrees arrays, y already flipped for screen"""
        la = np.radians(lat)
        dl = np.radians(np.asarray(lon) - self.lon0)
        y = math.cos(self.lat0) * np.sin(la) - math.sin(self.lat0) * np.cos(la) * np.cos(dl)
        z = math.sin(self.lat0) * np.sin(la) + math.cos(self.lat0) * np.cos(la) * np.cos(dl)
        return np.cos(la) * np.sin(dl), -y, z

    def project(self, p):
        x, y, z = (float(a) for a in self.vec(np.array([p[0]]), np.array([p[1]])))
        if z >= 0:
            return (x, y), True
        n = max(math.hypot(x, y), 2.2e-16)
        return (x / n, y / n), False

    def visible_outline(self, ring, arc_step=5.0):
        arr = np.array(ring)
        xs, ys, zs = self.vec(arr[:, 0], arr[:, 1])
        if not (zs >= 0).any():
            return []
        n = len(ring)
        out = []
        for i in range(n):
            j = (i + 1) % n
            cz, nz = zs[i], zs[j]
            if cz >= 0:
                out.append((xs[i], ys[i], False))
            if (cz >= 0) != (nz >= 0):
                t = cz / (cz - nz)
                x = xs[i] + (xs[j] - xs[i]) * t
                y = ys[i] + (ys[j] - ys[i]) * t
                ln = max(math.hypot(x, y), 2.2e-16)
                out.append((x / ln, y / ln, cz >= 0))
        res = []
        for i, (x, y, ex) in enumerate(out):
            res.append((x, y))
            if not ex:
                continue
            ex2, ey2, _ = out[(i + 1) % len(out)]
            start = math.atan2(y, x)
            delta = math.atan2(ey2, ex2) - start
            if delta > math.pi:
                delta -= 2 * math.pi
            if delta < -math.pi:
                delta += 2 * math.pi
            steps = math.ceil(abs(delta) / math.radians(arc_step))
            for s in range(1, steps):
                a = start + delta * s / steps
                res.append((math.cos(a), math.sin(a)))
        return res


def render_radius(a, b, size):
    g = Globe(midpoint(a, b))
    pa, _ = g.project(a)
    pb, _ = g.project(b)
    by_w = size[0] * SPAN_RATIO / abs(pa[0] - pb[0]) if pa[0] != pb[0] else math.inf
    by_h = size[1] * SPAN_RATIO / abs(pa[1] - pb[1]) if pa[1] != pb[1] else math.inf
    return min(by_w, by_h)


def radius_for_width_km(km, width):
    return width / (2 * math.sin(min(km / (2 * EARTH_KM), math.pi / 2)))


def min_box_scale(s, e, core):
    dx, dy = e[0] - s[0], e[1] - s[1]

    def scale(t):
        return max(abs(s[0] + dx * t) / core[0], abs(s[1] + dy * t) / core[1])

    r = min(scale(0), scale(1))

    def consider(t):
        nonlocal r
        if 0 < t < 1:
            r = min(r, scale(t))

    if dx:
        consider(-s[0] / dx)
    if dy:
        consider(-s[1] / dy)
    along, across = dx / core[0], dy / core[1]
    if along != across:
        consider((s[1] / core[1] - s[0] / core[0]) / (along - across))
    if along != -across:
        consider((-s[1] / core[1] - s[0] / core[0]) / (along + across))
    return r


def core_entry_radius(globe, core, rings, stop_at):
    best = 0.0
    for ring in rings:
        arr = np.array(ring)
        xs, ys, zs = globe.vec(arr[:, 0], arr[:, 1])
        pts = list(zip(xs, ys))
        vis = zs >= 0
        for i in range(len(ring)):
            p = i - 1
            if vis[i] and vis[p]:
                sc = min_box_scale(pts[p], pts[i], core)
                best = max(best, 1 / sc) if sc > 0 else math.inf
                if best >= stop_at:
                    return best
    return best


def zoom_radius_per_width(me, partner, rings):
    size = (ASPECT, 1.0)
    pair = render_radius(me, partner, size)
    start = min(pair, radius_for_width_km(MIN_KM, size[0]))
    core = (size[0] * COAST_CORE / 2, size[1] * COAST_CORE / 2)
    coast = core_entry_radius(Globe(midpoint(me, partner)), core, rings, start)
    if not coast < start:
        return start / ASPECT
    cap = radius_for_width_km(MAX_KM, size[0])
    return min(start, max(coast, cap)) / ASPECT


def great_circle(a, b, steps):
    def unit(p):
        la, lo = math.radians(p[0]), math.radians(p[1])
        return (math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))

    ua, ub = unit(a), unit(b)
    dot = min(1, max(-1, sum(x * y for x, y in zip(ua, ub))))
    ang = math.acos(dot)
    if ang <= 1e-9:
        return [a, b]
    out = []
    for i in range(steps + 1):
        t = i / steps
        wa, wb = math.sin((1 - t) * ang) / math.sin(ang), math.sin(t * ang) / math.sin(ang)
        x, y, z = (wa * ua[k] + wb * ub[k] for k in range(3))
        out.append((math.degrees(math.atan2(z, math.hypot(x, y))), math.degrees(math.atan2(y, x))))
    return out


def label_side(center, kind, obstacles, bounds):
    lw, lh = LABEL_W[kind], LABEL_H
    ax, ay = center[0] - PIN / 2, center[1] - PIN / 2

    def frame(side):
        if side == "below":
            return (ax + PIN / 2 - lw / 2, ay + PIN + LABEL_GAP, lw, lh)
        if side == "leading":
            return (ax - LABEL_GAP - lw, ay + PIN / 2 - lh / 2, lw, lh)
        return (ax + PIN + LABEL_GAP, ay + PIN / 2 - lh / 2, lw, lh)

    def inside(f):
        return f[0] >= bounds[0] and f[1] >= bounds[1] and f[0] + f[2] <= bounds[2] and f[1] + f[3] <= bounds[3]

    def hits(f, o):
        return f[0] < o[0] + o[2] and o[0] < f[0] + f[2] and f[1] < o[1] + o[3] and o[1] < f[1] + f[3]

    for side in ("below", "leading", "trailing"):
        f = frame(side)
        if inside(f) and not any(hits(f, o) for o in obstacles):
            return side
    return "below" if inside(frame("below")) else "leading"


def gradient(d, stops):
    """d: normalized distance array -> RGB float array, clamped"""
    d = np.clip(d, 0, 1)
    out = np.zeros(d.shape + (3,))
    for (s0, c0), (s1, c1) in zip(stops, stops[1:]):
        m = (d >= s0) & (d <= s1)
        t = ((d - s0) / (s1 - s0))[m][:, None]
        out[m] = np.array(c0) * (1 - t) + np.array(c1) * t
    return out


def mask_of(draw, ss=2):
    fig = plt.figure(figsize=(IMG_W * ss / 100, IMG_H * ss / 100), dpi=100, facecolor="none")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, IMG_W)
    ax.set_ylim(IMG_H, 0)
    ax.axis("off")
    draw(ax)
    fig.canvas.draw()
    a = np.asarray(fig.canvas.buffer_rgba())[:, :, 3].astype(float) / 255
    plt.close(fig)
    img = Image.fromarray((a * 255).astype(np.uint8)).resize((IMG_W, IMG_H), Image.LANCZOS)
    return np.clip(np.asarray(img).astype(float) / 255, 0, 1)


def render(city, rings, k, out_dir):
    me, partner = SEOUL, (city["lat"], city["lon"])
    mid = midpoint(me, partner)
    g = Globe(mid)
    R = IMG_W * zoom_radius_per_width(me, partner, rings)
    cx, cy = IMG_W / 2, IMG_H / 2
    s = IMG_W / REF_W

    def screen(p):
        return (cx + p[0] * R, cy + p[1] * R)

    mp, mvis = g.project(me)
    pp, pvis = g.project(partner)
    ref = REF_W / IMG_W
    my_ref = tuple(c * ref for c in screen(mp))
    pa_ref = tuple(c * ref for c in screen(pp))
    overlap = mvis and pvis and math.hypot(my_ref[0] - pa_ref[0], my_ref[1] - pa_ref[1]) < PIN
    merged = distance_km(me, partner) < 10 or overlap

    yy, xx = np.mgrid[0:IMG_H, 0:IMG_W].astype(float)
    canvas = np.zeros((IMG_H, IMG_W, 3))

    hr = R * HALO_RATIO
    dh = np.hypot(xx - cx, yy - cy) / hr
    alpha = np.where(dh <= HALO_STOP, HALO_OPACITY, HALO_OPACITY * np.clip((1 - dh) / (1 - HALO_STOP), 0, 1))[:, :, None]
    canvas = canvas * (1 - alpha) + np.array(HALO_COLOR) * alpha

    box_l, box_t = cx - R, cy - R
    disc = mask_of(lambda ax: ax.add_patch(Circle((cx, cy), R, fc="k", ec="none")))[:, :, None]
    od = np.hypot(xx - (box_l + OCEAN_CENTER[0] * 2 * R), yy - (box_t + OCEAN_CENTER[1] * 2 * R)) / (2 * R * OCEAN_RADIUS)
    canvas = canvas * (1 - disc) + gradient(od, OCEAN) * disc

    verts, codes = [], []
    for ring in rings:
        out = g.visible_outline(ring)
        if not out:
            continue
        pts = [screen(p) for p in out]
        verts += pts + [pts[0]]
        codes += [MPath.MOVETO] + [MPath.LINETO] * (len(pts) - 1) + [MPath.CLOSEPOLY]
    land = mask_of(lambda ax: ax.add_patch(PathPatch(MPath(verts, codes), fc="k", ec="none", lw=0))) [:, :, None] * disc
    land_color = np.array(LAND) * (1 - LAND_SHADOW_OPACITY) + np.array(LAND_SHADOW) * LAND_SHADOW_OPACITY
    canvas = canvas * (1 - land) + land_color * land

    sd = np.hypot(xx - (box_l + SHADE_CENTER[0] * 2 * R), yy - (box_t + SHADE_CENTER[1] * 2 * R)) / (2 * R * SHADE_RADIUS)
    shade = (SHADE_OPACITY * np.clip((sd - SHADE_STOP) / (1 - SHADE_STOP), 0, 1))[:, :, None] * disc
    canvas = canvas * (1 - shade)

    if not merged:
        segs, cur = [], []
        for p in great_circle(me, partner, ROUTE_STEPS):
            pr, vis = g.project(p)
            if not vis:
                if len(cur) > 1:
                    segs.append(cur)
                cur = []
                continue
            cur.append(screen(pr))
        if len(cur) > 1:
            segs.append(cur)

        def draw_route(ax):
            for sg in segs:
                a = np.array(sg)
                ax.plot(a[:, 0], a[:, 1], color="k", lw=ROUTE_WIDTH * s * 2 * 0.72, dashes=(ROUTE_DASH[0] / ROUTE_WIDTH, ROUTE_DASH[1] / ROUTE_WIDTH), dash_capstyle="round", solid_capstyle="round")

        route = mask_of(draw_route)[:, :, None]
        canvas = canvas * (1 - route) + 255 * route

    img = Image.fromarray(np.clip(canvas + 0.5, 0, 255).astype(np.uint8))
    img.save(out_dir / f"{city['id']}.webp", "WEBP", quality=k, method=6)

    h_ref = REF_W / ASPECT
    pins = []
    bounds = (0, 0, REF_W, h_ref)

    def pin_info(kind, p, other):
        pr, vis = g.project(p)
        if not vis:
            return None
        pt = tuple(c * ref for c in screen(pr))
        obs = [(other[0] - PIN / 2, other[1] - PIN / 2, PIN, PIN)] if other else []
        return {
            "kind": kind,
            "x": round(pt[0] / REF_W * 100, 3),
            "y": round(pt[1] / h_ref * 100, 3),
            "side": label_side(pt, kind, obs, bounds),
        }

    if merged:
        pins.append(pin_info("couple", mid, None))
    else:
        pins.append(pin_info("gyeonu", partner, my_ref))
        pins.append(pin_info("jiknyeo", me, pa_ref))
    pins = [p for p in pins if p]
    return {"merged": merged, "pins": pins, "radius": round(R / IMG_W, 4)}


def parse_cities():
    text = HOME_JS.read_text()
    out = []
    for m in re.finditer(r"\{ id: '(\w+)', name: '([^']+)'.*?lat: (-?[\d.]+), lon: (-?[\d.]+)", text):
        out.append({"id": m.group(1), "name": m.group(2), "lat": float(m.group(3)), "lon": float(m.group(4))})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--land", required=True)
    ap.add_argument("--quality", type=int, default=90)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--only")
    a = ap.parse_args()
    out = a.out
    out.mkdir(parents=True, exist_ok=True)
    rings = load_rings(a.land)
    meta = {}
    for c in parse_cities():
        if a.only and c["id"] != a.only:
            continue
        meta[c["id"]] = render(c, rings, a.quality, out)
        print(c["id"], meta[c["id"]], (out / f"{c['id']}.webp").stat().st_size // 1024, "KB")
    if not a.only:
        (out / "cards.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
