// Website for Pond Guard. A source is the camera or an uploaded video; both are judged by the same backend.
'use strict';
const $ = id => document.getElementById(id);
const main = $('main');
let videos = [], status = null, current = '', upload = null, timer = null, shownKey = '';

const EVENTS = {
  person_fall: 'Có người té ngã', person_fall_pond: 'Có người té gần mép ao', person_in_water: 'Có người rơi xuống ao',
  unknown_in_water: 'Vật lớn rơi xuống ao, có thể là người', animal_in_water: 'Động vật rơi xuống ao',
  object_in_water: 'Có vật rơi xuống ao', fish_out: 'Cá nhảy ra ngoài', test: 'Báo động thử',
  camera_offline: 'Mất kết nối camera', camera_frozen: 'Hình camera bị đứng', camera_covered: 'Camera bị che hoặc quá tối',
  engine_offline: 'Bộ nhận diện không chạy',
};
const CLASSES = { bird: 'chim', cat: 'mèo', dog: 'chó', 'sports ball': 'bóng', bottle: 'chai' };
const STATES = { uploaded: 'Chưa phân tích', queued: 'Đang chờ', done: 'Xong', failed: 'Lỗi' };

function el(tag, props = {}, ...children) {
  const { data, ...rest } = props;
  const node = Object.assign(document.createElement(tag), rest);
  for (const [k, v] of Object.entries(data ?? {})) node.setAttribute(k, v);
  node.append(...children.filter(c => c != null));
  return node;
}
function svg(tag, attributes) {
  const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [k, v] of Object.entries(attributes)) node.setAttribute(k, v);
  return node;
}
const button = (text, onclick, className = '') => el('button', { type: 'button', textContent: text, onclick, className });
const clock = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
const title = e => (EVENTS[e.type] ?? e.type) + (e.detail.class ? ` (${CLASSES[e.detail.class] ?? e.detail.class})` : '');

function toast(text) {
  $('toast').textContent = text;
  $('toast').hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { $('toast').hidden = true; }, 6000);
}

async function api(path, method = 'GET', body) {
  let res;
  try {
    res = await fetch('/api/' + path, {
      method, body: body && JSON.stringify(body), headers: body ? { 'Content-Type': 'application/json' } : {},
    });
  } catch { throw new Error('Không kết nối được backend. Kiểm tra run.sh còn chạy không.'); }
  const data = await res.json().catch(() => ({}));
  if (res.status === 401 && path !== 'login') showLogin();
  if (!res.ok) throw new Error(data.error ?? `Lỗi ${res.status}`);
  return data;
}
/** Run an action from a button and show its error. */
async function act(work) {
  try { return await work(); } catch (e) { toast(e.message); }
}

