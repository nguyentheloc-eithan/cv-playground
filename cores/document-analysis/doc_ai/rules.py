"""Reads ordinary documents (manuals, datasheets, register maps) with word patterns and table headings.

Runs on this computer and never invents anything: each item is copied from a line that can be looked up.
It can miss things that are said in an unusual way, so "not found" means "not found by this reader".
"""
import json
import re

from . import profile
from .specs import access

I = re.I

PROTOCOLS = {
    "modbus_rtu": r"modbus[\s/®-]*(?:rtu|ascii)", "modbus_tcp": r"modbus[\s/®-]*tcp(?:/ip)?", "modbus": r"modbus",
    "mqtt": r"\bmqtts?\b", "http": r"\b(?:api|json|commands?|requests?)\s+over\s+https?\b|\brest(?:ful)?\b(?=.{0,20}\b(?:api|interface|service)\b)|\bhttps?\s+(?:api|request|get|post|server|interface|endpoint)|\b(?:GET|POST|PUT|DELETE)\s+(?:https?://|/)\S+",
    "websocket": r"\bweb\s?sockets?\b", "grpc": r"\bgrpc\b", "rtsp": r"\brtsp\b", "onvif": r"\bonvif\b",
    "opcua": r"\bopc[\s-]?ua\b", "bacnet": r"\bbacnet\b", "canopen": r"\bcanopen\b|\bj1939\b", "can": r"\bcan[\s-]?(?:bus|fd|2\.0)\b|\bcan\s+(?:frame|id|identifier|protocol|message)s?\b",
    "mavlink": r"\bmavlink\b", "nmea": r"\bnmea\b", "snmp": r"\bsnmp\b", "coap": r"\bcoap\b", "profinet": r"\bprofinet\b",
    "ethernetip": r"\bethernet/ip\b", "ble": r"\bbluetooth\b|\bble\b", "zigbee": r"\bzigbee\b", "zwave": r"\bz-?wave\b",
    "lorawan": r"\blora(?:wan)?\b", "tcp": r"(?<!modbus )(?<!modbus/)(?<!modbus-)\btcp\b(?!\s*/\s*udp)", "udp": r"\budp\b", "serial": r"\b(?:rs-?232|uart|serial)\s+(?:port|command|protocol|interface|communication)s?\b",
}
CASED = {"can": r"\bCAN[\s-]?(?:bus|BUS|FD|2\.0)\b|\bCAN\s+(?:[Ff]rame|ID|[Ii]dentifier|[Pp]rotocol|[Mm]essage)s?\b"}
INTERFACES = {
    "network": r"\bethernet\b|\brj-?45\b|\blan\b|\bpoe\b", "wifi": r"\bwi-?fi\b|\bwlan\b|\b802\.11", "rs485": r"\brs-?\s?485\b", "rs232": r"\brs-?\s?232\b",
    "uart": r"\buart\b|\bttl\s+serial\b", "usb": r"\busb\b", "can": r"\bcan[\s-]bus\b", "i2c": r"\bi2c\b|\bi²c\b", "spi": r"\bspi\b",
    "gpio": r"\bgpio\b|\bdry\s+contact\b|\brelay\s+output\b", "cellular": r"\b(?:4g|5g|lte|nb-?iot)\b", "bluetooth": r"\bbluetooth\b",
}
KINDS = {
    "drone_detector": r"\b(?:drone|uav|uas)s?\s+(?:signal\s+)?(?:decod|detect|track|monitor)\w*|\bcounter[\s-]*(?:drone|uav|uas)\b|\bc-?uas\b|\bdetects?\s+(?:and\s+\w+\s+)?drones?\b",
    "drone": r"\bdrones?\b|\buav\b|\baircraft\b|\bquadcopter\b|\btakeoff\b", "camera": r"\bcameras?\b|\bnvr\b|\bcctv\b|\bptz\b",
    "meter": r"\b(?:smart|energy|power|electricity|water|gas)\s+meters?\b|\bkwh\b", "lock": r"\b(?:door|smart|gate)\s+(?:lock|controller|opener)s?\b|\bunlock\b|\baccess\s+control",
    "switch": r"\brelays?\b|\bsmart\s+(?:plug|switch)\b|\bswitch(?:es)?\s+(?:on|off)\b", "light": r"\b(?:street)?lights?\b|\bluminaire\b|\bdimm(?:er|ing)\b|\bleds?\b",
    "pan_tilt": r"\bpan[\s/-]*tilt\b|\bgimbal\b|\bturntable\b|\bazimuth\b", "motor": r"\bservo\b|\bstepper\b|\bmotor\s+(?:driver?|controller|error|current)s?\b|\bvfd\b|\binverter\b",
    "robot": r"\brobot(?:ic)?s?\b|\bmanipulator\b|\bcobot\b", "sensor": r"\bsensors?\b|\btransmitter\b|\bprobe\b|\bdetector\b", "climate": r"\bthermostat\b|\bhvac\b|\bair\s+condition",
    "radar": r"\bradars?\b|\blidar\b", "positioning": r"\bgnss\b|\bgps\s+(?:receiver|module)\b", "gateway": r"\bgateways?\b|\bplc\b",
}
AUTH = {
    "oauth2": r"\boauth\s?2?(?:\.0)?\b", "digest": r"\bdigest\s+auth", "basic": r"\bbasic\s+auth", "bearer": r"\bbearer\b|\baccess\s+token\b|\bjwt\b",
    "api_key": r"\bapi[\s_-]?key\b", "certificate": r"\bclient\s+certificate\b|\bx\.?509\b|\bmutual\s+tls\b|\bmtls\b",
    "password": r"\buser\s?name\b.{0,60}\bpassword\b|\blog\s?in\b.{0,40}\bpassword\b|\bpassword\b.{0,40}\bauthenticat|\bdefault\s+password\b|\bpassword[\s-]protected\b|\brequires?\s+(?:a\s+)?password\b",
    "none": r"\bno\s+(?:authentication|password|login)\b|\bwithout\s+(?:authentication|a\s+password)\b|\bauthentication\s+is\s+not\s+(?:required|supported)\b|\b(?:do(?:es)?\s+not|don't|doesn't)\s+(?:require|need|use|have)\s+(?:any\s+)?(?:authentication|a\s+(?:password|login))\b",
}
TOPICS = {
    "byte_order": r"\b(?:big|little)[\s-]?endian\b|\bnetwork\s+byte\s+order\b|\bmost\s+significant\s+(?:byte|register|word)\s+first\b|\b(?:msb|lsb)\s+first\b|\bbyte\s+order\b|\bword\s+order\b",
    "checksum": r"\bcrc[\s-]?(?:8|16|32|ccitt)?\b|\bchecksum\b|\berror[\s-]check(?:ing)?\s+(?:field|value)\b|\blrc\b",
    "framing": r"\b(?:start|sync|header|preamble)\s+(?:byte|word|marker)s?\b|\bframe\s+(?:format|structure|layout)\b|\bpacket\s+(?:format|structure)\b|\bmessage\s+(?:format|structure)\b|\bframe\s+header\b",
    "text_protocol": r"\b(?:text|ascii|plain[\s-]text)\s+(?:command|string|protocol|message)s?\b|\bdata\s+type:\s*string\b|^\s*```json|\bjson\s+(?:format|payload|message|object|over)\b|\bterminated\s+(?:by|with)\s+(?:cr|lf|\\r|\\n|a\s+(?:newline|carriage))",
    "heartbeat": r"\bheart\s?beat\b|\bkeep[\s-]?alive\b|\bwatchdog\b",
    "timeout": r"\btime[\s-]?out\b|\btime[\s-]?out\b.{0,60}?\d+\s*(?:ms|s|sec|seconds|milliseconds|minutes)\b|\bwithin\s+\d+\s*(?:ms|milliseconds|s|seconds)\b|\b\d+\s*seconds?\b.{0,40}\bland\s+automatically\b",
    "rate": r"\b\d+\s*hz\b(?=.{0,30}\b(?:rate|update|report|frequency|detect))|\b(?:update|refresh|polling|poll|sampling|report(?:ing)?|telemetry|detection|transmission|message)\s+(?:rate|frequency|interval|period)\b.{0,40}?\b\d+\s*(?:hz|ms|seconds?|times)\b|\bevery\s+\d+\s*(?:ms|milliseconds|seconds?|minutes?)\b|\b(?:default|update|sample|output|frame)\s+rate\s*\((?:ms|hz)\)|\b(?:test|output|sampling)\s+frequency\s*:?\s*\d+\s*hz",
    "errors": r"\b(?:error|exception|fault|status)\s+codes?\b|\breturns?\s+[“\"']?error\b|\bnak\b|\bexception\s+response\b",
    "safety": r"\bemergency[\s-]*(?:stop|landing|shut\s?down|brake|off)\b|\bfails?[\s-]?(?:safe|secure)\b|\bon\s+(?:power|connection|signal)\s+loss\b|\b(?:loss|lost)\s+of\s+(?:power|connection|signal|communication)\b|\be-?stop\b|\bsafe\s+state\b|\binterlock\b|\bsafety\s+(?:zone|limit|function)\b",
    "encryption": r"\btls\b|\bssl\b|\bhttps\s+(?:only|is|port|support)|\baes-?\d*\b|\bencrypt(?:ed|ion)\b",
    "sample": r"\bsample\s+(?:program|code)\b|\bexample\s+code\b|\bsource\s+code\b|\bgithub\.com\b|\bpython\s+(?:sdk|library)\b|\bsdk\b",
    "simulator": r"\bsimulators?\b|\bemulator\b|\btest\s+(?:server|broker|mode)\b|\bsandbox\b",
    "power": r"\b(?:power\s+supply|supply\s+voltage|input\s+voltage|operating\s+voltage)\b.{0,50}?\d+",
}
NOT_BEFORE = re.compile(r"\b(?:no|not|without|cannot|can't|doesn't|don't|isn't|unsupported|excluding|except|không)\b[^.;:,]{0,30}$", I)
NOT_AFTER = re.compile(r"^[^.;:]{0,25}\b(?:is|are)\s+not\b|^\s*(?:not\s+supported|unsupported)", I)
TYPES = r"(?:u?int(?:8|16|32|64)?(?:_t)?|[us](?:8|16|32|64)|float(?:32|64)?|double|bool(?:ean)?|string|char|byte|u?short|u?long|d?word|bit(?:field)?|enum|ascii|hex|bcd|ieee\s?754|vector\d\w*)"

