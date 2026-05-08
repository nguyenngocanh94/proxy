#!/usr/bin/env python3
"""Load data.json symbols into symbols.db (SQLite).

Idempotent: drops and rebuilds the `symbols` table.
"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "data.json"
DB = ROOT / "symbols.db"

# (column, sql_type) — order defines table layout.
# JSON columns store arrays/objects as TEXT (JSON1 functions can query them).
# Reserved-word columns ("as", "in", "type") are double-quoted everywhere.
COLUMNS = [
    ("symbol", "TEXT PRIMARY KEY"),
    ("dn", "TEXT"),
    ("dne", "TEXT"),
    ("pot", "INTEGER"),
    ("bc", "TEXT"),
    ("qc", "TEXT"),
    ("bcn", "TEXT"),
    ("qcn", "TEXT"),
    ("ft", "INTEGER"),
    ("sc", "TEXT"),
    ("cs", "REAL"),
    ("minL", "INTEGER"),
    ("maxL", "INTEGER"),
    ("ccMaxL", "INTEGER"),
    ("ps", "INTEGER"),
    ("vs", "INTEGER"),
    ('"as"', "INTEGER"),
    ("pu", "REAL"),
    ("vu", "INTEGER"),
    ("minV", "INTEGER"),
    ("maxV", "INTEGER"),
    ("blpr", "REAL"),
    ("alpr", "REAL"),
    ("tfr", "REAL"),
    ("mfr", "REAL"),
    ("mmr", "REAL"),
    ("imr", "REAL"),
    ("rbv", "REAL"),
    ("riv", "REAL"),
    ("rlss", "REAL"),
    ("rim", "REAL"),
    ("rii", "REAL"),
    ("rll", "INTEGER"),
    ("pcv", "REAL"),
    ("io", "TEXT"),
    ("state", "INTEGER"),
    ('"in"', "INTEGER"),
    ("ih", "INTEGER"),
    ("ihd", "INTEGER"),
    ("ip", "INTEGER"),
    ("cp", "TEXT"),
    ("cpi", "TEXT"),
    ("rlt", "TEXT"),
    ("mno", "TEXT"),
    ("moml", "INTEGER"),
    ("moplr1", "REAL"),
    ("moplr2", "REAL"),
    ("tp", "REAL"),
    ("ae", "INTEGER"),
    ("sac", "INTEGER"),
    ("ad", "INTEGER"),
    ("aa", "INTEGER"),
    ("dsl", "TEXT"),
    ("lmv", "REAL"),
    ("tsd", "INTEGER"),
    ("dsn", "INTEGER"),
    ("bciu", "TEXT"),
    ("id", "INTEGER"),
    ("vid", "TEXT"),
    ("bcid", "TEXT"),
    ("ct", "INTEGER"),
    ("ot", "INTEGER"),
    ("oco", "INTEGER"),
    ("sbo", "INTEGER"),
    ("iml", "INTEGER"),
    ("izfr", "INTEGER"),
    ("leverageTags", "TEXT"),
    ("maxLeverageTip", "INTEGER"),
    ("rlm", "TEXT"),
    ("rlcs", "TEXT"),
    ("izfs", "INTEGER"),
    ("liqfr", "REAL"),
    ("frm", "TEXT"),
    ("levfrs", "TEXT"),
    ("tiefrs", "TEXT"),
    ('"type"', "INTEGER"),
    ("stopOnlyFair", "INTEGER"),
    ("pm", "INTEGER"),
    ("tl", "INTEGER"),
    ("fn", "TEXT"),
    ("frt", "TEXT"),
    ("tls", "TEXT"),
    ("tfrest", "INTEGER"),
    ("dt", "INTEGER"),
    ("dpt", "INTEGER"),
]

# Map quoted SQL identifier -> raw JSON key.
JSON_KEY = {col: col.strip('"') for col, _ in COLUMNS}
JSON_COLS = {"io", "cp", "cpi", "mno", "dsl", "leverageTags", "rlcs", "levfrs", "tiefrs", "tls"}


def row_values(record: dict) -> list:
    out = []
    for col, _ in COLUMNS:
        key = JSON_KEY[col]
        v = record.get(key)
        if key in JSON_COLS and v is not None:
            v = json.dumps(v, separators=(",", ":"))
        elif isinstance(v, bool):
            v = 1 if v else 0
        out.append(v)
    return out


def main() -> int:
    payload = json.loads(DATA.read_text())
    rows = payload["data"]
    print(f"Loaded {len(rows)} rows from {DATA.name}")

    con = sqlite3.connect(DB)
    try:
        cur = con.cursor()
        cur.execute("DROP TABLE IF EXISTS symbols")
        cols_sql = ",\n  ".join(f"{c} {t}" for c, t in COLUMNS)
        cur.execute(f"CREATE TABLE symbols (\n  {cols_sql}\n)")

        placeholders = ",".join(["?"] * len(COLUMNS))
        col_list = ",".join(c for c, _ in COLUMNS)
        insert_sql = f"INSERT INTO symbols ({col_list}) VALUES ({placeholders})"

        cur.executemany(insert_sql, [row_values(r) for r in rows])

        # Helpful indexes for analytics
        cur.execute("CREATE INDEX idx_symbols_qc ON symbols(qc)")
        cur.execute("CREATE INDEX idx_symbols_bc ON symbols(bc)")
        cur.execute("CREATE INDEX idx_symbols_state ON symbols(state)")
        cur.execute('CREATE INDEX idx_symbols_type ON symbols("type")')

        con.commit()
        (count,) = cur.execute("SELECT COUNT(*) FROM symbols").fetchone()
        print(f"Inserted {count} rows into {DB.name}")
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
