"""Compares what a document says with what the platform can do: percentage, what is missing, what is needed, and a plan.

The percentage is a checklist, not a prediction: every check has points, and the page shows how each one was counted.
Nothing here talks to a device.
"""
import re

from . import insights

STATE_POINTS = {"ok": 1.0, "partial": 0.5, "missing": 0.0}
SERIAL = ("modbus_rtu", "serial", "can", "canopen", "nmea")
RAW = ("tcp", "udp", "serial", "can")
WIRELESS = ("ble", "zigbee", "zwave", "lorawan")
AUTH = {"none": "không cần đăng nhập", "basic": "tên và mật khẩu (Basic)", "digest": "tên và mật khẩu (Digest)", "password": "tên và mật khẩu",
        "bearer": "mã truy cập (Bearer token)", "api_key": "khóa API", "oauth2": "OAuth 2", "certificate": "chứng chỉ riêng"}
SETTINGS = {"baud_rate": "tốc độ", "data_bits": "số bit dữ liệu", "parity": "parity", "stop_bits": "stop bit", "unit_id": "địa chỉ thiết bị"}
LEVELS = ((80, "ready", "Sẵn sàng tích hợp"), (55, "possible", "Tích hợp được, cần bổ sung"), (30, "risky", "Rủi ro cao, còn thiếu nhiều"), (0, "unknown", "Chưa đủ thông tin"))

# What a person can type in for something the documents do not say.
ANSWERABLE = ("identity", "protocol", "endpoint", "auth", "framing", "data", "behaviour", "safety", "test")


def _cite(items, limit=3):
    out = []
    for i in items:
        s = i.get("source") if i else None
        if s and s not in out:
            out.append(s)
    return out[:limit]


def _list(names, limit=4):
    names = [*dict.fromkeys(names)]
    return ", ".join(names[:limit]) + (f" và {len(names) - limit} mục khác" if len(names) > limit else "")


def choose_protocol(profile, platform, given=None):
    """The one to integrate through: what the person said, else the best mix of what the document stresses and what we support."""
    known = platform["protocols"]
    if given in known:
        return given
    weight = {"ready": 1.0, "partial": 0.8, "none": 0.6}
    # A command that is itself a web path or a topic says more than a word in passing.
    shown = {"http": sum(o["kind"] == "http" for o in profile["operations"]), "mqtt": sum(o["kind"] == "topic" for o in profile["operations"])}
    options = [((p["mentions"] + shown.get(p["name"], 0)) * weight[known[p["name"]]["support"]] * (0.3 if p["name"] in RAW else 1), p["name"])
               for p in profile["protocols"] if p["name"] in known]
    return max(options)[1] if options else None


def rank_kinds(profile, platform):
    """Kinds of device the documents point to, likeliest first, as (weight, name).

    Counting words is not enough: a motor with a status LED mentions "LED" more often than "motor". So a kind also has to be able
    to do its job with the commands that were found."""
    out = []
    for k in profile["kinds"]:
        if k["name"] not in platform["kinds"]:
            continue
        required = [c for c in capabilities(profile, platform["kinds"][k["name"]]) if c["required"]]
        fit = sum(bool(c["found"]) for c in required) / len(required) if required else 0
        out.append((bool(k.get("defined")), k["mentions"] * (0.5 + fit), k["name"]))
    return sorted(out, key=lambda k: (not k[0], -k[1]))                      # the document's own definition wins


def choose_kind(profile, platform, given=None):
    if given in platform["kinds"]:
        return given
    ranked = rank_kinds(profile, platform)
    return ranked[0][2] if ranked else "other"


def _words(text):
    return re.sub(r"([a-z])([A-Z])", r"\1 \2", str(text or "")).replace("_", " ")


