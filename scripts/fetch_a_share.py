import json
import math
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

WATCHLIST = {
    "600519": "sh600519",
    "300750": "sz300750",
    "300308": "sz300308",
    "002594": "sz002594",
    "688041": "sh688041",
    "688981": "sh688981",
}
OUTPUT = Path("data/a_share.json")
URL = "https://qt.gtimg.cn/q="

def number(value):
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None

def fetch_quotes():
    symbols = ",".join(WATCHLIST.values())
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36",
        "Referer": "https://finance.qq.com/",
        "Accept": "*/*",
    }
    last_error = None
    for attempt in range(3):
        try:
            response = requests.get(URL + symbols, headers=headers, timeout=20)
            response.raise_for_status()
            text = response.content.decode("gbk", errors="replace")
            quotes = {}
            for line in text.split(";"):
                match = re.search(r'v_([a-z0-9]+)="([^"]*)"', line, re.I)
                if not match:
                    continue
                fields = match.group(2).split("~")
                if len(fields) < 35:
                    continue
                code = fields[2].zfill(6)
                if code not in WATCHLIST:
                    continue
                price = number(fields[3])
                change = number(fields[32])
                if not fields[1] or price is None or price <= 0 or change is None:
                    continue
                amount_wan = number(fields[57] if len(fields) > 57 and fields[57].strip() else fields[37])
                quotes[code] = {
                    "code": code,
                    "name": fields[1],
                    "price": price,
                    "change_pct": change,
                    "turnover_yuan": amount_wan * 10000 if amount_wan is not None else None,
                }
            if quotes:
                return list(quotes.values())
            raise RuntimeError("腾讯行情接口返回内容为空或字段格式变化")
        except Exception as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"腾讯行情接口连续请求失败: {last_error}")

def main():
    rows = fetch_quotes()
    if not rows:
        raise RuntimeError("未取得任何自选股票行情；保留旧数据。")
    payload = {
        "as_of": datetime.now(timezone.utc).isoformat(),
        "source": "腾讯财经公开行情接口（qt.gtimg.cn）",
        "data_type": "third_party_market_snapshot",
        "stocks": rows,
        "note": "第三方公开行情快照；可能延迟、停牌或因上游接口限制而无法更新，不构成投资建议。",
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {len(rows)} stocks to {OUTPUT}")
    for row in rows:
        print(f'{row["code"]} {row["name"]}: {row["price"]} ({row["change_pct"]}%)')

if __name__ == "__main__":
    main()
