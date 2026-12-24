"""「神商品あげてけ」型のショート（2026-11-16〜）.

伸びている商品紹介ショートの型：暗い背景（商品写真をぼかしたもの）に大きな「第N位」、商品写真、
掲示板の書き込み風の吹き出しを2〜3個。6位から1位まで数えていく。

前の日に商品を決めて（prepare）、副業 Muse に★5のレビューを読んで言い換えた良い点を書いてもらい
（tools/agete_muse.py がこのPCで依頼と取り込みをする）、次の日の朝の更新で動画にする（topic）。
レビューが届いていない商品は、レビューの点数・件数・値段だけの吹き出しにする。
吹き出しの言葉は、実際のレビューの意味を変えずに言い換えたもの（作り話は入れない）。
"""
import datetime as dt
import json
import random
from pathlib import Path

DIR = Path(__file__).resolve().parent / "data" / "agete"
N = 7  # 第7位から第1位まで（11/29 伸びている型に合わせて7商品）
CAND = 9  # Muse に口コミを頼む候補の数。口コミが取れた商品だけ動画に出す（11/18 黒さま「口コミがない商品は除外」）
MIN_ITEMS = 5  # 口コミが取れた商品がこれより少ない日は、あげてけをやめて曜日のテーマにする
BUBBLE_COLORS = [(230, 40, 60), (40, 170, 70), (40, 90, 220)]
MAX_SEC = 60  # 動画全体の長さの上限。超える日は下の順位から吹き出しを減らす（1商品1つまで）
TEMPO = 1.25  # 口コミも声で読むので、声を少し速める（11/29 黒さま「無音になるより読んだ方がいい」）
# 2本目・3本目もあげてけ型に（11/29 黒さま「組み込んで」）。2本目は日替わりで budget／monster、3本目は furu
EXTRA = 9  # 枠ごとに Muse に口コミを頼む候補の数


def slot2(day):
    return "budget" if dt.date.fromisoformat(day).toordinal() % 2 == 0 else "monster"


# 3本目の枠：12/31 まではふるさと納税。1/1 から冬の売れ筋、1/25〜2/14 はバレンタイン（12/24 黒さま）
SEASON_WORDS = {
    "winter": ("布団", "敷きパッド", "加湿器", "電気毛布", "ヒーター", "湯たんぽ", "暖房", "あったか", "裏起毛", "保湿", "ハンドクリーム", "リップ",
               "ネックウォーマー", "こたつ", "毛布", "発熱", "防寒", "手袋", "乾燥", "ブランケット", "ルームシューズ"),
    "valentine": ("バレンタイン", "チョコ"),
}
# 冬の枠の値段（12/24 黒さま）：小物は3000〜5000円、暖を取る布団・暖房などは1〜2万円。どちらも人気のもの
WINTER_BIG = ("布団", "ふとん", "毛布", "電気毛布", "こたつ", "ヒーター", "暖房", "敷きパッド", "敷パッド", "加湿器")
WINTER_SMALL_PRICE = (3000, 5000)
WINTER_BIG_PRICE = (10000, 20000)


def winter_price_ok(it):
    p, name = it.get("price", 0), it.get("name", "")
    lo, hi = WINTER_BIG_PRICE if any(w in name for w in WINTER_BIG) else WINTER_SMALL_PRICE
    return lo <= p <= hi


def slot3(day):
    d = day[5:]
    if day < "2027-01-01" or d >= "03-01":  # 3月からは未定（花粉・新生活は別に決める）。それまではふるさと納税
        return "furu"
    if "01-25" <= d <= "02-14":
        return "valentine"
    return "winter"


def man(n):
    """レビュー件数を見出し用に丸める（23,456 → 2万、3,456 → 3000）."""
    if n >= 10000:
        return f"{n // 10000}万"
    if n >= 1000:
        return f"{n // 1000 * 1000}"
    return f"{n // 100 * 100}" if n >= 100 else ""  # 100件未満は件数を出さない


HEAD = {  # 見出し（上の赤い1行、下の大きな2行）
    "main": ("楽天で買ってよかった", "神商品\nあげてけ"),
    "fuku": ("楽天で買ってよかった", "福袋\nあげてけ"),
    "budget": ("楽天でレビュー{rv}件超え", "1000円台の\n神商品{n}選"),
    "monster": ("楽天でレビュー{rv}件超え", "怪物級の\n神商品{n}選"),
    "furu": ("ふるさと納税で", "得しかない\n返礼品{n}選"),
    "winter": ("楽天でレビュー{rv}件超え", "冬の神アイテム\n{n}選"),
    "valentine": ("楽天でレビュー{rv}件超え", "バレンタイン\nチョコ{n}選"),
}