BAUD = (1200, 2400, 4800, 9600, 14400, 19200, 38400, 57600, 115200, 128000, 230400, 256000, 460800, 921600, 1000000)

HEADINGS = {
    "name": r"\b(?:json\s+key|name|parameters?|field|signal|variable|quantity|item|register\s+name|symbol|tên)\b",
    "command": r"\b(?:commands?|function(?!\s+code)|route|instruction|endpoint|method|action|message|operation|packages?|packets?|lệnh)\b",
    "topic": r"\b(?:topic)\b",
    "address": r"\b(?:address|addr|register|reg|offset|start\s+byte|byte|bytes|index|opcode|op\s?code|code|cmd|id|hex|địa\s+chỉ)\b",
    "type": r"\b(?:type|format|data\s+type|kiểu)\b", "unit": r"\b(?:units?|đơn\s+vị)\b", "range": r"\b(?:range|values?|valid|options|min|max|limits?)\b",
    "length": r"\b(?:length|size|bytes?\s+count|len|registers?\s+count)\b", "access": r"\b(?:access|r/?w|read/?write|mode|permission)\b",
    "params": r"\b(?:parameters?|payload|arguments?|params|request|body)\b",
    "description": r"\b(?:description|contents?|meaning|remarks?|notes?|function|definition|comment|purpose|summary|what\s+it\s+does|use|usage|mô\s+tả)\b",
    "answer": r"\b(?:response|reply|return|answer|result)s?\b",
}


