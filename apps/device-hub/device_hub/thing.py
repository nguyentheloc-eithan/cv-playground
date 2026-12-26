"""Export as a W3C Thing Description 1.1, the common format for describing how a device is reached.

It is a DRAFT: only what the documents say is filled in, and every item keeps the page it came from.
"""
import re

SECURITY = {"none": {"scheme": "nosec"}, "basic": {"scheme": "basic", "in": "header"}, "digest": {"scheme": "digest"}, "password": {"scheme": "basic"},
            "bearer": {"scheme": "bearer"}, "api_key": {"scheme": "apikey"}, "oauth2": {"scheme": "oauth2", "flow": "code"}, "certificate": {"scheme": "auto"}}
SCHEMES = {"http": "http", "mqtt": "mqtt", "modbus_tcp": "modbus+tcp", "websocket": "ws", "coap": "coap", "rtsp": "rtsp"}
TYPES = ((r"bool", "boolean"), (r"u?int|word|short|long|[us](?:8|16|32|64)$|byte|bcd|hex", "integer"), (r"float|double|ieee", "number"), (r"str|char|ascii|enum", "string"))


def _key(name, used):
    key = re.sub(r"\W+", "_", name).strip("_") or "item"
    unique, n = key, 2
    while unique in used:
        unique, n = f"{key}_{n}", n + 1
    return unique


def _where(source):
    place = f", page {source['page']}" if source.get("page") else f", line {source['line']}" if source.get("line") else ""
    return f"{source['document']}{place}"


def describe(project, result, profile):
    protocol, form = result["protocol"], project["form"]
    end = next((e for e in profile["endpoints"] if e["port"]), None) or (profile["endpoints"] or [{}])[0]
    host, port = form.get("host") or end.get("host"), form.get("port") or end.get("port")
    names = [a["name"] for a in profile["auth"] if a["name"] in SECURITY]
    # "auto" is the standard's own word for "not described here"
    definitions = {f"{n}_sc": SECURITY[n] for n in names} or {"unknown_sc": {"scheme": "auto"}}
    thing = {
        "@context": ["https://www.w3.org/2022/wot/td/v1.1", {"hub": "urn:device-hub:"}], "@type": "Thing", "id": f"urn:device-hub:{project['id']}", "title": result["name"] or project["name"],
        "description": "Draft made from documents. An engineer must check every item against the page named in hub:source before it is used.",
        "securityDefinitions": definitions, "security": [next(iter(definitions))], "properties": {}, "actions": {},
    }
    if protocol in SCHEMES and host:
        thing["base"] = f"{SCHEMES[protocol]}://{host}{f':{port}' if port else ''}"

    def form_for(address, op, method=None):
        out = {"op": op, "href": str(address or "").strip() or "/", "hub:protocol": protocol or "unknown"}
        if method:
            out["htv:methodName"] = method
        return [out]

    fields = []
    for f in profile["fields"]:
        if not f.get("address"):                                           # known, but not how to reach it: listed without an address
            fields.append({k: f[k] for k in ("name", "type", "unit", "range", "description") if f.get(k)} | {"source": _where(f["source"])})
            continue
        item = {"title": f["name"], **({"readOnly": True} if f.get("access") == "read" else {}), "hub:source": _where(f["source"])}
        kind = next((t for pattern, t in TYPES if re.search(pattern, f.get("type") or "", re.I)), None)
        item.update({k: v for k, v in (("type", kind), ("unit", f.get("unit")), ("description", f.get("description")), ("hub:type", f.get("type"))) if v})
        item["forms"] = form_for(f.get("address"), ["readproperty", "writeproperty"] if f.get("access") == "write" else "readproperty")
        thing["properties"][_key(f["name"], thing["properties"])] = item
    for o in profile["operations"]:
        method = re.match(r"(GET|POST|PUT|PATCH|DELETE)\s+(.*)", o.get("address") or o["name"])
        item = {"title": o["name"], "hub:source": _where(o["source"]), **({"description": o["description"]} if o.get("description") else {})}
        address = method.group(2) if method else o.get("address") or o["name"]
        if o.get("access") == "read":
            item.update(readOnly=True, forms=form_for(address, "readproperty", method and method.group(1)))
            thing["properties"][_key(o["name"], thing["properties"])] = item
        else:
            item["forms"] = form_for(address, "invokeaction", method and method.group(1))
            thing["actions"][_key(o["name"], thing["actions"])] = item
    if fields:
        thing["hub:dataFields"] = fields
    return thing
