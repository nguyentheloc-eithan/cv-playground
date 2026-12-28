// "Teach the system": what the owner provides, and how well the system does on it. Loaded before app.js, whose helpers it uses.
// Both languages are written side by side here, so nothing has to be added to en.js.
'use strict';
const ENGLISH = (new URLSearchParams(location.search).get('lang') ?? localStorage.getItem('lang')) === 'en';
const L = (vi, en) => (ENGLISH ? en : vi);

const LESSON_TEXT = {
  empty: [L('Ao bình thường, không có ai', 'Normal pond, nobody there'),
    L('Quay ít nhất 5 phút ban ngày. Cho AI biết thế nào là bình thường: cá, máy bơm, bóng cây, gió.', 'At least 5 minutes in daylight. Shows what normal looks like: fish, pump, shadows, wind.')],
  walk: [L('Người lớn đi quanh ao và cho cá ăn', 'An adult walks around and feeds the fish'),
    L('2 đoạn, tổng 2 phút: đi, cúi, ngồi xổm. Giúp giảm báo nhầm té ngã.', '2 clips, 2 minutes in all: walking, bending, squatting. Cuts false fall alarms.')],
  family: [L('Trẻ em và ông bà sinh hoạt bình thường', 'Children and grandparents, ordinary life'),
    L('2 đoạn trong vườn, như mọi ngày, để AI quen vóc dáng trẻ nhỏ và dáng đi người lớn tuổi. Trẻ luôn có người lớn trong tầm tay, không lại gần mép ao, không diễn gì cả.',
      '2 clips in the garden, as on any day, so we can test on small children and on how older people move. An adult within arm’s reach of every child, away from the edge, nothing acted.')],
  hide: [L('Người lớn khuất sau hòn non bộ', 'An adult hidden behind the rockery'),
    L('3 đoạn: ngồi xuống sau đá vài giây rồi đứng lên. Giúp phân biệt “bị khuất” với “đã chìm”.', '3 clips: crouch behind the rocks for some seconds, then stand up. Tells “hidden” apart from “went under”.')],
  fall: [L('Người lớn khỏe mạnh diễn té ngã', 'A healthy adult acts a fall'),
    L('5 đoạn, trên nệm, xa ao. Không để trẻ em hay người lớn tuổi diễn.', '5 clips, on a mattress, far from the pond. Never a child or an older person.')],
  doll: [L('Hình nộm mặc đồ trẻ em rơi xuống nước', 'A doll in children’s clothes goes into the water'),
    L('5 đoạn ở các chỗ khác nhau. Đây là bài quan trọng nhất. Tuyệt đối không dùng người thật.', '5 clips in different places. The most important lesson. Never use a real person.')],
  things: [L('Bóng, chai, lá rơi xuống nước', 'A ball, a bottle and leaves fall in'), L('5 đoạn. Giúp phân biệt đồ vật với người.', '5 clips. Tells objects apart from people.')],
  night_empty: [L('Ao buổi tối, không có ai', 'The pond in the evening, nobody there'), L('Quay ít nhất 5 phút với đèn vườn như thường ngày.', 'At least 5 minutes with the usual garden lights.')],
  night_walk: [L('Người lớn đi quanh ao buổi tối', 'An adult walks around in the evening'), L('2 đoạn, tổng 1 phút.', '2 clips, 1 minute in all.')],
  found: [L('Chuyện đã xảy ra thật', 'Something that really happened'), L('Video có sẵn. Không bắt buộc, và không bao giờ dàn dựng.', 'Recordings you already have. Not required, and never staged.')],
};
const KIND_TEXT = {
  water: L('Người (hoặc hình nộm) xuống nước', 'Person (or doll) goes into the water'), fall: L('Người té ngã', 'Person falls'),
  edge: L('Người ở sát mép nước', 'Person at the edge'), animal: L('Động vật rơi xuống ao', 'Animal falls in'),
  object: L('Đồ vật rơi xuống ao', 'Object falls in'), fish: L('Cá nhảy ra ngoài', 'Fish jumps out'),
};
const BRANDS = { Hikvision: '/Streaming/Channels/101', 'Dahua, Imou': '/cam/realmonitor?channel=1&subtype=0', 'TP-Link Tapo': '/stream1', Reolink: '/h264Preview_01_main' };