def _said(line, m):
    """False when the sentence says the device does NOT have it."""
    return not NOT_BEFORE.search(line[:m.start()]) and not NOT_AFTER.search(line[m.end():])


def _lines(doc):
    for page in doc.pages:
        for n, line in enumerate(page.text.split("\n"), 1):
            if line.strip():
                # Links would count as protocols and file names as commands.
                plain = re.sub(r"[ \t]+", " ", re.sub(r"\]\([^)]*\)", "]", line))
                yield page, n, plain, profile.source(doc.name, page.number, None if page.number else n, line)


def read(doc, ask=None):
    """ask(heading and rows) -> what the columns mean, for tables these rules do not understand."""
    out = profile.empty()
    lines = [*_lines(doc)]
    _words(out, lines)
    _numbers(out, lines)
    _identity(out, doc, lines)
    _tables(out, doc, ask)
    _calls(out, lines)
    _samples(out, doc)
    if sum(len(x[2]) for x in lines) < 200:
        out["warnings"].append({"code": "little_text", "document": doc.name})
    elif not re.search(r"\b(?:the|and|for|with|to)\b", doc.text, I):
        out["warnings"].append({"code": "not_english", "document": doc.name})
    return out


def words(doc):
    out = profile.empty()
    _words(out, [*_lines(doc)])
    return out


def _words(out, lines):
    found = {k: {} for k in ("protocols", "interfaces", "kinds", "auth")}
    tables = [("protocols", PROTOCOLS), ("interfaces", INTERFACES), ("kinds", KINDS), ("auth", AUTH)]
    tables = [(k, {n: re.compile(CASED[n]) if n in CASED else re.compile(p, I) for n, p in t.items()}) for k, t in tables]
    topics = {n: re.compile(p, I) for n, p in TOPICS.items()}
    for _, _, line, where in lines:
        for group, patterns in tables:
            for name, pattern in patterns.items():
                m = pattern.search(line)
                if m and (name == "none" or _said(line, m)):
                    item = found[group].setdefault(name, {"name": name, "mentions": 0, "source": where})
                    item["mentions"] += 1
        for name, pattern in topics.items():
            if name not in out["topics"]:
                m = pattern.search(line)
                if m and _said(line, m):
                    out["topics"][name] = {"value": " ".join(m.group(0).split())[:80], "source": where}
    p = found["protocols"]
    if "modbus_rtu" in p or "modbus_tcp" in p:                             # "Modbus" alone then means the one named
        p.pop("modbus", None)
    elif "modbus" in p and {"rs485", "rs232"} & set(found["interfaces"]) and "network" not in found["interfaces"]:
        p["modbus_rtu"] = {**p.pop("modbus"), "name": "modbus_rtu", "assumed": True}
    if "canopen" in p and p["canopen"]["mentions"] >= p.get("can", p["canopen"])["mentions"]:
        p.pop("can", None)
    for group, items in found.items():
        out[group] = sorted(items.values(), key=lambda i: -i["mentions"])