// ---------------------------------------------------------------- zone editor
/** Draw water and bank on a picture. `zones` is changed in place. */
function zoneEditor(src, zones, changed = () => {}) {
  let active = 'water', held = null;
  const img = el('img', { src, alt: 'Hình để vẽ vùng', draggable: false });
  const layer = svg('svg', { viewBox: '0 0 1 1', preserveAspectRatio: 'none' });
  const view = el('div', { className: 'view edit' }, img, layer);
  const at = e => {
    const r = layer.getBoundingClientRect();
    return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height].map(v => Math.min(1, Math.max(0, v)));
  };
  const remove = i => {
    if (zones[active].length <= 3) return toast('Mỗi vùng cần ít nhất 3 điểm.');
    zones[active].splice(i, 1);
    draw(); changed();
  };
  function draw(focus) {
    const box = layer.getBoundingClientRect(), r = 9;
    layer.replaceChildren();
    for (const name of ['bank', 'water'])
      layer.append(svg('polygon', { points: zones[name].join(' '), class: `zone ${name} ${name === active ? 'on' : ''}` }));
    if (!box.width) return;
    zones[active].forEach((p, i) => {
      const dot = svg('ellipse', { cx: p[0], cy: p[1], rx: r / box.width, ry: r / box.height, class: `dot ${active}-dot`,
        tabindex: 0, role: 'button', 'aria-label': `Điểm ${i + 1}: phím mũi tên để dời, Delete để xóa` });
      dot.addEventListener('pointerdown', e => {
        if (e.button) return;
        held = i;
        layer.setPointerCapture(e.pointerId);
        e.stopPropagation();
      });
      dot.addEventListener('contextmenu', e => { e.preventDefault(); held = null; remove(i); });
      dot.addEventListener('dblclick', () => remove(i));
      dot.addEventListener('keydown', e => {
        const move = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
        if (e.key === 'Delete' || e.key === 'Backspace') { e.preventDefault(); return remove(i); }
        if (!move) return;
        e.preventDefault();
        zones[active][i] = p.map((v, k) => Math.min(1, Math.max(0, v + move[k] * 0.005)));
        draw(i); changed();
      });
      layer.append(dot);
      if (focus === i) dot.focus();
    });
  }
  layer.addEventListener('pointerdown', e => {              // empty place: a new point on the closest side
    if (e.button) return;
    const p = at(e), points = zones[active], ratio = layer.clientHeight / layer.clientWidth;
    let best = 0, near = Infinity;
    points.forEach((a, i) => {
      const b = points[(i + 1) % points.length], dx = b[0] - a[0], dy = (b[1] - a[1]) * ratio;
      const px = p[0] - a[0], py = (p[1] - a[1]) * ratio, len = dx * dx + dy * dy;
      const u = len ? Math.min(1, Math.max(0, (px * dx + py * dy) / len)) : 0;
      const d = Math.hypot(px - u * dx, py - u * dy);
      if (d < near) { near = d; best = i + 1; }
    });
    points.splice(best, 0, p);
    held = best;
    layer.setPointerCapture(e.pointerId);
    draw(); changed();
  });
  layer.addEventListener('pointermove', e => {
    if (held === null) return;
    zones[active][held] = at(e);
    draw(); changed();
  });
  for (const name of ['pointerup', 'pointercancel']) layer.addEventListener(name, () => { held = null; });
  img.addEventListener('load', () => draw());
  new ResizeObserver(() => draw()).observe(view);

  const tabs = [['water', 'Mặt nước'], ['bank', 'Bờ ao']].map(([name, text]) => {
    const b = button(text, () => {
      active = name;
      tabs.forEach(t => t.setAttribute('aria-pressed', t === b));
      draw();
    });
    b.setAttribute('aria-pressed', name === active);
    return b;
  });
  return el('div', {},
    el('div', { className: 'bar' }, ...tabs,
      el('span', { className: 'muted', textContent: 'Kéo chấm để sửa, bấm chỗ trống để thêm, bấm đúp chấm để xóa.' })), view);
}

// ---------------------------------------------------------------- pages
function eventList(events, onPick) {
  if (!events.length) return el('p', { className: 'muted', textContent: 'Chưa có sự kiện nào.' });
  return el('ul', { className: 'events' }, ...events.map(e => el('li', {},
    el(onPick ? 'button' : 'div', onPick ? { type: 'button', onclick: () => onPick(e) } : {},
      el('b', { textContent: e.when }),
      el('span', { textContent: title(e), className: e.level === 'urgent' ? 'urgent-text' : '' }),
      el('span', { textContent: e.level === 'urgent' ? 'Khẩn cấp' : 'Báo thường', className: 'muted' })))));
}

function welcome() {
  const drop = el('div', { className: 'drop' },
    el('h1', { textContent: 'Tải một video ao cá lên để thử' }),
    el('p', { textContent: 'Kéo tệp MP4 hoặc MOV vào đây, hoặc chọn tệp từ máy.' }),
    button('Chọn video', () => $('file').click(), 'primary'));
  return el('section', {}, drop,
    el('ul', { className: 'tips' }, ...[
      'Đặt điện thoại cố định trên cao, chếch xuống, thấy trọn ao và khoảng 1 m bờ. Cầm tay sẽ làm sai kết quả.',
      'Quay ngang, để cảnh trống vài giây trước khi có chuyện xảy ra.',
      'Đừng ai diễn cảnh rơi xuống nước: dùng hình nộm, bóng, chai. Diễn té ngã trên nệm, xa mép ao.',
      'Video chỉ nằm trên máy tính này.'].map(t => el('li', { textContent: t }))));
}