# ふるさと納税の見出しは日ごとに替える（同じ題名の回は 12/9〜13 に0〜27回。研究メモ I7）
FURU_HEAD = [
    ("ふるさと納税で", "得しかない\n返礼品{n}選"),
    ("寄付{lo}円から", "ふるさと納税\n神返礼品{n}選"),
    ("楽天ふるさと納税", "今いちばん\n選ばれてる{n}選"),
    ("ふるさと納税", "迷ったら\nこの{n}品"),
    ("ふるさと納税", "リピ確定の\n返礼品{n}選"),
    ("レビュー{rv}件超え", "ふるさと納税\n鉄板{n}選"),
]
FURU_LAST = [  # 12/26〜31：2026年分は12/31まで（研究メモ J6）
    ("年内に間に合う", "ふるさと納税\n駆け込み{n}選"),
    ("最後の駆け込み", "ふるさと納税\n返礼品{n}選"),
]
FURU_NEW = [  # 1/1〜：新しい年の分のはじまり
    ("{y}年分スタート", "ふるさと納税\n最初の{n}選"),
    ("今年の1発目は", "ふるさと納税\n鉄板{n}選"),
]


def furu_head(day):
    d = dt.date.fromisoformat(day)
    md = day[5:]
    heads = FURU_LAST if "12-26" <= md <= "12-31" else FURU_NEW if md <= "01-15" else FURU_HEAD
    return heads[d.toordinal() % len(heads)]


def read_sec(txt):
    """吹き出し1つを読み終える時間（11/19 黒さま「読む時間がないぐらい早すぎる」）."""
    return max(2.5, len(txt) * 0.15 + 1.0)


def item_page(it):
    """アフィリエイトでない商品ページ（Muse がレビューを読みに行く入口）."""
    shop, _, iid = it["code"].partition(":")
    return f"https://item.rakuten.co.jp/{shop}/{iid}/"


HOOK = ("復興支援", "先行予約", "2027年発送", "2027出荷", "お正月", "おせち", "年内配送", "年内発送", "シャインマスカット", "新米")


def _pick(pool, used, n):
    from itemfilter import similar
    picks = []
    for it in pool:
        if it["code"] in used or any(similar(it, o) for o in picks):
            continue
        picks.append(it)
        if len(picks) == n:
            break
    return picks


