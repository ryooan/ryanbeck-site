"""Turn the raw ISPP downloads into one compact data file for the viewer.

For every school and test year it keeps, for ELA and math:
  - proficiency (percent meeting grade-level expectations): all students, low-income (FRL),
    and not low-income, which the state does not publish and is derived from counts:
        (all proficient - FRL proficient) / (all tested - FRL tested)
  - growth (median student growth percentile): all students and low-income only. A median
    cannot be split, so there is no not-low-income growth.
plus the school's share of low-income students, its overall index score and rating.

Rules:
  - The state's download already drops groups under 20 students. A derived not-low-income
    group is kept only if it also has at least 20 tested students (same rule, and it keeps
    a derived figure from exposing a small group).
  - If the school reports no low-income students at all (Count_FRL == 0), the not-low-income
    group is the whole school.
  - If the low-income group exists but was suppressed (under 20), not-low-income is unknown.

Usage: python tools/iowa-schools/build_data.py
  reads   private-data/iowa-schools/raw/<year>/
  writes  public/iowa-schools/data.json (the page) and
          private-data/iowa-schools/school_measures.csv (one row per school-year, for checks)
"""
import json
import math
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]  # the site repo
DATA = ROOT / "private-data" / "iowa-schools"
RAW = DATA / "raw"
MIN_N = 20
FRL = "Low Socio-Economic Status (FRL)"
ALL = "All Students"
# The state labels reading "Reading" in 2018 (all measures, Iowa Assessments) and for 2019
# growth, and "English Language Arts" otherwise. Both are the reading series.
SUBJ = {"English Language Arts": "ela", "Reading": "ela", "Mathematics": "math"}


def measure_kind(name):
    if re.search(r"Proficien|Grade-Level", name, re.I):
        return "p"
    if re.fullmatch(r"\s*Growth\s*", name, re.I):
        return "g"
    if re.search(r"Participation|Achievement", name, re.I):  # scale score: not reported every year
        return None
    raise ValueError(f"unknown measure {name!r}")


def num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) else v


def end_year(s):
    m = re.search(r"(\d{4})\s*$", str(s))
    return int(m.group(1)) if m else None


def load_year(ydir):
    mfiles = sorted(ydir.glob("measures_*.xlsx"))
    sfiles = sorted(ydir.glob("summary_*.xlsx"))
    if not mfiles:
        return None, None
    m = pd.concat([pd.read_excel(f, dtype=str) for f in mfiles], ignore_index=True)
    s = pd.concat([pd.read_excel(f, dtype=str) for f in sfiles], ignore_index=True)
    return m, s