def _numbers(out, lines):
    seen = set()

    def setting(name, value, where):
        if (name, value) not in seen:
            seen.add((name, value))
            out["settings"].append({"name": name, "value": value, "source": where})

    for _, _, line, where in lines:
        transport = "udp" if re.search(r"\budp\b", line, I) else "tcp" if re.search(r"\btcp\b", line, I) else None
        ports = [int(m.group(1)) for m in re.finditer(r"\b(?:tcp|udp|network|http|server|listening|default)?\s*(?:port|cổng)\b[^\d\n]{0,30}?(?<![A-Za-z\d-])(\d{2,5})\b(?!\s*(?:v|ma|mm|bits?|bps|°)\b)", line, I) if "baud" not in m.group(0).lower()]
        ports += [int(m.group(1)) for m in re.finditer(r"\b(?:tcp|udp)\s*[:/]\s*(\d{2,5})\b", line, I)]
        ports += [int(m.group(1)) for m in re.finditer(r"\b(?:mqtts?|modbus|tcp|udp|wss?|rtsp)://[^\s/:]+:(\d{2,5})\b", line, I)]
        hosts = [m for m in re.finditer(r"(?<![\d.])((?:\d{1,3}\.){3}\d{1,3})(?::(\d{2,5}))?(?!\d|\.\d)", line)
                 if all(int(x) < 256 for x in m.group(1).split(".")) and not m.group(1).startswith(("0.", "127.", "255."))
                 and not re.search(r"(?:version|firmware|v)\s*$", line[:m.start()], I)]
        for m in hosts:
            if not m.group(2) and not ports and not re.search(r"\bip\b|address|\bhost\b|default|gateway|connect", line[:m.start()], I):
                continue                                                   # an address in a log or an example
            port = int(m.group(2)) if m.group(2) else None
            _endpoint(out, m.group(1), port or (ports[0] if len(ports) == 1 else None), transport, where)
        if not hosts:
            for port in ports:
                if 20 <= port <= 65535:
                    _endpoint(out, None, port, transport, where)
        for m in re.finditer(r"\bbaud(?:\s*rate)?\b[^\d\n]{0,40}(\d{4,6})\b|\b(\d{4,6})\s*(?:bps|baud)\b", line, I):
            if int(m.group(1) or m.group(2)) in BAUD:
                setting("baud_rate", m.group(1) or m.group(2), where)
        m = re.search(r"\b([78])[\s,/-]*([NEO])[\s,/-]*([12])\b", line)
        if m:
            setting("data_bits", m.group(1), where)
            setting("parity", {"N": "none", "E": "even", "O": "odd"}[m.group(2)], where)
            setting("stop_bits", m.group(3), where)
        for m in re.finditer(r"\b(no|even|odd)\s+parity\b|\bparity\b[^\n]{0,25}?\b(none|even|odd|no)\b", line, I):
            value = (m.group(1) or m.group(2)).lower()
            setting("parity", "none" if value == "no" else value, where)
        m = re.search(r"\bdata\s+bits?\b[^\d\n]{0,12}([78])\b|\b([78])\s+data\s+bits?\b", line, I)
        if m:
            setting("data_bits", m.group(1) or m.group(2), where)
        if re.search(r"\bparity(?:\s+bit)?\s*:?\s*0\s*$", line, I):
            setting("parity", "none", where)
        m = re.search(r"\bstop\s+bits?\b[^\d\n]{0,12}([12])\b|\b(1|2|one|two)\s+stop\s+bits?\b", line, I)
        if m:
            setting("stop_bits", {"one": "1", "two": "2"}.get(str(m.group(1) or m.group(2)).lower(), m.group(1) or m.group(2)), where)
        m = re.search(r"\b(?:(?:slave|unit|device|node|modbus)\s+(?:address|id)|address\b[^.\n]{0,40}\bset)\b[^\d\n]{0,40}\b(?!0\d)(\d{1,3})(?![\d.]|-?\s?bit)(?:\s*(?:to|and|-|–|\.\.)\s*(\d{1,3}))?", line, I)
        if m and int(m.group(2) or m.group(1)) <= 247:
            setting("unit_id", f"{m.group(1)}..{m.group(2)}" if m.group(2) else m.group(1), where)


    registers = r"\b([A-Z][A-Z0-9_#]{2,})\s*(?:\(|is\s+at\s+|at\s+)(?:address\s+)(\d{1,5}|0x[0-9A-Fa-f]{1,4})\b"      # a register named in a sentence
    for _, _, line, where in lines:
        for m in re.finditer(registers, line):
            if m.group(1) not in {f["name"] for f in out["fields"]}:
                out["fields"].append({"name": m.group(1), "type": None, "unit": None, "address": m.group(2), "access": None, "range": None, "description": line[:240], "source": where})
    if not any(e["port"] for e in out["endpoints"]):                       # a web address without a port means the standard one
        for _, _, line, where in lines:
            m = re.search(r"\b(https?)://(?:[^/\s:]+)(?::(\d{2,5}))?/(?:api|v\d|rpc|rest|json|cgi-bin)\b", line)
            if m:
                _endpoint(out, None, int(m.group(2) or (443 if m.group(1) == "https" else 80)), "tcp", where)
                break


