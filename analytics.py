#!/usr/bin/env python3
"""Starter analytics queries against symbols.db.

Run: python3 analytics.py
Each section prints a small table. Add your own queries at the bottom.
"""
import sqlite3
from pathlib import Path

DB = Path(__file__).parent / "symbols.db"


def show(con, title, sql, params=()):
    print(f"\n=== {title} ===")
    cur = con.execute(sql, params)
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    widths = [max(len(c), *(len(str(r[i])) for r in rows)) if rows else len(c) for i, c in enumerate(cols)]
    print("  ".join(c.ljust(w) for c, w in zip(cols, widths)))
    print("  ".join("-" * w for w in widths))
    for r in rows:
        print("  ".join(str(r[i]).ljust(w) for i, w in enumerate(widths)))
    print(f"({len(rows)} rows)")


def main() -> None:
    con = sqlite3.connect(DB)

    show(con, "Symbols by quote currency",
         """
         SELECT qc, COUNT(*) AS n
         FROM symbols
         GROUP BY qc
         ORDER BY n DESC
         """)

    show(con, "Top 15 base currencies by symbol count",
         """
         SELECT bc, COUNT(*) AS n
         FROM symbols
         GROUP BY bc
         ORDER BY n DESC
         LIMIT 15
         """)

    show(con, "Distribution of max leverage",
         """
         SELECT maxL, COUNT(*) AS n
         FROM symbols
         GROUP BY maxL
         ORDER BY maxL
         """)

    show(con, "Exchange coverage (io array via JSON1)",
         """
         SELECT j.value AS exchange, COUNT(*) AS n
         FROM symbols, json_each(symbols.io) j
         GROUP BY j.value
         ORDER BY n DESC
         """)

    show(con, "Category coverage (cp array)",
         """
         SELECT j.value AS category, COUNT(*) AS n
         FROM symbols, json_each(symbols.cp) j
         GROUP BY j.value
         ORDER BY n DESC
         LIMIT 20
         """)

    show(con, "State counts (0 = active?)",
         """
         SELECT state, COUNT(*) AS n
         FROM symbols
         GROUP BY state
         ORDER BY state
         """)

    show(con, "Highest taker fee rate (tfr) symbols",
         """
         SELECT symbol, tfr, mfr, mmr, imr
         FROM symbols
         ORDER BY tfr DESC
         LIMIT 10
         """)

    show(con, "Symbols with delisting time (dt) set",
         """
         SELECT symbol, dt, dpt
         FROM symbols
         WHERE dt IS NOT NULL
         ORDER BY dt
         """)

    show(con, "Average maintenance / initial margin by quote currency",
         """
         SELECT qc,
                COUNT(*) AS n,
                ROUND(AVG(mmr), 6) AS avg_mmr,
                ROUND(AVG(imr), 6) AS avg_imr,
                ROUND(AVG(maxL), 1) AS avg_max_lev
         FROM symbols
         GROUP BY qc
         ORDER BY n DESC
         """)

    show(con, "Risk-limit tiers count distribution (rlcs)",
         """
         SELECT json_array_length(rlcs) AS tiers, COUNT(*) AS n
         FROM symbols
         WHERE rlcs IS NOT NULL
         GROUP BY tiers
         ORDER BY tiers
         """)

    con.close()


if __name__ == "__main__":
    main()
