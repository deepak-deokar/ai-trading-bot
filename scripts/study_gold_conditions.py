# ruff: noqa: E501
"""When is gold's next move more predictable? Definitions: docs/gold-conditions.md.

Usage: PYTHONPATH=src .venv/bin/python scripts/study_gold_conditions.py
Writes result tables to docs/gold-conditions/*.csv and every event to
~/TradingData/gold-conditions/*.csv. Uses 2014-2020 only.
"""

from __future__ import annotations

from math import erfc, sqrt
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from study_xauusd_box_theory import load

from trading_bot.backtesting import behaviour as H
from trading_bot.backtesting import conditions as Q

OUT, EVENTS = Path("docs/gold-conditions"), Path.home() / "TradingData/gold-conditions"
YEARS = range(2014, 2021)
SESSION = ("Asia 17-02", "London 02-08", "New York 08-12", "Afternoon 12-17")
MOVES = {
    "body": "last candle's body", "closed_at": "where the last candle closed", "last_part": "share made in the last 15 min", "straight": "straightness of the hour",
    "size": "size of the move", "volatility": "ATR against a normal day", "before_4h": "4 hours before", "before_day": "day before",
}  # fmt: skip
BREAKS = {
    "body": "breakout candle's body",
    "closed_at": "where the breakout candle closed",
    "candle_size": "breakout candle's size against normal",
    "before_4h": "4 hours before the quiet",
    "width": "width of the quiet range",
    "quiet_min": "length of the quiet",
}

tests: list[dict[str, Any]] = []
tables: list[dict[str, Any]] = []
yearly: list[dict[str, Any]] = []


def test(
    question: int,
    name: str,
    t: pd.DataFrame,
    one: Any,
    zero: Any,
    main: str,
    labels: tuple[str, str],
    extra: tuple[str, ...] = (),
    session: bool = False,
    own: str = "",
) -> None:
    """Group one against group zero at every horizon; ``main`` is the counted test."""
    one, zero = np.asarray(one, bool), np.asarray(zero, bool)
    kind = main.split("_", 1)[1]
    for m in Q.HORIZONS:
        col = f"{m}_{kind}"
        use = (one | zero) & t[col].notna().to_numpy() & (t.vol3 >= 0).to_numpy()
        q, g = t[use], one[use]
        names = (
            ["year", "vol3", *extra] if session else ["hour", "year", "vol3", *extra]
        )
        names = [c for c in names if c != own]  # a condition cannot be its own control
        ctrl = [q[c].to_numpy() for c in names]
        y = q[col].to_numpy(float)
        b, se = Q.compare(y, g, q.day.to_numpy(), ctrl)
        row = {
            "question": question,
            "test": name,
            "measure": kind,
            "minutes": m,
            "main": col == main,
            "group": labels[0],
            "against": labels[1],
            "n_group": int(g.sum()),
            "n_against": int((~g).sum()),
            "days": q.day.nunique(),
            "raw_difference": y[g].mean() - y[~g].mean(),
            "difference": b,
            "low95": b - 1.96 * se,
            "high95": b + 1.96 * se,
            "t": b / se,
        }
        row["p"] = erfc(abs(b / se) / sqrt(2))
        same = 0
        for yr in YEARS:
            w = (q.year == yr).to_numpy()
            v = (
                Q.compare(
                    y[w],
                    g[w],
                    q.day.to_numpy()[w],
                    [c[w] for n, c in zip(names, ctrl, strict=True) if n != "year"],
                )[0]
                if g[w].sum() > 5 and (~g[w]).sum() > 5
                else np.nan
            )
            row[str(yr)] = v
            same += bool(np.isfinite(v) and np.sign(v) == np.sign(b))
        tests.append(row | {"same_sign_years": same})


