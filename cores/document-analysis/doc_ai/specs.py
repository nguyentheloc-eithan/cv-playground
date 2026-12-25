"""Machine-readable API descriptions (OpenAPI, AsyncAPI, Protocol Buffers): read exactly, nothing guessed."""
import json
import re
from urllib.parse import urlsplit

import yaml

from . import profile

METHODS = ("get", "post", "put", "patch", "delete")
MAX_FIELDS = 400


def read(doc):
    """A profile, or None when the document is not one of these formats."""
    text = doc.text
    if doc.format == "proto" or re.search(r'^\s*syntax\s*=\s*"proto[23]"', text, re.M):
        return _proto(doc, text)
    if doc.format not in ("json", "yaml", "yml", "txt"):
        return None
    if not re.search(r"""^\s*\{|^['"]?(openapi|swagger|asyncapi)\b""", text, re.M):
        return None
    try:
        spec = json.loads(text) if text.lstrip().startswith("{") else yaml.safe_load(text)
    except (ValueError, yaml.YAMLError, RecursionError):
        return None
    if not isinstance(spec, dict):
        return None
    if "openapi" in spec or "swagger" in spec:
        return _Spec(doc, text, spec).openapi()
    if "asyncapi" in spec:
        return _Spec(doc, text, spec).asyncapi()
    return None


def access(name, method=""):
    if method:
        return "read" if method == "get" else "write"
    return "read" if re.match(r"(get|read|query|status|list|poll|fetch)|.*\?$", name, re.I) else "write"


