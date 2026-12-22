// Docs viewer. nav.json lists every space (project, core, shared guides) and its pages.
// The URL hash names the markdown file, optionally with a heading:
//   #content/pond-guard/overview.md#safety-position
const $ = id => document.getElementById(id);
const nav = $('nav'), doc = $('doc'), toc = $('toc'), q = $('q'), hits = $('hits');
const root = new URL('.', location.href.split('#')[0]);
const dark = matchMedia('(prefers-color-scheme: dark)').matches;
mermaid.initialize({ startOnLoad: false, theme: dark ? 'dark' : 'default' });

let site, pages = [], shown = null, request = 0;

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}
const slug = text => text.toLowerCase().trim().replace(/[^\p{L}\p{N}\s_-]/gu, '').replace(/\s/g, '-');
const urlOf = path => new URL(path, root).pathname;      // one key per file, however it was written
const pageOf = path => pages.find(p => urlOf(p.path) === urlOf(path));

async function read(path) {
  const res = await fetch(path, { cache: 'no-cache' });
  if (!res.ok) throw new Error(`${path} returned ${res.status}`);
  return res.text();
}

// ---------------------------------------------------------------- navigation
function link(page, title = page.title) {
  const a = el('a', { textContent: title, href: '#' + page.path });
  if (page === shown) a.setAttribute('aria-current', 'page');
  return a;
}

function drawNav(space) {
  nav.replaceChildren(el('a', { textContent: 'All docs', href: '#', className: 'all' }));
  for (const kind of new Set(site.spaces.map(s => s.kind))) {
    nav.append(el('h2', { textContent: kind }));
    for (const s of site.spaces.filter(s => s.kind === kind)) {
      const box = el('details', { open: s === space }, el('summary', { textContent: s.title }));
      for (const group of s.groups) {
        if (group.title) box.append(el('h3', { textContent: group.title }));
        for (const page of pages.filter(p => p.group === group)) box.append(link(page));
      }
      nav.append(box);
    }
  }
  nav.querySelector('[aria-current]')?.scrollIntoView({ block: 'nearest' });
}

function openMenu(open) {
  document.body.classList.toggle('menu', open);
  $('menu').setAttribute('aria-expanded', open);
}

// ---------------------------------------------------------------- pages
function home() {
  shown = null;
  document.title = `${site.title} docs`;
  doc.replaceChildren(el('h1', { textContent: `${site.title} docs` }));
  for (const kind of new Set(site.spaces.map(s => s.kind))) {
    const list = el('div', { className: 'cards' });
    for (const s of site.spaces.filter(s => s.kind === kind)) {
      const own = pages.filter(p => p.space === s);
      const meta = [s.status, `${own.length} ${own.length === 1 ? 'page' : 'pages'}`].filter(Boolean).join(' · ');
      list.append(el('a', { className: 'card', href: '#' + own[0].path },
        el('strong', { textContent: s.title }), el('span', { textContent: s.summary }), el('small', { textContent: meta })));
    }
    doc.append(el('h2', { textContent: kind }), list);
  }
  toc.replaceChildren();
  drawNav(null);
  scrollTo(0, 0);
}

function fail(title, text) {
  doc.replaceChildren(el('h1', { textContent: title }), el('p', { textContent: text }),
    el('p', {}, el('a', { href: '#', textContent: 'Go to all docs' })));
  toc.replaceChildren();
}

function fixLinks(path) {
  const base = new URL(path, root);
  for (const img of doc.querySelectorAll('img')) img.src = new URL(img.getAttribute('src'), base);
  for (const a of doc.querySelectorAll('a[href]')) {
    const url = new URL(a.getAttribute('href'), base);
    if (url.origin === location.origin && url.pathname.endsWith('.md')) {
      const known = pageOf(url.pathname);
      a.href = '#' + (known ? known.path : url.pathname) + url.hash;
    } else a.href = url.href;
  }
}

function addHeadings(path) {
  const used = {};
  toc.replaceChildren();
  for (const h of doc.querySelectorAll('h1, h2, h3, h4')) {
    const name = slug(h.textContent);
    h.id = used[name] === undefined ? name : `${name}-${used[name]}`;
    used[name] = (used[name] ?? 0) + 1;
    if (h.tagName !== 'H2' && h.tagName !== 'H3') continue;
    toc.append(el('a', { href: `#${path}#${h.id}`, textContent: h.textContent, className: h.tagName.toLowerCase() }));
  }
  if (toc.childElementCount > 1) toc.prepend(el('h2', { textContent: 'On this page' }));
  else toc.replaceChildren();
}

function addPager(page) {
  const own = pages.filter(p => p.space === page.space), i = own.indexOf(page);
  const pager = el('div', { className: 'pager' });
  if (own[i - 1]) pager.append(link(own[i - 1], `Previous: ${own[i - 1].title}`));
  if (own[i + 1]) pager.append(link(own[i + 1], `Next: ${own[i + 1].title}`));
  doc.append(pager);
}