def _endpoint(out, host, port, transport, where):
    for e in out["endpoints"]:
        if e["port"] == port and (host is None or e["host"] in (None, host)):
            e["host"] = e["host"] or host
            e["transport"] = e["transport"] or transport
            return
        if host and e["host"] == host and port is None:
            return
    out["endpoints"].append({"host": host, "port": port, "transport": transport, "source": where})


def _definition(out, doc):
    """The sentence that says what the device is, such as "The X100 is a radio decoder". It outweighs any count of words."""
    names = {w.lower() for w in re.findall(r"\w+", out["device"]["name"] or "") if len(w) > 3 or re.search(r"\d", w)}
    for page in doc.pages[:30]:
        for part in re.split(r"\n\s*\n", page.text):
            text = " ".join(part.split())
            m = re.search(r"(?:^|(?<=[.!?:] ))(?:The |This )?((?:[\w/&-]+ ){0,7}?[\w/&-]+) (?:is|are) (?:an? |the )([a-z(][^.]{8,240}|[A-Z][^.]{8,240})\.(?: (?:It|This) [^.]{10,240}\.)?", text)
            if not m or not (names & {w.lower() for w in re.findall(r"\w+", m.group(1))} or re.search(r"^(?:device|product|unit|module|sensor|instrument)$", m.group(1), I)):
                continue
            where = profile.source(doc.name, page.number, None if page.number else doc.text[:max(0, doc.text.find(part.strip()))].count("\n") + 1, m.group(0))
            clause = re.split(r"\b(?:that|which|for|with|used|designed|to)\b|[,;]", m.group(2))[0]
            found = [(k.end(), name) for name, pattern in KINDS.items() for k in re.finditer(pattern, clause, I)]
            if not found:                                                  # "is a device that measures ...": the rest of the sentence
                found = [(-k.start(), name) for name, pattern in KINDS.items() for k in re.finditer(pattern, m.group(2), I)]
            out["device"]["about"] = {"text": m.group(0)[:480], "source": where}
            return max(found)[1] if found else None, where
    return None, None


def _identity(out, doc, lines):
    generic = r"(?:copy|user|api|sdk|manual|guide|document|untitled|microsoft|index|readme|introduction|overview|configure|install|getting\s+started|contents?|skip\s+to|\d|v\d|page)"
    head = [x[2].strip(" #*=-\t") for x in lines[:4] if (x[0].number or 1) == 1 and not x[2].startswith(("!", "|", "<"))]
    name = next((o for o in [doc.title, *head] if 5 <= len(o) <= 70 and re.search(r"[A-Za-z]{2}", o) and not re.match(generic + r"\b[\s\w.]{0,18}$", o, I)
                 and not re.search(r"\.(?:docx?|pdf|indd)$|[.:;]$|^(?:id|slug|layout|sidebar\w*|version):", o, I)), None)
    name = re.sub(r"\s*[:|,-]\s*(?:interface|user|programming|api|communication|modbus|protocol|reference)\b.*$", "", name, flags=I) if name else None
    out["device"]["name"] = name or re.sub(r"[_\s]+", " ", doc.name.rsplit(".", 1)[0]).strip()
    kind, where = _definition(out, doc)
    if not kind:                                                           # the last word of a title says most: "drone decoder"
        found = [(k.end(), n) for n, pattern in KINDS.items() for k in re.finditer(pattern, name or "", I)]
        kind, where = (max(found)[1], profile.source(doc.name, doc.pages[0].number, None if doc.pages[0].number else 1, name)) if found else (None, None)
    if kind:
        item = next((k for k in out["kinds"] if k["name"] == kind), None) or {"name": kind, "mentions": 1}
        out["kinds"] = [{**item, "defined": True, "source": where}, *(k for k in out["kinds"] if k["name"] != kind)]
    company = re.compile(r"([A-Z][\w&.\- ]{2,50}?,?\s?(?:Co\.?,?\s?Ltd\.?|Inc\.?|GmbH|Corp(?:oration)?\.?|Ltd\.?|LLC|S\.?A\.?|B\.V\.))(?!\w)")
    owner = re.compile(r"(?:©|\([cC]\)|[Cc]opyright|COPYRIGHT)\s*(?:\d{4}(?:\s*-\s*\d{4})?)?\s*(?:by\s+)?([A-Z][\w&\- ]{1,40}?)(?=[.,]|\s+[Aa]ll\s+[Rr]ights|$)")
    for _, _, line, _ in lines:
        m = company.search(line) or owner.search(line)
        if m and not re.match(r"(?:Pte|Pty|Co|All|The|Rights)\b", m.group(1).strip()):
            out["device"]["vendor"] = m.group(1).strip()
            break


ELECTRICAL = re.compile(r"\btypical\b|\btyp\b|\bsymbol\b.*\bunit|\bcondition")   # what the hardware bears, not what it says
REGISTER = re.compile(r"\bregister\b|\bjson\s+key\b|\bhi\s+byte\b|\boffset\b")