def describe(
    question: int, name: str, group: str, t: pd.DataFrame, base: pd.DataFrame
) -> None:
    """Probabilities, sizes and durations at every horizon, beside matched moments."""
    kinds = [("state", "continues / reverses")] + (
        [("break", "sustained / failed")] if "60_break" in t else []
    )
    for m in Q.HORIZONS:
        q = t[t[f"{m}_state"].notna()]
        if len(q) < 20:
            continue
        ref = (
            base[base[f"{m}_state"].notna()]
            .groupby("cell")[f"{m}_state"]
            .agg(up=lambda s: (s > 0).mean(), down=lambda s: (s < 0).mean())
        )
        ref = ref.reindex(q.cell)
        for kind, label in kinds:
            s = q[f"{m}_{kind}"]
            up, down = s > 0, s < 0
            tables.append({
                "question": question, "condition": name, "group": group, "outcome": label, "minutes": m, "events": len(q), "days": q.day.nunique(), "continues": up.mean(), "reverses": down.mean(), "neither": 1 - up.mean() - down.mean(),
                "matched_continues": ref.up.mean() if kind == "state" else np.nan, "matched_reverses": ref.down.mean() if kind == "state" else np.nan,
                "forward_usd": q[f"{m}_forward"].median(), "back_usd": q[f"{m}_back"].median(), "size_if_continues_usd": q[f"{m}_forward"][up].median(), "size_if_reverses_usd": q[f"{m}_back"][down].median(),
                "minutes_if_continues": q[f"{m}_forward_min"][up].median(), "minutes_if_reverses": q[f"{m}_back_min"][down].median(), "range_against_usual": q[f"{m}_range_u"].median(), "average_move_u": q[f"{m}_move_u"].mean(),
            })  # fmt: skip
            for yr in YEARS:
                w = (q.year == yr).to_numpy()
                if w.sum() >= 10:
                    yearly.append(
                        {
                            "question": question,
                            "condition": name,
                            "group": group,
                            "outcome": label,
                            "minutes": m,
                            "year": yr,
                            "events": int(w.sum()),
                            "continues": up[w].mean(),
                            "reverses": down[w].mean(),
                            "neither": 1 - up[w].mean() - down[w].mean(),
                            "range_against_usual": q[f"{m}_range_u"][w].median(),
                        }
                    )


def chance_breaks(
    f: Q.Frame, b: pd.DataFrame, base: pd.DataFrame, draws: int = 40
) -> None:
    """How often random moments of the same hour, year and volatility would be 'sustained' or
    'failed' if the two edges were as far away (in ATR) as they are for each breakout."""
    rng, pool = (
        np.random.default_rng(12),
        {c: g.k.to_numpy() for c, g in base.groupby("cell")},
    )
    c, d = f.c.c, b.d.to_numpy()
    to_edge = d * (c[b.k] - b.edge.to_numpy()) / b.atr.to_numpy()
    to_far = d * (c[b.k] - b.far_edge.to_numpy()) / b.atr.to_numpy()
    for m in (60, 240):
        w = {x: f.ahead[m][x].to_numpy() for x in ("high", "low", "close")}
        up, down, n = np.zeros(len(b)), np.zeros(len(b)), np.zeros(len(b))
        for _ in range(draws):
            k = np.array([rng.choice(pool[x]) if x in pool else -1 for x in b.cell])
            size = f.atr[k]
            back = np.where(d > 0, c[k] - w["low"][k], w["high"][k] - c[k]) / size
            move = (w["close"][k] - c[k]) * d / size
            ok = (k >= 0) & np.isfinite(move)
            failed = ok & (back >= to_far)
            n, down, up = n + ok, down + failed, up + (ok & ~failed & (move > -to_edge))
        b[f"{m}_chance"] = np.where(
            n >= draws / 4, (up - down) / np.maximum(n, 1), np.nan
        )
        b[f"{m}_chance_failed"] = np.where(
            n >= draws / 4, down / np.maximum(n, 1), np.nan
        )
        b[f"{m}_beyond_chance"] = b[f"{m}_break"] - b[f"{m}_chance"]


def after_two_minutes(f: Q.Frame, t: pd.DataFrame) -> None:
    """The same outcome measured from two minutes after the event's close."""
    mk = f.mk
    i = np.minimum(f.c.i1[t.k] + 2, len(mk.wall) - 1)
    start = mk.mid["open"][i]
    for m in Q.HORIZONS:
        w = f.ahead[m].iloc[t.k].reset_index(drop=True)
        move = (w.close.to_numpy() - start) * t.d.to_numpy()
        usual = w.usual.to_numpy()
        state = np.where(
            move >= Q.NEAR * usual, 1.0, np.where(move <= -Q.NEAR * usual, -1.0, 0.0)
        )
        t[f"{m}_later"] = np.where(t[f"{m}_state"].notna(), state, np.nan)


