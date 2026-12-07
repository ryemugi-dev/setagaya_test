"""文京区 有料版の「見本」（記事のスクショ用）を作る。点の表示は全区共通の新しい形（2026-12-06 決定）：
  数字＝4月1次の募集、色＝選んだ年度の判定（今と同じ）
使い方: python3 -I make_sample_bunkyo.py 公開中のindex.html 出力.html
- 園名・住所・リンク・注記は消し、数字はすべて乱数（実在の数字は残さない）。位置・エリア・種別・クラスの有無は実在のまま
- マス（通園圏）は公開中のページのものをそのまま使う
- 部品・地図は相対パス ../map/ で読む（テスト用リポジトリの GitHub Pages で動かすため）
"""
import collections, json, math, random, sys

src, out = sys.argv[1:3]
h = open(src, encoding="utf-8").read()
tag = '<script type="application/json" id="data">'
s0 = h.index(tag) + len(tag); e0 = h.index("</script>", s0)
D = json.loads(h[s0:e0])

# ---- 見本のデータ（build_site_bunkyo_paid.make_sample と同じ作り方） ----
rnd = random.Random(20261207)
D["dummy"] = D["sample"] = True
label = {"区立": "見本区立保育園", "公設委託": "見本保育園", "私立": "見本保育園", "小規模": "見本小規模保育",
         "事業所内保育": "見本事業所内保育", "家庭的保育": "見本家庭的保育室"}
cnt = collections.Counter()
def letters(i):
    o = ""; i += 1
    while i:
        i, r = divmod(i - 1, 26); o = chr(65 + r) + o
    return o
order = sorted(range(len(D["sites"])), key=lambda i: (D["areaOrder"].index(D["sites"][i]["a"]), D["sites"][i]["lat"] or 0))
for i in order:
    s = D["sites"][i]
    lab = label.get(s["t"], "見本保育園")
    s["n"] = lab + letters(cnt[lab]); cnt[lab] += 1
    s["addr"], s["web"], s["notes"], s["no"] = "", None, [], 999
    for yr in s["d"]:
        for a, c in enumerate(yr):
            if c is None: continue
            cap = rnd.choice([6, 9, 12, 15, 18, 20, 24])
            f = 0.5 + 0.5 * math.sin((s["lon"] or 139.75) * 220) * math.cos((s["lat"] or 35.72) * 260) if s["lat"] else 0.5
            if rnd.random() > 0.1 + 0.6 * f: vac = 0
            elif rnd.random() < 0.8: vac = rnd.randint(1, 2)
            else: vac = rnd.randint(3, 6)
            bosyu = rnd.choice([0, 1, 2, 3, 3, 4, 5, 6, 8, 10]) if a < 2 else rnd.choice([0, 0, 1, 2, 3, 5])
            q = rnd.random()
            idx = "定員割れ" if q < 0.3 else ("(1名)" if q < 0.4 else ("空きなし" if q < 0.45 else rnd.randint(20, 30)))
            jan = (rnd.randint(1, vac) if rnd.random() < 0.6 else 0) if vac else 0
            code = ("h" if jan else "f") if vac else "n"
            yr[a] = [bosyu, rnd.randint(0, 40), idx, cap, vac, rnd.randint(0, 5), jan, code]
D["pending"] = False
blob = json.dumps(D, ensure_ascii=False)
assert "保育ママ" not in blob
for s in D["sites"]:
    if s["t"] == "家庭的保育": assert s["lat"] is None and not s["addr"]

# ---- ページの書き換え ----
body = json.dumps(D, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
h = h[:s0] + body + h[e0:]
def rep(a, b, n=1):
    global h
    assert h.count(a) == n, (a[:60], h.count(a)); h = h.replace(a, b)
# 点の数字：4月1日の空き → 4月1次の募集（数字でないときは「－」）
rep('p["k"+y+a] = c ? c[7] + "-" + Math.min(c[4], 99) + (isFav(s) ? "-s" : "") : "";',
    'p["k"+y+a] = c ? c[7] + "-" + (typeof c[0] === "number" ? Math.min(c[0], 99) : "x") + (isFav(s) ? "-s" : "") : "";')
rep('var mm = /^([hfnxe])-(\\d+)(-s)?$/.exec(e.id); if (!mm || map.hasImage(e.id)) return;',
    'var mm = /^([hfnxe])-(\\d+|x)(-s)?$/.exec(e.id); if (!mm || map.hasImage(e.id)) return;')
rep('var d = DOT[mm[1]], n = mm[2], S = 30', 'var d = DOT[mm[1]], n = mm[2] === "x" ? "－" : mm[2], S = 30')
rep('box.appendChild(el("span", null, "数字＝4月1日の空き"));', 'box.appendChild(el("span", null, "数字＝4月1次の募集人数"));')
# 部品・地図は相対パス
h = h.replace('href="/map/', 'href="../map/').replace('src="/map/', 'src="../map/')
rep('new URL("/map/style/std.json", location.href)', 'new URL("../map/style/std.json", location.href)')
rep('new URL("/map/tiles/", location.href)', 'new URL("../map/tiles/", location.href)')
assert 'href="/map/' not in h and 'src="/map/' not in h and 'URL("/map/' not in h
# 見本の帯
h = h.replace("<title>", "<title>【見本】", 1)
rep('<div class="wrap">', '<div class="wrap">\n  <p style="margin:12px 0 0;padding:8px 12px;border-radius:8px;background:#fff4dc;color:#8a5a00;font-weight:700">'
    '見本です。園名と数字はすべて架空のものです（点の位置・エリアは実在の園のもの）。</p>')
open(out, "w", encoding="utf-8").write(h)
print(out, len(h) // 1024, "KB", "園", len(D["sites"]))
