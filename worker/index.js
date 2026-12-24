/**
 * Everything static is served by Cloudflare's asset layer before this runs.
 * The Worker handles /api/* and forwards the two integrated project apps.
 */

/* The site's address comes from site.config.json, the one place it is
   defined. Wrangler bundles the JSON import at deploy time. */
import SITE from '../site.config.json';
const SITE_HOST = SITE.origin.replace(/^https?:\/\//, '');

const SUBSTACK_FEED = 'https://themissingnuance.substack.com/feed';

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (url.pathname === "/index.html") {
      url.pathname = "/";
      return Response.redirect(url.href, 308);
    }

    if (url.pathname === '/mtg-cheat-sheet' || url.pathname.startsWith('/mtg-cheat-sheet/')) return env.MTG.fetch(request);
    if (url.pathname === '/march-madness' || url.pathname.startsWith('/march-madness/')) return env.MARCH_MADNESS.fetch(request);

    // Igor's homepage: /igor -> /igor/, which serves public/igor/index.html. (Done
    // here when _redirects was at its rule limit; that was fixed 2026-12-18.)
    if (url.pathname === '/igor') {
      url.pathname = '/igor/';
      return Response.redirect(url.href, 308);
    }
    if (url.pathname === '/igor/') {
      logIgorLink(request, env, ctx, 'visit', url.searchParams.get('src'));
      return env.ASSETS.fetch(new Request(new URL('/igor/index.html', url), request));
    }
    // Igor's Lab, his Discord server: a short address that outlives any one invite code.
    // 302, not permanent, so a new invite only needs this line changed.
    if (url.pathname === '/igor/discord') {
      logIgorLink(request, env, ctx, 'lab', url.searchParams.get('src'));
      return Response.redirect('https://discord.gg/J7T2jFNheB', 302);
    }
    // Igor's install link, tagged by where it was posted: /igor/add?src=reddit.
    if (url.pathname === '/igor/add') return igorAdd(request, env, ctx, url);
    // Igor added to a person's own Discord account (2026-12-14): /wow card, claim and mine in any server or DM.
    if (url.pathname === '/igor/me') return igorMe(request, env, ctx, url);
    // "Try it now": the box at the top of the homepage. /igor/tried is its beacon: a card was drawn (never whose).
    if (url.pathname === '/igor/try') return Response.redirect(new URL('/igor/' + (igorSrc(url.searchParams.get('src')) ? '?src=' + igorSrc(url.searchParams.get('src')) : '') + '#try', url).href, 302);
    if (url.pathname === '/igor/tried') {
      if (request.method === 'POST') logIgorLink(request, env, ctx, 'try', url.searchParams.get('src'));
      return new Response(null, { status: 204 });
    }
    // Venue paths for places that show links bare (Discord): /igor/na, /igor/na/add, /igor/na/lab
    // count like ?src=na-forum without a query string in the post.
    const venue = url.pathname.match(/^\/igor\/([a-z]+)(\/add|\/lab|\/me|\/try)?\/?$/);
    if (venue && IGOR_VENUES[venue[1]]) {
      const src = IGOR_VENUES[venue[1]];
      if (venue[2] === '/add') return igorAdd(request, env, ctx, url, src);
      if (venue[2] === '/me') return igorMe(request, env, ctx, url, src);
      if (venue[2] === '/try') return Response.redirect(new URL('/igor/' + venue[1] + '#try', url).href, 302);
      if (venue[2] === '/lab') {
        logIgorLink(request, env, ctx, 'lab', src);
        return Response.redirect('https://discord.gg/J7T2jFNheB', 302);
      }
      logIgorLink(request, env, ctx, 'visit', src);
      // The page's own add and Lab buttons carry ?src=site; give them this venue instead.
      const page = await env.ASSETS.fetch(new Request(new URL('/igor/index.html', url), request));
      const html = (await page.text()).replaceAll('?src=site', '?src=' + src);
      return new Response(html, { status: page.status, headers: page.headers });
    }
    // Discord sends the browser back here after an install made through /igor/add
    // (only once IGOR_REDIRECT is registered in the developer portal; see igorAdd).
    if (url.pathname === '/igor/added') return igorAdded(request, env, ctx, url);

    if (url.pathname === '/api/substack') return substack(request, ctx);
    if (url.pathname === '/api/subscribe') return subscribe(request, env);

    if (url.pathname.startsWith('/api/')) {
      return json({ error: 'not found' }, 404);
    }

    return env.ASSETS.fetch(request);
  },
};