def prepare_extra(day, budget, fcats, results=None, base_url=""):
    """2本目（1000円台／レビューの多い怪物級）と3本目（ふるさと納税）の候補を data/agete/<day>.json に足す.

    items に group を付ける（無いものは main）。Muse には全部まとめて口コミを頼む（tools/agete_muse.py）。"""
    from itemfilter import excluded
    DIR.mkdir(parents=True, exist_ok=True)
    path = DIR / f"{day}.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"day": day, "items": []}
    have = {x.get("group", "main") for x in data["items"]}
    used = {x["code"] for x in data["items"]}
    days = [p for p in sorted(DIR.glob("20*.json")) if not p.stem.endswith("reviews") and p != path]
    for p in days[-14:]:  # 2週間は同じ商品を出さない（口コミのファイルを数えると1週間分しか見ず、8日ごとに同じ顔ぶれが出ていた）
        used |= {x["code"] for x in json.loads(p.read_text(encoding="utf-8")).get("items", [])}

    def ok(it):
        return it.get("image") and (it.get("rating") or 0) >= 4.2 and not excluded(it)

    added = False
    g = slot2(day)
    if g not in have:
        if g == "budget":
            pool = [it for it in (budget or []) if 1000 <= it.get("price", 0) < 2000 and it.get("reviews", 0) >= 300 and ok(it)]
        else:
            pool = [it for it in (budget or []) if it.get("reviews", 0) >= 3000 and ok(it)]
        pool.sort(key=lambda x: -x.get("reviews", 0))
        picks = _pick(pool, used, EXTRA)
        if len(picks) >= MIN_ITEMS:
            data["items"] += [{**it, "group": g, "page": item_page(it)} for it in picks]
            used |= {x["code"] for x in picks}
            added = True
    g3 = slot3(day)
    if g3 != "furu" and g3 not in have:  # 冬の売れ筋・バレンタイン：全ジャンルのランキングから名前で拾う
        words = SEASON_WORDS[g3]
        seen, pool = set(), []
        extra = []
        # サイトのランキング（各ジャンル30件）だけでは足りないので、もっと深く取る
        # バレンタイン：スイーツ。冬：総合・寝具インテリア・家電・美容の2〜4ページ目（値段で絞ると1ページ目だけでは6件だった）
        want = [(551167, p) for p in (1, 2)] if g3 == "valentine" else \
            [(None, p) for p in (1, 2, 3)] + [(gid, p) for gid in (100804, 562637, 100939) for p in (2, 3, 4)]
        if base_url:
            from build import fetch_ranking
            import time
            for gid, page in want:
                time.sleep(1.1)  # 楽天APIは1秒に1回まで
                try:
                    extra += fetch_ranking(gid, base_url, page=page)
                except Exception as ex:  # noqa: BLE001
                    print(f"[agete] {g3} ジャンル{gid} {page}ページ目: 取得失敗 {ex}")
        for it in extra + [x for lst in (results or {}).values() for x in lst] + list(budget or []):
            if it["code"] in seen:
                continue
            seen.add(it["code"])
            if it.get("reviews", 0) >= 100 and ok(it) and any(w in it.get("name", "") for w in words):
                if g3 == "winter" and not winter_price_ok(it):
                    continue
                pool.append(it)
        pool.sort(key=lambda x: -x.get("reviews", 0))
        picks = _pick(pool, used, EXTRA)
        if len(picks) >= MIN_ITEMS:
            data["items"] += [{**it, "group": g3, "page": item_page(it)} for it in picks]
            added = True
        else:
            print(f"[agete] {g3} の候補が{len(picks)}件で足りない")
    if g3 == "furu" and "furu" not in have and fcats:
        pool = [it for c in fcats for it in c.get("items", []) if it.get("reviews", 0) >= 50 and ok(it)]
        pool.sort(key=lambda x: -x.get("reviews", 0))
        picks = _pick(pool, used, EXTRA)
        hot = [it for it in picks if any(w in it.get("name", "") for w in HOOK)]
        if hot:  # 時期の話題がある品を先頭に（12/4 復興支援の米・12/8 先行予約のシャインマスカットが当たり）
            picks = [hot[0]] + [it for it in picks if it is not hot[0]]
        if len(picks) >= MIN_ITEMS:
            data["items"] += [{**it, "group": "furu", "page": item_page(it)} for it in picks]
            added = True
    if added:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    return data


def prepare(results, day, base_url):
    """day（明日）の「あげてけ」の商品を、今日のランキングから選んで data/agete/<day>.json に置く."""
    from itemfilter import excluded, similar
    DIR.mkdir(parents=True, exist_ok=True)
    path = DIR / f"{day}.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    if old and any(x.get("group", "main") == "main" for x in old["items"]):
        return old
    used = {x["code"] for x in old["items"]} if old else set()
    for p in sorted(DIR.glob("20*.json"))[-14:]:  # 2週間は同じ商品を出さない
        if not p.stem.endswith("reviews"):
            used |= {x["code"] for x in json.loads(p.read_text(encoding="utf-8")).get("items", [])}
    fuku = False
    try:
        from shorts import fuku_ok, fuku_season, search_items
        fuku = fuku_season(day) == "daily"  # 12/1〜1/3 は「買ってよかった福袋」版
    except Exception:  # noqa: BLE001
        pass
    if fuku:
        src = {"fuku": [it for w in ("福袋 2027", "福袋 2027 コスメ", "福袋 2027 食品", "福袋 2027 雑貨")
                        for it in search_items(w, base_url, 1000, 20000) if fuku_ok(it)]}
        results = src
    pool = [it for items in (results or {}).values() for it in items
            if it.get("reviews", 0) >= (20 if fuku else 100) and (it.get("rating") or 0) >= 4.3 and 800 <= it.get("price", 0) <= (20000 if fuku else 8000)
            and it.get("image") and not excluded(it) and it["code"] not in used]
    pool.sort(key=lambda x: (-x["reviews"]))
    picks = []
    for it in pool:
        if any(similar(it, o) for o in picks):
            continue
        picks.append(it)
        if len(picks) == CAND:
            break
    if len(picks) < N:
        return None
    data = {"day": day, "fuku": fuku, "items": [{**it, "page": item_page(it)} for it in picks] + (old["items"] if old else [])}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    return data


