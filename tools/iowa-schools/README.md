# Iowa schools by family income

The page at `/iowa-schools/` (`public/iowa-schools/`) compares Iowa schools'
state test results within income groups, from the Iowa School Performance Profiles
(ISPP) data download. It started as a private Claude artifact in
`projects/personal/iowa-school-income-comparison/` (workspace), whose `AGENTS.md` holds the
data notes; the code and data live here since 2026-12-18 so the update can run in Actions.

| File | What it does |
| --- | --- |
| `update.py` | Reads the state's year list; downloads any year not yet here, rebuilds, tests |
| `download.py` | Downloads one year's measures and summary spreadsheets (GET endpoints) |
| `build_data.py` | Raw spreadsheets -> `public/iowa-schools/data.json` |
| `test_output.py` | Range, recombination and coverage checks; fails the update on any problem |

Raw downloads: `private-data/iowa-schools/raw/<year>/` (committed, not served). A year
counts as present once its `.complete` marker exists.

`.github/workflows/iowa-schools.yml` runs `update.py` every Monday, commits a new year and
deploys. Run it by hand with `refresh` to re-download a year the state corrected.

```
pip install -r tools/iowa-schools/requirements.txt
python tools/iowa-schools/update.py --check      # what the state lists
python tools/iowa-schools/update.py              # add new years
```

## When a new year fails the checks

A year whose download page lists no schools is never marked `.complete` (the weekly run tries again),
and `test_output.py` fails if any downloaded year other than 2020 (no spring test) is missing from
the build, so an empty year can't be committed as "added".

Usually the state changed a label or a test. 2026 is the example: "Percent Proficient"
became "Meeting Grade-Level Expectations" when Iowa LEAD replaced ISASP. Fix
`build_data.py`, and if a new test started, add a break in `panelOpts` in the page
(`breaks: ... {x: <year - .5>, t: 'New test'}`) and the About text.