def main():
    schools = {}      # code -> info (latest year wins)
    records = []      # one per school-year
    year_meta = {}
    for ydir in sorted(p for p in RAW.iterdir() if p.is_dir()):
        m, s = load_year(ydir)
        if m is None:
            continue
        ry = int(ydir.name)
        names = sorted(m.Measure.dropna().unique())
        print(ry, "measures:", names, "rows:", len(m), "schools:", s.School_Code.nunique(),
              file=sys.stderr)
        if m.empty:
            # 2020: no spring test (COVID). The summary file repeats earlier scores, so the
            # year is skipped rather than plotted as a repeat.
            print(ry, "has no learning measures; skipped", file=sys.stderr)
            continue
        m = m[m.Subject.isin(SUBJ) & m.Subgroup.isin([ALL, FRL])].copy()
        m["kind"] = m.Measure.map(measure_kind)
        m = m[m.kind.notna()]
        dy = sorted(set(m.Data_Year.dropna()))
        year_meta[ry] = {"data_years": dy}

        summ = {}
        for _, r in s.iterrows():
            code = str(r.School_Code).zfill(8)
            summ[code] = r
            if code not in schools or ry >= schools[code]["ry"]:
                schools[code] = {
                    "ry": ry, "name": r.School_Name, "district": r.District_Name,
                    "type": r.get("School_Type"), "grades": r.get("Grade_Range"),
                    "city": r.get("City"),
                }

        cells = {}
        for _, r in m.iterrows():
            code = str(r.School_Code).zfill(8)
            g = "all" if r.Subgroup == ALL else "frl"
            key = (code, r.kind, SUBJ[r.Subject])
            if g in cells.get(key, {}):
                raise ValueError(f"{ry}: two rows for {key} {g} (Reading and ELA both present?)")
            cells.setdefault(key, {})[g] = (num(r.Numerator), num(r.Denominator),
                                            num(r.Percentage), end_year(r.Data_Year))

        for code, r in summ.items():
            rec = {
                "code": code, "ry": ry,
                "pct_frl": num(r.get("Percent_FRL")), "count_frl": num(r.get("Count_FRL")),
                "enroll": num(r.get("Count_All_Students")),
                # From 2024 the index is points (700/900) with a percent-earned column; before
                # that School_Index was already on a 0-100 scale. The framework changed in 2024.
                "index": first(num(r.get("INDEX_PERCENT_ALL")), pct_scale(r.get("School_Index"))),
                "index_frl": first(num(r.get("Index_Percent_Earned_FRL")), pct_scale(r.get("Index_FRL"))),
                "rating": r.get("School_Rating_Category") if isinstance(r.get("School_Rating_Category"), str) else None,
                "type": r.get("School_Type") if isinstance(r.get("School_Type"), str) else None,
            }
            any_data = False
            for kind in ("p", "g"):
                for subj in ("ela", "math"):
                    c = cells.get((code, kind, subj), {})
                    a, f = c.get("all"), c.get("frl")
                    p = kind + "_" + subj
                    rec[p + "_all"] = a[2] if a else None
                    rec[p + "_all_n"] = a[1] if a else None
                    rec[p + "_frl"] = f[2] if f else None
                    rec[p + "_frl_n"] = f[1] if f else None
                    rec[p + "_dy"] = (a or f or (None, None, None, None))[3]
                    non = non_n = None
                    if kind == "p" and a and a[0] is not None and a[1]:
                        if f and f[0] is not None and f[1] is not None:
                            dn = a[1] - f[1]
                            if dn >= MIN_N:
                                non, non_n = round(100 * (a[0] - f[0]) / dn, 2), dn
                        elif not f and rec["count_frl"] == 0:
                            non, non_n = a[2], a[1]
                    rec[p + "_non"] = non
                    rec[p + "_non_n"] = non_n
                    any_data = any_data or a is not None
            if any_data or rec["index"] is not None:
                records.append(rec)

    df = pd.DataFrame(records)
    df.to_csv(DATA / "school_measures.csv", index=False)

    # Compact JSON for the page.
    codes = sorted(schools)
    idx = {c: i for i, c in enumerate(codes)}
    sch = [[c, schools[c]["name"], schools[c]["district"], schools[c]["type"],
            schools[c]["grades"], schools[c]["city"]] for c in codes]
    fields = ["ry", "pct_frl", "enroll", "index", "index_frl", "rating", "type"]
    mkeys = [f"{k}_{s}" for k in ("p", "g") for s in ("ela", "math")]
    rows = []
    for r in records:
        row = [idx[r["code"]]] + [clean(r[f]) for f in fields]
        for mk in mkeys:
            row += [clean(r[f"{mk}_{g}"]) for g in ("all", "all_n", "frl", "frl_n", "non", "non_n")]
        rows.append(row)
    data = {
        "built": pd.Timestamp.now().strftime("%Y-%m-%d"),
        "years": year_meta,
        "schools_cols": ["code", "name", "district", "type", "grades", "city"],
        "schools": sch,
        "row_cols": ["school"] + fields + [f"{mk}_{g}" for mk in mkeys
                                           for g in ("all", "all_n", "frl", "frl_n", "non", "non_n")],
        "rows": rows,
    }
    page = ROOT / "public" / "iowa-schools" / "data.json"
    page.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    print(f"{len(records)} school-years, {len(codes)} schools -> public/iowa-schools/data.json "
          f"({page.stat().st_size:,} bytes)", file=sys.stderr)


def first(*vals):
    return next((v for v in vals if v is not None), None)


def pct_scale(x):
    v = num(x)
    return v if v is not None and v <= 100 else None


def clean(v):
    if v is None:
        return None
    if isinstance(v, float):
        if math.isnan(v):
            return None
        return int(v) if v.is_integer() else round(v, 2)
    return v


if __name__ == "__main__":
    main()
