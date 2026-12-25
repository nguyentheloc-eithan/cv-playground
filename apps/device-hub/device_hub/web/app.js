// Everything that comes from a document is put on the page as text, never as HTML.
const $ = (s) => document.querySelector(s);
const el = (tag, props = {}, ...kids) => {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else if (k === "class") n.className = v;
    else if (k in n && k !== "list") n[k] = v;
    else n.setAttribute(k, v === true ? "" : v);
  }
  n.append(...kids.flat(9).filter((k) => k != null && k !== false && k !== ""));
  return n;
};
const api = async (path, options = {}) => {
  let r;
  try { r = await fetch(path, { ...options, headers: { "X-Device-Hub": "1", ...options.headers } }); } catch { throw new Error("Không kết nối được máy chủ. Hãy chạy lại ./run.sh."); }
  if (r.status === 204) return null;
  const body = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error(body.error || "Có lỗi, hãy thử lại."), { status: r.status });
  return body;
};
const send = (path, method, body) => api(path, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
let toastTimer;
const toast = (text) => { $("#toast").textContent = text; $("#toast").classList.add("on"); clearTimeout(toastTimer); toastTimer = setTimeout(() => $("#toast").classList.remove("on"), 5000); };
const guard = (work) => async (e) => { e?.preventDefault?.(); const b = e?.submitter || e?.currentTarget; if (b && "disabled" in b) b.disabled = true; try { await work(e); } catch (x) { toast(x.message); } finally { if (b && "disabled" in b) b.disabled = false; } };

let platform, project, timer, turn = 0;
const STATE = { ok: ["✓", "Đủ"], partial: ["!", "Một phần"], missing: ["✕", "Thiếu"] };
const TABS = [["", "Tổng quan"], ["plan", "Kế hoạch"], ["missing", "Thiếu và cần"], ["data", "Lệnh và dữ liệu"], ["score", "Cách tính điểm"]];
const state = (s) => el("span", { class: `state ${s}` }, el("span", { "aria-hidden": "true" }, STATE[s][0]), STATE[s][1]);
const show = (...kids) => { $("#main").replaceChildren(...el("div", {}, ...kids).childNodes); };
const size = (b) => b > 1e6 ? `${(b / 1e6).toFixed(1)} MB` : `${Math.max(1, Math.round(b / 1e3))} KB`;

function source(s) {
  const i = project.files.findIndex((f) => f.name === s.document), place = s.page ? `trang ${s.page}` : s.line ? `dòng ${s.line}` : "";
  return el("a", { class: "source", href: `/api/projects/${project.id}/documents/${i}${s.page ? `#page=${s.page}` : ""}`, target: "_blank", rel: "noopener", title: s.quote || "" }, `${s.document}${place ? `, ${place}` : ""}`);
}

async function sidebar() {
  const list = await api("/api/projects"), open = location.hash.split("/")[2];
  $("#projects").replaceChildren(...list.map((p) => el("a", { class: "item", href: `#/p/${p.id}`, "aria-current": p.id === open ? "page" : null },
    el("span", { class: `num ${p.summary?.level || ""}` }, p.summary ? `${p.summary.score}%` : p.status === "failed" ? "✕" : "…"),
    el("span", { style: "min-width:0" }, el("b", { title: p.name }, p.name), el("span", { class: "hint" }, p.summary ? p.summary.kind_title : p.status === "failed" ? "Không đọc được" : "Đang đọc")))));
}

const options = (items, chosen, first) => [el("option", { value: "" }, first), ...items.map((i) => el("option", { value: i.id, selected: i.id === chosen }, i.title))];
const field = (label, control, hint) => el("label", { class: "field" }, label, control, hint && el("span", { class: "hint", style: "font-weight:400" }, hint));
function details(form = {}) {
  const tick = (name, text) => el("label", { class: "check" }, el("input", { type: "checkbox", name, value: "1", checked: !!form[name] }), text);
  return [el("div", { class: "grid" },
    field("Tên thiết bị", el("input", { type: "text", name: "name", value: form.name || "", maxLength: 120 })),
    field("Loại thiết bị", el("select", { name: "kind" }, options(platform.kinds, form.kind, "Tự nhận biết"))),
    field("Giao thức", el("select", { name: "protocol" }, options(platform.protocols, form.protocol, "Tự nhận biết"))),
    field("Địa chỉ IP hoặc tên máy", el("input", { type: "text", name: "host", value: form.host || "", placeholder: "192.168.1.50" })),
    field("Cổng mạng", el("input", { type: "number", name: "port", value: form.port || "", min: 1, max: 65535, placeholder: "502" }))),
  el("div", { class: "grid" }, tick("has_device", "Có thiết bị thật để thử"), tick("has_access", "Đã có tài khoản hoặc khóa"), tick("reachable", "Mạng đã tới được thiết bị"))];
}

function picker(button, onsubmit, withDetails) {
  let files = [];
  const list = el("ul", { class: "files" }), input = el("input", { type: "file", multiple: true, hidden: true, accept: ".pdf,.docx,.xlsx,.xlsm,.csv,.txt,.md,.rst,.json,.yaml,.yml,.xml,.proto,.html,.htm", onchange: () => { add(input.files); input.value = ""; } });
  const draw = () => list.replaceChildren(...files.map((f, i) => el("li", {}, el("span", {}, f.name, " ", el("span", { class: "hint" }, size(f.size))), el("button", { type: "button", class: "button quiet", "aria-label": `Bỏ ${f.name}`, onclick: () => { files.splice(i, 1); draw(); } }, "Bỏ"))));
  const add = (more) => { files.push(...more); draw(); };
  const zone = el("div", { class: "drop", ondragover: (e) => { e.preventDefault(); zone.classList.add("over"); }, ondragleave: () => zone.classList.remove("over"), ondrop: (e) => { e.preventDefault(); zone.classList.remove("over"); add(e.dataTransfer.files); } },
    el("h2", {}, "Kéo tài liệu vào đây"), el("p", { class: "hint" }, "Thông số phần cứng, tài liệu API, giao thức, bảng thanh ghi. PDF, Word, Excel, OpenAPI, văn bản. Tối đa 40 MB."),
    el("button", { type: "button", class: "button", onclick: () => input.click() }, "Chọn tệp"), input);
  const text = el("textarea", { name: "text", placeholder: "Ví dụ: cổng 502, Modbus TCP, địa chỉ thiết bị 1" });
  const form = el("form", { onsubmit: guard(async (e) => {
    const body = new FormData(form);
    files.forEach((f) => body.append("document", f));
    await onsubmit(body, e);
  }) }, el("div", { class: "card" }, zone, list, el("div", { style: "margin-top:12px" }, field("Hoặc dán nội dung", text, "Đừng nhập mật khẩu hay khóa bí mật."))),
  withDetails && el("div", { class: "card" }, el("h2", {}, "Thông tin bạn đã biết"), el("p", { class: "hint" }, "Không bắt buộc. Để trống thì hệ thống tìm trong tài liệu."), details()),
  el("div", { class: "row", style: "margin-top:16px" }, el("button", { class: "button primary" }, button)));
  form.add = add;
  return form;
}

function home() {
  const form = picker("Phân tích", async (body) => { const p = await api("/api/projects", { method: "POST", body }); location.hash = `#/p/${p.id}`; }, true);
  const sample = (name, label) => el("button", { type: "button", class: "button", onclick: guard(async () => { const r = await fetch(`/api/samples/${name}`); form.add([new File([await r.blob()], name)]); toast(`Đã thêm ${name}. Bấm Phân tích.`); }) }, label);
  show(el("h1", {}, "Thiết bị này tích hợp được tới đâu?"), el("p", { class: "hint", style: "margin-top:4px" }, "Đưa tài liệu vào, nhận lại: thiết bị là gì, phần trăm khả năng tích hợp, còn thiếu gì, cần gì và kế hoạch. Tài liệu chỉ được đọc trên máy này, không có lệnh nào gửi tới thiết bị."), form,
    el("div", { class: "row", style: "margin-top:24px" }, el("span", { class: "hint" }, "Thử với tài liệu mẫu:"), sample("gate-lock-openapi.yaml", "Khóa cổng"), sample("pan-tilt-icd.md", "Bệ quay"), sample("air-sensor-brochure.txt", "Tờ quảng cáo cảm biến")));
}

async function fleet() {
  const mine = turn, f = await api("/api/fleet");
  if (mine !== turn) return;
  document.title = "Toàn bộ thiết bị | Device Hub";
  const link = (d) => el("a", { href: `#/p/${d.id}` }, d.name);
  const end = (label, d) => el("p", {}, `${label}: `, link(d), ` · ${d.does.toLowerCase()} `, el("span", { class: "hint" }, d.command ? `${d.command}${d.sure ? "" : " (cần xác nhận)"}` : "chưa thấy lệnh trong tài liệu"));
  show(el("h1", {}, "Toàn bộ thiết bị"), el("p", { class: "hint" }, `Nhìn chung ${f.devices} thiết bị đã đọc. Đây là gợi ý, không có lệnh nào được gửi đi.`),
    el("section", { class: "card" }, el("h2", {}, "Nên viết driver nào trước"), f.drivers.length ? f.drivers.map((d) => el("div", { class: "line" }, el("div", { class: "row between" }, el("h3", {}, d.title), el("span", { class: "gain" }, `+${d.gain} điểm, ${d.devices.length} thiết bị`)),
      d.devices.map((x) => el("p", {}, link(x), " ", el("span", { class: "hint" }, `${x.before}% → ${x.after}%`))))) : el("p", { style: "margin-top:8px" }, "Không có thiết bị nào đang chờ driver.")),
    el("section", { class: "card" }, el("h2", {}, "Kịch bản tự động có thể làm"), f.scenes.length ? f.scenes.map((s) => el("div", { class: "line" }, el("div", { class: "row between" }, el("h3", {}, s.title), s.possible ? s.drivers.length ? el("span", { class: "state partial" }, "! Chờ driver") : s.when.sure && s.then.sure ? state("ok") : el("span", { class: "state partial" }, "! Cần xác nhận") : state("missing")), end("Khi", s.when), end("Thì", s.then),
      s.drivers.length > 0 && el("p", { class: "hint" }, `Cần driver trước: ${s.drivers.join(", ")}.`), s.note && el("p", { class: "hint" }, `${s.note}.`), s.moves && el("p", { class: "hint" }, "Thiết bị này có thể gây tai nạn: phải thử an toàn trước khi để chạy tự động."))) : el("p", { style: "margin-top:8px" }, "Chưa có cặp thiết bị nào khớp. Thêm ví dụ một cảm biến và một công tắc.")));
}

function checkLine(c, full) {
  const line = el("div", { class: "line" }, el("div", { class: "row between" }, el("h3", {}, c.title), el("span", { class: "row" }, full && el("span", { class: "hint" }, `${+c.earned.toFixed(1)} / ${c.points} điểm`), state(c.state))),
    c.found && el("p", {}, c.found), c.missing && el("p", { class: "hint" }, c.missing), full && el("p", { class: "hint" }, c.why), c.sources.length > 0 && el("div", {}, c.sources.map(source)));
  return line;
}

function answerBox(c) {
  const key = c.key, given = project.answers[key] || "";
  const input = key === "protocol" ? el("select", { "aria-label": c.title }, options(platform.protocols, given, "Chọn giao thức")) : el("input", { type: "text", value: given, maxLength: 500, "aria-label": `Câu trả lời: ${c.title}`, placeholder: "Nhập câu trả lời của hãng" });
  return el("form", { class: "answer", onsubmit: guard(async () => { const before = project.result.score; project = await send(`/api/projects/${project.id}`, "PATCH", { answers: { [key]: input.value } }); draw(); sidebar(); toast(`Đã lưu. Điểm: ${before}% → ${project.result.score}%`); }) }, input, el("button", { class: "button" }, "Lưu"));
}

const VIEWS = {
  ""(r) {
    return [r.next.length > 0 && el("section", { class: "card" }, el("div", { class: "row between" }, el("h2", {}, "Nên làm gì trước"), el("a", { href: `#/p/${project.id}/missing` }, `Xem tất cả ${r.missing.length} mục thiếu`)), el("p", { class: "hint" }, "Xếp theo mức tăng điểm. Điểm tính với giả định các bước phía trên đã xong."),
        el("ol", { class: "steps" }, r.next.map((n) => el("li", {}, el("div", { class: "row between" }, el("b", {}, n.title), el("span", { class: "gain" }, n.gain > 0 ? `+${n.gain} → ${n.score}%` : `${n.score}%`)), el("div", {}, n.ask, " ", el("span", { class: "hint" }, n.who)))))),
      r.doubts.length > 0 && el("section", { class: "card" }, el("h2", {}, "Cần kiểm tra lại"), r.doubts.map((d) => el("div", { class: "line" }, el("p", {}, d.text), d.sources.map(source)))),
      el("section", { class: "card" }, el("h2", {}, "Thiết bị là gì"), el("p", { style: "margin-top:8px" }, `${r.kind_title}${r.vendor ? `, ${r.vendor}` : ""}. ${r.protocol_title ? `Điều khiển qua ${r.protocol_title}.` : "Chưa rõ giao thức."}`),
      r.about && el("div", { class: "line" }, el("p", {}, `“${r.about.text}”`), el("span", { class: "hint" }, "Nguyên văn trong ", source(r.about.source))),
      r.capabilities.map((c) => el("div", { class: "line row between" }, el("span", {}, c.name, c.required ? "" : el("span", { class: "hint" }, " (không bắt buộc)")), el("span", { class: "row" }, el("span", { class: "hint" }, c.found[0] || ""), c.sources.map(source), c.found.length && !c.sure ? el("span", { class: "state partial" }, "! Cần xác nhận") : state(c.found.length ? "ok" : "missing"))))),
    el("section", { class: "card" }, el("h2", {}, "Tài liệu đã đọc"), el("ul", { class: "files" }, project.files.map((f, i) => el("li", {}, el("a", { href: `/api/projects/${project.id}/documents/${i}`, target: "_blank", rel: "noopener" }, f.name), el("span", { class: "hint" }, size(f.bytes)))))) ];
  },
  plan: (r) => r.plan.map((p, i) => el("section", { class: "card" }, el("h2", {}, `${i + 1}. ${p.title}`), el("p", { class: "hint" }, `Xong khi: ${p.goal}`), el("ol", { class: "steps" }, p.steps.map((s) => el("li", {}, s.text, " ", el("span", { class: "hint" }, s.who), s.waits.length > 0 && el("div", { class: "state partial", style: "white-space:normal" }, `! Đang chờ: ${s.waits.join(", ")}`)))))),
  missing: (r) => [el("section", { class: "card" }, el("h2", {}, "Còn thiếu"), el("p", { class: "hint" }, "Có câu trả lời thì nhập vào, điểm sẽ tính lại ngay. Đừng nhập mật khẩu."), r.missing.length ? r.missing.map((c) => { const l = checkLine(c); l.append(el("p", { style: "margin-top:4px" }, `Hỏi hãng: ${c.ask}`)); if (c.answerable) l.append(answerBox(c)); return l; }) : el("p", { style: "margin-top:12px" }, "Không thiếu gì."),
      r.checks.filter((c) => c.by_user).map((c) => el("div", { class: "line" }, el("div", { class: "row between" }, el("h3", {}, c.title), state("ok")), answerBox(c), el("p", { class: "hint" }, "Bạn đã nhập. Xóa trắng rồi Lưu để bỏ.")))),
    el("section", { class: "card" }, el("h2", {}, "Cần chuẩn bị"), r.needs.map((n) => el("div", { class: "line" }, el("div", { class: "row between" }, el("h3", {}, n.title), n.done ? state("ok") : el("span", { class: "hint" }, n.who)), el("p", { class: "hint" }, n.detail)))),
    el("section", { class: "card" }, el("h2", {}, "Bổ sung tài liệu"), el("div", { class: "row" }, el("span", { class: "hint" }, "Đọc lại các tài liệu đã có:"), el("button", { class: "button", onclick: guard(async () => { project = await api(`/api/projects/${project.id}/documents`, { method: "POST", body: new FormData() }); route(); }) }, "Đọc lại")), picker("Đọc thêm", async (body) => { project = await api(`/api/projects/${project.id}/documents`, { method: "POST", body }); route(); }))],
  data(r) {
    const p = project.profile;
    const table = (title, heads, rows) => rows.length > 0 && el("section", { class: "card" }, el("h2", {}, `${title} (${rows.length})`), el("div", { class: "scroll", tabIndex: 0, role: "region", "aria-label": title }, el("table", {}, el("thead", {}, el("tr", {}, heads.map((h) => el("th", { scope: "col" }, h)))), el("tbody", {}, rows))));
    const td = (t, c) => el("td", { class: c }, t ?? ""), way = (a) => a === "read" ? "Đọc" : a === "write" ? "Ghi" : "";
    const parts = [table("Lệnh", ["Lệnh", "Loại", "Mô tả", "Nguồn"], p.operations.map((o) => el("tr", {}, td(o.name, "code"), td(way(o.access)), td(o.description), el("td", {}, source(o.source))))),
      table("Dữ liệu", ["Tên", "Địa chỉ", "Kiểu", "Đơn vị", "Quyền", "Nguồn"], p.fields.map((f) => el("tr", {}, td(f.name), td(f.address, "code"), td(f.type), td(f.unit), td(way(f.access)), el("td", {}, source(f.source)))))].filter(Boolean);
    return parts.length ? [el("div", { class: "message warn" }, "Đọc tự động từ tài liệu. Kỹ sư phải đối chiếu với trang gốc trước khi gửi lệnh tới thiết bị."), parts] : el("div", { class: "center" }, el("h2", {}, "Không thấy lệnh hay dữ liệu nào"), el("p", { class: "hint" }, "Hãy xin hãng tài liệu API, giao thức hoặc bảng thanh ghi."));
  },
  score: (r) => ["document", "platform"].map((g) => el("section", { class: "card" }, el("h2", {}, g === "document" ? `Tài liệu đủ tới đâu: ${r.document_score}%` : `Nền tảng sẵn tới đâu: ${r.platform_score}%`), r.checks.filter((c) => c.group === g).map((c) => checkLine(c, true)))).concat(
    el("section", { class: "card" }, el("h2", {}, "Con số này nghĩa là gì"), el("p", { style: "margin-top:8px" }, "Đây là bảng chấm điểm cố định, không phải dự đoán xác suất thành công. Điểm của từng mục và danh sách giao thức nền tảng hỗ trợ là giả định ban đầu, đặt trong config/platform.yaml."))),
};

function edit() {
  const form = el("form", { class: "card", onsubmit: guard(async () => {
    const f = new FormData(form), body = Object.fromEntries(["name", "kind", "protocol", "host", "port"].map((k) => [k, f.get(k)]));
    for (const k of ["has_device", "has_access", "reachable"]) body[k] = f.has(k);
    project = await send(`/api/projects/${project.id}`, "PATCH", { form: body }); draw(); sidebar();
  }) }, el("h2", {}, "Sửa thông tin"), details(project.form), el("div", { class: "row", style: "margin-top:16px" }, el("button", { class: "button primary" }, "Lưu"), el("button", { type: "button", class: "button", onclick: draw }, "Hủy"),
    el("button", { type: "button", class: "button quiet unknown", onclick: guard(async () => { if (!confirm(`Xóa “${project.name}” và các tài liệu đã tải lên?`)) return; await api(`/api/projects/${project.id}`, { method: "DELETE" }); location.hash = "#/"; sidebar(); }) }, "Xóa thiết bị")));
  $("#panel").replaceChildren(form);
  form.querySelector("input").focus();
}

function warnings() {
  const w = project.profile.warnings, out = [], pages = w.filter((x) => x.code === "unread_page").map((x) => x.page);
  if (pages.length) out.push(`Không đọc được trang ${pages.slice(0, 12).join(", ")}: trang là ảnh chụp.`);
  const scanned = project.profile.documents.filter((d) => d.scanned_pages?.length);
  if (scanned.length) out.push(`${scanned.map((d) => d.name).join(", ")} có trang là ảnh chụp. Bảng trong ảnh dễ bị đọc sót, hãy xin bản PDF gốc nếu có.`);
  if (w.some((x) => x.code === "little_text")) out.push("Tài liệu có rất ít chữ.");
  if (w.some((x) => x.code === "not_english")) out.push("Bộ đọc hiểu tốt nhất tài liệu tiếng Anh, nên có thể bỏ sót.");
  return out.map((t) => el("div", { class: "message warn" }, t));
}

function draw() {
  const tab = location.hash.split("/")[3] || "", r = project.result;
  document.title = `${project.name} | Device Hub`;
  if (project.status !== "ready") {
    const failed = project.status === "failed";
    return show(el("div", { class: "center" }, failed ? el("h1", {}, "Không đọc được tài liệu") : [el("div", { class: "spin" }), el("h1", {}, "Đang đọc tài liệu")], el("p", {}, failed ? project.error : "Tài liệu dài hoặc bản chụp có thể mất vài phút."),
      failed && el("div", { class: "row" }, el("button", { class: "button primary", onclick: guard(async () => { project = await api(`/api/projects/${project.id}/documents`, { method: "POST", body: new FormData() }); route(); }) }, "Đọc lại"),
        el("button", { class: "button", onclick: guard(async () => { await api(`/api/projects/${project.id}`, { method: "DELETE" }); location.hash = "#/"; sidebar(); }) }, "Xóa và làm lại"))));
  }
  const meter = (label, v) => el("div", {}, el("span", {}, label, el("b", {}, `${v}%`)), el("div", { class: "bar", role: "img", "aria-label": `${label} ${v}%` }, el("i", { style: `width:${v}%` })));
  show(el("div", { class: "row between" }, el("h1", {}, r.name || project.name), el("div", { class: "row" }, el("button", { class: "button", onclick: edit }, "Sửa thông tin"),
      el("a", { class: "button", href: `/api/projects/${project.id}/thing.json`, title: "Mô tả thiết bị theo chuẩn W3C Thing Description, bản nháp" }, "Tải bản mô tả"), el("a", { class: "button primary", href: `/api/projects/${project.id}/report.md` }, "Tải báo cáo"))),
    el("section", { class: "card score" }, el("div", { class: `big ${r.level}` }, r.score, el("small", {}, "%")), el("div", {}, el("h2", { class: r.level }, r.verdict), el("p", { class: "hint" }, "Khả năng tích hợp, tính theo bảng điểm"), el("div", { class: "halves" }, meter("Tài liệu đủ", r.document_score), meter("Nền tảng sẵn", r.platform_score)))),
    r.limit && el("div", { class: "message bad" }, `Điểm bị giới hạn: ${r.limit}. Nếu không có giới hạn này: ${r.before_limit}%.`), warnings(),
    el("nav", { class: "tabs", "aria-label": "Kết quả" }, TABS.map(([id, title]) => el("a", { href: `#/p/${project.id}${id && `/${id}`}`, "aria-current": id === tab ? "page" : null }, id === "missing" ? `${title} (${r.missing.length})` : title))),
    el("div", { id: "panel" }, (VIEWS[tab] || VIEWS[""])(r)));
}

async function route() {
  const mine = ++turn, [, page, id] = location.hash.split("/");
  clearTimeout(timer);
  sidebar().catch((e) => toast(e.message));
  if (page === "fleet") { project = null; return fleet().catch((e) => mine === turn && show(el("div", { class: "center" }, el("h1", {}, "Không tải được"), el("p", {}, e.message)))); }
  if (page !== "p") { project = null; document.title = "Device Hub"; return home(); }
  try {
    if (project?.id !== id || project.status !== "ready") project = await api(`/api/projects/${id}`);
  } catch (e) {
    if (mine === turn) show(el("div", { class: "center" }, el("h1", {}, e.status === 404 ? "Không tìm thấy thiết bị" : "Không tải được"), el("p", {}, e.message), el("a", { class: "button", href: "#/" }, "Về trang đầu")));
    return;
  }
  if (mine !== turn) return;
  draw();
  if (!["ready", "failed"].includes(project.status)) timer = setTimeout(route, 1500);
}

try {
  platform = await api("/api/platform");
  const { ok, assistant } = platform.reader;
  $("#reader").textContent = ok ? `Bộ đọc: sẵn sàng${assistant ? ", có mô hình hỗ trợ" : ""}` : "✕ Bộ đọc chưa chạy, hãy chạy ./run.sh";
  addEventListener("hashchange", route);
  route();
} catch (e) { show(el("div", { class: "center" }, el("h1", {}, "Không tải được"), el("p", {}, e.message))); }