let teachStep = 0;              // kept while a practice video is open
const field = (label, input, hint) => el('label', { className: 'field' }, el('span', { textContent: label }), input, hint ? el('small', { textContent: hint }) : null);
const select = (value, options, onchange) => {
  const s = el('select', { onchange }, ...options.map(([v, t]) => el('option', { value: v, textContent: t })));
  s.value = value;
  return s;
};
const numeric = (value, min, max, step = 1) => el('input', { type: 'number', min, max, step, value: value ?? '', inputMode: 'decimal' });
const check = (label, checked, disabled = false) => {
  const box = el('input', { type: 'checkbox', checked, disabled });
  return [box, el('label', { className: 'check' }, box, el('span', { textContent: label }))];
};
const minutes = s => (s >= 60 ? L(`${+(s / 60).toFixed(1)} phút`, `${+(s / 60).toFixed(1)} min`) : L(`${s} giây`, `${s} s`));

// ---------------------------------------------------------------- on the page of one video
/** Under a video: what it is for, and what really happened in it. The answers are what the system is tested against. */
function teachPanel(v, player) {
  const box = el('div', { className: 'card' });
  let truth = v.truth ?? null, lesson = v.lesson ?? null;
  const save = change => act(async () => {
    const now = await api(`videos/${v.id}/teach`, 'POST', change);
    truth = now.truth;
    lesson = now.lesson;
    draw();
  });
  function draw() {
    const pick = select(lesson ?? '', [['', L('Không dùng để dạy', 'Not used for teaching')], ...Object.entries(LESSON_TEXT).map(([id, [name]]) => [id, name])],
      () => save({ lesson: pick.value || null }));
    const parts = [el('h2', { textContent: L('Dạy hệ thống bằng video này', 'Teach the system with this video') }), field(L('Video này quay gì?', 'What does this video show?'), pick)];
    if (lesson) {
      const kind = select('water', Object.entries(KIND_TEXT), () => {});
      parts.push(
        el('p', { textContent: L('Dừng video đúng lúc sự việc bắt đầu, chọn loại rồi bấm Thêm. Ghi điều thật sự xảy ra, kể cả khi AI bỏ sót.',
          'Pause the video at the moment it begins, choose what happened and press Add. Say what really happened, also when the AI missed it.') }),
        el('div', { className: 'bar' }, kind,
          button(L('Thêm tại thời điểm này', 'Add at this moment'), () => save({ truth: [...(truth ?? []), { kind: kind.value, t: player.currentTime }] }), 'primary'),
          truth?.length ? null : button(L('Không có chuyện gì xảy ra', 'Nothing happened'), () => save({ truth: [] }))));
      if (truth === null) parts.push(el('p', { className: 'muted', textContent: L('Chưa ghi nhận: video này chưa được tính điểm.', 'Not answered yet: this video does not count in the score.') }));
      else if (!truth.length) parts.push(el('p', { className: 'ok-text', textContent: L('Đã ghi: không có chuyện gì xảy ra. Mọi báo động ở đây là báo nhầm.', 'Saved: nothing happened. Every alarm here is a false one.') }));
      else parts.push(el('ul', { className: 'rows' }, ...truth.map((g, i) => el('li', {},
        button(clock(g.t), () => { player.currentTime = Math.max(0, g.t - 1); player.play(); }), el('span', { textContent: KIND_TEXT[g.kind] }),
        button(L('Xóa', 'Remove'), () => save({ truth: truth.length > 1 ? truth.filter((_, n) => n !== i) : null }))))));
    }
    if (lesson) parts.push(button(L('← Về danh sách video để dạy', '← Back to practice videos'), () => { teachStep = 2; location.hash = 'teach'; }));
    box.replaceChildren(...parts);
  }
  draw();
  return box;
}

