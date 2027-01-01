#!/usr/bin/env python3
"""Verifica automatica del sito costruito (Hugo + Congo) prima del deploy su GitHub Pages.

Uso, dalla radice del repo:

    hugo --minify --gc --cleanDestinationDir --panicOnWarning
    python3 scripts/verifica-sito.py [cartella]

La cartella di default e' `public`. Esce 0 se tutti i controlli bloccanti passano, 1 altrimenti.
ERRORE = il deploy non deve partire. AVVISO = da guardare, non blocca. INFO = misure.
Solo libreria standard di Python 3: gira sul runner di GitHub senza installare nulla.
"""

from __future__ import annotations

import gzip
import json
import posixpath
import re
import struct
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config" / "_default"
TEXT_EXT = {".html", ".css", ".js", ".json", ".xml", ".txt", ".webmanifest"}
# Firme che non devono comparire in nessun file di testo del build.
# "analytics" da solo no: la pagina privacy lo nomina nel testo.
FORBIDDEN = [
    "fonts.googleapis.com",
    "fonts.gstatic.com",
    "googletagmanager.com",
    "google-analytics.com",
    "googlesyndication.com",
    "gtag/js",
    "set-cookie",
    "livereload",
    "localhost",
    "127.0.0.1",
]
HOME_GZIP_BAND = (4.0, 10.0)  # kB, banda Congo concordata


def toml_str(path: Path, key: str) -> str:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return ""
    m = re.search(r"^\s*" + re.escape(key) + r'\s*=\s*"([^"]*)"', text, re.M)
    return m.group(1) if m else ""


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lang = None
        self.title = ""
        self.meta: list[tuple[str, str]] = []
        self.canonical = None
        self.links: list[tuple[str, str]] = []  # (kind, value): 'page' a[href], 'asset' tutto il resto
        self.imgs: list[dict[str, str]] = []
        self.ids: set[str] = set()
        self.headings: list[int] = []
        self.ld: list[str] = []
        self._capture = None
        self._buf = ""

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang")
        if "id" in a:
            self.ids.add(a["id"])
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.headings.append(int(tag[1]))
        if tag == "title":
            self._capture, self._buf = "title", ""
        elif tag == "script":
            if a.get("type") == "application/ld+json":
                self._capture, self._buf = "ld", ""
            elif a.get("src"):
                self.links.append(("asset", a["src"]))
        elif tag == "meta":
            key = (a.get("name") or a.get("property") or "").lower()
            if key:
                self.meta.append((key, a.get("content", "")))
        elif tag == "link":
            if a.get("href"):
                self.links.append(("asset", a["href"]))
                if a.get("rel", "").lower() == "canonical":
                    self.canonical = a["href"]
        elif tag == "a":
            if a.get("href"):
                self.links.append(("page", a["href"]))
        elif tag == "img":
            self.imgs.append(a)
            if a.get("src"):
                self.links.append(("asset", a["src"]))
            for u in srcset_urls(a.get("srcset", "")):
                self.links.append(("asset", u))
        elif tag in ("source", "iframe", "embed", "audio", "video", "track"):
            v = a.get("src") or a.get("poster") or ""
            if v:
                self.links.append(("asset", v))
            for u in srcset_urls(a.get("srcset", "")):
                self.links.append(("asset", u))

    def handle_data(self, data):
        if self._capture:
            self._buf += data

    def handle_endtag(self, tag):
        if tag == "title" and self._capture == "title":
            self.title = self._buf.strip()
            self._capture = None
        elif tag == "script" and self._capture == "ld":
            self.ld.append(self._buf.strip())
            self._capture = None

    def meta_values(self, key: str) -> list[str]:
        return [c for k, c in self.meta if k == key]

    def meta_first(self, key: str) -> str:
        vals = self.meta_values(key)
        return vals[0] if vals else ""

    def is_noindex(self) -> bool:
        return any("noindex" in c.lower() for c in self.meta_values("robots"))


def srcset_urls(value: str) -> list[str]:
    out = []
    for cand in value.split(","):
        parts = cand.strip().split()
        if parts:
            out.append(parts[0])
    return out


def front_matter(md: Path) -> dict[str, str]:
    try:
        text = md.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    fm: dict[str, str] = {}
    for line in text[3:end].splitlines():
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            fm[m.group(1)] = m.group(2).strip().strip("\"'")
    return fm


