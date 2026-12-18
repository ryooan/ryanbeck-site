"""Download Iowa School Performance Profiles (ISPP) data files for every public school.

The ISPP Data Download page (iaschoolperformance.gov) builds its spreadsheets from plain GET
endpoints; this script calls the same ones the page's buttons call:

  StateDetails?DetailType=Datadownload&y=YEAR      -> district keys (checkboxes)
  GetSchoolsDatadownload?DistKeyValues=..&year=..  -> school keys + measure keys
  MeasuresDatadownloadExport?KeyValues=..&SchoolKeyValues=..&year=..  -> learning measures xlsx
  SchoolsDatadownloadExport?KeyValues=..&year=..   -> school summary xlsx

Files land in private-data/iowa-schools/raw/<year>/ as batch_NN files. Raw files are never edited.

Usage: python tools/iowa-schools/download.py 2026 2025
(update.py calls this for any year the state lists that we don't have.)
"""
import json
import re
import sys
import time
from pathlib import Path

import requests

BASE = "https://www.iaschoolperformance.gov/ECP"
ROOT = Path(__file__).resolve().parents[2]  # the site repo
RAW = ROOT / "private-data" / "iowa-schools" / "raw"
BATCH = 150
# The site's origin lives in site.config.json only (see CLAUDE.md, "Known placeholders").
ORIGIN = json.loads((ROOT / "site.config.json").read_text(encoding="utf-8"))["origin"]
UA = f"Iowa schools updater (+{ORIGIN}/iowa-schools/)"
# Assessment measures only. On the 2026 page: 6 = Assessment Participation, 8 = Growth,
# 27 = Meeting Grade-Level Expectations. Keys are looked up by label each run.
WANTED_RE = re.compile(r"Participation|Growth|Grade-Level|Proficien|Scale Score|Achievement", re.I)
SKIP_RE = re.compile(r"English Language|Attendance", re.I)


def checkbox_values(html, container_id):
    m = re.search(r'id="%s"(.*?)</div>\s*</div>' % container_id, html, re.S)
    if not m:
        raise RuntimeError(f"no #{container_id} on page")
    block = m.group(1)
    out = []
    for inp in re.finditer(r"<input[^>]*type=[\"']checkbox[\"'][^>]*>([^<]*)", block, re.S):
        tag = inp.group(0)
        v = re.search(r'value="([^"]*)"', tag)
        if v and v.group(1) != "on":
            out.append((v.group(1), inp.group(1).strip()))
    return out


def get(session, path, **params):
    for attempt in range(4):
        try:
            r = session.get(BASE + path, params=params, timeout=180)
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            if attempt == 3:
                raise
            print(f"  retry after {e}", flush=True)
            time.sleep(5 * (attempt + 1))


def labels_after_inputs(html, container_id):
    """Measure checkboxes: label text sits after each input inside the container."""
    m = re.search(r'id="%s"(.*?)</div>\s*</div>' % container_id, html, re.S)
    block = m.group(1)
    # Each checkbox is followed by an ASP.NET hidden "false" input, and the label text
    # follows that hidden input.
    pairs = re.findall(r'<input[^>]*value="([^"]*)"[^>]*>\s*([^<]*)', block)
    out = []
    for i, (v, _) in enumerate(pairs):
        if v.isdigit():
            label = pairs[i + 1][1].strip() if i + 1 < len(pairs) else ""
            out.append((v, label))
    return out


def main(years):
    s = requests.Session()
    s.headers["User-Agent"] = UA
    for year in years:
        out = RAW / str(year)
        out.mkdir(parents=True, exist_ok=True)
        # The site keeps the chosen year in the session: without visiting the state summary
        # first, StateDetails redirects to the home page.
        get(s, "/Home/Index")
        get(s, "/StateDistrictSchool/StateSummary", y=year)
        page = get(s, "/StateDistrictSchool/StateDetails", DetailType="Datadownload", y=year).text
        districts = [v for v, _ in checkbox_values(page, "checkboxesDistrict")]
        print(f"{year}: {len(districts)} districts", flush=True)
        page = get(s, "/StateDistrictSchool/GetSchoolsDatadownload",
                   DistKeyValues=",".join(districts), year=year).text
        (out / "schools_page.html").write_text(page, encoding="utf-8")
        # Only selectedSchools inputs: the container's regex also reaches the measure checkboxes.
        schools = re.findall(r'name="selectedSchools\[\d+\]\.isSelected"[^>]*type="checkbox" value="(\d+)"', page)
        if not schools:
            # Never mark a year complete with nothing in it: the state may have
            # changed its page markup, or listed the year before posting data.
            # Without .complete the next weekly run simply tries again.
            raise SystemExit(f"{year}: no schools found on the download page; "
                             "the page markup may have changed. Nothing marked complete.")
        measures = labels_after_inputs(page, "checkboxesMeasures")
        # Labels differ across years (older years say "Proficiency"), so match by pattern.
        keys = [v for v, t in measures if WANTED_RE.search(t) and not SKIP_RE.search(t)]
        print(f"{year}: {len(schools)} schools; measures {measures}; using {keys}", flush=True)
        if not keys:
            raise RuntimeError("no assessment measures found; check the page")
        for i in range(0, len(schools), BATCH):
            n = i // BATCH
            batch = ",".join(schools[i:i + BATCH])
            for kind, path, params in [
                ("measures", "/StateDistrictSchool/MeasuresDatadownloadExport",
                 dict(KeyValues=",".join(keys), SchoolKeyValues=batch, year=year)),
                ("summary", "/StateDistrictSchool/SchoolsDatadownloadExport",
                 dict(KeyValues=batch, year=year)),
            ]:
                f = out / f"{kind}_{n:02d}.xlsx"
                if f.exists() and f.stat().st_size > 0:
                    continue
                r = get(s, path, **params)
                if "spreadsheetml" not in r.headers.get("content-type", ""):
                    raise RuntimeError(f"{kind} batch {n}: got {r.headers.get('content-type')}")
                f.write_bytes(r.content)
                print(f"  {kind} {n:02d}: {len(r.content):,} bytes", flush=True)
                time.sleep(1)
        # update.py treats a year as present only once every batch has landed.
        (out / ".complete").write_text(f"{len(schools)} schools\n", encoding="utf-8")


if __name__ == "__main__":
    main([int(y) for y in sys.argv[1:]] or [2026])