// ---------------------------------------------------------------- the page
function teachPage() {
  const page = el('section', { className: 'teach' }, el('h1', { textContent: L('Dạy hệ thống', 'Teach the system') }),
    el('p', { className: 'muted', textContent: L('Mọi thứ bạn nhập và mọi video chỉ nằm trên máy tính này. Riêng Telegram, nếu bạn bật, sẽ gửi cảnh báo ra ngoài.',
      'What you enter and every video stay on this computer. Only Telegram, if you turn it on, sends alerts outside.') }));
  const next = el('div'), videosBox = el('div', { className: 'card' }), scoreBox = el('div', { className: 'card' }), note = el('span', { className: 'muted', role: 'status' });
  let data = null, seen = '', loading = false;
  const cards = [], steps = el('div', { className: 'steps' }), foot = el('div', { className: 'bar' });
  const STEPS = [L('Gia đình', 'Family'), L('Cái ao', 'Pond'), 'Video' + (ENGLISH ? 's' : ''), L('Kết quả', 'Results'), L('Cảnh báo', 'Alerts'), 'Camera'];
  /** One step at a time, with a tick on what is finished. */
  function go(n, move) {
    teachStep = n;
    const { profile, lessons, alerts, camera } = data;
    const done = [profile.people.length > 0, !!(profile.pond.depth_cm && profile.pond.barrier), lessons.every(l => !l.want_clips || l.done), false, alerts.telegram, camera.source !== 'none'];
    const held = steps.contains(document.activeElement);
    steps.replaceChildren(...STEPS.map((name, i) => {
      const b = button('', () => go(i), done[i] ? 'done' : '');
      b.append(el('i', { textContent: done[i] ? '✓' : i + 1 }), el('span', { textContent: name }));
      if (i === n) b.setAttribute('aria-current', 'step');
      if (done[i]) b.setAttribute('aria-label', `${name}, ${L('xong', 'done')}`);
      return b;
    }));
    if (held) steps.children[n].focus();
    cards.forEach((c, i) => { c.hidden = i !== n; });
    const nextName = STEPS[n + 1];
    foot.replaceChildren(...[n ? button(L('← Quay lại', '← Back'), () => go(n - 1, true)) : null, note, nextName ? button(`${L('Tiếp', 'Next')}: ${nextName} →`, () => go(n + 1, true), 'primary end') : null].filter(Boolean));
    if (move) scrollTo({ top: 0 });
  }
  let chosen = null;                            // the lesson that the next chosen file is for
  const file = el('input', { type: 'file', accept: 'video/*,.mkv', hidden: true, onchange: () => { send(file.files[0], chosen); file.value = ''; } });

  const load = async () => { data = await api('teach'); live(); };
  const put = (path, body) => act(async () => { data = await api(`teach/${path}`, 'POST', body); live(); return data; });

  // ---- parts that follow the videos
  function live() {
    const { profile, lessons, score, alerts } = data, kids = profile.people.some(p => p.group !== 'adult');
    const lacking = lessons.filter(l => l.want_clips && !l.done), open = videos.filter(v => v.lesson && v.truth == null);
    const goal = lessons.filter(l => l.want_clips).length;
    const [to, todo] =
      profile.pond.barrier === 'none' && kids ? [null, L('Che hoặc rào ao trước đã. Camera chỉ báo sau khi có chuyện; lưới chịu lực hoặc hàng rào có cửa tự đóng mới ngăn được.',
        'Cover or fence the pond first. A camera only reports what has already happened; a load-bearing net or a fence with a self-closing gate prevents it.')] :
      !profile.people.length ? [0, L('Cho biết ai hay ở trong vườn.', 'Say who uses the garden.')] :
      !profile.pond.depth_cm || !profile.pond.barrier ? [1, L('Điền kích thước và cách bảo vệ ao.', 'Fill in the pond’s size and protection.')] :
      open.length ? [2, L(`Ghi điều đã xảy ra trong ${open.length} video.`, `Say what happened in ${open.length} ${open.length === 1 ? 'video' : 'videos'}.`)] :
      !alerts.telegram ? [4, L('Bật Telegram để có người nhận cảnh báo khi không mở app.', 'Turn on Telegram, so that someone is told when the app is closed.')] :
      lacking.length ? [2, L(`Quay tiếp: ${LESSON_TEXT[lacking[0].id][0]}.`, `Film next: ${LESSON_TEXT[lacking[0].id][0]}.`)] :
      [3, L('Đã đủ dữ liệu cho vòng cải thiện tiếp theo.', 'Everything needed for the next round of improvement is here.')];
    next.className = `note${profile.pond.barrier === 'none' && kids ? ' bad' : ''}`;
    next.replaceChildren(el('b', { textContent: L('Việc nên làm tiếp: ', 'Do this next: ') }), todo, ...(to === null || to === teachStep ? [] : [' ', button(L('Mở', 'Open'), () => { go(to); live(); })]));
    if (cards.length) go(teachStep);

    videosBox.replaceChildren(
      el('h2', { textContent: L(`Video để dạy (${goal - lacking.length}/${goal})`, `Practice videos (${goal - lacking.length} of ${goal})`) }),
      el('p', { textContent: L('Đặt điện thoại cố định ở chỗ sẽ treo camera: cao 2,5–3,5 m, chúc xuống 30–45°, thấy trọn ao và 1 m bờ. Quay ngang. Video ở đây không làm còi kêu.',
        'Fix the phone where the camera will hang: 2.5–3.5 m high, tilted down 30–45°, with the whole pond and 1 m of bank in view. Film in landscape. Videos added here do not sound the siren.') }),
      file, el('ul', { className: 'lessons' }, ...lessons.map(l => {
        const [name, how] = LESSON_TEXT[l.id], mine = videos.filter(v => v.lesson === l.id);
        const state = l.done ? L('Đủ', 'Enough') : l.want_clips ? `${l.clips}/${l.want_clips} ${L('đoạn', 'clips')}, ${minutes(l.seconds)}/${minutes(l.want_seconds)}` : L(`${l.clips} đoạn`, `${l.clips} clips`);
        return el('li', {}, el('div', {}, el('b', { textContent: name }), el('span', { className: l.done ? 'ok-text' : 'muted', textContent: state }), el('p', { className: 'muted', textContent: how }),
          mine.length ? el('div', { className: 'chips' }, ...mine.map(v => button(`${v.name}: ${['queued', 'running'].includes(v.state) ? L('đang phân tích', 'analysing') :
            v.state !== 'done' ? L('chưa phân tích xong', 'not analysed') : v.truth == null ? L('cần ghi điều đã xảy ra', 'say what happened') : L('đã ghi', 'answered')}`,
            () => { location.hash = v.id; }, v.state === 'done' && v.truth == null ? 'todo' : ''))) : null),
          button(L('Thêm video', 'Add video'), () => { chosen = l.id; file.click(); }));
      })),
      el('p', { className: 'muted', textContent: L('Video đã tải lên trước đây: mở nó trong mục Video, rồi chọn loại ở cuối trang.', 'Videos uploaded earlier: open one in the Videos tab, then choose its kind at the bottom of the page.') }));

    const table = (title, s) => s.videos ? el('div', {}, el('h3', { textContent: `${title}: ${s.videos} video${ENGLISH && s.videos > 1 ? 's' : ''}, ${s.minutes} ${L('phút', 'min')}` }),
      el('ul', { className: 'rows' },
        ...Object.entries(s.kinds).map(([k, n]) => el('li', {}, el('b', { textContent: `${n.caught}/${n.total}`, className: n.caught < n.total ? 'urgent-text' : 'ok-text' }), el('span', { textContent: KIND_TEXT[k] }))),
        el('li', {}, el('b', { textContent: s.false_people }), el('span', { textContent: L('báo nhầm về người', 'false alarms about people') })),
        el('li', {}, el('b', { textContent: s.false_other }), el('span', { textContent: L('báo nhầm về cá, đồ vật, động vật', 'false alarms about fish, objects and animals') })),
        s.slowest === null ? null : el('li', {}, el('b', { textContent: `${s.slowest} s` }), el('span', { textContent: L('chậm nhất để báo về người', 'slowest alarm about a person') }))),
      s.outdated ? el('p', { className: 'muted', textContent: L(`${s.outdated} video được phân tích với cài đặt cũ. Bấm “Kiểm tra lại”.`, `${s.outdated} analysed with older settings. Press “Check again”.`) }) : null) : null;
    const some = score.practice.videos + score.exam.videos;
    scoreBox.replaceChildren(...[el('h2', { textContent: L('Kết quả và độ nhạy', 'Results and sensitivity') }),
      some ? null : el('p', { className: 'muted', textContent: L('Chưa có điểm. Hãy ghi điều đã xảy ra trong ít nhất một video.', 'No score yet. Say what happened in at least one video.') }),
      table(L('Luyện tập', 'Practice'), score.practice), table(L('Thi (không bao giờ dùng để chỉnh)', 'Exam (never used for tuning)'), score.exam),
      some ? el('p', { className: 'muted', textContent: L('Ít video thì con số chưa nói lên nhiều: cần 59 lần liên tiếp không sót để tin là bắt được 95%.', 'Few videos prove little: it takes 59 catches with no miss to trust a 95% rate.') }) : null,
      el('fieldset', {}, el('legend', { textContent: L('Độ nhạy', 'Sensitivity') }), ...[
        ['normal', L('Bình thường', 'Normal'), L('Mức đã thử với các video có sẵn.', 'The level tried on the videos so far.')],
        ['cautious', L('Thận trọng', 'Cautious'), L('Báo sớm hơn, với dấu hiệu yếu hơn. Báo nhầm nhiều hơn; chưa đo tại ao của bạn.', 'Reports sooner and on weaker signs. More false alarms; not measured at your pond yet.')],
      ].map(([id, name, why]) => {
        const radio = el('input', { type: 'radio', name: 'level', checked: data.sensitivity === id, onchange: () => put('sensitivity', { level: id }) });
        return el('label', { className: 'check' }, radio, el('span', {}, el('b', { textContent: name }), el('small', { textContent: why })));
      }), data.sensitivity === 'custom' ? el('p', { className: 'muted', textContent: L('Đang dùng giá trị riêng trong config.json.', 'Your own values in config.json are in use.') }) : null),
      some ? button(L('Kiểm tra lại tất cả video đã ghi', 'Check all answered videos again'), () => act(async () => { await api('teach/recheck', 'POST'); await refresh(); })) : null].filter(Boolean));
  }

  // ---- forms: drawn once, so that typing is never interrupted
  function forms() {
    const { profile, alerts, camera } = data, pond = profile.pond;
    let wait = null;
    const saveSoon = () => {
      note.textContent = L('Đang lưu…', 'Saving…');
      clearTimeout(wait);
      wait = setTimeout(async () => {
        try {
          data.profile = await api('teach/profile', 'PUT', collect());
          note.textContent = L('Đã lưu', 'Saved');
          note.className = 'ok-text';
          live();
        } catch (e) { note.textContent = L('Chưa lưu: kiểm tra số vừa nhập. ', 'Not saved: check the number you typed. ') + e.message; note.className = 'error'; }
      }, 500);
    };
    const num = i => (i.value === '' ? null : Number(i.value));
    const rows = [], people = el('div', { className: 'people' });
    const addPerson = (p = { group: 'child' }) => {
      const row = { name: el('input', { value: p.name ?? '', maxLength: 40, placeholder: L('Tên gọi', 'Name or nickname') }), height: numeric(p.height_cm, 40, 230), notes: el('input', { value: p.notes ?? '', maxLength: 300, placeholder: L('ví dụ: đi gậy, chưa biết bơi', 'e.g. walks with a stick, cannot swim') }),
        group: select(p.group, [['child', L('Trẻ em', 'Child')], ['adult', L('Người lớn', 'Adult')], ['older', L('Người lớn tuổi', 'Older adult')]]) };
      const node = el('div', { className: 'person' }, field(L('Tên', 'Name'), row.name), field(L('Nhóm', 'Group'), row.group), field(L('Chiều cao (cm)', 'Height (cm)'), row.height), field(L('Lưu ý', 'Good to know'), row.notes),
        button(L('Xóa', 'Remove'), () => { rows.splice(rows.indexOf(row), 1); node.remove(); saveSoon(); }));
      rows.push(row);
      people.append(node);
    };
    profile.people.forEach(p => addPerson(p));
    const p = { length_m: numeric(pond.length_m, 0.3, 50, 0.1), width_m: numeric(pond.width_m, 0.3, 50, 0.1), depth_cm: numeric(pond.depth_cm, 5, 500), fish_cm: numeric(pond.fish_cm, 1, 200), camera_m: numeric(pond.camera_m, 0.5, 10, 0.1) };
    const barrier = select(pond.barrier, [['', L('Chọn…', 'Choose…')], ['none', L('Chưa có gì', 'Nothing yet')], ['net', L('Lưới chịu lực', 'Load-bearing net')], ['fence', L('Hàng rào, cửa tự đóng', 'Fence with a self-closing gate')], ['both', L('Cả hai', 'Both')]]);
    const moving = select(pond.moving_water, [['', L('Chọn…', 'Choose…')], ['none', L('Không', 'None')], ['pump', L('Máy bơm hoặc sủi', 'Pump or bubbles')], ['waterfall', L('Thác nước', 'Waterfall')]]);
    const notes = el('textarea', { value: pond.notes, maxLength: 2000, rows: 3, placeholder: L('ví dụ: đá cao phía sau che khuất, chiều nắng chói mặt nước', 'e.g. tall rocks at the back hide people; strong glare in the afternoon') });
    const collect = () => ({ people: rows.map(r => ({ name: r.name.value, group: r.group.value, height_cm: num(r.height), notes: r.notes.value })),
      pond: { ...Object.fromEntries(Object.entries(p).map(([k, i]) => [k, num(i)])), barrier: barrier.value, moving_water: moving.value, notes: notes.value } });
    const family = el('div', { className: 'card' }, el('h2', { textContent: L('Ai hay ở trong vườn?', 'Who uses the garden?') }),
      el('p', { textContent: L('Để biết phải bảo vệ ai và thử nghiệm đúng vóc dáng. AI không nhận diện khuôn mặt, và chưa tự dùng chiều cao này.', 'So we know whom to protect and which body sizes to test. The AI does not recognise faces, and does not use the heights by itself yet.') }),
      people, button(L('Thêm người', 'Add a person'), () => { addPerson(); saveSoon(); }));
    const pondCard = el('div', { className: 'card' }, el('h2', { textContent: L('Cái ao', 'The pond') }),
      el('div', { className: 'grid' }, field(L('Ngăn trẻ té xuống nước bằng gì?', 'What keeps a child out of the water?'), barrier), field(L('Dài (m)', 'Length (m)'), p.length_m), field(L('Rộng (m)', 'Width (m)'), p.width_m), field(L('Sâu (cm)', 'Depth (cm)'), p.depth_cm),
        field(L('Cá dài khoảng (cm)', 'Fish length, about (cm)'), p.fish_cm), field(L('Độ cao treo camera (m)', 'Camera height (m)'), p.camera_m), field(L('Nước có tự động không?', 'Does the water move by itself?'), moving)),
      field(L('Điều khác nên biết', 'Anything else worth knowing'), notes));
    for (const card of [family, pondCard]) card.addEventListener('input', saveSoon);

    // alerts
    const token = el('input', { type: 'password', autocomplete: 'off', placeholder: alerts.has_token ? L('Đã lưu. Để trống nếu không đổi', 'Saved. Leave empty to keep it') : '' });
    const chats = el('div'), [onBox, on] = check(L('Gửi cảnh báo qua Telegram', 'Send alerts by Telegram'), alerts.telegram), [photoBox, photo] = check(L('Gửi kèm hình (hình sẽ rời khỏi mạng nhà bạn)', 'Include a picture (it leaves your home network)'), alerts.send_photo);
    const [sirenBox, siren] = check(L('Hú còi trên máy Mac này khi khẩn cấp', 'Sound a siren on this Mac when urgent'), alerts.siren, !data.can_siren && !alerts.siren);
    let known = alerts.chats.map(id => ({ id, name: String(id), on: true }));
    const drawChats = () => chats.replaceChildren(...(known.length ? known.map(c => {
      const [box, line] = check(c.name, c.on);
      box.onchange = () => { c.on = box.checked; };
      return line;
    }) : [el('p', { className: 'muted', textContent: L('Chưa có người nhận.', 'Nobody receives alerts yet.') })]));
    drawChats();
    const saveAlerts = extra => put('alerts', { bot_token: token.value, chats: known.filter(c => c.on).map(c => c.id), send_photo: photoBox.checked, siren: sirenBox.checked, ...extra });
    const saved = done => { if (!done) return; if (token.value) token.placeholder = L('Đã lưu. Để trống nếu không đổi', 'Saved. Leave empty to keep it'); token.value = ''; toast(L('Đã lưu', 'Saved')); };
    const alertCard = el('div', { className: 'card' }, el('h2', { textContent: L('Ai nhận cảnh báo?', 'Who gets the alerts?') }),
      el('p', { textContent: L('Nên có ít nhất hai người, một người ở gần nhà.', 'At least two people, one of them living nearby.') }),
      el('ol', {}, ...[L('Trong Telegram, nhắn /newbot cho @BotFather và dán mã nhận được vào đây.', 'In Telegram, send /newbot to @BotFather and paste the token you get here.'),
        L('Mỗi người nhận nhắn một tin bất kỳ cho bot.', 'Everyone who should get alerts sends the bot any message.'), L('Bấm “Tìm người nhận”, chọn người, rồi lưu.', 'Press “Find people”, choose them, then save.')].map(t => el('li', { textContent: t }))),
      field(L('Mã bot', 'Bot token'), token), el('div', { className: 'bar' }, button(L('Tìm người nhận', 'Find people'), () => act(async () => {
        if (token.value && !await saveAlerts({ telegram: false })) return;
        const found = await api('teach/telegram-chats', 'POST');
        if (!found.length) return toast(L('Chưa ai nhắn cho bot. Nhắn một tin rồi thử lại.', 'Nobody has written to the bot yet. Send it a message and try again.'));
        known = [...found.map(f => ({ ...f, on: known.find(k => k.id === f.id)?.on ?? false })), ...known.filter(k => !found.some(f => f.id === k.id))];
        drawChats();
      }))), chats, on, photo, siren,
      el('div', { className: 'bar' }, button(L('Lưu', 'Save'), async () => saved(await saveAlerts({ telegram: onBox.checked })), 'primary'),
        button(L('Thử báo động thật', 'Send a real test alarm'), () => act(async () => { await api('test-alert', 'POST'); await refresh(); }))));

    // camera
    const host = el('input', { value: camera.source === 'none' ? '' : camera.host, placeholder: '192.168.1.100' }), path = el('input', { value: camera.path }), user = el('input', { value: camera.username, autocomplete: 'off' });
    const password = el('input', { type: 'password', autocomplete: 'new-password', placeholder: camera.has_password ? L('Đã lưu. Để trống nếu không đổi', 'Saved. Leave empty to keep it') : '' });
    const brand = select(Object.values(BRANDS).includes(camera.path) ? camera.path : '', [...Object.entries(BRANDS).map(([n, v]) => [v, n]), ['', L('Hãng khác', 'Another brand')]], () => { if (brand.value) path.value = brand.value; });
    const connect = on => act(async () => {
      if (on && !host.value.trim()) throw new Error(L('Nhập địa chỉ của camera.', 'Enter the camera’s address.'));
      if (await put('camera', { ...(on ? { host: host.value, path: path.value, username: user.value, password: password.value } : {}), on })) { password.value = ''; if (on) location.hash = 'camera'; else refresh(); }
    });
    const cameraCard = el('div', { className: 'card' }, el('h2', { textContent: L('Camera (khi đã có)', 'Camera (when you have one)') }),
      el('div', { className: 'grid' }, field(L('Hãng', 'Brand'), brand), field(L('Địa chỉ trong mạng nhà', 'Address on the home network'), host), field(L('Đường dẫn', 'Path'), path), field(L('Tên đăng nhập', 'User name'), user), field(L('Mật khẩu', 'Password'), password)),
      el('div', { className: 'bar' }, button(L('Kết nối', 'Connect'), () => connect(true), 'primary'), camera.source === 'none' ? null : button(L('Ngắt camera', 'Disconnect'), () => connect(false))));
    cards.push(family, pondCard, videosBox, scoreBox, alertCard, cameraCard);
    page.append(steps, next, ...cards, foot);
  }

  page.update = () => {
    const now = videos.map(v => [v.id, v.lesson, v.state, v.truth?.length].join()).join(';');
    if (now === seen || loading) return;
    loading = true;
    const first = data === null;
    load().then(() => { seen = now; if (first) { forms(); live(); } }).catch(e => { if (first) toast(e.message); }).finally(() => { loading = false; });
  };
  page.update();
  return page;
}