def _match(item, is_field, c):
    """How well one command or value does what is asked: (points, surely), or None when it cannot be the one."""
    name = _words(item["name"])
    text = name if is_field else f"{name} {_words(item.get('address'))}"
    if c.get("not") and re.search(c["not"], text, re.I):
        return None
    in_name = re.search(c["find"], name, re.I)
    if not in_name and not re.search(c["find"], f"{text} {_words(item.get('description'))}", re.I):
        return None
    want, access, unit = c.get("do"), item.get("access"), item.get("unit")
    if want == "write" and access == "read":                               # a value that can only be read never switches anything
        return None
    points, sure = (4 if in_name else 0), bool(in_name)
    if want and access == want:
        points += 2
    elif want and not (is_field and want == "read"):                       # any value can be read, but not every value can be set
        sure = False
    if c.get("unit") and unit:
        if not re.search(c["unit"], unit, re.I):
            return None
        points += 3
    if in_name:
        points += len(in_name.group()) / max(len(name), 1)                 # "Stop" says it better than "Stop bit of port 2"
    return points, sure


def capabilities(profile, kind):
    """For each thing the platform asks from this kind of device: the command or value of the device that does it, best first."""
    items = [(o, False) for o in profile["operations"]] + [(f, True) for f in profile["fields"]]
    out = []
    for c in kind["capabilities"]:
        fits = [(m, i) for i, is_field in items if (m := _match(i, is_field, c))]
        if any(m[0] >= 4 for m, _ in fits):                                # the name says more than the description
            fits = [f for f in fits if f[0][0] >= 4]
        fits.sort(key=lambda f: -f[0][0])                                  # stable: on a tie the order of the document stays
        found = [i for _, i in fits]
        out.append({"name": c["name"], "required": bool(c.get("required")), "found": [*dict.fromkeys(i["name"] for i in found)][:3], "sure": bool(fits) and fits[0][0][1], "sources": _cite(found, 1)})
    return out


def _percent(rows):
    return round(100 * sum(c["earned"] for c in rows) / sum(c["points"] for c in rows)) if rows else 0


def total(checks):
    """(score, score before the limit, why it is limited or None)."""
    state, raw = {c["key"]: c["state"] for c in checks}, _percent(checks)
    limits = [(25, "Chưa biết giao thức, nên không quá 25%", state["protocol"] == "missing"),
              (40, "Chưa có danh sách lệnh, nên không quá 40%", state["commands"] == "missing"),
              (55, "Nền tảng chưa có driver cho giao thức này, nên không quá 55%", state["driver"] == "missing" and state["protocol"] != "missing"),
              (60, "Chưa rõ cấu trúc bản tin, nên không quá 60%", state.get("framing") == "missing"),
              (75, "Chưa rõ cách dừng an toàn, nên không quá 75%", state.get("safety") == "missing")]
    limit = min((l for l in limits if l[2]), default=None)
    return (limit[0], raw, limit[1]) if limit and limit[0] < raw else (raw, raw, None)