function removeButton(v) {
  return button('Xóa video', () => {
    if (!confirm(`Xóa "${v.name}" và kết quả của nó?`)) return;
    act(async () => { await api(`videos/${v.id}`, 'DELETE'); location.hash = ''; await refresh(); });
  }, 'end');
}

function setupPage(v) {
  const zones = structuredClone(v.zones);
  const go = button('Phân tích', () => act(async () => {
    go.disabled = true;
    try { await api(`videos/${v.id}/analyze`, 'POST', { zones }); } finally { go.disabled = false; }
    redo = '';
    await refresh();
  }), 'primary');
  return el('section', {},
    el('h1', { textContent: v.name }),
    el('p', { className: 'muted', textContent: `${v.width}×${v.height}, ${clock(v.seconds)}` }),
    v.state === 'failed' ? el('p', { className: 'note bad', textContent: v.error }) : null,
    el('h2', { textContent: 'Vẽ vùng cho video này' }),
    el('p', { textContent: 'Mặt nước: người, con vật hoặc đồ vật rơi vào đây thì báo. Bờ ao: vẽ bao quanh mặt nước, rộng khoảng 1 m; người té trong vùng này được báo sớm là té gần mép ao. Người té ở chỗ khác vẫn được báo. Cá ra khỏi mặt nước là báo ngay, kể cả còn ở mép.' }),
    zoneEditor(`/api/videos/${v.id}/first.jpg`, zones),
    el('div', { className: 'bar' }, go,
      v.events.length || redo === v.id ? button('Quay lại kết quả', () => { redo = ''; render(true); }) : null, removeButton(v)));
}

function runningPage(v) {
  const preview = el('img', { alt: 'Hình đang phân tích', src: `/api/videos/${v.id}/first.jpg` });
  const bar = el('progress', { max: 1, value: v.progress }), text = el('p', { role: 'status' }), list = el('div');
  const page = el('section', {},
    el('h1', { textContent: v.name }), text, bar, el('div', { className: 'view' }, preview),
    el('div', { className: 'bar' }, button('Dừng', () => act(async () => { await api(`videos/${v.id}/cancel`, 'POST'); await refresh(); }))),
    el('h2', { textContent: 'Đã phát hiện' }), list);
  page.update = now => {
    bar.value = now.progress;
    text.textContent = now.state === 'queued' ? 'Đang chờ video trước xong…' : `Đang phân tích: ${Math.round(now.progress * 100)}%`;
    if (now.progress > 0) {
      const next = new Image();                 // swap only when loaded, so the picture does not flicker
      next.onload = () => { preview.src = next.src; };
      next.src = `/api/videos/${v.id}/preview.jpg?${now.progress}`;
    }
    list.replaceChildren(eventList(now.events.map(e => ({ ...e, when: clock(e.t) }))));
  };
  page.update(v);
  return page;
}