def checks(
    f: Q.Frame, sets: dict[str, pd.DataFrame], base: pd.DataFrame
) -> pd.DataFrame:
    """Added after the first run to understand it; they change no verdict."""
    b, t, rows = sets["breakouts"], sets["moves"], []
    chance_breaks(f, b, base)
    after_two_minutes(f, t)

    def row(
        name: str, q: pd.DataFrame, col: str, one: Any, zero: Any, names: list[str]
    ) -> None:
        one, zero = np.asarray(one, bool), np.asarray(zero, bool)
        use = (one | zero) & q[col].notna().to_numpy() & (q.vol3 >= 0).to_numpy()
        z, g = q[use], one[use]
        d, se = Q.compare(
            z[col].to_numpy(float),
            g,
            z.day.to_numpy(),
            [z[c].to_numpy() for c in names],
        )
        out = {
            "check": name,
            "column": col,
            "n_group": int(g.sum()),
            "n_against": int((~g).sum()),
            "group_average": z[col][g].mean(),
            "against_average": z[col][~g].mean(),
            "difference": d,
            "low95": d - 1.96 * se,
            "high95": d + 1.96 * se,
            "t": d / se,
        }
        for yr in YEARS:
            v = (
                z[col][(z.year == yr).to_numpy() & g].mean()
                - z[col][(z.year == yr).to_numpy() & ~g].mean()
            )
            out[str(yr)] = v
        rows.append(out)

    usual = ["hour", "year", "vol3"]
    for m in (60, 240):
        for col, name in BREAKS.items():
            r = Q.third(b[col].to_numpy())
            row(
                f"breakouts beyond chance: {name}, high v low third",
                b,
                f"{m}_beyond_chance",
                r == 2,
                r == 0,
                usual,
            )
        row(
            "breakouts beyond chance: trend's side, yes v no",
            b,
            f"{m}_beyond_chance",
            b.trend_side == 1,
            b.trend_side == 0,
            usual,
        )
        for z, word in enumerate(SESSION):
            row(
                f"breakouts beyond chance: {word} v others",
                b,
                f"{m}_beyond_chance",
                b.session == z,
                b.session != z,
                ["year", "vol3"],
            )
    r = Q.third(t.closed_at.to_numpy())
    for m in Q.HORIZONS:
        row(
            "strong moves from 2 minutes later: closed near its end, high v low third",
            t,
            f"{m}_later",
            r == 2,
            r == 0,
            usual,
        )
        row(
            "strong moves, average move in usual ranges: closed near its end, high v low third",
            t,
            f"{m}_move_u",
            r == 2,
            r == 0,
            usual,
        )
    for d, w in (("rises", t.d == 1), ("falls", t.d == -1)):
        row(
            f"strong {d}: closed near its end, high v low third",
            t,
            "60_state",
            (r == 2) & w,
            (r == 0) & w,
            usual,
        )
    return pd.DataFrame(rows)


