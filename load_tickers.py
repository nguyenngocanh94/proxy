#!/usr/bin/env python3
"""Fetch MEXC ticker snapshot and load it into symbols.db.

Endpoint: https://futures.mexc.com/api/v1/contract/ticker
Idempotent: drops and rebuilds the `tickers` table from a fresh fetch (or local file).

The 24h % change comes back as a decimal — `riseFallRate=0.2295` means +22.95%.
Multi-timeframe % change is flattened from the `riseFallRates` sub-object into
columns r, r7, r30, r90, r180, r365 plus the `zone` string.
"""
import json
import sqlite3
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
DB = ROOT / "symbols.db"
LOCAL = ROOT / "tickers.json"
URL = "https://futures.mexc.com/api/v1/contract/ticker"

COLUMNS = [
    ("contractId", "INTEGER PRIMARY KEY"),
    ("symbol", "TEXT NOT NULL"),
    ("lastPrice", "REAL"),
    ("bid1", "REAL"),
    ("ask1", "REAL"),
    ("volume24", "INTEGER"),
    ("amount24", "REAL"),
    ("holdVol", "INTEGER"),
    ("lower24Price", "REAL"),
    ("high24Price", "REAL"),
    ("riseFallRate", "REAL"),
    ("riseFallValue", "REAL"),
    ("indexPrice", "REAL"),
    ("fairPrice", "REAL"),
    ("fundingRate", "REAL"),
    ("maxBidPrice", "REAL"),
    ("minAskPrice", "REAL"),
    ("timestamp", "INTEGER"),
    ("zone", "TEXT"),
    ("r", "REAL"),
    ("v", "REAL"),
    ("r7", "REAL"),
    ("r30", "REAL"),
    ("r90", "REAL"),
    ("r180", "REAL"),
    ("r365", "REAL"),
    ("rtz", "TEXT"),
]

FLAT_KEYS = [c for c, _ in COLUMNS if c not in {"zone", "r", "v", "r7", "r30", "r90", "r180", "r365", "rtz"}]


def fetch() -> list:
    if LOCAL.exists():
        print(f"Using cached {LOCAL.name}")
        return json.loads(LOCAL.read_text())["data"]
    print(f"Fetching {URL}")
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read()
    LOCAL.write_bytes(body)
    return json.loads(body)["data"]


def row_values(r: dict) -> list:
    out = []
    rates = r.get("riseFallRates") or {}
    for col, _ in COLUMNS:
        if col in FLAT_KEYS:
            out.append(r.get(col))
        elif col == "rtz":
            out.append(json.dumps(r.get("riseFallRatesOfTimezone")))
        else:
            out.append(rates.get(col))
    return out


def main() -> int:
    rows = fetch()
    print(f"Loaded {len(rows)} ticker rows")

    con = sqlite3.connect(DB)
    try:
        cur = con.cursor()
        cur.execute("DROP TABLE IF EXISTS tickers")
        cols_sql = ",\n  ".join(f'"{c}" {t}' for c, t in COLUMNS)
        cur.execute(f"CREATE TABLE tickers (\n  {cols_sql}\n)")

        ph = ",".join(["?"] * len(COLUMNS))
        col_list = ",".join(f'"{c}"' for c, _ in COLUMNS)
        cur.executemany(f"INSERT INTO tickers ({col_list}) VALUES ({ph})", [row_values(r) for r in rows])

        cur.execute("CREATE INDEX idx_tickers_symbol ON tickers(symbol)")
        cur.execute("CREATE INDEX idx_tickers_rate ON tickers(riseFallRate DESC)")
        cur.execute("CREATE INDEX idx_tickers_amount ON tickers(amount24 DESC)")

        con.commit()
        (n,) = cur.execute("SELECT COUNT(*) FROM tickers").fetchone()
        print(f"Inserted {n} rows into tickers")

        # Quick join sanity check
        joined = cur.execute("""
            SELECT COUNT(*) FROM symbols s JOIN tickers t ON t.contractId = s.id
        """).fetchone()[0]
        unjoined_t = cur.execute("""
            SELECT COUNT(*) FROM tickers t LEFT JOIN symbols s ON s.id = t.contractId WHERE s.id IS NULL
        """).fetchone()[0]
        unjoined_s = cur.execute("""
            SELECT COUNT(*) FROM symbols s LEFT JOIN tickers t ON t.contractId = s.id WHERE t.contractId IS NULL
        """).fetchone()[0]
        print(f"join: {joined} matched / tickers without symbol: {unjoined_t} / symbols without ticker: {unjoined_s}")
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
