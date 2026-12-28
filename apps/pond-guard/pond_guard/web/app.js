// Website for Pond Guard. A source is the camera or an uploaded video; both are judged by the same backend.
'use strict';
const $ = id => document.getElementById(id);
const main = $('main');
let videos = [], status = null, current = '', upload = null, timer = null, shownKey = '';

const EVENTS = {
  person_fall: 'Có người té ngã', person_fall_pond: 'Có người té gần mép ao', person_in_water: 'Có người rơi xuống ao',
  person_at_edge: 'Có người ở sát mép nước', child_near_water: 'Trẻ em ở gần mặt nước', person_vanished: 'Người biến mất ở mép nước', person_down: 'Có người nằm cạnh ao',
  water_not_found: 'Không nhận ra mặt nước, hiện chỉ báo được người té ngã',
  struggle_in_water: 'Có thể có người đang vùng vẫy dưới nước', water_rough: 'Mặt ao động mạnh bất thường',
  unknown_in_water: 'Vật lớn rơi xuống ao, có thể là người', animal_in_water: 'Động vật rơi xuống ao',
  object_in_water: 'Có vật rơi xuống ao', fish_out: 'Cá nhảy ra ngoài', test: 'Báo động thử',
  camera_offline: 'Mất kết nối camera', camera_frozen: 'Hình camera bị đứng', camera_covered: 'Camera bị che hoặc quá tối',
  engine_offline: 'Bộ nhận diện không chạy',
};
const IN_WATER = ['person_in_water', 'person_vanished', 'unknown_in_water', 'struggle_in_water'];     // stays until someone says they are out
const CLASSES = { bird: 'chim', cat: 'mèo', dog: 'chó', 'sports ball': 'bóng', bottle: 'chai' };
const STATES = { uploaded: 'Đã dừng', queued: 'Đang chờ', done: 'Xong', failed: 'Lỗi' };

