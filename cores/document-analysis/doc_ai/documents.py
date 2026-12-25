"""Opens a document and returns its pages: text, tables and where they are. Nothing here understands the content."""
import csv
import io
import re
import shutil
import subprocess
import zipfile
from dataclasses import dataclass, field
from html import unescape
from html.parser import HTMLParser
from xml.etree import ElementTree

import openpyxl
import pymupdf

MAX_UNPACKED = 200 * 1024 * 1024


class DocumentError(Exception):
    """The file cannot be read. The message is for people, the code is for programs."""

    def __init__(self, message, code):
        super().__init__(message)
        self.code, self.document = code, None


@dataclass
class Table:
    rows: list          # lists of strings
    line: int = 1       # where it starts, for text formats
    before: str = ""    # the text just above it: often says what the table is


@dataclass
class Page:
    number: int | None  # None for formats without pages
    text: str
    tables: list = field(default_factory=list)


@dataclass
class Document:
    name: str
    format: str
    pages: list
    title: str = ""
    scanned: list = field(default_factory=list)      # pages that are pictures
    unread: list = field(default_factory=list)       # of those, pages nobody could read

    @property
    def text(self):
        return "\n".join(p.text for p in self.pages)


def open_document(name, data, max_pages=600):
    kind = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if not data:
        raise DocumentError("The file is empty.", "empty")
    try:
        if kind == "pdf" or data[:5] == b"%PDF-":
            return _pdf(name, data, max_pages)
        if kind == "docx":
            return _docx(name, data)
        if kind in ("xlsx", "xlsm"):
            return _xlsx(name, data)
    except DocumentError:
        raise
    except Exception as e:                           # a broken file must not stop the service
        raise DocumentError(f"The file is damaged or is not a real .{kind} file.", "damaged") from e
    if b"\0" in data[:4096] and not data.startswith((b"\xff\xfe", b"\xfe\xff")):
        raise DocumentError("This kind of file is not supported. Use PDF, Word, Excel or a text file.", "unsupported")
    text = _decode(data)
    if kind in ("html", "htm"):
        return _html(name, text)
    if kind in ("csv", "tsv"):
        rows = [[c.strip() for c in r] for r in csv.reader(io.StringIO(text), delimiter="\t" if kind == "tsv" else ",")]
        return Document(name, kind, [Page(None, text, [Table(rows)])])
    title = re.search(r"\A---\n(?:.*\n){0,20}?title:\s*(.+)", text) or re.search(r"^#\s+(.+)", text, re.M) if kind in ("md", "markdown") else None
    return Document(name, kind or "txt", [Page(None, text, _text_tables(text))], title.group(1).strip() if title else "")


def _decode(data):
    for encoding in ("utf-16",) if data.startswith((b"\xff\xfe", b"\xfe\xff")) else ("utf-8-sig", "gb18030", "latin-1"):
        try:
            return data.decode(encoding).replace("\r\n", "\n")
        except UnicodeDecodeError:
            continue
    raise DocumentError("The text encoding is not known. Save the file as UTF-8.", "encoding")


def _clean(cell):
    return re.sub(r"[ \t]+", " ", str(cell if cell is not None else "")).strip()


def _pdf(name, data, max_pages):
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        if pdf.needs_pass:
            raise DocumentError("The PDF is locked with a password. Remove the password first.", "locked")
        if len(pdf) > max_pages:
            raise DocumentError(f"The PDF has {len(pdf)} pages; the limit is {max_pages}. Split it and keep the integration chapters.", "too_many_pages")
        out = Document(name, "pdf", [], _clean((pdf.metadata or {}).get("title")))
        for number, page in enumerate(pdf, 1):
            text = page.get_text("text", sort=True)
            if len(text.strip()) < 20 and (page.get_images() or page.get_drawings()):
                out.scanned.append(number)
                text = _ocr(page) or text
                if len(text.strip()) < 20:
                    out.unread.append(number)
            tables = []
            found = page.find_tables().tables
            for t in found:
                above = page.get_text("text", clip=(0, max(0, t.bbox[1] - 90), page.rect.width, t.bbox[1]))
                rows = [[_clean(c) for c in row] for row in t.extract()]
                if len(rows) == 1 and len(rows[0]) > 1:
                    rows += _open_rows(page, t)
                tables.append(Table(rows, before=above.strip()))
            for top, rows in _line_tables(page, found):
                tables.append(Table(rows, before=page.get_text("text", clip=(0, max(0, top - 90), page.rect.width, top)).strip()))
            out.pages.append(Page(number, text, tables))
        return out


