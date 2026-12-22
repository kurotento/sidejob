"""楽天のセール（お買い物マラソン・スーパーSALE）の先回り投稿（Instagram ストーリーの予告）.

- 日程・倍率は data/sales.json（楽天の公式ページで確かめた値だけ）から読む。ここで推測しない。
- 始まる LEAD_DAYS 日前から当日まで、ストーリー素材（story.html）の先頭に予告カードを1枚足す。
  中身は「いつから・何がお得・エントリーを先に」の3つだけ。リンクはエントリーページ（アフィリエイトリンク）。
- 公式ページから「終了しました」が消えた（＝次の回の案内が出た）のに sales.json に次の回がないときは、
  story.html の先頭に「日程を sales.json に入れて」というお知らせを出す（人が公式ページで確かめて書き足す）。
- X・Threads には足さない（投稿数を増やさないため）。
"""
import datetime as dt
import urllib.request
from pathlib import Path

import afflink
import sale

LEAD_DAYS = 5
W, H = 1080, 1920
OFFICIAL = {  # 公式ページ: 開催がないときは「終了しました」と出る
    "お買い物マラソン": "https://event.rakuten.co.jp/campaign/point-up/marathon/",
    "楽天スーパーSALE": "https://event.rakuten.co.jp/campaign/supersale/",
}


def upcoming(day):
    """LEAD_DAYS 日以内に始まる（当日を含む）回. なければ None."""
    d = dt.date.fromisoformat(day)
    for s in sorted(sale.load(), key=lambda x: x["start"]):
        start = dt.date.fromisoformat(s["start"][:10])
        if 0 <= (start - d).days <= LEAD_DAYS:
            return s
    return None


def entry_link(s):
    return afflink.tag(sale.aff(s["entry_url"]), "igstory")


def make_image(s, path):
    from PIL import Image, ImageDraw

    import design
    bg, accent = "#fff1f2", "#d6204e"
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    f = lambda n: design.font("sans", n)  # noqa: E731
    d.text((W // 2, 250), "楽天", font=f(64), fill="#444", anchor="mm")
    d.text((W // 2, 360), s["name"], font=f(96), fill=accent, anchor="mm")
    d.rounded_rectangle((110, 470, W - 110, 1330), 48, fill="white")
    d.text((W // 2, 570), "いつから", font=f(44), fill="#888", anchor="mm")
    d.text((W // 2, 660), sale.when(s["start"]), font=f(70), fill="#222", anchor="mm")
    d.text((W // 2, 750), f"〜 {sale.when(s['end'])}", font=f(48), fill="#444", anchor="mm")
    d.text((W // 2, 880), "何がお得", font=f(44), fill="#888", anchor="mm")
    d.text((W // 2, 970), f"買い回りでポイント{s['kaimawari_say']}", font=f(60), fill=accent, anchor="mm")
    d.text((W // 2, 1050), "（1店1,000円以上をお店の数だけ）", font=f(40), fill="#555", anchor="mm")
    d.text((W // 2, 1190), "エントリーは先にすませておく", font=f(54), fill="#222", anchor="mm")
    d.text((W // 2, 1560), "▼ エントリーはこちら ▼", font=f(48), fill=accent, anchor="mm")
    d.text((W - 60, H - 60), "PR", font=f(36), fill="#888", anchor="rd")
    im.save(path, quality=90)


def official_news(day):
    """公式ページに次の回の案内が出ているのに sales.json に入っていないセールの名前."""
    have = {s["name"] for s in sale.load() if s["end"][:10] >= day}
    out = []
    for name, url in OFFICIAL.items():
        if name in have:
            continue
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
        except Exception:  # noqa: BLE001 - 見張りの失敗で素材づくりは止めない
            continue
        if "終了しました" not in html:
            out.append(name)
    return out