def assess(profile, platform, answers=None, form=None):
    answers, form = {k: v for k, v in (answers or {}).items() if v}, form or {}
    protocol = choose_protocol(profile, platform, answers.get("protocol") or form.get("protocol"))
    kind_name = choose_kind(profile, platform, form.get("kind"))
    kind, topics = platform["kinds"][kind_name], profile["topics"]
    ours = platform["protocols"].get(protocol) or {"title": None, "support": "none"}
    caps = capabilities(profile, kind)
    serial, raw, wireless = protocol in SERIAL, bool(ours.get("codec")), protocol in WIRELESS
    checks = []

    def check(key, group, points, title, state, found, missing="", why="", ask="", sources=()):
        said = answers.get(key)
        if said and state != "ok" and key in ANSWERABLE:
            state, found, sources = "ok", f"Bạn đã nhập: {said if key != 'protocol' else ours['title']}", ()
        checks.append({"key": key, "group": group, "points": points, "title": title, "state": state, "found": found, "by_user": bool(said) and key in ANSWERABLE,
                       "missing": "" if state == "ok" else missing, "why": why, "ask": "" if state == "ok" else ask, "sources": list(sources),
                       "earned": points * STATE_POINTS[state], "answerable": key in ANSWERABLE})

    # What the documents say
    name = form.get("name") or profile["device"]["name"]
    check("identity", "document", 5, "Biết rõ thiết bị là gì", "ok" if name and kind_name != "other" else "partial" if name else "missing",
          f"{name or 'Chưa rõ tên'}, loại: {kind['title']}", "Chưa rõ loại thiết bị", "Biết loại thiết bị thì mới biết nền tảng cần những lệnh nào.",
          "Thiết bị này thuộc loại nào, mã sản phẩm và phiên bản firmware là gì?", _cite(profile["kinds"], 1))
    mentioned = next((p for p in profile["protocols"] if p["name"] == protocol), None)
    check("protocol", "document", 15, "Giao thức điều khiển", "missing" if not protocol else "partial" if protocol == "modbus" or (mentioned or {}).get("assumed") else "ok",
          ours["title"] or "", "Không thấy tài liệu nói thiết bị dùng giao thức nào" if not protocol else "Tài liệu chưa nói rõ biến thể của giao thức",
          "Không biết giao thức thì không thể nói chuyện với thiết bị.", "Thiết bị cho phần mềm bên ngoài điều khiển qua giao thức nào (HTTP, MQTT, Modbus, TCP...)?", _cite([mentioned]))
    if serial:
        have = {s["name"] for s in profile["settings"]}
        need = {"baud_rate", "parity", "stop_bits"} | ({"unit_id"} if protocol == "modbus_rtu" else set()) if protocol in ("modbus_rtu", "serial") else {"baud_rate"}
        lack = need - have
        check("endpoint", "document", 10, "Thông số cổng nối tiếp", "ok" if not lack else "partial" if have & need else "missing",
              "; ".join(f"{SETTINGS[n]}: {_list([s['value'] for s in profile['settings'] if s['name'] == n], 8)}" for n in SETTINGS if n in have),
              "Thiếu " + ", ".join(SETTINGS[n] for n in SETTINGS if n in lack), "Sai một thông số là hai bên không đọc được nhau.",
              "Tốc độ (baud), parity, stop bit và địa chỉ mặc định là bao nhiêu?", _cite([s for s in profile["settings"] if s["name"] in need]))
    elif not wireless:
        ends = profile["endpoints"]
        port = next((e for e in ends if e["port"]), None)
        given = form.get("port")
        check("endpoint", "document", 10, "Địa chỉ và cổng mạng", "ok" if port or given else "partial" if ends or form.get("host") else "missing",
              f"Bạn đã nhập: {form.get('host') or ''}:{given}" if given else _list([f"{e['host'] or 'địa chỉ tùy mạng'}:{e['port'] or '?'}" for e in ends]),
              "Không thấy số cổng mạng", "Cần địa chỉ và cổng để kết nối và mở tường lửa.", "Thiết bị nghe ở cổng mạng nào? Địa chỉ mặc định, cách đổi địa chỉ?", _cite(ends))
    if not serial and not wireless:
        auth = profile["auth"]
        check("auth", "document", 10, "Cách đăng nhập", "ok" if auth else "missing", _list([AUTH.get(a["name"], a["name"]) for a in auth]),
              "Không thấy nói cách đăng nhập", "Phải biết trước để xin tài khoản và giữ thiết bị an toàn.", "Thiết bị xác thực bằng cách nào? Ai cấp tài khoản hoặc khóa?", _cite(auth))
    ops = profile["operations"]
    registers = [f for f in profile["fields"] if f.get("address")] if (protocol or "").startswith("modbus") else []
    count = len(ops) + len(registers)
    check("commands", "document", 20, "Danh sách lệnh", "ok" if count >= 2 else "partial" if count else "missing",
          f"{count} lệnh: {_list([o['name'] for o in ops + registers])}" if count else "", "Không thấy lệnh, API hoặc bảng thanh ghi nào" if not count else "Chỉ thấy một lệnh",
          "Đây là phần chính của việc tích hợp. Không có thì không làm được.", "Xin tài liệu API hoặc giao thức (ICD), hoặc bảng thanh ghi đầy đủ.", _cite(ops + registers))
    typed = [f for f in profile["fields"] if f.get("type")]
    described = [o for o in ops if o.get("params") or o.get("description")]
    check("data", "document", 10, "Kiểu dữ liệu và đơn vị", "ok" if typed and any(f.get("unit") for f in typed) else "partial" if typed or described else "missing",
          f"{len(typed)} trường có kiểu, {sum(bool(f.get('unit')) for f in typed)} có đơn vị" if typed else "Lệnh có mô tả tham số, chưa có bảng kiểu dữ liệu" if described else "",
          "Chưa thấy đơn vị của các giá trị" if typed else "Chưa thấy bảng kiểu dữ liệu", "Hiểu sai đơn vị sẽ đọc sai hoặc ra lệnh sai.",
          "Kiểu dữ liệu, đơn vị, khoảng giá trị và hệ số nhân của từng trường?", _cite(typed))
    if raw:
        text, have = topics.get("text_protocol"), [k for k in ("framing", "byte_order", "checksum") if k in topics]
        named = {"framing": "cấu trúc khung", "byte_order": "thứ tự byte", "checksum": "mã kiểm tra lỗi"}
        check("framing", "document", 10, "Cấu trúc bản tin", "ok" if text or len(have) == 3 else "partial" if have else "missing",
              "Lệnh dạng văn bản" if text else "Có " + ", ".join(named[k] for k in have) if have else "", "Thiếu " + ", ".join(v for k, v in named.items() if k not in have),
              "Giao thức riêng của hãng: thiếu một byte là thiết bị bỏ qua lệnh.", "Cấu trúc khung, thứ tự byte và cách tính mã kiểm tra lỗi? Xin một bản tin mẫu đã mã hóa.",
              _cite([text] if text else [topics[k] for k in have]))
    have = [k for k in ("errors", "timeout", "heartbeat", "rate") if k in topics]
    named = {"errors": "mã lỗi", "timeout": "thời gian chờ", "heartbeat": "tín hiệu giữ kết nối", "rate": "nhịp gửi nhận"}
    check("behaviour", "document", 5, "Lỗi và nhịp gửi nhận", "ok" if len(have) >= 2 else "partial" if have else "missing", "Có " + ", ".join(named[k] for k in have) if have else "",
          "Chưa thấy " + ", ".join(v for k, v in named.items() if k not in have), "Để biết khi nào thiết bị hỏng hay mất kết nối.",
          "Danh sách mã lỗi? Được gửi lệnh nhanh tới đâu, bao lâu không trả lời thì coi là mất kết nối?", _cite([topics[k] for k in have]))
    if kind.get("moves"):
        safe = topics.get("safety")
        stop = [c for c in caps if "Dừng" in c["name"] and c["found"]]
        check("safety", "document", 10, "Dừng an toàn", "ok" if safe else "partial" if stop else "missing", f"“{safe['value']}”" if safe else f"Có lệnh dừng: {stop[0]['found'][0]}" if stop else "",
              "Chưa rõ thiết bị làm gì khi mất kết nối", "Thiết bị này có thể gây tai nạn hoặc hư hỏng.", "Khi mất kết nối hoặc mất điện, thiết bị dừng, giữ nguyên hay chạy tiếp? Có nút dừng khẩn cấp không?",
              _cite([safe]) if safe else stop[0]["sources"] if stop else ())
    simulated, sample, unit = topics.get("simulator"), topics.get("sample"), form.get("has_device")
    check("test", "document", 5, "Có cách để thử", "ok" if simulated or unit else "partial" if sample else "missing",
          "Bạn có thiết bị thật để thử" if unit else "Tài liệu có nhắc tới bộ mô phỏng hoặc máy chủ thử" if simulated else "Có mã mẫu hoặc SDK" if sample else "",
          "Chưa có thiết bị mẫu hoặc bộ mô phỏng", "Không thử được thì không biết chạy đúng hay chưa.", "Có thể mượn thiết bị mẫu, bộ mô phỏng hoặc máy chủ thử không?", _cite([simulated or sample]))

    # What the platform has
    support = ours["support"] if protocol else "none"
    check("driver", "platform", 25, "Nền tảng hỗ trợ giao thức", {"ready": "ok", "partial": "partial", "none": "missing"}[support],
          {"ready": f"Dùng lại driver {ours.get('driver')}", "partial": f"Dùng lại phần kết nối của {ours.get('driver')}, viết thêm phần riêng cho thiết bị", "none": ""}[support],
          "Chưa biết giao thức nên chưa đối chiếu được" if not protocol else f"Nền tảng chưa có driver {ours['title']}" if support == "none" else "Cần viết thêm phần riêng cho thiết bị",
          "Driver có sẵn thì chỉ cần cấu hình.", "")
    required = [c for c in caps if c["required"]]
    if not caps:
        check("coverage", "platform", 20, "Đủ chức năng của loại thiết bị", "missing", "", "Chưa chọn loại thiết bị nên chưa đối chiếu được chức năng", "Mỗi loại thiết bị có danh sách chức năng riêng.",
              "Thiết bị này thuộc loại nào? Chọn trong phần Sửa thông tin.")
    covered = [c for c in required if c["found"]]
    if required:
        check("coverage", "platform", 20, f"Đủ chức năng của loại {kind['title']}", "ok" if len(covered) == len(required) else "partial" if covered else "missing",
              f"{len(covered)}/{len(required)} chức năng bắt buộc: {_list([c['name'] for c in covered])}" if covered else "",
              "Không tìm thấy lệnh cho: " + _list([c["name"] for c in required if not c["found"]]), "Đây là những gì nền tảng cần để hiện nút điều khiển.",
              "Lệnh nào dùng để: " + _list([c["name"].lower() for c in required if not c["found"]]) + "?")
        checks[-1]["earned"] = 20 * len(covered) / len(required)

    state = {c["key"]: c["state"] for c in checks}
    score, raw_score, limit = total(checks)
    level = next(l for l in LEVELS if score >= l[0])
    if level[1] == "ready" and support != "ready":
        level = (80, "possible", "Khả thi cao, cần viết thêm phần driver")
    result = {"score": score, "before_limit": raw_score, "limit": limit, "level": level[1], "verdict": level[2],
              "document_score": _percent([c for c in checks if c["group"] == "document"]), "platform_score": _percent([c for c in checks if c["group"] == "platform"]),
              "name": name, "vendor": profile["device"]["vendor"], "about": profile["device"].get("about"), "kind": kind_name, "kind_title": kind["title"], "protocol": protocol, "protocol_title": ours["title"],
              "checks": checks, "capabilities": caps}
    result["missing"] = sorted((c for c in checks if c["state"] != "ok" and c["ask"]), key=lambda c: c["earned"] - c["points"])
    result["next"] = insights.next_steps(checks, score)
    result["doubts"] = insights.doubts(profile, platform, result, answers, form)
    result["needs"] = _needs(profile, ours, protocol, kind, form, state, serial, wireless)
    result["plan"] = _plan(result, ours, support, kind, form, state, serial, raw)
    return result


