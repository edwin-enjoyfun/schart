"""data/universe.json 에 있는 종목·지수·ETF의 일별 종가를 받아 data/prices.json 으로 저장.

GitHub Actions가 평일 장 마감 후 자동 실행한다. 로컬에서 직접 돌려도 된다.
    pip install finance-datareader pandas
    python scripts/fetch_prices.py
"""
import json
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import FinanceDataReader as fdr
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
UNIVERSE = ROOT / "data" / "universe.json"
OUT = ROOT / "data" / "prices.json"
LOOKBACK_DAYS = 430  # 1년 + YTD 기준일 여유분


def main() -> int:
    universe = json.loads(UNIVERSE.read_text(encoding="utf-8"))
    start = (date.today() - timedelta(days=LOOKBACK_DAYS)).isoformat()

    closes, meta, failed = {}, {}, []
    for u in universe:
        code = u["code"]
        try:
            df = fdr.DataReader(code, start)
            s = df["Close"].dropna()
            if s.empty:
                raise ValueError("빈 데이터")
            closes[code] = s
            meta[code] = {"name": u["name"], "kind": u["kind"]}
        except Exception as e:  # 한 종목 실패가 전체를 멈추지 않게
            failed.append(f"{code}({e})")
        time.sleep(0.3)

    if not closes:
        print("가져온 데이터가 없습니다:", failed)
        return 1

    table = pd.DataFrame(closes).sort_index()
    table = table[table.index.dayofweek < 5].ffill().bfill()
    dates = [d.strftime("%Y-%m-%d") for d in table.index]

    out = {
        "updated": dates[-1],
        "dates": dates,
        "series": {
            code: {
                "name": meta[code]["name"],
                "kind": meta[code]["kind"],
                "close": [round(float(v), 4) for v in table[code].tolist()],
            }
            for code in table.columns
        },
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"저장: {OUT} ({len(dates)}일, {len(out['series'])}개)")
    if failed:
        print("실패:", ", ".join(failed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