def _title(cell):
    return re.sub(r"-\n", "", cell).replace("\n", " ")


def _columns(head):
    """Which column holds what. Each heading is used once, most telling meaning first."""
    columns = {}
    for meaning in ("topic", "unit", "type", "access", "length", "answer", "description", "range", "address", "command", "name", "params"):
        for i, title in enumerate(head):
            if meaning == "name" and re.search(r"\bnumber\b|\bno\.|#", title, I) or meaning == "address" and re.search(r"\bregister\s+name\b", title, I):
                continue
            if i not in columns.values() and meaning not in columns and re.search(HEADINGS[meaning], title.replace("\n", " "), I):
                columns[meaning] = i
                break
    if {"command", "topic"} & set(columns) and "params" not in columns and "name" in columns and re.search(r"param", head[columns["name"]], I):
        columns["params"] = columns.pop("name")
    return columns


def _head(rows):
    """The heading of a table (one or two rows) and how many rows it takes."""
    first = [_title(c) for c in rows[0]]
    if len(rows) > 2 and (not all(first) or not rows[1][0]) and not any(re.search(r"\d{2,}|0x", c) for c in rows[1]) and sum(map(bool, rows[1])) > 1:
        second = [_title(c) for c in rows[1]]
        joined = [b if b else a for a, b in zip(first, second)]
        if len(_columns(joined)) >= len(_columns(first)):
            return joined, 2
    return first, 1


def _speeds(out, rows, where):
    """Baud rates listed in a table. True when the table lists nothing else."""
    column = next((i for i, h in enumerate(rows[0]) if re.search(r"\bbaud", h or "", I)), None)
    for i, row in enumerate(rows):
        cells = [row[column]] if column is not None and column < len(row) else row if any("baud" in c.lower() for c in row if c) else []
        for value in re.findall(r"(?<![\dx.])\d[\d,]{3,8}(?!\d)", " ".join(filter(None, cells))):
            value = value.replace(",", "")
            if int(value) in BAUD and not any(s["name"] == "baud_rate" and s["value"] == value for s in out["settings"]):
                out["settings"].append({"name": "baud_rate", "value": value, "source": where(i, " | ".join(c for c in row if c))})
    return column is not None and len(rows[0]) <= 3


def _tables(out, doc, ask=None):
    before = None                                                          # a table may go on over the next page
    for page in doc.pages:
        for t in page.tables:
            rows = [r for r in t.rows if any(r)]
            if not rows:
                continue
            if _speeds(out, rows, lambda i, text: profile.source(doc.name, page.number, None if page.number else t.line + i, text)):
                before = None
                continue
            layout = [(r, [c for c in r if c]) for r in rows]
            layout = [(r, c) for r, c in layout if len(c) == 2 and re.fullmatch(r"byte\s?\d+(?:\s?[-~]\s?\d+)?", c[0].strip(), I)]
            if len(layout) == len(rows) or len(layout) > 2:                                    # a message drawn as one row for each byte
                for i, (_, (place, text)) in enumerate(layout):
                    text = " ".join(text.split())
                    name = re.split(r"\s+(?:is|are)\s+|[.:]\s", text)[0][:60].rstrip(".")
                    out["fields"].append({"name": name, "type": None, "unit": None, "address": place, "access": None, "range": None, "description": text[:240],
                                          "source": profile.source(doc.name, page.number, None if page.number else t.line + i, text)})
                before = None
                continue
            head, skip = _head(rows)
            columns, kind = _columns(head), None
            joined = " ".join(head).lower()
            example = "example" in joined and len(head) <= 2
            if not example and any(len(h) > 60 for h in head):
                columns = {}
            if ELECTRICAL.search(joined) or re.search(r"\b(?:exception|error)\b.*\b(?:code|description)\b|\bcode\b.*\b(?:exception|error)\b", joined):
                before = None
                continue
            numbers = columns.get("type")
            if "command" in columns and numbers is not None and "address" not in columns and all(re.fullmatch(r"\d+|0x[0-9a-f]+", r[numbers], I) for r in rows[skip:] if len(r) > numbers and r[numbers]):
                columns["address"] = columns.pop("type")                   # "package type: 86" is a number to send, not a data type
            if "topic" in columns:
                kind = "topic"
            elif "command" in columns and ({"description", "answer", "params", "address"} & set(columns)):
                kind = "command"
            elif ({"name", "address", "description"} & set(columns)) and ({"type", "unit", "length"} & set(columns) or REGISTER.search(joined)) and len(columns) >= 3:
                kind = "field"
            if kind is None and {"name", "address"} <= set(columns) and all(re.match(r"0x", r[columns["address"]] or "", I) for r in rows[skip:] if len(r) > columns["address"]):
                if REGISTER.search(joined):
                    kind = "field"                                         # a register map without types
                else:
                    columns["command"], kind = columns.pop("name"), "command"       # numbered messages
            if kind and ask and not any(_usable(kind, columns, r, head) for r in rows[skip:skip + 4]):
                kind = None                                                # the headings looked right, the rows do not
            if (kind is None or example) and before and len(before[1]) == len(head) and not example and (page.number or 0) - before[3] <= 1:
                head, columns, kind, skip, above = before[1], before[0], before[2], 0, before[4]
            elif kind is None or example:
                answer = ask(t) if ask and not example and len(rows) > 2 and len(head) > 1 else None
                if not answer:
                    before = None
                    continue
                kind, columns, skip, above = answer["kind"], answer["columns"], answer["header_rows"], t.before
            else:
                above = t.before
            before = (columns, head, kind, page.number or 0, above)
            path = None
            for i, row in enumerate(rows[skip:], skip):
                if kind == "command" and len(row) > columns["command"]:     # one address, several methods: written once
                    row = [*row]
                    path = row[columns["command"]] or path
                    row[columns["command"]] = path or ""
                where = profile.source(doc.name, page.number, None if page.number else t.line + i, " | ".join(c for c in row if c))
                _row(out, kind, columns, row, head, above, where)


