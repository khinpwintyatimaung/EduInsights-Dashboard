"""Checks every filter combination on every page against the original UCI files.
Usage: python test_dashboard.py <folder with student-mat.csv and student-por.csv>
Totals here are counted with plain Python, separately from metrics.py.
"""
import csv, itertools, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from streamlit.testing.v1 import AppTest

HERE = Path(__file__).parent
BATCH = 90  # small batches keep memory use low
PAGES = ["overview", "progress", "factors", "support", "warning"]
FILTERS = [["All subjects", "Mathematics", "Portuguese"],
           ["Both schools", "Gabriel Pereira (GP)", "Mousinho da Silveira (MS)"],
           ["All bands", "Under 2 h", "2–5 h", "5–10 h", "Over 10 h"],
           ["All records", "yes", "no"], ["All records", "F", "M"], [False, True]]


def raw(folder):
    rows = []
    for name, subject in [("student-mat.csv", "Mathematics"), ("student-por.csv", "Portuguese")]:
        with open(Path(folder) / name, encoding="utf-8") as f:
            rows += [dict(r, subject=subject) for r in csv.DictReader(f, delimiter=";")]
    return rows


def expected(rows, subject, school, study, support, sex, zeros):
    keep = []
    for r in rows:
        if subject != FILTERS[0][0] and r["subject"] != subject: continue
        if school != FILTERS[1][0] and f"({r['school']})" not in school: continue
        if study != FILTERS[2][0] and int(r["studytime"]) != FILTERS[2].index(study): continue
        if support != "All records" and r["schoolsup"] != support: continue
        if sex != "All records" and r["sex"] != sex: continue
        if zeros and int(r["G3"]) == 0: continue
        keep.append(r)
    n = len(keep)
    if not n: return None
    g1, g3 = [int(r["G1"]) for r in keep], [int(r["G3"]) for r in keep]
    low = sum(g < 10 for g in g3)
    return [n, sum(g3) / n, low, 100 * low / n, sum(int(r["absences"]) for r in keep) / n,
            (sum(g3) - sum(g1)) / n]


def check(job):
    page, folder, start = job
    rows, passed, empty, failures = raw(folder), 0, 0, []
    source = (HERE / "app.py").read_text(encoding="utf-8").replace(", default=True", "")
    marker = f"st.Page({page}, "
    assert source.count(marker) == 1
    source = source.replace(marker, marker + "default=True, ")
    sys.path.insert(0, str(HERE))
    app = AppTest.from_string(source, default_timeout=60).run()
    for combo in list(itertools.product(*FILTERS))[start:start + BATCH]:
        for key, value in zip(["subject", "school", "study", "support", "sex", "zeros"], combo):
            app.session_state[key] = value
        app.run()
        want = expected(rows, *combo)
        if app.exception: failures.append((page, combo, app.exception[0].value)); continue
        if want is None:
            if app.warning and not app.metric: passed += 1; empty += 1
            else: failures.append((page, combo, "no empty message"))
            continue
        shown = [float(m.value.replace(",", "").replace("%", "")) for m in app.metric]
        limit = [0, .00501, 0, .0501, .00501, .00501]
        if len(shown) == 6 and all(abs(a - b) <= t for a, b, t in zip(shown, want, limit)): passed += 1
        else: failures.append((page, combo, shown, want))
    return page, passed, empty, failures


if __name__ == "__main__":
    jobs = [(p, sys.argv[1], i) for p in PAGES for i in range(0, 810, BATCH)]
    totals = {p: [p, 0, 0, []] for p in PAGES}
    with ProcessPoolExecutor(2, max_tasks_per_child=1) as pool:
        for page, passed, empty, failures in pool.map(check, jobs):
            totals[page][1] += passed; totals[page][2] += empty; totals[page][3] += failures
    results = totals.values()
    with open(HERE / "Test_Results.csv", "w", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        out.writerow(["Page", "Combinations passed", "Empty selections", "Failures"])
        for page, passed, empty, failures in results:
            out.writerow([page, passed, empty, len(failures)]); print(page, passed, empty, len(failures), failures[:2])
