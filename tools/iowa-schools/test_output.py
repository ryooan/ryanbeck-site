"""Checks on private-data/iowa-schools/school_measures.csv after build_data.py.

Run: python tools/iowa-schools/test_output.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def main():
    d = pd.read_csv(ROOT / "private-data" / "iowa-schools" / "school_measures.csv")
    problems = []
    for subj in ("ela", "math"):
        p = f"p_{subj}"
        both = d.dropna(subset=[f"{p}_all", f"{p}_frl", f"{p}_non"])
        # Range
        bad = both[(both[f"{p}_non"] < 0) | (both[f"{p}_non"] > 100)]
        if len(bad):
            problems.append(f"{p}: {len(bad)} not-low-income rates outside 0-100")
        # Minimum group size
        small = both[both[f"{p}_non_n"] < 20]
        if len(small):
            problems.append(f"{p}: {len(small)} derived groups under 20 students")
        # The two groups must recombine into the all-students rate (rounding tolerance)
        recomb = (both[f"{p}_frl"] * both[f"{p}_frl_n"] + both[f"{p}_non"] * both[f"{p}_non_n"]) / (
            both[f"{p}_frl_n"] + both[f"{p}_non_n"])
        off = both[(recomb - both[f"{p}_all"]).abs() > 0.6]
        if len(off):
            problems.append(f"{p}: {len(off)} rows where groups don't recombine to all students")
        n_off = both[both[f"{p}_frl_n"] + both[f"{p}_non_n"] != both[f"{p}_all_n"]]
        if len(n_off):
            problems.append(f"{p}: {len(n_off)} rows where group sizes don't add up")
        print(f"{p}: {len(both)} school-years with all three groups; "
              f"mean all {both[f'{p}_all'].mean():.1f}, low-income {both[f'{p}_frl'].mean():.1f}, "
              f"not low-income {both[f'{p}_non'].mean():.1f}")
    # Growth should never have a not-low-income value
    for subj in ("ela", "math"):
        if d[f"g_{subj}_non"].notna().any():
            problems.append(f"g_{subj}: not-low-income growth present")
    # Every test year should have every subject and measure for most schools. (2018 reading
    # and 2019 reading growth were once lost to the state's "Reading" label.)
    for col in ("p_ela_all", "p_math_all", "g_ela_all", "g_math_all", "p_ela_frl", "p_math_frl"):
        per = d.groupby("ry")[col].count()
        thin = per[per < 900]
        if len(thin) or set(per.index) != set(d.ry.unique()):
            problems.append(f"{col}: too few schools in years {dict(thin)}")
    # Every downloaded year must reach the page. build_data skips a year with no
    # assessment data (right for 2020, when there was no spring test), so a new
    # year that downloaded empty would otherwise be committed as "added" while
    # the page never shows it. Reporting year = folder name.
    raw = ROOT / "private-data" / "iowa-schools" / "raw"
    done = {int(f.parent.name) for f in raw.glob("*/.complete")}
    missing = sorted(done - {2020} - set(int(y) for y in d.ry.unique()))
    if missing:
        problems.append(f"downloaded years with no rows in the build: {missing}")
    if problems:
        raise SystemExit("FAIL\n" + "\n".join(problems))
    print("OK")


if __name__ == "__main__":
    main()
