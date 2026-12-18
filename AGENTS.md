<!-- AI-CONTEXT
project: personal-website
domain: personal
group:
stack: HTML/CSS/JS, Cloudflare Worker + app service bindings; sibling React/Vite March Madness with D1/R2 and MTG Worker; StPageFlip
hosting: Cloudflare personal account; ryanrobertbeck.com; live = master, deployed by GitHub Actions on every push and data commit (working since 2026-11-10)
status: active
patterns: cloudflare-workers-static-site
shared-env: COMTRADE_API_KEY (fetch_semiconductors.py; also an Actions secret)
-->

# personal-website (ryanbeck-site)

Ryan Beck's personal site: a drawn portal-hall landing page, four interior pages,
an about page rendered as a book, and one Cloudflare Worker for `/api/*`.

## To do: Ryan reviews the written copy

**Copy review (Ryan): PENDING** (asked 2026-12-18). Ryan wants to read every word on the site himself.
A scheduled task (`website-copy-review-reminder`, Mon and Thu mornings) reminds him while this line
says PENDING, and Claude mentions it at the end of conversations. When Ryan says it's done, change
PENDING to DONE with the date, and disable that task.

What to review:
- `copy/*.md`: every hand-written page, the project cards and the dashboard text. Easiest in the
  browser: `npm run edit`, then open http://localhost:8788 and use the tab on the right edge.
- Ryan approved the Iowa schools card and page copy on 2026-12-18. The page lives in
  `public/iowa-schools/index.html`. Its math example uses all school levels and a 51% statewide
  average for 2025–26. Keep the 2026 example link fixed when the selected year changes.