def _usable(kind, columns, row, head):
    trial = profile.empty()
    _row(trial, kind, columns, row, head, "", None)
    return any(re.search(r"[A-Za-z]{2}", i["name"]) for i in trial["fields"] + trial["operations"])


def _row(out, kind, columns, row, head, above, where):
    def cell(name):
        i = columns.get(name)
        return " ".join(row[i].split()) if i is not None and i < len(row) and row[i] else None

    if kind == "field":
        name, text = cell("name") or cell("description") or cell("command"), cell("description") or cell("range") or ""
        name = name.strip(" _") if name else None                          # an underline drawn apart from its word
        if sum(map(bool, row)) == 1 and out["fields"]:                      # the rest of a row broken over two pages
            if cell("name"):
                out["fields"][-1]["name"] += f" {name}"
            return
        if name and not re.search(r"[A-Za-zÀ-ỹ]", name):
            name = cell("description")
        if not name or len(name) > 80 or not re.search(r"[A-Za-zÀ-ỹ]", name) or re.fullmatch(TYPES, name, I):
            return
        address = cell("address")
        high = [columns["high"]] if "high" in columns else [i for i, h in enumerate(head) if re.search(r"\bhi(?:gh)?\s+byte\b", h, I)]
        low = [columns["low"]] if "low" in columns else [i for i, h in enumerate(head) if re.search(r"\blo(?:w)?\s+byte\b", h, I)]
        if high and low and max(high[0], low[0]) < len(row) and row[high[0]] and row[low[0]]:
            address = f"0x{row[high[0]]}{row[low[0]]}".replace(" ", "").replace("O", "0")
        first = row[0].strip() if row[0] else ""
        rights = cell("access")
        if rights:
            rights = "read" if re.fullmatch(r"r|ro|read(?:[\s-]only)?", rights, I) else "write"
        elif re.search(r"\bread[\s-]only\b", text, I):
            rights = "read"
        elif re.fullmatch(r"3\d{4,5}", first) or re.search(r"\binput\s+register|function\s+code\s+0?4\b", above, I):
            rights = "read"
        elif re.fullmatch(r"4\d{4,5}", first) or re.search(r"\bholding\s+register", above, I):
            rights = "write"
        type_, unit = cell("type"), cell("unit")
        if type_ and unit and re.fullmatch(TYPES, unit, I) and not re.fullmatch(TYPES, type_, I):
            type_, unit = unit, type_                                      # some documents swap the two halfway
        said = re.search(r"\bdata\s+(?:format|type)\s*:?\s*([\w ]{2,20}?)(?=\s+note|$|[.,;])", text, I)
        type_ = type_ or (said.group(1) if said else None)
        out["fields"].append({"name": name, "type": type_, "unit": None if (unit or "").lower() in ("none", "-", "n/a", "") else unit,
                              "address": address, "access": rights, "range": cell("range"),
                              "description": cell("description") if cell("description") != name else None, "source": where})
        return
    name = cell("topic") if kind == "topic" else cell("command")
    if not name or len(name) > 120 or not re.search(r"\w", name):
        return
    text = cell("description") or ""
    method = re.match(r"(GET|POST|PUT|PATCH|DELETE)\b", name)
    if not method and name.startswith("/"):
        method = next((m for m in (re.fullmatch(r"\[?(GET|POST|PUT|PATCH|DELETE)\]?", c or "") for c in row) if m), None)
        name = f"{method.group(1)} {name}" if method else name
    path = next((c for c in row if c and re.match(r"/\w", c)), None)
    given = cell("params")
    heard = kind == "topic" and next((c for c in row if c != name and re.match(r"(?:you\s+)?(?:receive|subscribe|publish|send|write|read)\w*$", c or "", I)), None)
    params = re.findall(r"[“\"']?\b([a-z]\w{0,15})\b[”\"']?\s*=", text) if not given else [p.strip() for p in re.split(r"[,;\n]", given) if p.strip()][:12]
    address = f"{method.group(1)} {path}" if method and path and path not in name else cell("address") or (name if kind == "topic" or method else None)
    out["operations"].append({
        "kind": "http" if method or kind == "command" and re.match(r"/[a-z]", name) else kind, "name": name, "address": address,
        "access": access("", method.group(1).lower()) if method else ("read" if re.search(r"receive|subscribe|read", heard, I) else "write") if heard else access(name) if not re.match(r"(?:obtain|read|get|return|report)", text, I) else "read",
        "description": text[:240] or cell("answer"), "params": [*dict.fromkeys(params)], "source": where})


