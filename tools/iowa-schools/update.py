"""Add any reporting year the state has published that the site doesn't have yet.

The ISPP data download page lists its reporting years in a <select>. Each run:

  1. read that list (one request);
  2. download every listed year with no complete copy in private-data/iowa-schools/raw/
     (a year is complete once download.py has written its `.complete` marker);
  3. rebuild public/iowa-schools/data.json and run test_output.py.

Any failure exits non-zero before anything is committed, so a year the state publishes in a
new shape stops the update instead of reaching the page. The Actions workflow
(.github/workflows/iowa-schools.yml) commits and deploys only when this succeeds and the
data changed.

Usage:
  python tools/iowa-schools/update.py               # add new years, rebuild, test
  python tools/iowa-schools/update.py --check       # only report what the state lists
  python tools/iowa-schools/update.py --refresh 2026  # download that year again (corrections)
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import download  # noqa: E402

LIST_URL = download.BASE + "/StateDistrictSchool/StateDetails"


def state_years():
    r = requests.get(LIST_URL, params={"DetailType": "Datadownload"},
                     headers={"User-Agent": download.UA}, timeout=60)
    r.raise_for_status()
    for sel in re.findall(r"<select[^>]*>(.*?)</select>", r.text, re.S):
        ys = [int(v) for v in re.findall(r'<option[^>]*value="(20\d\d)"', sel)]
        if ys:
            return sorted(ys)
    raise RuntimeError("no year list on the state's data download page; check the page")


def have_years():
    return sorted(int(p.name) for p in download.RAW.iterdir()
                  if p.is_dir() and p.name.isdigit() and (p / ".complete").exists())


def output(key, value):
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"{key}={value}\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--refresh", type=int, nargs="*", default=[])
    a = ap.parse_args()

    listed, have = state_years(), have_years()
    new = [y for y in listed if y not in have]
    print(f"State lists {listed}; site has {have}; new: {new or 'none'}")
    if a.check:
        output("new", " ".join(map(str, new)))
        return
    for y in a.refresh:
        if y not in listed:
            raise SystemExit(f"{y} is not on the state's list")
        shutil.rmtree(download.RAW / str(y), ignore_errors=True)
    todo = sorted(set(new) | set(a.refresh))
    output("years", " ".join(map(str, todo)))
    if not todo:
        print("Nothing to do.")
        return
    for y in todo:
        # A half-finished earlier attempt is started over.
        d = download.RAW / str(y)
        if d.exists() and not (d / ".complete").exists():
            shutil.rmtree(d)
    download.main(todo)
    for script in ("build_data.py", "test_output.py"):
        subprocess.run([sys.executable, str(HERE / script)], check=True)
    print(f"Added {todo}.")


if __name__ == "__main__":
    main()