function resultPage(v) {
  const player = el('video', { src: `/api/videos/${v.id}/result.mp4?${v.events.length}-${Date.now()}`, controls: true, muted: true, playsInline: true });
  const jump = e => { player.currentTime = Math.max(0, e.t - 2); player.play(); player.scrollIntoView({ block: 'nearest' }); };
  const events = v.events.map(e => ({ ...e, when: clock(e.t) })), needle = el('i');
  const track = el('div', { className: 'track' }, needle, ...events.map(e => {
    const b = el('button', { type: 'button', className: e.level, title: `${e.when} ${title(e)}`, onclick: () => jump(e) });
    b.setAttribute('aria-label', b.title);
    b.style.left = `${Math.min(99, 100 * e.t / Math.max(v.seconds, 1))}%`;
    return b;
  }));
  player.addEventListener('timeupdate', () => { needle.style.left = `${100 * player.currentTime / (player.duration || 1)}%`; });
  const urgent = events.filter(e => e.level === 'urgent').length;
  return el('section', {},
    el('h1', { textContent: v.name }),
    el('p', { textContent: events.length ? `Phát hiện ${events.length} sự kiện, ${urgent} khẩn cấp. Bấm vào sự kiện để xem.` : 'Không phát hiện sự kiện nào trong video này.' }),
    ...v.warnings.map(w => el('p', { className: 'note', textContent: w })),
    el('div', { className: 'view' }, player), track,
    events.length ? eventList(events, jump) : null,
    el('div', { className: 'bar' }, button('Vẽ lại vùng và phân tích lại', () => { redo = v.id; render(true); }), removeButton(v)));
}

function cameraPage() {
  const s = status;
  if (s.camera.state === 'none') {
    return el('section', {}, el('h1', { textContent: 'Chưa có camera' }),
      el('p', { textContent: 'Khi mua camera, mở config.json, đổi camera.source thành "rtsp" rồi điền host, path, username và password. Trang này sẽ tự hiện hình, không cần khởi động lại.' }),
      el('p', { textContent: 'Camera dùng chung bộ AI và luật với video tải lên. Bây giờ bạn có thể thử bằng video.' }));
  }
  const line = el('p', { role: 'status' }), list = el('div'), box = el('div');
  const live = () => box.replaceChildren(
    el('div', { className: 'view' }, el('img', { src: `/api/live.mjpg?${Date.now()}`, alt: 'Hình trực tiếp từ camera' })),
    el('div', { className: 'bar' }, button('Vẽ vùng ao', edit)));
  const edit = () => act(async () => {
    const zones = await api('zones');
    box.replaceChildren(zoneEditor(`/api/snapshot.jpg?${Date.now()}`, zones), el('div', { className: 'bar' },
      button('Lưu vùng', () => act(async () => { await api('zones', 'PUT', zones); live(); }), 'primary'), button('Hủy', live)));
  });
  const page = el('section', {}, el('h1', { textContent: s.camera.name }), line, box, el('h2', { textContent: 'Sự kiện gần đây' }), list);
  page.update = () => {
    const c = status.camera;
    line.className = c.problem ? 'note bad' : 'muted';
    line.textContent = c.problem ? `Ao không được theo dõi: ${EVENTS[c.problem]}. ${c.message}` :
      c.state === 'connecting' ? 'Đang mở camera…' : `Đang theo dõi, ${c.width}×${c.height}, ${Math.round(c.fps)} hình/giây`;
    api('events?limit=20').then(events => list.replaceChildren(eventList(
      events.map(e => ({ ...e, when: new Date(e.time * 1000).toLocaleTimeString('vi-VN') }))))).catch(() => {});
  };
  live();
  page.update();
  return page;
}

// ---------------------------------------------------------------- state
let redo = '', page = null;

function drawSources() {
  const item = (id, name, note) => {
    const b = el('button', { type: 'button', className: 'source', onclick: () => { location.hash = id; } },
      el('span', { textContent: name }), el('small', { textContent: note }));
    b.setAttribute('aria-current', current === id);
    return b;
  };
  const focus = [...$('sources').children].indexOf(document.activeElement);
  $('sources').replaceChildren(
    item('camera', 'Camera trực tiếp', status.camera.state === 'none' ? 'Chưa có' : status.camera.problem ? 'Có lỗi' : 'Đang chạy'),
    ...(upload ? [el('div', { className: 'source' }, el('span', { textContent: upload.name }),
      el('small', { textContent: upload.share < 1 ? `Đang tải lên ${Math.round(upload.share * 100)}%` : 'Đang kiểm tra…' }))] : []),
    ...videos.map(v => item(v.id, v.name, v.state === 'running' ? `Đang phân tích ${Math.round(v.progress * 100)}%` :
      v.state === 'done' ? `Xong, ${v.events.length} sự kiện` : STATES[v.state])));
  if (focus >= 0) $('sources').children[focus]?.focus();
  const bad = Object.values(status.engines).includes('offline');
  $('engines').textContent = bad ? 'AI không chạy' : 'AI sẵn sàng';
  $('engines').className = bad ? 'error' : 'muted';
}