def png_size(path: Path) -> tuple[int, int] | None:
    try:
        b = path.read_bytes()[:24]
    except OSError:
        return None
    if len(b) < 24 or b[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", b[16:24])


def main() -> int:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "public")
    if not out.is_absolute():
        out = (Path.cwd() / out).resolve()
    errors: list[str] = []
    warnings: list[str] = []

    def err(msg: str) -> None:
        if msg not in errors:
            errors.append(msg)

    def warn(msg: str) -> None:
        if msg not in warnings:
            warnings.append(msg)

    if not out.is_dir():
        print(f"ERRORE: cartella '{out}' assente: costruisci il sito prima (hugo --minify --gc ...)")
        return 1

    base = toml_str(CONFIG / "hugo.toml", "baseURL")
    robots_param = toml_str(CONFIG / "params.toml", "robots")
    locale = ""
    for lang_file in sorted(CONFIG.glob("languages.*.toml")):
        locale = toml_str(lang_file, "locale") or locale
    if not base:
        err("config/_default/hugo.toml: baseURL mancante")
    bu = urlparse(base)
    base_origin = f"{bu.scheme}://{bu.netloc}" if bu.netloc else ""
    closed_mode = "noindex" in robots_param.lower()

    # --- 1. Build: file essenziali, file di sistema, public/ fuori da git ---
    for name in ("index.html", "404.html", "sitemap.xml", "robots.txt"):
        if not (out / name).is_file():
            err(f"{name}: file essenziale mancante nel build")
    for f in out.rglob("*"):
        if f.name in (".DS_Store", "Thumbs.db"):
            err(f"{f.relative_to(out).as_posix()}: file di sistema nel build")
    try:
        r = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files", "--", "public"],
            capture_output=True, text=True, timeout=20,
        )
        if r.returncode == 0 and r.stdout.strip():
            err("public/: file tracciati in git (deve restare fuori dal repo)")
    except Exception:
        pass

    # --- Lettura di tutte le pagine HTML ---
    pages: dict[str, Page] = {}
    raw_html: dict[str, str] = {}
    alias_pages: set[str] = set()
    for f in sorted(out.rglob("*.html")):
        rel = f.relative_to(out).as_posix()
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            err(f"{rel}: non leggibile")
            continue
        # Le pagine di alias di Hugo (ex URL di una pagina spostata) sono solo un redirect:
        # niente description, h1 o meta social. Non sono pagine del sito e non si controllano.
        if re.search(r"http-equiv\s*=\s*[\"']?refresh", text, re.I):
            alias_pages.add(rel)
            continue
        p = Page()
        p.feed(text)
        pages[rel] = p
        raw_html[rel] = text

    # --- Contenuto: ogni pagina con front matter non draft ha il suo index.html ---
    content_pages: dict[str, dict[str, str]] = {}
    drafts: list[str] = []
    content = ROOT / "content"
    if content.is_dir():
        for md in sorted(content.rglob("*.md")):
            fm = front_matter(md)
            relmd = md.relative_to(content).as_posix()
            if fm.get("draft", "").lower() == "true":
                drafts.append(relmd)
                continue
            url = fm.get("url", "")
            if url.startswith("/"):
                u = url.strip("/")
                out_rel = f"{u}/index.html" if u else "index.html"
            elif md.name == "_index.md":
                d = md.relative_to(content).parent.as_posix()
                out_rel = "index.html" if d == "." else f"{d}/index.html"
            else:
                stem = fm.get("slug") or md.stem
                d = md.relative_to(content).parent.as_posix()
                out_rel = f"{d}/{stem}/index.html" if d != "." else f"{stem}/index.html"
            content_pages[out_rel] = fm
            if not (out / out_rel).is_file():
                err(f"content/{relmd}: manca {out_rel} nel build")
    for d in drafts:
        warn(f"content/{d}: draft (non pubblicato)")

    # --- 2. Link interni, asset referenziati, ancore ---
    def resolve(page_rel: str, raw: str):
        """-> ('external'|'skip'|'missing'|'ok', target_rel, fragment)"""
        raw = raw.strip()
        if not raw:
            return ("skip", None, None)
        u = urlparse(raw)
        if u.scheme in ("mailto", "tel", "data", "javascript"):
            return ("skip", None, None)
        if u.scheme in ("http", "https"):
            if not u.netloc or u.netloc != bu.netloc:
                return ("external", None, None)
            path = u.path or "/"
        elif raw.startswith("//"):
            if urlparse("https:" + raw).netloc != bu.netloc:
                return ("external", None, None)
            path = urlparse("https:" + raw).path or "/"
        else:
            path = u.path
        if path == "":
            target = page_rel
        else:
            if path.startswith("/"):
                joined = path.lstrip("/")
            else:
                joined = posixpath.join(posixpath.dirname(page_rel), path)
            joined = posixpath.normpath(joined)
            if joined in (".", "/"):
                joined = ""
            cand = out / joined
            if cand.is_dir():
                target = (joined + "/index.html").lstrip("/")
            elif cand.is_file():
                target = joined
            else:
                return ("missing", None, None)
        if not (out / target).is_file():
            return ("missing", None, None)
        return ("ok", target, u.fragment or None)

    internal_links = 0
    for rel, p in pages.items():
        for kind, value in p.links:
            status, target, frag = resolve(rel, value)
            if status == "external":
                if kind == "asset":
                    err(f"{rel}: asset da un altro host: {value}")
                continue
            if status == "skip":
                continue
            if status == "missing":
                what = "link interno rotto" if kind == "page" else "asset mancante"
                err(f"{rel}: {what}: {value}")
                continue
            internal_links += 1
            if frag and target in pages and frag not in pages[target].ids:
                err(f"{rel}: ancora mancante: {value}")

    # --- Sitemap: loc esistenti, nessuna pagina noindex ---
    smap = out / "sitemap.xml"
    if smap.is_file():
        locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", smap.read_text(encoding="utf-8", errors="replace"))
        if not locs:
            err("sitemap.xml: nessun <loc>")
        for loc in locs:
            u = urlparse(loc)
            if u.netloc and u.netloc != bu.netloc:
                err(f"sitemap.xml: loc su un altro host: {loc}")
                continue
            joined = u.path.lstrip("/")
            cand = out / joined
            target = (joined.rstrip("/") + "/index.html").lstrip("/") if (joined == "" or cand.is_dir()) else joined
            if not (out / target).is_file():
                err(f"sitemap.xml: loc senza file nel build: {loc}")
                continue
            tp = pages.get(target)
            # In stato chiuso (pre-lancio) tutte le pagine sono noindex per params.toml:
            # la regola vale solo a sito aperto, per le pagine noindex dichiarate nel front matter.
            if tp and tp.is_noindex() and not closed_mode:
                err(f"sitemap.xml: pagina noindex in sitemap: {loc}")

    # --- 3. Testa SEO (404.html escluso: e' una pagina di servizio) ---
    title_seen: dict[str, list[str]] = {}
    desc_seen: dict[str, list[str]] = {}
    og_image_target: str | None = None
    for rel, p in pages.items():
        if rel == "404.html":
            continue
        if p.lang != locale:
            err(f"{rel}: lang={p.lang!r}, atteso {locale!r}")
        if not p.title:
            err(f"{rel}: <title> vuoto")
        title_seen.setdefault(p.title, []).append(rel)
        desc = p.meta_first("description").strip()
        noidx = p.is_noindex()
        if not desc:
            if noidx:
                warn(f"{rel}: description vuota (pagina noindex)")
            else:
                err(f"{rel}: description mancante")
        else:
            desc_seen.setdefault(desc, []).append(rel)
        # canonical
        expected_canon = base.rstrip("/") + "/" + (rel[: -len("index.html")] if rel.endswith("index.html") else rel)
        if not p.canonical:
            err(f"{rel}: canonical mancante")
        elif p.canonical != expected_canon:
            err(f"{rel}: canonical {p.canonical} diverso da {expected_canon}")
        # Open Graph
        for key in ("og:title", "og:description", "og:image", "twitter:image"):
            val = p.meta_first(key).strip()
            if not val:
                if key == "og:description" and noidx and not desc:
                    warn(f"{rel}: og:description vuota (pagina noindex)")
                else:
                    err(f"{rel}: {key} mancante")
        ogimg = p.meta_first("og:image").strip()
        if ogimg:
            status, target, _ = resolve(rel, ogimg)
            if status != "ok":
                err(f"{rel}: og:image non risolve nel build: {ogimg}")
            else:
                og_image_target = og_image_target or target
        # Gerarchia
        if p.headings.count(1) != 1:
            err(f"{rel}: {p.headings.count(1)} tag h1 (atteso 1)")
        for a, b in zip(p.headings, p.headings[1:]):
            if b > a + 1:
                err(f"{rel}: salto di titolo h{a} -> h{b}")
                break
        # Dati strutturati
        for block in p.ld:
            try:
                data = json.loads(block)
            except Exception as e:
                err(f"{rel}: JSON-LD non valido: {e}")
                continue
            objs = data if isinstance(data, list) else [data]
            for obj in objs:
                if not isinstance(obj, dict) or "@context" not in obj or "@type" not in obj:
                    err(f"{rel}: JSON-LD senza @context o @type")
    for t, rels in title_seen.items():
        if len(rels) > 1:
            err(f"title duplicato ({t[:60]!r}): {', '.join(rels)}")
    for d, rels in desc_seen.items():
        if len(rels) > 1:
            err(f"description duplicata: {', '.join(rels)}")
    if og_image_target:
        og_file = out / og_image_target
        size = png_size(og_file)
        if size is None:
            err(f"{og_image_target}: og:image non e' un PNG leggibile")
        elif size != (1200, 630):
            err(f"{og_image_target}: og:image {size[0]}x{size[1]}, atteso 1200x630")
        elif not (ROOT / "static" / og_image_target).is_file():
            err(f"static/{og_image_target}: og:image non e' in static/")

    # --- 4. Stato pre-lancio coerente: params.toml, robots.txt, meta di ogni pagina ---
    src_robots = ROOT / "layouts" / "robots.txt"
    src_txt = src_robots.read_text(encoding="utf-8", errors="replace") if src_robots.is_file() else ""
    built_robots_path = out / "robots.txt"
    built_txt = built_robots_path.read_text(encoding="utf-8", errors="replace") if built_robots_path.is_file() else ""
    lines = lambda t: [ln.strip() for ln in t.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    src_lines, built_lines = lines(src_txt), lines(built_txt)
    allowed_noindex: set[str] = {rel for rel, fm in content_pages.items() if "noindex" in fm.get("robots", "").lower()}
    if closed_mode:
        if "Disallow: /" not in src_lines:
            err("layouts/robots.txt: manca 'Disallow: /' mentre params.toml e' in noindex")
        if "Disallow: /" not in built_lines:
            err("public/robots.txt: manca 'Disallow: /' mentre params.toml e' in noindex")
        for rel, p in pages.items():
            if not p.is_noindex():
                err(f"{rel}: manca noindex mentre params.toml e' in noindex")
    else:
        if "Disallow: /" in src_lines:
            err("layouts/robots.txt: c'e' ancora 'Disallow: /' mentre params.toml e' aperto")
        if "Disallow: /" in built_lines:
            err("public/robots.txt: c'e' ancora 'Disallow: /' mentre params.toml e' aperto")
        if f"Sitemap: {base}sitemap.xml" not in built_lines:
            err("public/robots.txt: manca la riga Sitemap sul dominio")
        for rel, p in pages.items():
            if p.is_noindex() and rel not in allowed_noindex:
                err(f"{rel}: noindex senza essere dichiarata nel front matter")

    # --- 5. Privacy, asset, voce ---
    for f in out.rglob("*"):
        if not f.is_file() or f.suffix.lower() not in TEXT_EXT:
            continue
        rel = f.relative_to(out).as_posix()
        try:
            text = f.read_text(encoding="utf-8", errors="ignore").lower()
        except OSError:
            continue
        for sig in FORBIDDEN:
            if sig in text:
                err(f"{rel}: contiene '{sig}'")
    for rel, p in pages.items():
        for attrs in p.imgs:
            if "alt" not in attrs:
                err(f"{rel}: <img> senza alt: {attrs.get('src', '?')}")
            if not attrs.get("width") or not attrs.get("height"):
                err(f"{rel}: <img> senza width/height: {attrs.get('src', '?')}")
        if "—" in raw_html.get(rel, ""):
            err(f"{rel}: em dash nel testo")
        if re.search(r"<\s*(strong|b)[\s>]", raw_html.get(rel, ""), re.I):
            err(f"{rel}: grassetto (<strong>/<b>) nel testo")

    # --- Misure (INFO) ---
    home = out / "index.html"
    if home.is_file():
        gz = len(gzip.compress(home.read_bytes(), 9)) / 1024
        print(f"INFO: home gzip {gz:.1f} kB (banda {HOME_GZIP_BAND[0]:.0f}-{HOME_GZIP_BAND[1]:.0f} kB)")
        if not (HOME_GZIP_BAND[0] <= gz <= HOME_GZIP_BAND[1]):
            warn(f"home gzip {gz:.1f} kB fuori dalla banda {HOME_GZIP_BAND[0]:.0f}-{HOME_GZIP_BAND[1]:.0f} kB")
    all_files = [f for f in out.rglob("*") if f.is_file()]
    total = sum(f.stat().st_size for f in all_files)
    biggest = max(all_files, key=lambda f: f.stat().st_size) if all_files else None
    if biggest:
        print(f"INFO: build {total / 1024 / 1024:.1f} MB in {len(all_files)} file; piu' pesante: "
              f"{biggest.relative_to(out).as_posix()} {biggest.stat().st_size / 1024:.0f} kB")
    print(f"INFO: {len(pages)} pagine HTML, {len(alias_pages)} alias, {internal_links} link/asset interni, "
          f"{len(drafts)} draft, stato {'chiuso (noindex)' if closed_mode else 'aperto'}")

    for w in warnings:
        print(f"AVVISO: {w}")
    for e in errors:
        print(f"ERRORE: {e}")
    print(f"ESITO: {len(errors)} errori, {len(warnings)} avvisi — {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}"
          f" ({base})")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