class _Spec:
    def __init__(self, doc, text, spec):
        self.doc, self.lines, self.spec, self.out = doc, text.split("\n"), spec, profile.empty()
        info = spec.get("info") or {}
        self.out["device"]["name"] = str(info.get("title") or "") or None
        self.out["device"]["vendor"] = ((info.get("contact") or {}).get("name")) or None
        if info.get("version"):
            self.topic("version", str(info["version"]), "version")

    def at(self, *needles):
        """The line where the last needle appears, looking after each earlier one."""
        i = 0
        for needle in needles:
            i = next((n for n in range(i, len(self.lines)) if str(needle) in self.lines[n]), i)
        return profile.source(self.doc.name, line=i + 1, quote=self.lines[i])

    def definition(self, name):
        pattern = re.compile(rf"""(?<![\w-])['"]?{re.escape(name)}['"]?\s*:\s*(?!\S*\s*open|$)|^\s*{re.escape(name)}\s*:\s*$""")
        i = next((n for n, line in enumerate(self.lines) if pattern.search(line)), 0)
        return profile.source(self.doc.name, line=i + 1, quote=self.lines[i])

    def topic(self, name, value, *needles):
        self.out["topics"].setdefault(name, {"value": value, "source": self.at(*needles)})

    def ref(self, node):
        for _ in range(20):
            if not isinstance(node, dict) or not str(node.get("$ref", "")).startswith("#/"):
                break
            target = self.spec
            for part in node["$ref"][2:].split("/"):
                target = target.get(part.replace("~1", "/").replace("~0", "~"), {}) if isinstance(target, dict) else {}
            node = target
        return node if isinstance(node, dict) else {}

    def fields(self, schema, prefix="", depth=0):
        schema = self.ref(schema)
        if depth > 4 or len(self.out["fields"]) >= MAX_FIELDS:
            return []
        for part in schema.get("allOf") or []:
            self.fields(part, prefix, depth + 1)
        if schema.get("type") == "array":
            return self.fields(schema.get("items") or {}, prefix, depth + 1)
        names = []
        for name, node in (schema.get("properties") or {}).items():
            node = self.ref(node)
            names.append(name)
            limits = [str(node[k]) for k in ("minimum", "maximum") if k in node]
            text = str(node.get("description") or "")
            unit = re.search(r"\b(?:in|unit:?)\s+(percent|%|seconds|milliseconds|degrees|volts|amps|watts|kWh|lumens|meters|celsius)", text, re.I)
            item = {"name": prefix + name, "type": str(node.get("format") or node.get("type") or "object"),
                    "unit": node.get("x-unit") or (unit.group(1) if unit else None),
                    "address": None, "access": None, "description": text[:200] or None,
                    "range": ", ".join(map(str, node["enum"][:12])) if node.get("enum") else "..".join(limits) or None,
                    "source": self.definition(name)}
            if not any(f["name"] == item["name"] for f in self.out["fields"]):
                self.out["fields"].append(item)
            if node.get("properties") or node.get("type") == "array":
                self.fields(node, f"{prefix}{name}.", depth + 1)
        return names

    def security(self):
        schemes = (self.spec.get("components") or {}).get("securitySchemes") or self.spec.get("securityDefinitions") or {}
        for name, node in schemes.items():
            node = self.ref(node)
            kind = {"http": node.get("scheme", "basic"), "apikey": "api_key", "httpapikey": "api_key", "userpassword": "password",
                    "openidconnect": "oauth2"}.get(str(node.get("type", "")).lower(), str(node.get("type", "")))
            if not any(a["name"] == kind.lower() for a in self.out["auth"]):
                self.out["auth"].append({"name": kind.lower(), "mentions": 1, "source": self.at("securit", name)})

    def server(self, url, protocol, needle):
        parts = urlsplit(url if "://" in url else f"{protocol}://{url}")
        try:
            port = parts.port
        except ValueError:
            port = None
        host = parts.hostname if parts.hostname and "{" not in parts.hostname else None
        port = port or {"http": 80, "https": 443, "mqtt": 1883, "mqtts": 8883, "secure-mqtt": 8883}.get(parts.scheme)
        self.out["endpoints"].append({"host": host, "port": port, "transport": "tcp", "source": self.at(needle)})
        if parts.scheme in ("https", "mqtts", "secure-mqtt", "wss"):
            self.topic("encryption", parts.scheme, needle)

    def openapi(self):
        spec, out = self.spec, self.out
        out["protocols"].append({"name": "http", "mentions": 100, "source": self.at("openapi" if "openapi" in spec else "swagger")})
        out["interfaces"].append({"name": "network", "mentions": 1, "source": self.at("openapi" if "openapi" in spec else "swagger")})
        for s in spec.get("servers") or []:
            url = str(s.get("url", ""))
            for k, v in (s.get("variables") or {}).items():
                url = url.replace("{%s}" % k, str((v or {}).get("default", "")))
            if "://" in url:
                self.server(url, "http", s.get("url"))
        if spec.get("host"):
            self.server(f"{(spec.get('schemes') or ['http'])[0]}://{spec['host']}", "http", spec["host"])
        for path, item in (spec.get("paths") or {}).items():
            item = self.ref(item)
            for method in METHODS:
                node = item.get(method)
                if not isinstance(node, dict):
                    continue
                params = [self.ref(p).get("name") for p in (item.get("parameters") or []) + (node.get("parameters") or [])]
                body = self.ref(node.get("requestBody"))
                for media in [*(body.get("content") or {}).values()][:1]:
                    params += self.fields(media.get("schema") or {})
                for code, answer in (node.get("responses") or {}).items():
                    answer = self.ref(answer)
                    if str(code)[:1] in "45":
                        self.topic("errors", f"HTTP {code}: {answer.get('description', '')}".strip(), path, str(code))
                    for media in [*(answer.get("content") or {}).values()][:1] or ([answer] if answer.get("schema") else []):
                        self.fields(media.get("schema") or {})
                name = node.get("operationId") or node.get("summary") or f"{method} {path}"
                out["operations"].append({
                    "kind": "http", "name": str(name), "address": f"{method.upper()} {path}", "access": access("", method),
                    "description": str(node.get("summary") or node.get("description") or "")[:240] or None,
                    "params": [p for p in params if p], "source": self.at(path, f"{method}")})
        self.security()
        return out

    def asyncapi(self):
        spec, out = self.spec, self.out
        first = next(iter((spec.get("servers") or {}).values()), None) or {}
        protocol = str(first.get("protocol") or "mqtt").lower()
        name = {"mqtts": "mqtt", "secure-mqtt": "mqtt", "ws": "websocket", "wss": "websocket", "https": "http"}.get(protocol, protocol)
        out["protocols"].append({"name": name, "mentions": 100, "source": self.at("asyncapi")})
        out["interfaces"].append({"name": "network", "mentions": 1, "source": self.at("asyncapi")})
        for s in (spec.get("servers") or {}).values():
            host = str(s.get("host") or s.get("url") or "")
            shown = host
            for k, v in (s.get("variables") or {}).items():
                host = host.replace("{%s}" % k, str((v or {}).get("default", "")))
            if host:
                self.server(host, str(s.get("protocol") or "mqtt"), shown)
        channels = spec.get("channels") or {}

        def add(title, address, reading, node, messages):
            params = []
            for m in messages:
                params += self.fields(self.ref(m).get("payload") or {})
            out["operations"].append({"kind": "topic" if name == "mqtt" else "message", "name": title, "address": address,
                                      "access": "read" if reading else "write", "params": params,
                                      "description": str(node.get("summary") or node.get("description") or "").strip()[:240] or None,
                                      "source": self.at(address)})

        if spec.get("operations"):                                         # version 3
            for title, node in spec["operations"].items():
                channel = self.ref(node.get("channel"))
                reading = node.get("action") == "receive"
                add(title, str(channel.get("address") or title), reading, node, (channel.get("messages") or {}).values())
        else:                                                              # version 2: said from the client's side
            for address, channel in channels.items():
                for verb, reading in (("subscribe", True), ("publish", False)):
                    node = (channel or {}).get(verb)
                    if node:
                        add(str(node.get("operationId") or address), address, reading, node, [node.get("message") or {}])
        self.security()
        return out


