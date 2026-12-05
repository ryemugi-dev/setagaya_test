"""世田谷区：水面（多摩川など）の上にあるマスを調べる（GitHub Actions から実行）。
使い方: python3 scripts/water_cells_setagaya.py data/setagaya_geo.json map/tiles data/setagaya_水面のマス.json
出力: 水面の上のマスの中心の並び、水面の形（確認用・間引き済み）、マスの数
"""
import json, sys
from shapely.geometry import mapping
import zone_grid

geo, tiles, out = sys.argv[1:4]
ring = json.load(open(geo, encoding="utf-8"))["outer"]
xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
bbox = (min(xs) - 0.01, min(ys) - 0.01, max(xs) + 0.01, max(ys) + 0.01)
water = zone_grid.load_water(tiles, bbox)
dry, meta, wet = zone_grid.make_cells(ring, [], water)
all_cells, _, _ = zone_grid.make_cells(ring, [], None)
dry_set = {(c[0], c[1]) for c in dry}
wet_cells = [[c[0], c[1]] for c in all_cells if (c[0], c[1]) not in dry_set]
shape = None
if water is not None:
    shape = mapping(water.context.simplify(0.00005))
json.dump({"マスの数_全部": len(all_cells), "マスの数_水面": wet, "水面のマス": wet_cells,
           "マスの大きさ": meta, "水面の形": shape},
          open(out, "w", encoding="utf-8"), ensure_ascii=False)
print(f"マス {len(all_cells)} のうち水面の上 {wet}")
