/* Walks every .html under public/ and fails if an internal href or src points
   at a file that doesn't exist. Cheap insurance against a bad rename.
 *
 * Recursive on purpose: it used to read only the top level, so anything in a
 * subdirectory was neither checked nor able to have its own links checked.
 * That was harmless while public/ was flat and stopped being so when the
 * forecasting dashboard moved into public/forecasting/. */
import { readdirSync, readFileSync, existsSync, statSync } from 'node:fs';
import { join, resolve, dirname, relative } from 'node:path';

const ROOT = resolve('public');

/* The ryanbeckauthor archive is a mirror of the old site as it was actually
   served. A dead link inside it is a historical fact about that site, not a
   defect in this one -- works.html has pointed at a missing /works/SEER.html
   for years. Fixing them would make the archive a fiction, so it is not
   walked. Links INTO it from the live pages are still checked, because those
   are ours. */
const ARCHIVE = 'ryanbeckauthor';
/* Paths the Worker answers (Igor's links, the app routes, /api/*), read from
   wrangler.toml's run_worker_first rather than kept by hand: a hand list here
   once passed a link to /igor/me one deploy before the Worker routed it. */
const WORKER_FIRST = (readFileSync(resolve('wrangler.toml'), 'utf8')
  .match(/run_worker_first\s*=\s*\[([^\]]*)\]/) || [, ''])[1]
  .match(/"[^"]+"/g)?.map((s) => s.slice(1, -1)) || [];
const workerAnswers = (path) => WORKER_FIRST.some((p) => p.endsWith('/*')
  ? path.startsWith(p.slice(0, -1)) : path === p);

/* html_handling = "none": a URL that is not a file is served only if a plain
   _redirects rule names it exactly. A directory on disk is NOT enough (that
   passed /ryanbeckauthor/vaccines/, a live 404), nor is a pretty URL whose
   .html exists but has no rule. */
const RULES = new Set(readFileSync(join(ROOT, '_redirects'), 'utf8').split(/\r?\n/)
  .map((l) => l.trim()).filter((l) => l && !l.startsWith('#'))
  .map((l) => l.split(/\s+/)[0]).filter((s) => !/[*:]/.test(s)));
const isFile = (p) => { try { return statSync(p).isFile(); } catch { return false; } };

function walk(dir) {
  const out = [];
  for (const name of readdirSync(dir)) {
    if (name === ARCHIVE) continue;
    const full = join(dir, name);
    if (statSync(full).isDirectory()) out.push(...walk(full));
    else if (name.endsWith('.html')) out.push(relative(ROOT, full));
  }
  return out;
}
const pages = walk(ROOT);
const problems = [];

for (const page of pages) {
  const html = readFileSync(join(ROOT, page), 'utf8');
  const refs = [...html.matchAll(/(?:href|src)="([^"]+)"/g)].map((m) => m[1]);
  for (const ref of refs) {
    if (/^(https?:|mailto:|data:|#)/.test(ref)) continue;
    let clean = ref.split('#')[0].split('?')[0];
    if (!clean) continue;
    /* A relative href resolves against the page's own directory, not the
       root. Treating them all as root-relative passed subdirectory links
       that would 404 in a browser. */
    /* A URL path is percent-encoded; the file on disk is not. The archive
       has posts named "Robots-and-Rubik's-Cubes.html", linked as %27, and a
       literal comparison called every one of them broken. The server itself
       redirects the encoded form to the decoded one and serves it. */
    try { clean = decodeURIComponent(clean); } catch { /* leave as-is */ }
    const urlPath = clean.startsWith('/')
      ? clean
      : '/' + join(dirname(page), clean).split('\\').join('/').replace(/^\.\//, '');
    const target = join(ROOT, urlPath);
    const ok = isFile(target) || RULES.has(urlPath) || workerAnswers(urlPath);
    if (!ok) problems.push(`${page} -> ${ref}`);
  }
}

if (problems.length) {
  console.error('Broken internal links:\n  ' + problems.join('\n  '));
  process.exit(1);
}
console.log(`OK — ${pages.length} pages, no broken internal links.`);
