"""The answer of this core: what a device is and how to talk to it. Every item names the place it was read from."""

LISTS = ("kinds", "interfaces", "protocols", "endpoints", "settings", "auth", "operations", "fields")


def empty():
    return {"device": {"name": None, "vendor": None, "about": None}, **{k: [] for k in LISTS}, "topics": {}, "documents": [], "warnings": []}


def source(doc, page=None, line=None, quote=""):
    return {"document": doc, "page": page, "line": line, "quote": " ".join(quote.split())[:240]}


def _key(kind, item):
    if kind == "endpoints":
        return item.get("host"), item.get("port")
    if kind == "settings":
        return item["name"], item["value"]
    if kind == "operations":
        return item["kind"], (item.get("address") or item["name"]).lower(), item["name"].lower()
    if kind == "fields":
        return item["name"].lower(), (item.get("address") or "").lower()
    return item["name"]


def merge(profiles):
    """Several documents about one device become one profile; the first place that says something is kept."""
    out = empty()
    for p in profiles:
        for k, v in p["device"].items():
            out["device"][k] = out["device"][k] or v
        for kind in LISTS:
            known = {_key(kind, i): i for i in out[kind]}
            for item in p[kind]:
                same = known.get(_key(kind, item))
                if same is None:
                    known[_key(kind, item)] = item
                    out[kind].append(item)
                else:
                    if "mentions" in item:
                        same["mentions"] += item["mentions"]
                    for k, v in item.items():
                        if same.get(k) in (None, "", []):
                            same[k] = v
        for k, v in p["topics"].items():
            out["topics"].setdefault(k, v)
        out["documents"] += p["documents"]
        out["warnings"] += p["warnings"]
    for kind in ("kinds", "protocols", "interfaces"):
        out[kind].sort(key=lambda i: (not i.get("defined"), -i["mentions"]))
    return out