/** Rebuild the page only when what it shows has really changed, so drawing or playing is not interrupted. */
function render(force) {
  drawSources();
  const v = videos.find(v => v.id === current);
  const running = v && ['queued', 'running'].includes(v.state);
  const key = v ? [v.id, running ? 'run' : v.state, redo === v.id].join() :
    current === 'camera' ? `camera,${status.camera.state === 'none'}` : 'welcome';
  if (!force && key === shownKey) return page.update?.(v);
  shownKey = key;
  page = !v ? (current === 'camera' ? cameraPage() : welcome()) :
    running ? runningPage(v) : v.state === 'done' && redo !== v.id ? resultPage(v) : setupPage(v);
  main.replaceChildren(page);
}

async function refresh() {
  clearTimeout(timer);
  try {
    [status, videos] = await Promise.all([api('status'), api('videos')]);
    $('shell').hidden = false;
    $('login').hidden = true;
    render();
  } catch (e) {
    $('engines').textContent = $('login').hidden ? e.message : '';
    $('engines').className = 'error';
    if (!$('login').hidden) return;
  }
  clearTimeout(timer);
  timer = setTimeout(refresh, videos.some(v => ['queued', 'running'].includes(v.state)) ? 700 : 3000);
}

function send(file) {
  if (!file) return;
  if (upload) return toast('Đợi video trước tải xong.');
  upload = { name: file.name, share: 0 };
  const xhr = new XMLHttpRequest();             // fetch cannot report upload progress
  xhr.open('POST', `/api/videos?name=${encodeURIComponent(file.name)}`);
  xhr.setRequestHeader('Content-Type', 'application/octet-stream');
  xhr.upload.onprogress = e => { upload.share = e.loaded / e.total; drawSources(); };
  xhr.onloadend = async () => {
    upload = null;
    let data = {};
    try { data = JSON.parse(xhr.responseText); } catch { /* handled below */ }
    if (xhr.status === 201) { location.hash = data.id; }
    else toast(data.error ?? (xhr.status === 413 ? 'Video quá lớn. Tăng uploads.max_mb trong config.json.' : 'Tải lên không thành công. Tệp có thể quá lớn hoặc mất kết nối.'));
    refresh();
  };
  xhr.send(file);
  drawSources();
}

function showLogin() {
  clearTimeout(timer);
  $('shell').hidden = true;
  $('login').hidden = false;
}

$('login').addEventListener('submit', async e => {
  e.preventDefault();
  try {
    await api('login', 'POST', { token: $('token').value.trim() });
    $('login').hidden = true;
    $('login-error').textContent = $('token').value = '';
    refresh();
  } catch { $('login-error').textContent = 'Token không đúng.'; }
});
$('pick').addEventListener('click', () => $('file').click());
$('file').addEventListener('change', () => { send($('file').files[0]); $('file').value = ''; });
for (const name of ['dragover', 'dragleave', 'drop']) addEventListener(name, e => {
  e.preventDefault();
  document.body.classList.toggle('dragging', name === 'dragover');
  if (name === 'drop' && status) send(e.dataTransfer.files[0]);
});
addEventListener('hashchange', () => { current = location.hash.slice(1); redo = ''; if (status) { render(); refresh(); } });

(async () => {
  const token = /^#token=(.+)$/.exec(location.hash)?.[1];
  if (token) {
    history.replaceState(null, '', '/');        // keep the token out of the address bar and history
    await act(() => api('login', 'POST', { token: decodeURIComponent(token) }));
  }
  current = location.hash.slice(1);
  refresh();
})();