async function drawDiagrams() {
  for (const code of doc.querySelectorAll('code.language-mermaid'))
    code.parentElement.replaceWith(el('div', { className: 'mermaid', textContent: code.textContent }));
  try { await mermaid.run({ nodes: doc.querySelectorAll('.mermaid') }); }
  catch (error) { console.error('Diagram failed', error); }
}

async function show() {
  const [path, heading] = decodeURIComponent(location.hash.slice(1)).split('#');
  if (path === 'doc') return doc.focus();                 // skip link
  const id = ++request;
  openMenu(false);
  if (!path || path === 'content/home.md') return home();

  const page = pageOf(path);
  if (!page || page !== shown || !doc.querySelector('h1, h2')) {
    let text;
    try { text = await read(path); }
    catch (error) {
      if (id !== request) return;
      shown = null;
      drawNav(null);
      return fail('Page not found', `${error.message}. It may have been moved or renamed.`);
    }
    if (id !== request) return;                           // a newer click won
    shown = page ?? null;
    doc.innerHTML = marked.parse(text);
    for (const table of doc.querySelectorAll('table')) {
      const box = el('div', { className: 'wide', tabIndex: 0 });
      table.replaceWith(box);
      box.append(table);
    }
    fixLinks(path);
    addHeadings(path);
    if (page) {
      doc.prepend(el('p', { className: 'crumb', textContent: [page.space.title, page.group.title].filter(Boolean).join(' / ') }));
      addPager(page);
    }
    document.title = `${page?.title ?? path} · ${page?.space.title ?? site.title}`;
    drawNav(page?.space);
    await drawDiagrams();
    if (id !== request) return;
  }
  const target = heading && document.getElementById(heading);
  target ? target.scrollIntoView() : scrollTo(0, 0);
}

// ---------------------------------------------------------------- search
let index;
const buildIndex = () => index ??= Promise.all(pages.map(async page => {
  const text = await read(page.path).catch(() => '');
  return { page, text: text.replace(/[#*`|>\[\]]+/g, ' ').replace(/\s+/g, ' ') };
}));

async function search() {
  const query = q.value.trim().toLowerCase(), words = query.split(/\s+/);
  if (query.length < 2) { hits.hidden = true; return; }
  const all = await buildIndex();
  if (query !== q.value.trim().toLowerCase()) return;     // typed on while loading
  const found = [];
  for (const { page, text } of all) {
    const title = `${page.title} ${page.space.title}`.toLowerCase(), body = text.toLowerCase();
    if (!words.every(w => title.includes(w) || body.includes(w))) continue;
    const exact = body.indexOf(query), at = Math.max(0, exact >= 0 ? exact : body.indexOf(words[0]));
    const score = words.filter(w => title.includes(w)).length * 10 + (exact >= 0 ? 5 : 0);
    found.push({ page, score, snippet: text.slice(Math.max(0, at - 40), at + 90) });
  }
  found.sort((a, b) => b.score - a.score);
  hits.replaceChildren(...found.slice(0, 12).map(f => el('a', { href: '#' + f.page.path },
    el('strong', { textContent: f.page.title }), el('small', { textContent: f.page.space.title }),
    el('span', { textContent: `…${f.snippet}…` }))));
  if (!found.length) hits.append(el('p', { textContent: `No page contains “${q.value.trim()}”. Try fewer words.` }));
  hits.hidden = false;
}

q.addEventListener('input', search);
q.addEventListener('focus', search);
hits.addEventListener('click', e => { if (e.target.closest('a')) hits.hidden = true; });
$('find').addEventListener('keydown', e => {
  const items = [...hits.querySelectorAll('a')], i = items.indexOf(document.activeElement);
  if (e.key === 'Escape') { hits.hidden = true; q.blur(); }
  else if (e.key === 'Enter' && i < 0 && items[0] && !hits.hidden) items[0].click();
  else if (e.key === 'ArrowDown') { e.preventDefault(); items[i + 1]?.focus(); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); i > 0 ? items[i - 1].focus() : q.focus(); }
});
addEventListener('click', e => { if (!$('find').contains(e.target)) hits.hidden = true; });
addEventListener('keydown', e => {
  if (e.key === '/' && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) { e.preventDefault(); q.focus(); }
  if (e.key === 'Escape') openMenu(false);
});
$('menu').addEventListener('click', () => openMenu(!document.body.classList.contains('menu')));

// ---------------------------------------------------------------- start
read('nav.json').then(text => {
  site = JSON.parse(text);
  for (const space of site.spaces) for (const group of space.groups)
    for (const [title, path] of Object.entries(group.pages)) pages.push({ title, path, space, group });
  addEventListener('hashchange', show);
  return show();
}).catch(error => fail('The docs could not start', `${error.message}. Serve the repo root over HTTP and check docs/nav.json.`));
