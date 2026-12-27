// English interface. Open the page with ?lang=en (the browser remembers it); ?lang=vi goes back to Vietnamese.
// app.js writes Vietnamese; this file replaces it on the page. Add new text here when it is added there.
const EXACT = {
  'Nguồn hình': 'Video source', 'Tải video lên': 'Upload a video', 'Đăng nhập': 'Sign in', 'Token hiện ra khi bạn chạy': 'The token is shown when you run',
  'Vào': 'Sign in', 'Token không đúng.': 'Wrong token.', 'Hình lúc xảy ra': 'Picture of the moment',
  'Có người té ngã': 'A person fell', 'Có người té gần mép ao': 'A person fell near the edge of the pond', 'Có người rơi xuống ao': 'A person fell into the pond',
  'Có người ở sát mép nước': 'A person is at the edge of the water', 'Trẻ em ở gần mặt nước': 'A child is near the water', 'Người biến mất ở mép nước': 'A person disappeared at the edge of the water',
  'Có người nằm cạnh ao': 'A person is lying by the pond', 'Không nhận ra mặt nước, hiện chỉ báo được người té ngã': 'Water not found: only falls can be reported now',
  'Có thể có người đang vùng vẫy dưới nước': 'Someone may be struggling in the water', 'Mặt ao động mạnh bất thường': 'The water is unusually rough',
  'Vật lớn rơi xuống ao, có thể là người': 'Something large fell into the pond, possibly a person', 'Động vật rơi xuống ao': 'An animal fell into the pond',
  'Có vật rơi xuống ao': 'Something fell into the pond', 'Cá nhảy ra ngoài': 'A fish jumped out', 'Báo động thử': 'Test alarm',
  'Mất kết nối camera': 'Camera connection lost', 'Hình camera bị đứng': 'The camera picture is frozen', 'Camera bị che hoặc quá tối': 'The camera is covered or too dark', 'Bộ nhận diện không chạy': 'The AI engine is not running',
  'chim': 'bird', 'mèo': 'cat', 'chó': 'dog', 'bóng': 'ball', 'chai': 'bottle',
  'Đã dừng': 'Stopped', 'Đang chờ': 'Waiting', 'Xong': 'Done', 'Lỗi': 'Error',
  'Không kết nối được backend. Kiểm tra run.sh còn chạy không.': 'Cannot reach the backend. Check that run.sh is still running.',
  'Chưa có sự kiện nào.': 'No events yet.', 'Khẩn cấp': 'Urgent', 'Báo thường': 'Normal',
  'Tải một video ao cá lên để thử': 'Upload a pond video to try it', 'Kéo tệp MP4 hoặc MOV vào đây, hoặc chọn tệp từ máy.': 'Drop an MP4 or MOV file here, or choose one.', 'Chọn video': 'Choose a video',
  'Tải lên là phân tích ngay, không cần cài đặt gì. Có chuyện là cảnh báo bật lên liền, kèm còi. Hãy bật loa.': 'Analysis starts right after the upload, with nothing to set up. Alarms appear at once, with a siren. Turn the sound on.',
  'Tốt nhất là máy quay cố định trên cao, thấy trọn ao và khoảng 1 m bờ. Khi máy quay di chuyển, đồ vật rơi xuống nước không được kiểm tra; người, cá và động vật thì vẫn có.': 'Best is a fixed camera high up that sees the whole pond and about 1 m of its bank. While the camera moves, objects falling in are not checked; people, fish and animals still are.',
  'Quay ngang, để cảnh trống vài giây trước khi có chuyện xảy ra.': 'Film in landscape, with a few quiet seconds before anything happens.',
  'Đừng ai diễn cảnh rơi xuống nước: dùng hình nộm, bóng, chai. Diễn té ngã trên nệm, xa mép ao.': 'Nobody should act out falling into water: use a dummy, a ball or a bottle. Act a fall on a mattress, away from the pond.',
  'Video chỉ nằm trên máy tính này.': 'Videos stay on this computer.',
  'Phân tích lại': 'Analyse again', 'Xóa video': 'Delete video', 'Đã dừng phân tích.': 'Analysis stopped.', 'Hình đầu của video': 'First picture of the video', 'Hình đang phân tích': 'Picture being analysed',
  'Dừng': 'Stop', 'Đã phát hiện': 'Found so far', 'Đang chờ video trước xong…': 'Waiting for the previous video…',
  'Không phát hiện sự kiện nào trong video này.': 'No events found in this video.', 'Đường viền xanh là mặt nước do AI tự tìm.': 'The blue outline is the water, found by the AI.',
  'Không thấy mặt nước trong video, nên chỉ kiểm tra người té ngã.': 'No water found in the video, so only falls are checked.',
  'Chưa có camera': 'No camera yet',
  'Khi mua camera, mở config.json, đổi camera.source thành "rtsp" rồi điền host, path, username và password. Trang này sẽ tự hiện hình, không cần khởi động lại.': 'When you have a camera, open config.json, set camera.source to "rtsp" and fill in host, path, username and password. The picture appears here without a restart.',
  'Camera dùng chung bộ AI và luật với video tải lên. Bây giờ bạn có thể thử bằng video.': 'The camera uses the same AI and rules as uploaded videos, so you can try it with a video now.',
  'Hình trực tiếp từ camera': 'Live picture from the camera', 'Sự kiện gần đây': 'Recent events', 'Đang mở camera…': 'Opening the camera…',
  'Camera trực tiếp': 'Live camera', 'Chưa có': 'None yet', 'Có lỗi': 'Problem', 'Đang chạy': 'Running', 'Đang kiểm tra…': 'Checking…',
  'AI không chạy': 'AI not running', 'AI sẵn sàng': 'AI ready', 'Ao cá': 'Fish pond', 'Ao cá (demo)': 'Fish pond (demo)',
  'Chưa ai xác nhận người đó đã lên bờ.': 'Nobody has confirmed that they are out of the water.',
  'Đã thấy, tắt còi': 'Seen, stop the siren', 'Đã thấy': 'Seen', 'Đã đưa lên bờ an toàn': 'Safely out of the water', 'Chắc chắn mọi người đã lên bờ? Bấm lần nữa': 'Is everyone out of the water? Press again',
  'Báo nhầm, không có ai dưới nước': 'False alarm, nobody is in the water',
  'Đợi video trước tải xong.': 'Wait for the previous upload.', 'Video quá lớn. Tăng uploads.max_mb trong config.json.': 'The video is too large. Raise uploads.max_mb in config.json.',
  'Tải lên không thành công. Tệp có thể quá lớn hoặc mất kết nối.': 'Upload failed. The file may be too large, or the connection was lost.',
  'Không tìm thấy video.': 'Video not found.', 'Chưa có tệp này.': 'This file does not exist yet.', 'Không đọc được video này. Hãy dùng tệp MP4 hoặc MOV.': 'Cannot read this video. Use an MP4 or MOV file.',
  'Video này đang được xử lý.': 'This video is being processed.', 'Lỗi khi xử lý video. Xem log của backend.': 'Error while processing the video. See the backend log.',
  'Bộ nhận diện AI không trả lời. Kiểm tra run.sh rồi phân tích lại.': 'The AI engine does not answer. Check run.sh, then analyse again.', 'Không đọc được video này.': 'Cannot read this video.',
  'Máy quay di chuyển hoặc video có cắt cảnh, nên đồ vật rơi xuống nước không được kiểm tra. Người, cá và động vật vẫn được kiểm tra.': 'The camera moves or the video has cuts, so objects falling in are not checked. People, fish and animals still are.',
  'Hình rung hoặc ánh sáng đổi nhiều, nên vật rơi và cá nhảy có thể bị bỏ sót.': 'The picture shakes or the light changes a lot, so falling objects and jumping fish may be missed.',
};
const PATTERNS = [
  [/^⚠ (.+)$/, a => `⚠ ${tr(a)}`],
  [/^Có thể có người dưới nước: phát hiện lúc (\S+), đã ít nhất (\S+), chưa ai xác nhận đã lên bờ\.( AI .+)?$/, (at, long, unseen) =>
    `Someone may be in the water: found at ${at}, for at least ${long}, nobody has confirmed that they are out.${unseen ? ' The AI cannot see them clearly: search the whole pond, also outside the red outline.' : ''}`],
  [/^Đã ít nhất (\S+), chưa ai xác nhận đã lên bờ\. Đến ngay\. Cấp cứu: 115\.$/, long => `For at least ${long}, nobody has confirmed that they are out. Go now. Ambulance: 115.`],
  [/^Đang phân tích: (\d+%)$/, a => `Analysing: ${a}`], [/^Đang phân tích (\d+%)$/, a => `Analysing ${a}`], [/^Đang tải lên (\d+%)$/, a => `Uploading ${a}`],
  [/^Xong, (\d+) sự kiện$/, n => `Done, ${n} ${n === '1' ? 'event' : 'events'}`],
  [/^Phát hiện (\d+) sự kiện, (\d+) khẩn cấp\. Bấm vào sự kiện để xem\.$/, (n, u) => `Found ${n} ${n === '1' ? 'event' : 'events'}, ${u} urgent. Click an event to watch it.`],
  [/^Đang theo dõi, (\S+), (\d+) hình\/giây\.( Chưa .+)?$/, (size, fps, none) => `Watching, ${size}, ${fps} frames per second.${none ? ' Water not found yet, so only falls are checked.' : ''}`],
  [/^Ao không được theo dõi: ([^.]+)\. ?(.*)$/, (why, more) => `The pond is not being watched: ${tr(why)}. ${more}`],
  [/^Xóa "(.+)" và kết quả của nó\?$/, a => `Delete "${a}" and its results?`], [/^Video dài hơn (.+) phút\.$/, a => `The video is longer than ${a} minutes.`],
  [/^Lỗi (\d+)$/, a => `Error ${a}`],
  [/^(.+)\. Còn (\d+) cảnh báo khác\.$/, (a, n) => `${tr(a)}. ${n} more ${n === '1' ? 'alert' : 'alerts'}.`],
  [/^Trong video (.+)$/, a => `In the video ${a}`],
  [/^(Ao cá(?: \(demo\))?), (.+)$/, (a, b) => `${tr(a)}, ${b}`],
  [/^(\d+:\d\d) (.+)$/, (a, b) => `${a} ${tr(b)}`],
  [/^(.+) \(([^()]+)\)$/, (a, b) => `${tr(a)} (${tr(b)})`],
];