/* ------------------------------------------------------------------ *
 * GET /api/substack — the latest posts from The Missing Nuance.
 * Substack's RSS has no CORS headers, so the browser can't read it
 * directly; we fetch it here and hand back clean JSON.
 * ------------------------------------------------------------------ */
async function substack(request, ctx) {
  const cache = caches.default;
  const key = new Request(new URL('/api/substack', request.url).toString(), { method: 'GET' });

  const hit = await cache.match(key);
  if (hit) return hit;

  let posts = [];
  try {
    const res = await fetch(SUBSTACK_FEED, {
      headers: { 'user-agent': SITE_HOST + '/1.0' },
      cf: { cacheTtl: 1800, cacheEverything: true },
    });
    if (!res.ok) throw new Error('feed ' + res.status);
    posts = parseFeed(await res.text()).slice(0, 8);
  } catch (err) {
    // Never break the page over this — the client keeps its static list.
    return json({ error: String(err), posts: [] }, 200, 60);
  }

  const out = json({ posts }, 200, 1800);
  ctx.waitUntil(cache.put(key, out.clone()));
  return out;
}

function parseFeed(xml) {
  const items = [...xml.matchAll(/<item>([\s\S]*?)<\/item>/g)];
  return items.map(([, block]) => {
    const tag = (name) => {
      const m = block.match(
        new RegExp(`<${name}[^>]*>(?:<!\\[CDATA\\[)?([\\s\\S]*?)(?:\\]\\]>)?<\\/${name}>`)
      );
      return m ? m[1].trim() : '';
    };
    const strip = (s) => decode(s.replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ').trim();
    const blurb = strip(tag('description'));
    return {
      title: strip(tag('title')),
      link: tag('link'),
      date: tag('pubDate'),
      blurb: blurb.length > 190 ? blurb.slice(0, 187).trimEnd() + '…' : blurb,
    };
  });
}

/* Substack's feed is full of numeric and named entities. */
function decode(s) {
  return s
    .replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(Number(n)))
    .replace(/&#x([0-9a-f]+);/gi, (_, n) => String.fromCodePoint(parseInt(n, 16)))
    .replace(/&(amp|lt|gt|quot|apos|nbsp|hellip|mdash|ndash|rsquo|lsquo|ldquo|rdquo);/g, (_, e) =>
      ({ amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ',
         hellip: '…', mdash: '—', ndash: '–', rsquo: '\u2019', lsquo: '\u2018',
         ldquo: '\u201c', rdquo: '\u201d' }[e]));
}

/* ------------------------------------------------------------------ *
 * POST /api/subscribe — newsletter signup.
 * Right now this only validates and echoes. Wire it to whichever list
 * you actually use (Substack, Buttondown, Kit) by filling in the TODO.
 * ------------------------------------------------------------------ */
async function subscribe(request, env) {
  if (request.method !== 'POST') return json({ error: 'POST only' }, 405);

  let email = '';
  const type = request.headers.get('content-type') || '';
  if (type.includes('application/json')) {
    email = (await request.json().catch(() => ({}))).email || '';
  } else {
    email = (await request.formData().catch(() => new FormData())).get('email') || '';
  }
  email = String(email).trim().toLowerCase();

  if (!/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(email)) {
    return json({ error: 'that does not look like an email address' }, 400);
  }

  // TODO — pick one:
  //
  // Buttondown:
  //   await fetch('https://api.buttondown.email/v1/subscribers', {
  //     method: 'POST',
  //     headers: { authorization: `Token ${env.BUTTONDOWN_TOKEN}`, 'content-type': 'application/json' },
  //     body: JSON.stringify({ email_address: email }),
  //   });
  //
  // Substack has no public subscribe API — point the form at
  // https://themissingnuance.substack.com/subscribe instead and skip this route.
  //
  // Store the secret with:  npx wrangler secret put BUTTONDOWN_TOKEN

  return json({ ok: true, email });
}

/* ------------------------------------------------------------------ *
 * Igor launch links (2026-12-08): which post a visit or install came from.
 *
 * Each link in a launch post carries ?src=<venue>. Kinds: visit, lab, add (to a server), me (to a
 * person's own account), try (a card drawn in the homepage's box), installed, cancelled. The Worker writes one KV
 * key per click: "<kind>:<src>:<ISO time>:<random>", with the Discord server
 * ID as metadata for an install. Nothing about the visitor is kept: no IP, no
 * browser details, no cookie. Keys expire after 180 days. Link-preview bots
 * (Discord, Reddit, ...) are skipped so a post's own preview isn't a visit.
 * Counted by igor-discord-bot/scripts/launch-stats.ts.
 * ------------------------------------------------------------------ */
const IGOR_CLIENT_ID = '1570299717928091709';
const IGOR_PERMISSIONS = '275414895680';
// Set true once https://ryanrobertbeck.com/igor/added is listed under OAuth2 > Redirects in
// Igor's developer portal. Discord rejects an install link whose redirect isn't listed there,
// so until then installs go through the plain link and are matched to clicks by time.
const IGOR_REDIRECT = false;
const IGOR_REDIRECT_URI = 'https://ryanrobertbeck.com/igor/added';
const PREVIEW_BOT = /bot|crawl|spider|preview|facebookexternalhit|embedly|curl|wget|python|node-fetch|headless/i;

function igorSrc(raw) {
  const s = String(raw || '').toLowerCase();
  return /^[a-z0-9-]{1,32}$/.test(s) ? s : (raw ? 'other' : '');
}

function logIgorLink(request, env, ctx, kind, rawSrc, meta) {
  const src = igorSrc(rawSrc);
  if (!src || !env.IGOR_LINKS) return;
  if (PREVIEW_BOT.test(request.headers.get('user-agent') || '')) return;
  const key = `${kind}:${src}:${new Date().toISOString()}:${crypto.randomUUID().slice(0, 8)}`;
  // Never wait for it, never let it break the page.
  ctx.waitUntil(env.IGOR_LINKS.put(key, '', { expirationTtl: 180 * 86400, metadata: meta || {} }).catch(() => {}));
}

// Short venue names for bare links: /igor/<name>. The value is the src label launch-stats counts.
const IGOR_VENUES = {
  na: 'na-forum', pve: 'pve', eu: 'eu-pvp',
  friends: 'friends', github: 'doink', // not "doink": that's the setup guide's name
  reddit: 'r-wowforever', wow: 'r-wow', discordapp: 'r-discordapp', sideproject: 'r-sideproject', wowaddons: 'r-wowaddons',
};

function igorAdd(request, env, ctx, url, srcOverride) {
  const src = igorSrc(srcOverride || url.searchParams.get('src'));
  // From the button under a /card drawn in a server without Igor: that server, picked on Discord's page (it lists
  // only servers the person can add apps to), and kept with the click so the join it leads to is matched exactly.
  const guild = /^\d{17,20}$/.test(url.searchParams.get('guild') || '') ? url.searchParams.get('guild') : undefined;
  logIgorLink(request, env, ctx, 'add', src, guild ? { guild } : {});
  const q = new URLSearchParams({ client_id: IGOR_CLIENT_ID, permissions: IGOR_PERMISSIONS, scope: 'bot applications.commands' });
  if (guild) q.set('guild_id', guild);
  if (IGOR_REDIRECT) {
    q.set('response_type', 'code');
    q.set('redirect_uri', IGOR_REDIRECT_URI);
    if (src) q.set('state', src);
  }
  return Response.redirect('https://discord.com/oauth2/authorize?' + q, 302);
}

// Discord's "Add to My Apps" page for Igor: a user install (integration_type 1) needs only the commands scope and no
// permissions. Counted as kind "me"; nothing about a server is kept (there isn't one).
function igorMe(request, env, ctx, url, srcOverride) {
  logIgorLink(request, env, ctx, 'me', srcOverride || url.searchParams.get('src'));
  const q = new URLSearchParams({ client_id: IGOR_CLIENT_ID, integration_type: '1', scope: 'applications.commands' });
  return Response.redirect('https://discord.com/oauth2/authorize?' + q, 302);
}

function igorAdded(request, env, ctx, url) {
  const p = url.searchParams;
  const guild = /^\d{17,20}$/.test(p.get('guild_id') || '') ? p.get('guild_id') : undefined;
  if (p.get('error')) logIgorLink(request, env, ctx, 'cancelled', p.get('state'));
  else logIgorLink(request, env, ctx, 'installed', p.get('state'), guild ? { guild } : {});
  // The code Discord adds is never exchanged: Igor is already in the server.
  return Response.redirect(new URL('/igor/', url).href, 302);
}

/* ------------------------------------------------------------------ */
function json(body, status = 200, maxAge = 0) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      'content-type': 'application/json; charset=utf-8',
      'cache-control': maxAge
        ? `public, max-age=60, s-maxage=${maxAge}, stale-while-revalidate=86400`
        : 'no-store',
    },
  });
}