def _rules(page):
    """Horizontal lines of a page: (left, right, height)."""
    return sorted({(round(r.x0), round(r.x1), round(r.y1)) for r in (d["rect"] for d in page.get_drawings()) if r.height < 3 and r.width > 100}, key=lambda r: r[2])


def _open_rows(page, table):
    """The rows below the heading of a table drawn with only a few horizontal lines; the finder sees just its heading."""
    x0, _, x1, top = table.bbox
    ends = [y for a, b, y in _rules(page) if abs(a - x0) < 6 and abs(b - x1) < 6 and y > top + 8]
    words = page.get_text("words")
    starts = [min((w[0] for w in words if cell and w[0] >= cell[0] - 1 and w[2] <= cell[2] + 1 and w[1] >= cell[1] - 3 and w[3] <= cell[3] + 3), default=None)
              for cell in table.rows[0].cells]
    return _between(words, x0, x1, top, min(ends), starts) if ends and None not in starts else []


def _line_tables(page, found):
    """Tables the finder misses: three lines of the same width, with the heading between the first two. Gives (top, rows)."""
    lines, words, out = _rules(page), page.get_text("words"), []
    while len(lines) >= 3:
        x0, x1, top = lines.pop(0)
        same = [y for a, b, y in lines if abs(a - x0) < 6 and abs(b - x1) < 6]
        if len(same) < 2 or same[0] - top > 45 or any(t.bbox[1] - 6 < same[0] and t.bbox[3] + 6 > top for t in found):
            continue
        heading = sorted(w for w in words if w[0] >= x0 - 3 and w[2] <= x1 + 3 and w[1] >= top - 2 and w[3] <= same[0] + 2)
        starts, right = [], None
        for w in heading:
            if right is None or w[0] - right > 9:
                starts.append(w[0])
            right = max(right or 0, w[2])
        if len(starts) < 2:
            continue
        rows = _between(words, x0, x1, top, same[0], starts) + _between(words, x0, x1, same[0], same[1], starts)
        if len(rows) > 1:
            out.append((top, rows))
        lines = [r for r in lines if r[2] > same[1]]
    return out


def _between(words, x0, x1, top, bottom, starts):
    rows, heights = [], {}
    for w in sorted((w for w in words if w[0] >= x0 - 3 and w[2] <= x1 + 3 and w[1] >= top - 2 and w[3] <= bottom + 2), key=lambda w: (w[3], w[0])):
        y = next((h for h in heights if abs(h - w[3]) < 4), w[3])
        heights.setdefault(y, []).append(w)
    for _, line in sorted(heights.items()):
        cells = [""] * len(starts)
        for w in sorted(line):
            i = max((i for i, s in enumerate(starts) if s <= w[0] + 4), default=0)
            cells[i] = f"{cells[i]} {w[4]}".strip()
        if rows and not all(cells):                                        # a cell that goes on over the next line
            rows[-1] = [a + ("" if a.endswith(("/", "_", "-")) or not b else " ") + b for a, b in zip(rows[-1], cells)]
        else:
            rows.append(cells)
    return rows


def _ocr(page):
    if not shutil.which("tesseract"):
        return ""
    picture = page.get_pixmap(dpi=200).tobytes("png")
    try:
        done = subprocess.run(["tesseract", "-", "-", "-l", "eng"], input=picture, capture_output=True, timeout=60)
    except subprocess.TimeoutExpired:
        return ""
    return done.stdout.decode("utf-8", "replace")


def _docx(name, data):
    w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if z.getinfo("word/document.xml").file_size > MAX_UNPACKED:
            raise DocumentError("The Word file is too large.", "too_big_inside")
        body = ElementTree.fromstring(z.read("word/document.xml")).find(f"{w}body")

    def words(node):
        return "".join(t.text or "" if t.tag == f"{w}t" else "\t" if t.tag == f"{w}tab" else "" for t in node.iter())

    lines, tables = [], []
    for node in body:
        if node.tag == f"{w}p":
            lines.append(words(node))
        elif node.tag == f"{w}tbl":
            rows = [["\n".join(words(p) for p in cell.iter(f"{w}p")).strip() for cell in row.iter(f"{w}tc")]
                    for row in node.iter(f"{w}tr")]
            tables.append(Table(rows, len(lines) + 1, "\n".join(lines[-3:])))
            lines += [" | ".join(c.replace("\n", " ") for c in r) for r in rows]
    return Document(name, "docx", [Page(None, "\n".join(lines), tables)], next((x.strip() for x in lines if x.strip()), ""))