def topic(cfg, day, group="main"):
    """今日の「あげてけ」の回（前の日に準備した商品で）。作れないときは None."""
    from shorts import latest, short_name
    path = DIR / f"{day}.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    rv_path = DIR / f"{day}_reviews.json"
    reviews = json.loads(rv_path.read_text(encoding="utf-8")) if rv_path.exists() else {}
    def voices(it):
        return [s.strip() for s in reviews.get(it["code"], []) if 4 <= len(s.strip()) <= 34 and "。" not in s.strip()[:-1]][:3]

    items = []
    for it in data["items"]:
        if it.get("group", "main") != group:
            continue
        if not voices(it):  # 口コミの吹き出しが出せない商品は出さない（口コミを紹介するのがこの枠の売り）
            continue
        f = latest(it, cfg["base_url"])  # 売り切れは外し、値段は最新に
        if f:
            items.append(f)
    if len(items) < MIN_ITEMS:
        return None
    items = list(reversed(items[:N]))  # 最下位（レビューの少ないほう）から1位の順に並べる
    bubbles = {it["code"]: voices(it) for it in items}
    g = "fuku" if group == "main" and data.get("fuku") else group
    l1, l2 = furu_head(day) if g == "furu" else HEAD[g]
    rv = man(min(it.get("reviews", 0) for it in items))
    if "{rv}" in l1 and not rv:
        l1 = "楽天で大人気" if g != "furu" else "ふるさと納税"  # 「レビュー0件超え」にならないように
    lo = min(it.get("price", 0) for it in items)
    l1 = l1.format(rv=rv, n=len(items), lo=f"{lo:,}", y=day[:4])
    l2 = l2.format(n=len(items))
    furu = group == "furu"
    what = {"main": "楽天で買ってよかった神商品", "fuku": "楽天で買ってよかった福袋", "budget": "楽天の1000円台の神商品",
            "monster": "楽天でレビューの多い怪物級の神商品", "furu": "楽天ふるさと納税で得しかない返礼品",
            "winter": "楽天で冬に売れている神アイテム", "valentine": "楽天で人気のバレンタインチョコ"}[g]
    return dict(key="agete" if group == "main" else f"agete-{group}", kind="agete", group=g, fuku=g == "fuku",
                theme="green" if furu else "red", title=f"{l1}\n{l2.replace(chr(10), '')}", l1=l1, l2=l2,
                tag="ふるさと納税" if furu else {"budget": "1000円台", "winter": "冬の売れ筋", "valentine": "バレンタイン"}.get(g, "楽天購入品"),
                label="寄付額" if furu else "楽天の価格",
                items=[(it, f"第{len(items) - i}位") for i, it in enumerate(items)],
                labels={i + 1: f"第{len(items) - i}位" for i in range(len(items))},
                bubbles=bubbles, has_reviews=bool(reviews),
                what=what, order="countdown",
                fact=lambda it: f"{it['price']:,}円",
                lead=f"{what}｜レビューの多い人気どころ",
                tags=("#ふるさと納税 #楽天ふるさと納税 #返礼品 #PR" if furu else "#楽天購入品 #買ってよかった #楽天市場 #神商品 #PR"),
                short=lambda it: short_name(it["name"], 22))


# ---------- 描画 ----------