function el(tag, props = {}, ...children) {
  const { data, ...rest } = props;
  const node = Object.assign(document.createElement(tag), rest);
  for (const [k, v] of Object.entries(data ?? {})) node.setAttribute(k, v);
  node.append(...children.filter(c => c != null));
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

// ---------------------------------------------------------------- pages
function eventList(events, onPick) {
  if (!events.length) return el('p', { className: 'muted', textContent: 'Chưa có sự kiện nào.' });
  return el('ul', { className: 'events' }, ...events.map(e => el('li', {},
    el(onPick ? 'button' : 'div', onPick ? { type: 'button', onclick: () => onPick(e) } : {},
      el('b', { textContent: e.when }),
      el('span', { textContent: title(e), className: e.level === 'urgent' ? 'urgent-text' : '' }),
      el('span', { textContent: e.note ?? (e.level === 'urgent' ? 'Khẩn cấp' : 'Báo thường'), className: 'muted' })))));
}

/** What is known about someone in the water of a video, or null. */
const waterText = v => v.in_water && `Có thể có người dưới nước: phát hiện lúc ${clock(v.in_water.since)}, đã ít nhất ${clock(v.in_water.now - v.in_water.since)}, chưa ai xác nhận đã lên bờ.` +
  (v.in_water.now - v.in_water.seen > 2 ? ' AI không nhìn thấy rõ người, hãy tìm trong toàn bộ ao, kể cả ngoài viền đỏ.' : '');

function welcome() {
  const drop = el('div', { className: 'drop' },
    el('h1', { textContent: 'Tải một video ao cá lên để thử' }),
    el('p', { textContent: 'Kéo tệp MP4 hoặc MOV vào đây, hoặc chọn tệp từ máy.' }),
    button('Chọn video', () => $('file').click(), 'primary'));
  return el('section', {}, drop,
    el('ul', { className: 'tips' }, ...[
      'Tải lên là phân tích ngay, không cần cài đặt gì. Có chuyện là cảnh báo bật lên liền, kèm còi. Hãy bật loa.',
      'Tốt nhất là máy quay cố định trên cao, thấy trọn ao và khoảng 1 m bờ. Khi máy quay di chuyển, đồ vật rơi xuống nước không được kiểm tra; người, cá và động vật thì vẫn có.',
      'Quay ngang, để cảnh trống vài giây trước khi có chuyện xảy ra.',
      'Đừng ai diễn cảnh rơi xuống nước: dùng hình nộm, bóng, chai. Diễn té ngã trên nệm, xa mép ao.',
      'Video chỉ nằm trên máy tính này.'].map(t => el('li', { textContent: t }))));
}

function again(v, className = '') {
  return button('Phân tích lại', () => act(async () => { await api(`videos/${v.id}/analyze`, 'POST'); await refresh(); }), className);
}

function removeButton(v) {
  return button('Xóa video', () => {
    if (!confirm(`Xóa "${v.name}" và kết quả của nó?`)) return;
    act(async () => { await api(`videos/${v.id}`, 'DELETE'); location.hash = 'videos'; await refresh(); });
  }, 'end');
}

/** Cancelled or failed: nothing to show but the first picture and a way to try again. */
function stoppedPage(v) {
  return el('section', {},
    el('h1', { textContent: v.name }),
    el('p', { className: v.error ? 'note bad' : 'muted', textContent: v.error ?? 'Đã dừng phân tích.' }),
    el('div', { className: 'view' }, el('img', { src: `/api/videos/${v.id}/first.jpg`, alt: 'Hình đầu của video' })),
    el('div', { className: 'bar' }, again(v, 'primary'), removeButton(v)));
}

function runningPage(v) {
  const preview = el('img', { alt: 'Hình đang phân tích', src: `/api/videos/${v.id}/first.jpg` });
  const bar = el('progress', { max: 1, value: v.progress }), text = el('p', { role: 'status' }), list = el('div');
  const danger = el('p', { className: 'danger', hidden: true });
  const page = el('section', {},
    el('h1', { textContent: v.name }), text, bar, danger, el('div', { className: 'view' }, preview),
    el('div', { className: 'bar' }, button('Dừng', () => act(async () => { await api(`videos/${v.id}/cancel`, 'POST'); await refresh(); }))),
    el('h2', { textContent: 'Đã phát hiện' }), list);
  page.update = now => {
    bar.value = now.progress;
    text.textContent = now.state === 'queued' ? 'Đang chờ video trước xong…' : `Đang phân tích: ${Math.round(now.progress * 100)}%`;
    danger.hidden = !now.in_water;
    danger.textContent = waterText(now) ?? '';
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
  const span = v.in_water && el('span');            // how long someone was in the water
  if (span) {
    span.style.left = `${100 * v.in_water.since / Math.max(v.seconds, 1)}%`;
    span.style.right = `${Math.max(0, 100 - 100 * v.in_water.now / Math.max(v.seconds, 1))}%`;
  }
  const track = el('div', { className: 'track' }, span, needle, ...events.map(e => {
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
    v.in_water ? el('p', { className: 'danger', textContent: waterText(v) }) : null,
    el('p', { className: 'muted', textContent: v.water ? 'Đường viền xanh là mặt nước do AI tự tìm.' :
      'Không thấy mặt nước trong video, nên chỉ kiểm tra người té ngã.' }),
    ...v.warnings.map(w => el('p', { className: 'note', textContent: w })),
    el('div', { className: 'view' }, player), track,
    events.length ? eventList(events, jump) : null,
    teachPanel(v, player),
    el('div', { className: 'bar' }, again(v), removeButton(v)));
}

function cameraPage() {
  const s = status;
  if (s.camera.state === 'none') {
    return el('section', {}, el('h1', { textContent: 'Chưa có camera' }),
      el('p', { textContent: 'Khi mua camera, mở “Dạy hệ thống”, bước 6, rồi điền địa chỉ và mật khẩu. Trang này sẽ tự hiện hình, không cần khởi động lại.' }),
      el('p', { textContent: 'Camera dùng chung bộ AI và luật với video tải lên. Bây giờ bạn có thể thử bằng video.' }));
  }
  const line = el('p', { role: 'status' }), list = el('div');
  const page = el('section', {}, el('h1', { textContent: s.camera.name }), line,
    el('div', { className: 'view' }, el('img', { src: `/api/live.mjpg?${Date.now()}`, alt: 'Hình trực tiếp từ camera' })), el('h2', { textContent: 'Sự kiện gần đây' }), list);
  page.update = () => {
    const c = status.camera;
    line.className = c.problem ? 'note bad' : 'muted';
    line.textContent = c.problem ? `Ao không được theo dõi: ${EVENTS[c.problem]}. ${c.message}` :
      c.state === 'connecting' ? 'Đang mở camera…' : `Đang theo dõi, ${c.width}×${c.height}, ${Math.round(c.fps)} hình/giây.${status.water_found ? '' : ' Chưa tìm thấy mặt nước, nên mới chỉ kiểm tra người té ngã.'}`;
    api('events?limit=20').then(events => list.replaceChildren(eventList(
      events.map(e => ({ ...e, when: new Date(e.time * 1000).toLocaleTimeString('vi-VN') }))))).catch(() => {});
  };
  page.update();
  return page;
}

// ---------------------------------------------------------------- alarm
let shown = null, newest = null, open = [], sound = null, siren = null;

// Browsers allow sound only after a click or key press on the page.
for (const kind of ['pointerdown', 'keydown']) addEventListener(kind, () => {
  sound ??= new AudioContext();
  sound.resume();
}, { capture: true });

/** People: a siren until accepted. Anything else: one soft chime. */
function beep(urgent) {
  if (sound?.state !== 'running') return;
  (urgent ? [880, 660] : [520]).forEach((pitch, i) => {
    const tone = sound.createOscillator(), volume = sound.createGain(), at = sound.currentTime + i * 0.3;
    tone.type = urgent ? 'square' : 'sine';
    tone.frequency.value = pitch;
    volume.gain.value = 0.15;
    tone.connect(volume).connect(sound.destination);
    tone.start(at);
    tone.stop(at + 0.28);
  });
}

/** People in danger fill the page in red; fish, objects and faults show a card. Both stay until someone presses the button. */
function checkAlarm(events) {
  if (newest === null) newest = events[0]?.id ?? 0;      // what happened before this page opened, unless still open
  const fresh = events.filter(e => e.id > newest);
  newest = Math.max(newest, ...events.map(e => e.id));
  const known = new Set(open.map(e => e.id)), waiting = new Set(status.urgent.map(e => e.id));
  open = [...fresh, ...status.urgent, ...open.filter(e => e.level !== 'urgent' || waiting.has(e.id))]
    .filter((e, i, all) => all.findIndex(o => o.id === e.id) === i).sort((a, b) => (b.level === 'urgent') - (a.level === 'urgent') || b.id - a.id);
  $('alarm').hidden = !open.length;
  document.title = open.length ? `⚠ ${title(open[0])}` : 'Pond Guard';
  if (!open.length) { clearInterval(siren); siren = null; return; }
  followWater(open[0]);
  if (known.has(open[0].id) && shown === open[0].id) return;
  const e = open[0], urgent = e.level === 'urgent';
  shown = e.id;
  $('alarm').className = urgent ? '' : 'notice';
  askAgain(false);
  $('alarm-false').hidden = !IN_WATER.includes(e.type);
  $('alarm-title').textContent = title(e);
  $('alarm-note').textContent = `${e.detail.video ? `Trong video ${e.detail.video}` : status.camera.name}, ${new Date(e.time * 1000).toLocaleTimeString('vi-VN')}` +
    (open.length > 1 ? `. Còn ${open.length - 1} cảnh báo khác.` : '');
  $('alarm-picture').hidden = !e.snapshot;
  if (e.snapshot && !IN_WATER.includes(e.type)) $('alarm-picture').src = `/api/events/${e.id}/snapshot.jpg`;
  $('alarm-ok').focus();
  beep(urgent);
  if (urgent) siren ??= setInterval(beep, 1000, true);
}
/** Someone is in the water: how long already, and the newest picture with their place, not only the first one. */
function followWater(e) {
  const inWater = IN_WATER.includes(e.type);
  $('alarm-water').hidden = !inWater;
  if (!inWater) return;
  // Reported more than once: the clock runs from the first report.
  const first = Math.min(...open.filter(o => IN_WATER.includes(o.type) && o.detail.video_id === e.detail.video_id).map(o => o.time));
  const v = videos.find(v => v.id === e.detail.video_id), running = v?.state === 'running';
  $('alarm-water').textContent = v?.in_water ? waterText(v) : e.detail.video ? 'Chưa ai xác nhận người đó đã lên bờ.' :
    `Đã ít nhất ${clock(Date.now() / 1000 - first)}, chưa ai xác nhận đã lên bờ. Đến ngay. Cấp cứu: 115.`;
  const live = !e.detail.video && status.camera.state === 'online';
  const src = running ? `/api/videos/${v.id}/preview.jpg?${v.progress}` : live ? `/api/snapshot.jpg?${Date.now()}` :
    v?.state === 'done' && v.in_water ? `/api/videos/${v.id}/preview.jpg?end` : `/api/events/${e.id}/snapshot.jpg`;
  if (followWater.src === src) return;
  followWater.src = src;
  const next = new Image();                     // swap only when loaded, so the picture does not flicker
  next.onload = () => { $('alarm-picture').src = next.src; $('alarm-picture').hidden = false; };
  next.src = src;
}

/** Ending the alarm for someone in the water takes two presses, so that nobody ends it by accident. */
function askAgain(on) {
  clearTimeout(askAgain.timer);
  askAgain.on = on;
  const e = open[0];
  $('alarm-ok').textContent = on ? 'Chắc chắn mọi người đã lên bờ? Bấm lần nữa' :
    IN_WATER.includes(e?.type) ? 'Đã đưa lên bờ an toàn' : e?.level === 'urgent' ? 'Đã thấy, tắt còi' : 'Đã thấy';
  if (on) askAgain.timer = setTimeout(askAgain, 5000, false);
}

function answer(wrong) {
  if (!wrong && !askAgain.on && open.some(e => IN_WATER.includes(e.type))) return askAgain(true);
  act(async () => {
  const seen = open;
  open = [];
  shown = null;
  $('alarm').hidden = true;
  clearInterval(siren);
  siren = null;
  await Promise.all(seen.filter(e => e.level === 'urgent').map(async e => {
    await api(`events/${e.id}/ack`, 'POST', { name: 'Website' });
    if (wrong) await api(`events/${e.id}/review`, 'POST', { correct: false });
  }));
  await refresh();
  });
}
$('alarm-ok').addEventListener('click', () => answer(false));
$('alarm-false').addEventListener('click', () => answer(true));

// ---------------------------------------------------------------- state
let page = null;

/** The page asked for. Without one: the camera, or what still has to be filled in when there is no camera. */
const place = () => location.hash.slice(1) || (status?.camera.state === 'none' ? 'teach' : 'camera');

function drawTabs() {
  const here = ['teach', 'camera'].includes(current) ? current : 'videos';
  const tab = (id, name, bad) => {
    const a = el('a', { href: `#${id}`, textContent: name, className: bad ? 'bad' : '' });
    if (id === here) a.setAttribute('aria-current', 'page');
    return a;
  };
  const now = here + status.camera.problem;
  if (drawTabs.now !== now) $('tabs').replaceChildren(tab('camera', 'Camera', status.camera.problem), tab('videos', 'Video'  + (ENGLISH ? 's' : '')), tab('teach', L('Dạy hệ thống', 'Teach the system')));
  drawTabs.now = now;
  $('tabs').hidden = false;
  $('side').hidden = here !== 'videos';
  $('shell').classList.toggle('wide', here !== 'videos');
}

function drawSources() {
  const item = (id, name, note) => {
    const b = el('button', { type: 'button', className: 'source', onclick: () => { location.hash = id; } },
      el('span', { textContent: name }), el('small', { textContent: note }));
    b.setAttribute('aria-current', current === id);
    return b;
  };
  const focus = [...$('sources').children].indexOf(document.activeElement);
  $('sources').replaceChildren(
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
  current = place();
  drawTabs();
  drawSources();
  const v = videos.find(v => v.id === current);
  const running = v && ['queued', 'running'].includes(v.state);
  const key = v ? [v.id, running ? 'run' : v.state].join() :
    current === 'camera' ? `camera,${status.camera.state === 'none'}` : current === 'teach' ? 'teach' : 'welcome';
  if (!force && key === shownKey) return page.update?.(v);
  shownKey = key;
  page = !v ? (current === 'camera' ? cameraPage() : current === 'teach' ? teachPage() : welcome()) :
    running ? runningPage(v) : v.state === 'done' ? resultPage(v) : stoppedPage(v);
  main.replaceChildren(page);
}

async function refresh() {
  clearTimeout(timer);
  try {
    let events;
    [status, videos, events] = await Promise.all([api('status'), api('videos'), api('events?limit=20')]);
    $('shell').hidden = false;
    $('login').hidden = true;
    render();
    checkAlarm(events);
  } catch (e) {
    $('engines').textContent = $('login').hidden ? e.message : '';
    $('engines').className = 'error';
    if (!$('login').hidden) return;
  }
  clearTimeout(timer);
  timer = setTimeout(refresh, videos.some(v => ['queued', 'running'].includes(v.state)) || status?.camera.state === 'online' ? 500 : 3000);
}

/** `lesson`: a practice video for teach.js, which stays silent and does not leave the page. */
function send(file, lesson) {
  if (!file) return;
  if (upload) return toast('Đợi video trước tải xong.');
  upload = { name: file.name, share: 0 };
  const xhr = new XMLHttpRequest();             // fetch cannot report upload progress
  xhr.open('POST', `/api/videos?name=${encodeURIComponent(file.name)}${lesson ? `&lesson=${lesson}` : ''}`);
  xhr.setRequestHeader('Content-Type', 'application/octet-stream');
  xhr.upload.onprogress = e => { upload.share = e.loaded / e.total; drawSources(); };
  xhr.onloadend = async () => {
    upload = null;
    let data = {};
    try { data = JSON.parse(xhr.responseText); } catch { /* handled below */ }
    if (xhr.status === 201) { if (!lesson) location.hash = data.id; }
    else toast(data.error ?? (xhr.status === 413 ? 'Video quá lớn. Tăng uploads.max_mb trong config.json.' : 'Tải lên không thành công. Tệp có thể quá lớn hoặc mất kết nối.'));
    refresh();
  };
  xhr.send(file);
  drawSources();
}

function showLogin() {
  clearTimeout(timer);
  $('shell').hidden = $('tabs').hidden = true;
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
  if (name === 'drop' && current === 'teach') toast(L('Dùng nút “Thêm video” để chọn đúng loại.', 'Use an “Add video” button, so the video gets the right kind.'));
  else if (name === 'drop' && status) send(e.dataTransfer.files[0]);
});
addEventListener('hashchange', () => { if (status) { render(); scrollTo(0, 0); refresh(); } });

$('lang').textContent = ENGLISH ? 'Tiếng Việt' : 'English';
$('lang').addEventListener('click', e => { e.preventDefault(); location.href = `/?lang=${ENGLISH ? 'vi' : 'en'}${location.hash}`; });

(async () => {
  const token = /^#token=(.+)$/.exec(location.hash)?.[1];
  if (token) {
    history.replaceState(null, '', location.pathname + location.search);        // keep the token out of the address bar and history
    await act(() => api('login', 'POST', { token: decodeURIComponent(token) }));
  }
  refresh();
})();