def _xlsx(name, data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if sum(i.file_size for i in z.infolist()) > MAX_UNPACKED:
            raise DocumentError("The Excel file is too large.", "too_big_inside")
    book = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    lines, tables = [], []
    for sheet in book.worksheets:
        lines.append(f"## {sheet.title}")
        rows = [[_clean(c) for c in r] for r in sheet.iter_rows(values_only=True)]
        rows = [r for r in rows if any(r)]
        tables.append(Table(rows, len(lines) + 1, sheet.title))
        lines += [" | ".join(r) for r in rows]
    return Document(name, "xlsx", [Page(None, "\n".join(lines), tables)])


def _text_tables(text):
    """Tables of Markdown (with or without outer bars) and the list-table of reStructuredText."""
    tables, rows, start, lines = [], [], 0, text.split("\n")
    rule = re.compile(r"\s*\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)+\|?\s*")
    for i, line in enumerate([*lines, ""], 1):
        bare = i < len(lines) and "|" in line and rule.fullmatch(lines[i])
        if line.count("|") > 1 and line.lstrip().startswith("|") or rows and "|" in line or bare:
            plain = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", line)
            cells = [c.strip().strip("`*") for c in re.split(r"(?<!\\)\|", plain.strip().removesuffix("|"))]
            if not rows:
                start, outer = i, "|" in (plain.lstrip()[:1], lines[i].lstrip()[:1] if i < len(lines) else "")       # does every row begin with a bar?
            if outer and plain.lstrip().startswith("|"):
                cells = cells[1:]
            if not all(re.fullmatch(r":?-+:?|", c) for c in cells):
                rows.append(cells)
        elif rows:
            tables.append(Table(rows, start, "\n".join(lines[max(0, start - 4):start - 1])))
            rows = []
    for m in re.finditer(r"^\.\. list-table::.*\n((?:[ \t]+.*\n|\n)+)", text, re.M):
        start = text.count("\n", 0, m.start()) + 1
        for line in m.group(1).split("\n"):
            cell = re.match(r"\s+(\* )?\s*- ?(.*)", line)
            if cell and cell.group(1):
                rows.append([])
            if cell and rows:
                rows[-1].append(cell.group(2).strip().strip("`*"))
        tables.append(Table(rows, start, ""))
        rows = []
    return tables


class _Html(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lines, self.tables, self.row, self.cell, self.skip = [""], [], None, None, 0
        self.lists = []                                                    # for each open list: is it a menu?

    def handle_starttag(self, tag, attrs):
        if tag == "ul":
            self.lists.append(bool(re.search(r"nav|menu", dict(attrs).get("class") or "", re.I)))
            self.skip += self.lists[-1]
        if tag in ("script", "style", "nav"):                              # a menu names every other product of the maker
            self.skip += 1
        elif tag == "table":
            self.tables.append(Table([], len(self.lines), "\n".join(self.lines[-4:])))
        elif tag == "tr":
            self.row = []
        elif tag in ("td", "th"):
            self.cell = ""
        elif tag in ("p", "br", "div", "li", "h1", "h2", "h3", "h4", "pre") and self.cell is None:
            self.lines.append("")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "nav") or tag == "ul" and self.lists and self.lists.pop():
            self.skip = max(0, self.skip - 1)
        elif tag in ("td", "th") and self.cell is not None:
            if self.row is not None:
                self.row.append(_clean(self.cell))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if self.tables and self.row:
                self.tables[-1].rows.append(self.row)
                self.lines.append(" | ".join(self.row))
            self.row = None

    def handle_data(self, data):
        if self.skip:
            return
        if self.cell is not None:
            self.cell += data
        else:
            first, *rest = data.split("\n")
            self.lines[-1] += first
            self.lines += rest


def _html(name, text):
    parser = _Html()
    parser.feed(text)
    title = re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S)
    return Document(name, "html", [Page(None, "\n".join(parser.lines), parser.tables)], _clean(unescape(title.group(1))) if title else "")