def _proto(doc, text):
    out = profile.empty()

    def at(position):
        line = text.count("\n", 0, position) + 1
        return profile.source(doc.name, line=line, quote=text.split("\n")[line - 1])

    start = re.search(r"syntax|package|message|service", text)
    where = at(start.start() if start else 0)
    package = re.search(r"^\s*package\s+([\w.]+)", text, re.M)
    out["device"]["name"] = package.group(1) if package else None
    services = [*re.finditer(r"\bservice\s+(\w+)\s*\{", text)]
    if services:
        out["protocols"].append({"name": "grpc", "mentions": 100, "source": at(services[0].start())})
        out["interfaces"].append({"name": "network", "mentions": 1, "source": where})
    out["topics"]["framing"] = {"value": "Protocol Buffers", "source": where}
    messages = {}
    for m in re.finditer(r"\bmessage\s+(\w+)\s*\{([^{}]*)\}", text):
        for f in re.finditer(r"(?:repeated\s+|optional\s+)?([\w.]+|map<[^>]+>)\s+(\w+)\s*=\s*(\d+)[^;]*;(?:[ \t]*//[ \t]*(.*))?", m.group(2)):
            messages.setdefault(m.group(1), []).append(f.group(2))
            out["fields"].append({"name": f"{m.group(1)}.{f.group(2)}", "type": f.group(1), "unit": None, "address": f"#{f.group(3)}",
                                  "access": None, "range": None, "description": (f.group(4) or "").strip() or None,
                                  "source": at(m.start(2) + f.start())})
    for r in re.finditer(r"\brpc\s+(\w+)\s*\(\s*(?:stream\s+)?([\w.]+)\s*\)\s*returns\s*\(\s*(?:stream\s+)?([\w.]+)", text):
        service = [s.group(1) for s in services if s.start() < r.start()]
        out["operations"].append({"kind": "rpc", "name": r.group(1), "address": f"{service[-1] if service else ''}/{r.group(1)}",
                                  "access": access(r.group(1)), "description": f"{r.group(2)} -> {r.group(3)}",
                                  "params": messages.get(r.group(2).split(".")[-1], []), "source": at(r.start())})
    return out
