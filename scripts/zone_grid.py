"""通園圏のマスを作る（全区共通の部品）。2026-12-04 決定：マス250m四方、半径800m（マスの色もタップも同じ）。

  cells = make_cells(ward_ring, sites, water)   # [[中心の経度, 中心の緯度, [半径内の園の番号...]], ...]
  - ward_ring：区境 [[経度, 緯度], ...]。中心がこの中にあるマスだけ作る
  - sites：{"lon","lat"} を持つ園の並び（地図に出さない園は lat が None）
  - water：水域の多角形（load_water の戻り値）。中心が水面の上にあるマス（荒川など）は作らない
水域は、サイトに置いている地理院の最適化ベクトルタイル（map/tiles）の「WA（水域）」から読む。
"""
import glob
import math
import os

import mapbox_vector_tile
from shapely.geometry import Point, shape
from shapely.prepared import prep
from shapely.ops import unary_union

CELL_M = 250
RADIUS_M = 800
WATER_Z = 14
MIN_WATER_M2 = 200_000   # これより小さい水面（公園の池、神田川など）は無視する


def meters(lat0):
    return 111320 * math.cos(math.radians(lat0)), 110950


def inside(x, y, ring):
    c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def _tile_lonlat(z, x, y, px, py, extent):
    n = 2 ** z
    lon = (x + px / extent) / n * 360 - 180
    yy = y + 1 - py / extent   # タイルの座標は下が0（y上向き）
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * yy / n))))
    return lon, lat


def load_water(tiles_dir, bbox):
    """bbox=(西, 南, 東, 北) にかかる z14 のタイルから水域をまとめて返す（prepared geometry）"""
    w, s, e, n = bbox
    N = 2 ** WATER_Z
    tx0, tx1 = int((w + 180) / 360 * N), int((e + 180) / 360 * N)
    def ty(lat):
        r = math.radians(lat)
        return int((1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * N)
    ty0, ty1 = ty(n), ty(s)
    polys = []
    for x in range(tx0, tx1 + 1):
        for y in range(ty0, ty1 + 1):
            p = os.path.join(tiles_dir, str(WATER_Z), str(x), f"{y}.pbf")
            if not os.path.exists(p):
                continue
            t = mapbox_vector_tile.decode(open(p, "rb").read())
            if "WA" not in t:
                continue
            ext = t["WA"].get("extent", 4096)
            for f in t["WA"]["features"]:
                g = f["geometry"]
                def conv(c):
                    if isinstance(c[0], (int, float)):
                        return _tile_lonlat(WATER_Z, x, y, c[0], c[1], ext)
                    return [conv(i) for i in c]
                if g["type"] in ("Polygon", "MultiPolygon"):
                    try:
                        geo = shape({"type": g["type"], "coordinates": conv(g["coordinates"])}).buffer(0)
                    except Exception:
                        continue
                    polys.append(geo)
    if not polys:
        return None
    u = unary_union(polys)   # タイルの境で切れた水面をつなげてから、大きさで選ぶ
    parts = list(getattr(u, "geoms", [u]))
    mx, my = meters((s + n) / 2)
    big = [g for g in parts if g.area * mx * my >= MIN_WATER_M2]   # 大きな川だけ（池・細い川は除かない）
    return prep(unary_union(big)) if big else None


def make_cells(ward_ring, sites, water=None, cell_m=CELL_M, radius_m=RADIUS_M):
    xs = [p[0] for p in ward_ring]; ys = [p[1] for p in ward_ring]
    mx, my = meters((min(ys) + max(ys)) / 2)
    dlon, dlat = cell_m / mx, cell_m / my
    idx = [i for i, s in enumerate(sites) if s.get("lat") is not None]
    cells, wet = [], 0
    j = 0
    while min(ys) + (j + 0.5) * dlat < max(ys):
        cy = min(ys) + (j + 0.5) * dlat
        i = 0
        while min(xs) + (i + 0.5) * dlon < max(xs):
            cx = min(xs) + (i + 0.5) * dlon
            if inside(cx, cy, ward_ring):
                if water is not None and water.contains(Point(cx, cy)):
                    wet += 1
                else:
                    near = [k for k in idx if ((sites[k]["lon"] - cx) * mx) ** 2 + ((sites[k]["lat"] - cy) * my) ** 2 <= radius_m ** 2]
                    cells.append([round(cx, 6), round(cy, 6), near])
            i += 1
        j += 1
    return cells, {"dlon": round(dlon, 7), "dlat": round(dlat, 7)}, wet