def _needs(profile, ours, protocol, kind, form, state, serial, wireless):
    """Things to have in hand before starting."""
    out = []

    def need(title, detail, who, done=False):
        out.append({"title": title, "detail": detail, "who": who, "done": bool(done)})

    need("Một thiết bị thật để thử", "Để riêng cho việc thử, không phải máy đang chạy thật.", "Bạn", form.get("has_device"))
    if ours.get("need"):
        need(ours["need"], f"Để nền tảng nói chuyện được qua {ours['title']}.", "Bạn")
    if protocol and not serial and not wireless:
        port = form.get("port") or next((e["port"] for e in profile["endpoints"] if e["port"]), None)
        need("Đường mạng tới thiết bị", f"Máy chạy nền tảng phải tới được thiết bị{f' ở cổng {port}' if port else ''}. Nên để thiết bị ở mạng riêng.", "Quản trị mạng", form.get("reachable"))
    if protocol == "mqtt":
        need("Máy chủ MQTT (broker)", "Thiết bị và nền tảng cùng kết nối vào đây.", "Đội nền tảng")
    names = [a["name"] for a in profile["auth"]]
    if names and names != ["none"]:
        need("Tài khoản hoặc khóa truy cập", f"Loại: {_list([AUTH.get(n, n) for n in names if n != 'none'])}. Lưu trong kho bí mật, đừng ghi vào tài liệu hay trang này.", "Bạn", form.get("has_access"))
    if names == ["none"]:
        need("Mạng tách riêng", "Tài liệu nói thiết bị không cần đăng nhập, nên ai vào được mạng cũng điều khiển được.", "Quản trị mạng")
    if kind.get("moves"):
        need("Chỗ thử an toàn và người đứng cạnh", "Có cách ngắt điện bằng tay trong lúc thử lệnh.", "Bạn")
    return out


