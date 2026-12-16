// Renders the markdown file named in the URL hash, e.g. #content/solavis/solavis-srs.md
const dark = matchMedia('(prefers-color-scheme: dark)').matches;
mermaid.initialize({ startOnLoad: false, theme: dark ? 'dark' : 'default' });
const nav = document.getElementById('nav');
const doc = document.getElementById('doc');

async function show() {
  const path = decodeURIComponent(location.hash.slice(1)) || 'content/home.md';
  const res = await fetch(path);
  if (!res.ok) { doc.textContent = `Not found: ${path}`; return; }
  doc.innerHTML = marked.parse(await res.text());

  // Resolve links and images against the folder of the markdown file.
  const base = new URL(path, location.href);
  const root = new URL('.', location.href).href;
  for (const img of doc.querySelectorAll('img')) img.src = new URL(img.getAttribute('src'), base);
  for (const a of doc.querySelectorAll('a[href]')) {
    const url = new URL(a.getAttribute('href'), base);
    const local = url.origin === location.origin && url.pathname.endsWith('.md');
    a.href = local ? '#' + (url.href.startsWith(root) ? url.href.slice(root.length) : url.pathname) : url.href;
  }
  for (const code of doc.querySelectorAll('code.language-mermaid')) {
    const div = document.createElement('div');
    div.className = 'mermaid';
    div.textContent = code.textContent;
    code.parentElement.replaceWith(div);
  }
  await mermaid.run({ nodes: doc.querySelectorAll('.mermaid') });
  for (const a of nav.querySelectorAll('a')) a.classList.toggle('on', a.hash === '#' + path);
  scrollTo(0, 0);
}

fetch('nav.json').then(r => r.json()).then(groups => {
  for (const [group, pages] of Object.entries(groups)) {
    nav.append(Object.assign(document.createElement('h4'), { textContent: group }));
    for (const [title, path] of Object.entries(pages)) {
      nav.append(Object.assign(document.createElement('a'), { textContent: title, href: '#' + path }));
    }
  }
  addEventListener('hashchange', show);
  show();
});
