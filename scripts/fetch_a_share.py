import json
import math
from datetime import datetime, timezone
from pathlib import Path
import akshare as ak

WATCHLIST = {"600519", "300750", "300308", "002594", "688041", "688981"}
OUTPUT = Path("data/a_share.json")

def as_number(value):
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError):
        return None

def main():
    frame = ak.stock_zh_a_spot_em()
    required = {"代码", "名称", "最新价", "涨跌幅", "成交额"}
    missing = required.difference(frame.columns)
    if missing:
        raise RuntimeError(f"行情字段缺失: {sorted(missing)}")
    rows = []
    for _, row in frame.iterrows():
        code = str(row["代码"]).zfill(6)
        if code not in WATCHLIST:
            continue
        price, change = as_number(row["最新价"]), as_number(row["涨跌幅"])
        if price is None or change is None:
            continue
        rows.append({
            "code": code, "name": str(row["名称"]),
            "price": price, "change_pct": change,
            "turnover_yuan": as_number(row["成交额"])
        })
    if not rows:
        raise RuntimeError("未找到自选股票；为避免覆盖旧数据，本次停止。")
    payload = {
        "as_of": datetime.now(timezone.utc).isoformat(),
        "source": "AKShare / 东方财富公开行情接口",
        "data_type": "third_party_market_snapshot",
        "stocks": rows,
        "note": "第三方公开行情快照；可能延迟或因上游限流而无法更新，不构成投资建议。"
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {len(rows)} stocks to {OUTPUT}")

if __name__ == "__main__":
    main()