const words = new Map(Object.entries(EXACT).map(([vi, en]) => [vi.toLowerCase(), en]));
/** Text with no translation is returned as it is, so nothing is ever hidden. */
function tr(text) {
  const [, before, core, after] = /^(\s*)([\s\S]*?)(\s*)$/.exec(text);
  let en = words.get(core.toLowerCase());
  if (en !== undefined && core[0] !== core[0].toUpperCase()) en = en[0].toLowerCase() + en.slice(1);
  if (en === undefined) for (const [find, make] of PATTERNS) {
    const m = find.exec(core);
    if (m) { en = make(...m.slice(1)); break; }
  }
  return en === undefined ? text : before + en + after;
}

function apply(node) {
  if (node.nodeType === Node.TEXT_NODE) {
    const en = tr(node.data);
    if (en !== node.data) node.data = en;
  } else if (node.nodeType === Node.ELEMENT_NODE) {
    for (const name of ['title', 'aria-label', 'placeholder', 'alt']) {
      const value = node.getAttribute(name), en = value && tr(value);
      if (en && en !== value) node.setAttribute(name, en);
    }
    node.childNodes.forEach(apply);
  }
}

const asked = new URLSearchParams(location.search).get('lang');
if (asked) localStorage.setItem('lang', asked);
if ((asked ?? localStorage.getItem('lang')) === 'en') {
  document.documentElement.lang = 'en';
  const ask = window.confirm.bind(window);
  window.confirm = text => ask(tr(text));
  apply(document.documentElement);
  new MutationObserver(changes => changes.forEach(c => (c.type === 'childList' ? c.addedNodes.forEach(apply) : apply(c.target))))
    .observe(document.documentElement, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['title', 'aria-label', 'placeholder', 'alt'] });
}