def _bg(pic, W, H):
    """商品写真を画面いっぱいに広げてぼかし、暗くした背景."""
    from PIL import Image, ImageEnhance, ImageFilter
    if pic is None:
        return Image.new("RGB", (W, H), (18, 18, 28))
    s = max(W / pic.width, H / pic.height)
    big = pic.convert("RGB").resize((int(pic.width * s) + 2, int(pic.height * s) + 2))
    big = big.crop(((big.width - W) // 2, (big.height - H) // 2, (big.width - W) // 2 + W, (big.height - H) // 2 + H))
    big = big.filter(ImageFilter.GaussianBlur(28))
    return ImageEnhance.Brightness(big).enhance(0.38)


def _bubble(d, font, text, x, y, w, color):
    from shorts import wrap
    lines = wrap(d, text, font(50), w - 60, 2)
    h = 40 + 64 * len(lines)
    d.rectangle([x, y, x + w, y + h], fill=(255, 255, 255), outline=color, width=8)
    for i, ln in enumerate(lines):
        d.text((x + 30, y + 22 + i * 64), ln, font=font(50), fill=(20, 20, 20))
    return h


def item_frames(it, rank, bubbles, dur, out, seed=0, appear=None):
    from PIL import ImageDraw
    from shorts import FPS, H, W, fetch_image, font, pr_badge, short_name, wrap_cut
    pic = fetch_image(it.get("image"))
    bg = _bg(pic, W, H)
    rnd = random.Random(seed)
    cols = BUBBLE_COLORS[:]
    rnd.shuffle(cols)
    out.mkdir(parents=True, exist_ok=True)
    if appear is None:  # 前の吹き出しを読み終えたら次を出す（声で読むときは、読み始めの時刻を渡す）
        appear, at = [], 0.5
        for txt in bubbles:
            appear.append(at)
            at += read_sec(txt)
    # 商品名は1行で画面の幅に収める（11/20 黒さま「商品名が見切れてる」）。字を小さくしても入らなければ言葉の切れ目で「…」
    d = ImageDraw.Draw(bg.copy())
    name, nsize = short_name(it["name"], 40), 54
    while nsize > 40 and d.textlength(name, font=font(nsize)) > W - 100:
        nsize -= 2
    name = wrap_cut(d, name, font(nsize), W - 100, 1)[0]
    for f in range(int(dur * FPS)):
        t = f / FPS
        img = bg.copy()
        d = ImageDraw.Draw(img)
        s = 1.0 + 0.25 * max(0.0, 1 - t / 0.18)  # 「第N位」が少し大きく出てから落ち着く
        d.text((W // 2, 230), f"第{rank}位", font=font(int(190 * s)), fill=(255, 255, 255), anchor="mm",
               stroke_width=12, stroke_fill=(0, 0, 0))
        if pic:
            box = 620
            sc = box / max(pic.width, pic.height)
            p2 = pic.convert("RGB").resize((int(pic.width * sc), int(pic.height * sc)))
            img.paste(p2, ((W - p2.width) // 2, 420 + (box - p2.height) // 2))
            d = ImageDraw.Draw(img)
        d.text((W // 2, 1100), name, font=font(nsize), fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))
        y = 1170
        for i, (txt, at) in enumerate(zip(bubbles, appear)):
            if t >= at:
                y += _bubble(d, font, txt, 80, y, W - 220, cols[i % 3]) + 22
        pr_badge(d)
        img.save(out / f"f{f:04d}.jpg", quality=88)
    return [("pop", at) for at in appear] + [("whoosh", 0.0)]


def title_frames(t, dur, out):
    """最初の画面：黄色の地に、数字の入った大きな見出し。少しあとに「保存必須」（11/29 伸びている型に合わせて）."""
    from PIL import Image, ImageDraw
    from shorts import FPS, H, W, font, pr_badge
    out.mkdir(parents=True, exist_ok=True)
    lines = t["l2"].split("\n")
    d0 = ImageDraw.Draw(Image.new("RGB", (W, H)))
    s1 = 92
    while s1 > 50 and d0.textlength(t["l1"], font=font(s1)) > W - 120:
        s1 -= 4
    s2 = 190
    while s2 > 90 and max(d0.textlength(x, font=font(s2)) for x in lines) > W - 120:
        s2 -= 6
    for f in range(int(dur * FPS)):
        tt = f / FPS
        img = Image.new("RGB", (W, H), (255, 236, 70))
        d = ImageDraw.Draw(img)
        k = 1 + 0.08 * max(0.0, 1 - tt / 0.2)
        d.text((W // 2, 560), t["l1"], font=font(int(s1 * k)), fill=(220, 20, 40), anchor="mm", stroke_width=10, stroke_fill=(255, 255, 255))
        for i, ln in enumerate(lines):
            d.text((W // 2, 800 + i * 230), ln, font=font(int(s2 * k)), fill=(20, 20, 20), anchor="mm",
                   stroke_width=14, stroke_fill=(255, 255, 255))
        if tt > 1.6:
            d.text((W // 2, 1420), "保存必須", font=font(110), fill=(255, 255, 255), anchor="mm", stroke_width=10, stroke_fill=(220, 20, 40))
        pr_badge(d)
        img.save(out / f"f{f:04d}.jpg", quality=88)
    return [("whoosh", 0.0), ("pop", 1.6)]


def end_frames(dur, out):
    from PIL import Image, ImageDraw
    from shorts import FPS, H, W, font, pr_badge
    out.mkdir(parents=True, exist_ok=True)
    for f in range(int(dur * FPS)):
        img = Image.new("RGB", (W, H), (15, 15, 25))
        d = ImageDraw.Draw(img)
        for y, (txt, sz, col) in zip((700, 860, 1000, 1200), (("ほかにもあったら", 80, (255, 255, 255)), ("コメントで教えて", 96, (255, 225, 60)),
                                                               ("", 10, (0, 0, 0)), ("商品はプロフィールのリンクから", 58, (255, 255, 255)))):
            if txt:
                d.text((W // 2, y), txt, font=font(sz), fill=col, anchor="mm", stroke_width=7, stroke_fill=(0, 0, 0))
        pr_badge(d)
        img.save(out / f"f{f:04d}.jpg", quality=88)
    return [("pop", 0.1)]


def _say(text, spk, work, name):
    """読み上げを TEMPO 倍に速めて work/name.wav に。秒を返す."""
    import subprocess
    from shorts import synth
    raw = work / f"{name}_raw.wav"
    sec = synth(text, spk, raw) / TEMPO
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", f"atempo={TEMPO}", str(work / f"{name}.wav")], check=True)
    return sec


def _join(wavs, out, gap=0.15):
    import subprocess
    pads = "".join(f"[{k}]apad=pad_dur={gap}[p{k}];" for k in range(len(wavs)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + sum([["-i", str(w)] for w in wavs], [])
                   + ["-filter_complex", pads + "".join(f"[p{k}]" for k in range(len(wavs))) + f"concat=n={len(wavs)}:v=0:a=1", str(out)],
                   check=True)


def slides(t, spk, work, reading):
    """make_video_anim に渡す [(フレーム, 声, 秒, 効果音)]。商品名のあと、吹き出しの口コミも声で読む."""
    from shorts import short_name, synth
    l1, l2 = t["l1"], t["l2"].replace("\n", "")
    a = work / "a0.wav"
    sec = synth(f"{l1}、{l2}。これ保存しとかないと損なのだ。", spk, a) + 0.3
    head = (work / "a0", a, sec, title_frames(t, sec, work / "a0"))
    a9 = work / "a9.wav"
    end_sec = synth("ほかにもあったらコメントで教えてね。紹介した商品は、プロフィールのリンクから見られるのだ。", spk, a9) + 0.4
    n = len(t["items"])
    parts = {}  # rank -> [(wav, 秒)]  名前、口コミ1、口コミ2…
    for i, (it, _) in enumerate(t["items"]):
        rank = n - i
        ps = [(work / f"n{rank}.wav", _say(f"第{rank}位、{short_name(it['name'], 14)}。", spk, work, f"n{rank}"))]
        for j, b in enumerate(t["bubbles"][it["code"]]):
            ps.append((work / f"b{rank}_{j}.wav", _say(b + "。", spk, work, f"b{rank}_{j}")))
        parts[rank] = ps

    def item_sec(r):
        return sum(s + 0.15 for _, s in parts[r]) + 0.25

    while sec + end_sec + sum(item_sec(r) for r in parts) > MAX_SEC:  # 長すぎる日は、口コミの多い商品の下の順位から1つ減らす
        r = max((r for r in parts if len(parts[r]) > 2), key=lambda r: (len(parts[r]), r), default=None)
        if r is None:
            break
        parts[r].pop()
    out = [head]
    for i, (it, _) in enumerate(t["items"]):
        rank = n - i
        ps = parts[rank]
        starts, at = [], 0.0
        for _, s in ps:
            starts.append(at)
            at += s + 0.15
        wav = work / f"a{rank}.wav"
        _join([w for w, _ in ps], wav)
        s = item_sec(rank)
        bub = t["bubbles"][it["code"]][:len(ps) - 1]
        out.append((work / f"a{rank}", wav, s, item_frames(it, rank, bub, s, work / f"a{rank}", seed=rank, appear=starts[1:])))
    out.append((work / "a9", a9, end_sec, end_frames(end_sec, work / "a9")))
    return out


def is_day(day):
    """あげてけを出す日（曜日のテーマの枠と1日おきに交代）."""
    return dt.date.fromisoformat(day).toordinal() % 2 == 0


def tomorrow(day):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=1)).isoformat()