- Not in `copy/`, so read these pages directly: `privacy.html`, `not-human.html` (the story, verbatim), the Igor pages
  (generated from the igor-discord-bot repo) and the 19 migrated blog posts (Ryan's own old posts).
- Found in the 2026-12-18 review, Ryan's call: 8 images in the migrated posts have no alt text
  (3 in the vice-president post, 5 in the Robinhood post); about 12 external links in old posts
  are dead (could point at the Wayback Machine); the Projects page's GitHub button now goes to
  github.com/ryooan (it went to github.com's homepage), and its section heading and intro are blank.

## Live release, September 25, 2026

Live at https://ryanrobertbeck.com on personal Cloudflare account
Ryan's personal Cloudflare account, with Ryan's launch authorization.
Namecheap registration uses Cloudflare DNS; www redirects to the canonical host.

| Service | Deployed source | Worker version |
| --- | --- | --- |
| Website / | `master`, deployed by `deploy.yml` on every push and after each forecasting data commit (CI working since 2026-11-10; verified `cb364ce` → Worker `b88b6b3c`, 2026-11-11 02:34 UTC); last hand deploy `6d53442` on 2026-10-21 | follows `master` |
| www redirect | c38b0ce | 88431447-62a8-4c56-8ed6-296cb9b60011 |
| /march-madness/ | 4e7fadf | 373eebb9-9922-4a43-9f33-b69fe33175ab |
| /mtg-cheat-sheet/ | f10af98 | b50c5e21-ef54-453b-9631-4bd98a287fa2 |

D1 `march-madness` (a3530b66-c736-4728-9a80-d7b7da106fc6) has migrations
0001-0004 and finalized 2026 revision 2. Private R2 `march-madness-private`
has indefinite retention on `final/`. Production secrets are installed. The
15-minute Worker cron is active. A production refresh, immutable final archive,
encrypted backup, hash-checked local download and offline restore into a new
SQLite database succeeded (one season and two snapshots). MTG keeps its existing
FeedbackStore/community queue and daily update workflow. No feedback was submitted
by the launch checks. Only dashboard-linked CSVs are publicly downloadable.

Verified HTTPS root, projects, blog, old author site, dashboards, privacy, both app
routes and www path/query redirect. Browser checks show the live MTG About copy,
archived bracket and Google sign-in button. Ryan confirmed production Google login works. Cross-device account saving still needs an owner check. Google client ID is configured;
production demo login is disabled. Historical availability coverage remains empty.

Local automatic backup registration was denied by Windows. The first backup is
already downloaded; the recurring task is NOT installed. Run the installer once
from an Administrator PowerShell under Ryan's account (see domain-launch-checklist).
The cloud cron/backups do not depend on that Windows task. Original Vercel remains
available for old-browser bracket transfers. Website source is public at
github.com/ryooan/ryanbeck-site (since 2026-10-20); Metaculus work data in the
recovered archive was purged from the history first (see private-data/README.md).

Ryan was reminded before publication and deferred the MTG definitions and the Help
Improve empty-list wording until after launch; both were completed later on
2026-09-25 (see docs/domain-launch-checklist.md).

## Known problems (checked 2026-11-10)

- ~~`/api/substack` returned the 404 page in production.~~ **Fixed 2026-10-20**
  (`755b4e0`, Worker version `680a7201`): `/api/*` is now in `run_worker_first`
  in both `wrangler.toml` and the generated `.deploy/wrangler.json`, and
  `npm test` fails if it drops out of either. Verified live: `/api/substack`
  returns JSON and the blog renders it. `/api/subscribe` is now reachable too;
  it answers GET with 405 and still does nothing with a POSTed address
  (CLAUDE.md task 3 is Ryan's call).
- ~~Dashboard data frozen at late August 2026 while labeled Live.~~ **Fixed
  2026-10-20.** The data was refreshed by hand and deployed (Worker `6aca3636`),
  and the repo now has a public remote so `forecasting.yml` can run on GitHub.
  A live series now drops to **Out of date** once its newest row is older than
  its source allows (`EXPECT_DAYS` in `build_page.py`, repeated in the browser by
  `public/assets/js/freshness.js`), so a stopped refresh shows on the page.
  ~~CI deploys failing.~~ **Fixed 2026-11-10:** every `Deploy` and `Forecasting data`
  run from 2026-10-21 failed at its deploy step because the `CLOUDFLARE_API_TOKEN`
  Actions secret did not exist (the fetch-and-commit half worked, so ~20 bot data
  commits sat undeployed). Ryan created the token ("Edit Cloudflare Workers" template,
  scoped to the personal account and the `ryanrobertbeck.com` zone; no DNS permission
  needed) and added it. Manual `Deploy` run 42946222862 shipped `cf3a30b`; the files
  changed since 10-21 matched live; then `Forecasting data` run 42946509386 committed
  `cb364ce` and deployed it (Worker `b88b6b3c`), proving the daily chain.
- The www, March Madness and MTG rows in the table above are launch-day
  versions. MTG has since been redeployed from its own project.

## Read these, in order

This file is only the workspace adapter. The project's real documentation:

1. `HANDOFF.md` — orientation and current state
2. `CLAUDE.md` — how the tricky parts work and every trap found the hard way.
   **Read it before touching the landing page or the book.**
3. `README.md` — file tree and feature summaries
4. `HOSTING.md` — deployment options and the Astro question

The git history is a decision log — commit messages say why, not just what.

## Workspace notes

- App integration implemented locally 2026-09-25: /mtg-cheat-sheet/ and
  /march-madness/ route to sibling Workers, linked from Projects. MTG retains
  its existing feedback store. March Madness has yearly D1 brackets, Google
  sign-in, frozen seasons and private backups. Production resources and domain routing are live; Ryan verified production Google login. Read HOSTING.md, docs/cloudflare-costs.md
  and the sibling March Madness docs/OPERATIONS.md for launch requirements.

- Iowa schools by family income (added 2026-12-18): School detail and reports include the
  low-income enrollment share and an enrollment-weighted Iowa comparison. About explains
  income thresholds and reporting changes. Interactive charts show yearly values on hover,
  touch or arrow keys. About and the footer link to the selected Iowa reporting year. Shareable links (2026-12-18): the address bar always holds `?schools=<8-digit codes>&year=&group=&measure=&subject=&level=` (defaults left out), "Copy link to these schools" copies it, and a link's values win over the visitor's saved state. The scatter title's (i) button shows the first two paragraphs of About's "How to read the scatterplot", verbatim; keep them in step if that copy changes. About flows its sections in two columns (the first spans both). Every chart has a Copy PNG button (`copyChart`): it reuses the report's light-mode `pdfSvg` export, adds the chart's title, caption and a credit, and copies a 2x PNG; where a browser can't copy images it downloads the PNG instead. Source in `public/iowa-schools/` (page +
  `data.json`), pipeline in `tools/iowa-schools/` (README there), raw state spreadsheets in
  `private-data/iowa-schools/raw/` (committed, not served). `.github/workflows/iowa-schools.yml`
  checks the state's year list every Monday and, when a new reporting year appears, downloads,
  rebuilds, tests, commits and deploys; a failed check stops it before any commit. Served at
  `/iowa-schools/`; `/iowa-schools` 301s there because the page fetches `data.json` relatively. The page started
  as a private artifact; its data notes are in `projects/personal/iowa-school-income-comparison/AGENTS.md`.

- Data publication boundary (2026-09-25): no data archive page. Only CSVs
  linked by actual dashboard pages may be served. Recovered datasets and the
  build manifest belong in `private-data/forecasting/`, never `public/`.
  `tools/forecasting/public-csvs.json` controls fetcher publication;
  `npm test` rejects any extra served dataset. The old author-site archive
  is separate and remains available.

- As of 2026-09-25, `npm run blog-build` generates modern versions of the
  19 archived posts under `public/posts/`, preserving their prose and media.
  Sources stay in `public/ryanbeckauthor/`; Python dependencies are in
  `tools/requirements.txt`. Validate with `python tools/check-blog.py`.
  The Blog page links both the modern posts and the explorable original site.

- Dashboard copy/layout updated 2026-09-25: the landing page has a short
  overview and a table grouped by subject page (Series, State, Data through).
  Explanations across all dashboard pages are concise; avoid em dashes and
  rhetorical contrasts. Keep generated HTML and editable copy in sync.

- Dev server: `.claude/launch.json` at the workspace root has a
  `personal-website` entry running the website on port 8787 (serves the
  static site *and* `/api/*`). Prefer it over `npm run serve` (python, :8000),
  which ignores `_redirects` — every pretty URL 404s under it.
- `wrangler.toml` sets `html_handling = "none"` because `_redirects` owns the
  pretty URLs — the platform default combines with the `200` rewrites into an
  infinite redirect loop (found and fixed 2026-08-18).
- Integrated development: `npm run dev` builds apps, migrates local D1 and runs
  three Workers (8787, 8791, 8792). `npm run edit` provides the 8788 editor.
- Checks: `npm test` checks links, docs, origin consistency and public datasets.
  `check-docs.mjs` asserts the docs still describe the code, so a doc edit
  that names a file has to name a real one.
- The repo branch is `master`, pushed to the **public** GitHub repo
  `ryooan/ryanbeck-site` (2026-10-20). `deploy.yml` deploys on every push to
  master, by hand, and after a forecasting data commit. `npm run deploy` from
  this machine still works. Both paths regenerate `.deploy/wrangler.json` from
  `wrangler.toml` (`tools/site-deploy-config.py`, run by `predeploy`).
  Secrets: `CLOUDFLARE_API_TOKEN` (personal account) and `COMTRADE_API_KEY`.
  Nothing secret may be committed, and `private-data/local/` stays gitignored.
- **The history was rewritten on 2026-10-20** (git filter-repo, before the first
  push) to remove Metaculus work data, so every commit hash changed. The docs
  cite the new hashes. The old history is in
  `%USERPROFILE%\backups\personal-website\personal-website-pre-public-2026-10-20.bundle`.
- The hosting approach is written up as a reusable pattern at
  `hub/wiki/architecture/patterns/cloudflare-workers-static-site.md` — read it
  before starting another Cloudflare project, especially the `html_handling`
  and cache-header traps.

- Launch follow-up requested 2026-09-25 (MTG definitions, Help Improve empty-list
  wording): completed 2026-09-25, recorded in docs/domain-launch-checklist.md.

Launch preparation 2026-09-25: private D1 march-madness created and seeded
(a3530b66-c736-4728-9a80-d7b7da106fc6), finalized 2026 revision 2, 68 teams.
Production secrets were generated in the March Madness gitignored private-data
directory and installed at launch. The privacy page is live at /privacy.
Igor's (the Discord bot's) homepage is /igor/ (served by `worker/index.js`, since `_redirects` is full: `/igor` and `/igor/` are in `run_worker_first`, and `/igor` 308s to `/igor/`). `/igor/discord` (also in `run_worker_first`, 2026-11-21) 302s to the Igor's Lab invite, https://discord.gg/J7T2jFNheB: a short address for Igor's Discord server; a new invite code means changing that one line.

**Igor launch links (2026-12-08).** `/igor/?src=X`, `/igor/discord?src=X` and `/igor/add?src=X` (Igor's install link; 302 to Discord's authorize page), `/igor/me?src=X` (2026-12-14: Igor added to a person's own account, kind `me`; 302 to the authorize page with `integration_type=1`; also `/igor/<venue>/me`, and listed in `run_worker_first` and `tools/check-links.mjs`, `d39e413`) each write one key to Workers KV `igor-links` (binding `IGOR_LINKS`, id in `wrangler.toml`): `<visit|lab|add|installed|cancelled>:<src>:<ISO time>:<random>`, 180-day expiry, no IP/UA/cookie; link-preview bots are skipped. **Venue paths (2026-12-08)** for places that show links bare, like Discord: `/igor/na`, `/igor/na/add`, `/igor/na/lab` (and `pve`, `eu`, and for Reddit `reddit`, `wow`, `discordapp`, `sideproject`, `wowaddons`) count as `src` `na-forum`, `pve`, `eu-pvp`, `r-wowforever`, `r-wow`, `r-discordapp`, `r-sideproject`, `r-wowaddons` (`IGOR_VENUES` in `worker/index.js`; each path is also in `run_worker_first`); the homepage served there has its own add and Lab buttons relabeled with that venue. `/igor/added` is the install redirect, used only once `IGOR_REDIRECT` in `worker/index.js` is true, which needs `https://ryanrobertbeck.com/igor/added` added under OAuth2 > Redirects in Igor's developer portal first (the API ignores `redirect_uris`); until then installs are matched to `add` clicks by time. Counted by `igor-discord-bot/scripts/launch-stats.ts`; the privacy page's "Igor links" section describes it. KV, not D1, because the CI token is the Edit Workers template.
Its privacy policy, terms and DOINK setup guide are at /igor/privacy.html, /igor/terms.html and /igor/doink.html
(added 2026-11-12). They're generated from `projects/personal/igor-discord-bot/docs/` (the homepage from `docs/igor-home.html`):
run `npm run build-site -- --site ../personal-website` there; don't edit `public/igor/` by hand.
**`_redirects` limits: 2,000 static rules, 100 dynamic**, and Cloudflare counts every rule after the first
wildcard as dynamic. The file hit 100 that way and one more rule failed the deploy on 2026-11-12 (`cb0d1d9`,
reverted). Since 2026-12-18 plain rules come first and the wildcards last (10 dynamic); confirmed with
non-deployed `wrangler versions upload` tests, and `check-docs.mjs` fails if a plain rule lands after a wildcard.
Workers plan could not be read with the CLI token; Ryan must confirm it.

Homepage URL (2026-09-25): navigation links use `/`; `/index.html` permanently redirects to `/`, retaining query parameters. Verified live root returns 200 and old links redirect.