def _calls(out, lines):
    """Calls and topics written in running text or in code samples."""
    known = {(o["address"] or o["name"]).lower() for o in out["operations"]}

    def add(kind, address, rights, line, where):
        if address.lower() not in known and len(known) < 400:
            known.add(address.lower())
            text = re.sub(r"[`*|]", " ", line).strip()
            out["operations"].append({"kind": kind, "name": address, "address": address, "access": rights, "params": re.findall(r"[{<](\w+)[}>]", address),
                                      "description": " ".join(text.split())[:200] if text != address else None, "source": where})

    mqtt = any(p["name"] == "mqtt" for p in out["protocols"])
    for _, _, line, where in lines:
        for m in re.finditer(r"(?<![A-Za-z])(GET|POST|PUT|PATCH|DELETE)\s+[\"'`]?(?:https?://[^/\s]+)?(/[\w\-./{}<>:?=&%]*)", line):
            add("http", f"{m.group(1)} {m.group(2).rstrip('.')}", access("", m.group(1).lower()), line, where)
        m = re.match(r"\W{0,4}([A-Za-z][^:|]{3,70}?)\s*:\s*((?:(?:0x)?[0-9A-F]{2}[ ,]+){3,}(?:0x)?[0-9A-F]{2})\b", line)     # "Pan left: FF 01 00 04 3F 00 44"
        if m and not re.match(r"(?:send|receive|return|response|request|reply|tx|rx|example|answer|query)\w*\b", m.group(1), I) and m.group(2).lower() not in known:
            known.add(m.group(2).lower())
            out["operations"].append({"kind": "command", "name": m.group(1), "address": m.group(2), "access": access(m.group(1)), "params": [], "description": None, "source": where})
        for m in re.finditer(r"\brtsp://\S+", line):
            add("stream", m.group(0).rstrip(".,)`'\""), "read", line, where)
        if mqtt:
            line = re.sub(r"https?://\S+", "", line)
            for m in re.finditer(r"(?<![\w/.])((?:[%{<$]?[\w-]+[%}>]?/){1,8}(?:[%{<+#]?[\w-]+[%}>]?/?|[+#]))(?![\w/%])", line):
                topic = m.group(1)
                if topic.endswith("/") and line.strip(" #*-`") != topic or any(k.endswith(topic.lower()) for k in known):
                    continue                                               # a piece of a topic that is already known, or broken over two lines
                if (topic.count("/") > 1 or line.strip(" #*-`") == topic or re.search(r"\btopics?\b\s*[`:=(]|\b(?:publish|subscrib)\w*\s+to\s+`|←|→", line, I)) and not re.search(r"^message/payload$|^\d+/|\.(?:md|html?|png|js)$|^(?:and|or|on)/", topic, I):
                    reading = bool(re.search(r"\b(?:stat|state|status|tele|telemetry|events?|sensor|response)\b", topic, I))
                    add("topic", topic, "read" if reading else "write", line, where)


def _samples(out, doc):
    """The values inside JSON messages that a document shows as examples, when no table lists them."""
    known = {f["name"].lower().split(".")[-1] for f in out["fields"]}
    if len(known) > 20:
        return

    def walk(value, path):
        if isinstance(value, dict):
            for k, v in value.items():
                yield from walk(v, [*path, str(k)])
        elif isinstance(value, list):
            yield from walk(value[0] if value else None, path)
        else:
            yield path, value

    for page in doc.pages:
        at = 0
        while (at := page.text.find("{", at)) >= 0:
            try:
                value, length = json.JSONDecoder().raw_decode(page.text[at:])
            except ValueError:
                at += 1
                continue
            line = page.text.count("\n", 0, at) + 1
            for path, v in walk(value, []):
                if path and path[-1].lower() not in known and re.fullmatch(r"[A-Za-z]\w{1,40}", path[-1]) and len(out["fields"]) < 200:
                    known.add(path[-1].lower())
                    type_ = "bool" if isinstance(v, bool) else "int" if isinstance(v, int) else "float" if isinstance(v, float) else "string" if isinstance(v, str) else None
                    out["fields"].append({"name": ".".join(path), "type": type_, "unit": None, "address": None, "access": None, "range": None, "description": f"Example: {v}"[:120],
                                          "source": profile.source(doc.name, page.number, None if page.number else line, f'"{path[-1]}": {json.dumps(v, ensure_ascii=False)}')})
            at += length
