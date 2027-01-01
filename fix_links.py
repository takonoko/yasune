"""商品リンクにアフィリエイトの番号が付いているか確かめ、外れていたら付け直す。
2026/11/28に、手の書き換えでAmazonのリンクから番号が外れ、成果が付かなくなったための対策。
2027/01/02から、AmazonはAmazonアソシエイト（直接）のタグ、Yahoo!はバリューコマースの番号を付ける。
GitHub Actions で、自動更新のときと、データを書き換えた直後に動く。
"""
import json
import os
import re
import sys
from urllib.parse import parse_qs, parse_qsl, quote, urlencode, urlsplit, urlunsplit

DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs")
FILES = ["amazon.json", "deals.json", "check.json", "review.json", "watch.json"]
KEYS = ("url", "alt_url", "coupon_url")   # お客さんが押すリンク（page は管理用なので触らない）
SID = "3788353"
PIDS = {"store.shopping.yahoo.co.jp": "892749717"}
VC = "ck.jp.ap.valuecommerce.com"
AMAZON_HOSTS = {"www.amazon.co.jp", "amazon.co.jp"}
AMAZON_TAG = "yasune0d-22"   # Amazonアソシエイト（2027/01/02登録）


def amazon(url):
    """AmazonのURLなら、アソシエイトのタグを付けた直リンクを返す。Amazonでなければ None。"""
    u = urlsplit(url)
    target = url
    if u.hostname == VC:
        target = (parse_qs(u.query).get("vc_url") or [""])[0]
    t = urlsplit(target)
    if (t.hostname or "") not in AMAZON_HOSTS:
        return None
    qs = [(k, v) for k, v in parse_qsl(t.query, keep_blank_values=True) if k != "tag"]
    qs.append(("tag", AMAZON_TAG))
    return urlunsplit(("https", "www.amazon.co.jp", t.path, urlencode(qs), ""))


def fix(url):
    """直したURLを返す。問題なければそのまま返す。"""
    a = amazon(url)
    if a is not None:
        return a
    u = urlsplit(url)
    q = parse_qs(u.query)
    target = url
    if u.hostname == VC:
        target = (q.get("vc_url") or [""])[0]
    pid = PIDS.get(urlsplit(target).hostname or "")
    if not pid:
        return url   # LOHACOなど、番号を決めていない店はそのまま
    if u.hostname == VC and q.get("sid") == [SID] and q.get("pid") == [pid]:
        return url
    return f"https://{VC}/servlet/referral?sid={SID}&pid={pid}&vc_url={quote(target, safe='')}"


def walk(o, log):
    if isinstance(o, list):
        for x in o:
            walk(x, log)
    elif isinstance(o, dict):
        for k, v in o.items():
            if k in KEYS and isinstance(v, str) and re.match(r"https?://", v):
                new = fix(v)
                if new != v:
                    o[k] = new
                    log.append(f"{str(o.get('name') or '')[:30]} ({k})")
            else:
                walk(v, log)


def main():
    total = 0
    for fn in FILES:
        path = os.path.join(DOCS, fn)
        if not os.path.exists(path):
            continue
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except ValueError as e:
            print(f"::error::{fn} が読めません: {e}")
            sys.exit(1)
        log = []
        walk(data, log)
        if log:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
            for x in log:
                print(f"::warning::{fn}: 番号が外れていたので付け直した: {x}")
        total += len(log)
    print(f"[リンク確認] 付け直し {total}件")


if __name__ == "__main__":
    main()
