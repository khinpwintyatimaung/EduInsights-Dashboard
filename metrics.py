"""Calculations for the EduInsights dashboard. No Streamlit code, so they can be tested alone."""
from pathlib import Path
import pandas as pd

BENCHMARK = 10  # project benchmark out of 20, not an official pass mark
SUBJECTS = ["Mathematics", "Portuguese"]
SCHOOLS = {"GP": "Gabriel Pereira (GP)", "MS": "Mousinho da Silveira (MS)"}
STUDY = {1: "Under 2 h", 2: "2–5 h", 3: "5–10 h", 4: "Over 10 h"}


def load():
    d = pd.read_csv(Path(__file__).with_name("Student_Performance_Cleaned.csv"), encoding="utf-8-sig")
    d["low"] = d.G3 < BENCHMARK
    d["change"] = d.G3 - d.G1
    return d


def select(d, subject=None, school=None, study=None, support=None, sex=None, drop_zeros=False):
    for column, value in [("subject", subject), ("school", school), ("studytime", study),
                          ("schoolsup", support), ("sex", sex)]:
        if value is not None:
            d = d[d[column] == value]
    return d[d.G3 > 0] if drop_zeros else d


def summary(d):
    n = len(d)
    if n == 0:
        return dict(records=0)
    return dict(records=n, mean=d.G3.mean(), low=int(d.low.sum()), low_rate=d.low.mean(),
                absences=d.absences.mean(), change=d.change.mean(),
                improved=int((d.change > 0).sum()), unchanged=int((d.change == 0).sum()),
                declined=int((d.change < 0).sum()))


def by_group(d):
    rows = []
    for (school, subject), g in d.groupby(["school", "subject"]):
        rows.append({"School": school, "Subject": subject, "Records": len(g), "Below 10": int(g.low.sum()),
                     "Rate": g.low.mean(), "Declined": int((g.change < 0).sum()),
                     "Low but not declined": int((g.low & (g.change >= 0)).sum())})
    t = pd.DataFrame(rows, columns=["School", "Subject", "Records", "Below 10", "Rate", "Declined",
                                    "Low but not declined"])
    return t.sort_values("Below 10", ascending=False, ignore_index=True)


def signs(d):
    total = int(d.low.sum())
    rows = []
    for name, flag in [("First-period grade below 10", d.G1 < BENCHMARK),
                       ("Grade fell from G1 to G3", d.change < 0),
                       ("Previous failure recorded", d.failures > 0)]:
        found, flagged = int((flag & d.low).sum()), int(flag.sum())
        rows.append({"Warning sign": name, "Flagged": flagged, "Found": found, "Missed": total - found,
                     "Share found": found / total if total else float("nan"),
                     "Flagged that ended low": found / flagged if flagged else float("nan")})
    return pd.DataFrame(rows)