def main() -> None:
    f = Q.Frame(H.market(load(201401, 202012)))
    sets = {
        "moves": Q.strong_moves(f, 4, 1.0),
        "moves_4h": Q.strong_moves(f, 16, 2.0),
        "breakouts": Q.breakouts(f),
        "busy_2": Q.busy_runs(f, 2),
        "busy_3": Q.busy_runs(f, 3),
    }
    base = Q.every_moment(f)
    cuts = np.nanquantile(
        base.volatility, [1 / 3, 2 / 3]
    )  # only to match moments for the baseline rows
    for t in [*sets.values(), base]:
        t["cell"] = t.year * 1000 + t.hour * 10 + np.searchsorted(cuts, t.volatility)
    for t in sets.values():
        t["vol3"] = Q.third(t.volatility.to_numpy())
    thirds = ("low", "middle", "high")

    t = sets["moves"]
    describe(0, "every 15-minute moment", "baseline", base, base)
    describe(1, "all strong moves", "all", t, base)
    for col, name in MOVES.items():
        r = Q.third(t[col].to_numpy())
        for z, word in enumerate(thirds):
            describe(1, name, word, t[r == z], base)
        test(
            1,
            name,
            t,
            r == 2,
            r == 0,
            "60_state",
            ("high third", "low third"),
            own="vol3" if col == "volatility" else "",
        )
    for col, name in (
        ("beyond", "beyond the high/low of the 4 hours before"),
        ("trend_side", "on the trend's side"),
    ):
        for v, word in ((1, "yes"), (0, "no")):
            describe(1, name, word, t[t[col] == v], base)
        test(1, name, t, t[col] == 1, t[col] == 0, "60_state", ("yes", "no"))

    b = sets["breakouts"]
    describe(2, "all breakouts", "all", b, base)
    for col, name in BREAKS.items():
        r = Q.third(b[col].to_numpy())
        for z, word in enumerate(thirds):
            describe(2, name, word, b[r == z], base)
        for main_col in ("60_state", "240_break"):
            test(2, name, b, r == 2, r == 0, main_col, ("high third", "low third"))
    for v, word in ((1, "yes"), (0, "no")):
        describe(2, "on the trend's side", word, b[b.trend_side == v], base)
    for main_col in ("60_state", "240_break"):
        test(
            2,
            "on the trend's side",
            b,
            b.trend_side == 1,
            b.trend_side == 0,
            main_col,
            ("yes", "no"),
        )

    for n in (2, 3):
        r = sets[f"busy_{n}"]
        r["size3"] = Q.third(r["size"].to_numpy())
        for v, word in ((1, "same direction"), (0, "mixed")):
            describe(3, f"{n} busy candles", word, r[r.same_way == v], base)
        ok = r.size3 >= 0
        for main_col in ("60_state", "60_range_u"):
            test(
                3,
                f"{n} busy candles",
                r,
                (r.same_way == 1) & ok,
                (r.same_way == 0) & ok,
                main_col,
                ("same direction", "mixed"),
                ("size3",),
            )

    ahead, behind = t.place > 0.8, t.place < 0.2
    middle = ~ahead & ~behind
    for w, word in (
        (ahead, "at the end it moved towards"),
        (middle, "middle"),
        (behind, "at the opposite end"),
    ):
        describe(4, "place in today's range", word, t[w], base)
    for d, way in ((1, "rise"), (-1, "fall")):
        for w, word in (
            (t.place_raw > 0.8, "near the high"),
            ((t.place_raw >= 0.2) & (t.place_raw <= 0.8), "middle"),
            (t.place_raw < 0.2, "near the low"),
        ):
            describe(4, f"strong {way}", word, t[w & (t.d == d)], base)
    test(
        4,
        "at the end it moved towards",
        t,
        ahead,
        middle,
        "60_state",
        ("near", "middle"),
    )
    test(4, "at the opposite end", t, behind, middle, "60_state", ("near", "middle"))
    r = Q.third(t.day_used.to_numpy())
    for z, word in enumerate(thirds):
        describe(4, "today's range already used", word, t[r == z], base)
    test(
        4,
        "today's range already used",
        t,
        r == 2,
        r == 0,
        "60_state",
        ("high third", "low third"),
    )

    four = sets["moves_4h"]
    for name, x in (("strong 1h move", t), ("strong 4h move", four)):
        for d, word in ((1, "rise"), (-1, "fall")):
            describe(5, name, word, x[x.d == d], base)
    for d, word in ((1, "rise"), (-1, "fall")):
        describe(5, "every 15-minute moment", word, base[base.d == d], base)
    test(5, "strong 1h move", t, t.d == 1, t.d == -1, "60_state", ("rise", "fall"))
    test(5, "strong 1h move", t, t.d == 1, t.d == -1, "60_range_u", ("rise", "fall"))
    test(
        5,
        "strong 4h move",
        four,
        four.d == 1,
        four.d == -1,
        "60_state",
        ("rise", "fall"),
    )

    for z, word in enumerate(SESSION):
        describe(6, "strong moves", word, t[t.session == z], base)
        describe(6, "breakouts", word, b[b.session == z], base)
        describe(6, "every 15-minute moment", word, base[base.session == z], base)
        test(
            6,
            f"strong moves, {word}",
            t,
            t.session == z,
            t.session != z,
            "60_state",
            (word, "other sessions"),
            session=True,
        )
        test(
            6,
            f"breakouts, {word}",
            b,
            b.session == z,
            b.session != z,
            "240_break",
            (word, "other sessions"),
            session=True,
        )

    x = pd.DataFrame(tests)
    main_rows = x[x.main].sort_values("p")
    limit = 0.05 / (len(main_rows) - np.arange(len(main_rows)))
    passed = (main_rows.p.to_numpy() <= limit).cumprod().astype(bool)
    x["verdict"] = ""
    for i, good in zip(main_rows.index, passed, strict=True):
        q = x.loc[i]
        x.loc[i, "verdict"] = (
            "supported"
            if good and q.same_sign_years >= 6
            else "weak"
            if abs(q.t) >= 2 and q.same_sign_years >= 5
            else "insufficient"
        )
    more = checks(f, sets, base)
    OUT.mkdir(exist_ok=True)
    EVENTS.mkdir(parents=True, exist_ok=True)
    for name, rows in (
        ("tests", x),
        ("groups", pd.DataFrame(tables)),
        ("yearly", pd.DataFrame(yearly)),
        ("checks", more),
    ):
        rows.to_csv(OUT / f"{name}.csv", index=False, float_format="%.4f")
    for name, e in sets.items():
        when = (f.c.wall[e.k] + 15).astype("datetime64[m]")
        e.assign(closed_new_york=when, price=f.c.c[e.k]).to_csv(
            EVENTS / f"{name}.csv", index=False, float_format="%.5f"
        )
    print(
        {k: (len(v), v.day.nunique()) for k, v in sets.items()},
        "main tests:",
        len(main_rows),
    )


if __name__ == "__main__":
    main()