def _plan(result, ours, support, kind, form, state, serial, raw):
    """Phases in order. A step that waits for missing information says so."""
    names, missing = {c["key"]: c for c in result["checks"]}, {c["key"] for c in result["missing"]}
    title = ours["title"] or "giao thức còn thiếu"

    def step(text, who, waits=()):
        waiting = [names[k]["title"] for k in waits if k in missing and names[k]["state"] == "missing"]
        return {"text": text, "who": who, "waits": waiting}

    asks = [step(f"Hỏi hãng: {c['ask']}", "Bạn") for c in result["missing"] if c["ask"]]
    plan = [{"title": "Chốt thông tin còn thiếu", "goal": "Mọi mục bắt buộc đều có câu trả lời, kèm trang tài liệu.", "steps": asks + [
        step("Kỹ sư đối chiếu lại từng lệnh sẽ dùng với trang tài liệu gốc.", "Kỹ sư tích hợp", ("commands",))]}]
    connect = [step(("Nối thiết bị qua bộ chuyển đổi và đặt đúng thông số cổng: " if serial else "Mở đường mạng tới thiết bị: ") + (names["endpoint"]["found"] or "chờ thông tin") + "."
                    if "endpoint" in names else "Đặt cổng không dây gần thiết bị và ghép đôi.", "Quản trị mạng", ("endpoint",))]
    if "auth" in names:
        connect.append(step("Tạo tài khoản riêng cho nền tảng, chỉ có quyền cần dùng." if names["auth"]["found"] != AUTH["none"] else "Giữ thiết bị trong mạng tách riêng vì không có đăng nhập.", "Quản trị mạng", ("auth",)))
    read = next((c for c in result["capabilities"] if c["name"].startswith("Đọc") and c["found"]), None)
    connect.append(step(f"Đọc thử một giá trị, chưa gửi lệnh điều khiển{f': {read['found'][0]}' if read else ''}.", "Kỹ sư tích hợp", ("protocol", "commands")))
    plan.append({"title": "Kết nối và đọc thử", "goal": "Đọc được trạng thái thật từ thiết bị.", "steps": connect})
    build = [step({"ready": f"Cấu hình driver có sẵn {ours.get('driver')} cho {title}.", "partial": f"Dùng lại phần kết nối {ours.get('driver')}, viết thêm phần {title} cho thiết bị này.",
                   "none": f"Viết driver mới cho {title}." if ours["title"] else "Chọn hoặc viết driver khi đã biết giao thức."}[support], "Đội nền tảng", ("protocol",))]
    if raw:
        build.append(step("Viết bộ mã hóa và giải mã bản tin, kiểm tra bằng bản tin mẫu của hãng.", "Kỹ sư tích hợp", ("framing",)))
    for c in result["capabilities"]:
        if c["found"]:
            build.append(step(f"Nối chức năng “{c['name']}” với {c['found'][0]}.", "Kỹ sư tích hợp"))
        elif c["required"]:
            build.append({"text": f"Nối chức năng “{c['name']}”.", "who": "Kỹ sư tích hợp", "waits": ["Chưa tìm thấy lệnh"]})
        if c["found"] and not c["sure"]:
            build[-1]["waits"].append("Kỹ sư xác nhận đúng lệnh")
    if not result["capabilities"]:
        build.append(step("Chọn loại thiết bị, rồi nối từng chức năng với lệnh của thiết bị.", "Kỹ sư tích hợp", ("commands",)))
    build.append(step("Đổi giá trị về đơn vị chung của nền tảng, từ chối giá trị ngoài khoảng cho phép.", "Kỹ sư tích hợp", ("data",)))
    plan.append({"title": "Viết phần tích hợp", "goal": "Mỗi chức năng của nền tảng gọi đúng một lệnh của thiết bị.", "steps": build})
    test = [step("Chạy với bộ mô phỏng hoặc bản tin ghi sẵn trước.", "Kỹ sư tích hợp", ("test",)), step("Thử trên thiết bị thật: đọc trước, ghi sau, mỗi lần một lệnh.", "Kỹ sư tích hợp", ("test",)),
            step("Thử tình huống xấu: rút mạng, sai mật khẩu, thiết bị trả lỗi, trả lời chậm.", "Kỹ sư tích hợp", ("behaviour",))]
    if kind.get("moves"):
        test.append(step("Thử dừng khẩn cấp và mất kết nối khi có người đứng cạnh.", "Bạn và kỹ sư", ("safety",)))
    plan.append({"title": "Kiểm thử", "goal": "Lệnh đúng thì chạy, tình huống xấu thì dừng an toàn.", "steps": test})
    plan.append({"title": "Đưa vào dùng", "goal": "Người dùng thêm được thiết bị mà không cần viết mã.", "steps": [
        step("Đóng gói thành plugin có phiên bản, ghi rõ firmware đã thử.", "Đội nền tảng"),
        step("Phân quyền: ai được xem, ai được điều khiển. Ghi nhật ký mọi lệnh.", "Đội nền tảng"),
        step("Theo dõi kết nối và báo khi thiết bị mất liên lạc.", "Đội nền tảng")]})
    return plan


def markdown(project, result):
    """The report as text, to send to a vendor or keep with the project."""
    where = lambda s: f"{s['document']}{f', trang {s['page']}' if s['page'] else f', dòng {s['line']}' if s['line'] else ''}"
    lines = [f"# {result['name'] or project['name']}: khả năng tích hợp {result['score']}%", "", f"{result['verdict']}. Loại: {result['kind_title']}. Giao thức: {result['protocol_title'] or 'chưa rõ'}.",
             f"Tài liệu đủ {result['document_score']}%, nền tảng sẵn {result['platform_score']}%.", ""]
    if result["about"]:
        lines += [f"> {result['about']['text']} ({where(result['about']['source'])})", ""]
    if result["limit"]:
        lines += [f"{result['limit']}.", ""]
    if result["next"]:
        lines += ["## Nên làm gì trước", ""] + [f"{i}. {n['title']}: {n['ask']} (điểm lên {n['score']}%)" for i, n in enumerate(result["next"], 1)] + [""]
    if result["doubts"]:
        lines += ["## Cần kiểm tra lại", ""] + [f"- {d['text']}{' (' + '; '.join(map(where, d['sources'])) + ')' if d['sources'] else ''}" for d in result["doubts"]] + [""]
    lines += ["## Cách tính", ""] + [f"- {c['title']}: {c['earned']:g}/{c['points']} điểm. {c['found'] or c['missing']}{' (' + '; '.join(map(where, c['sources'])) + ')' if c['sources'] else ''}" for c in result["checks"]]
    lines += ["", "## Còn thiếu, cần hỏi hãng", ""] + ([f"- {c['title']}: {c['ask']}" for c in result["missing"]] or ["- Không thiếu gì."])
    lines += ["", "## Cần chuẩn bị", ""] + [f"- [{'x' if n['done'] else ' '}] {n['title']} ({n['who']}): {n['detail']}" for n in result["needs"]]
    lines += ["", "## Kế hoạch", ""]
    for i, p in enumerate(result["plan"], 1):
        lines += [f"### {i}. {p['title']}", "", p["goal"], ""] + [f"- {s['text']} ({s['who']}){' Đang chờ: ' + ', '.join(s['waits']) + '.' if s['waits'] else ''}" for s in p["steps"]] + [""]
    return "\n".join(lines + ["Kết quả đọc tự động từ tài liệu. Kỹ sư phải đối chiếu với trang gốc trước khi gửi lệnh tới thiết bị.", ""])
