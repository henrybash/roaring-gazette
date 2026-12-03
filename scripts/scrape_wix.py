#!/usr/bin/env python3
"""
Migrate The Roaring Gazette's Wix blog into Astro content files.

What it does
  1. Reads the Wix blog sitemap to find every published post.
  2. Crawls the 16 Wix category pages to learn each post's category.
  3. Downloads each post, converts its body to Markdown, and writes
     src/content/articles/<slug>.md with frontmatter matching src/content.config.ts.
  4. Downloads cover and inline images to public/images/articles/<slug>/.

Usage (from the repository root)
  pip install requests beautifulsoup4
  python scripts/scrape_wix.py               # migrate everything, skip files that already exist
  python scripts/scrape_wix.py --limit 5     # try a few posts first
  python scripts/scrape_wix.py --force       # overwrite existing Markdown files
  python scripts/scrape_wix.py --only the-gum-by-alex-o

Raw HTML is cached in scripts/.cache/ so re-runs are fast and polite to Wix.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup, NavigableString, Tag

BASE_URL = "https://www.theroaringgazette.net"
ROOT = Path(__file__).resolve().parent.parent
ARTICLES_DIR = ROOT / "src" / "content" / "articles"
ARCHIVE_DIR = ROOT / "src" / "content" / "archive"  # older posts (scripts/archive-old.mjs)
IMAGES_DIR = ROOT / "public" / "images" / "articles"
CACHE_DIR = Path(__file__).resolve().parent / ".cache"
DEFAULT_AUTHOR = "JWMS Newspaper Club"
FALLBACK_CATEGORY = "JWMS Life"
# Posts missing from every Wix category page: guess from recurring series in the slug.
SLUG_RULES: list[tuple[str, str]] = [
    (r"sandy-comics|red-blue|blue-red|red-and-blue|comic", "Comics"),
    (r"word-search|crossword|sudoku", "Games"),
    (r"country-series", "The Country Series"),
    (r"^(an-)?interview", "Interviews"),
]


def guess_category(slug: str) -> str:
    for pattern, name in SLUG_RULES:
        if re.search(pattern, slug):
            return name
    return FALLBACK_CATEGORY
IMAGE_MAX_PX = 1600  # images are resized by Wix's CDN to keep the repo small

# Wix category slug -> official category name (must match src/lib/categories.ts)
WIX_CATEGORIES: dict[str, str] = {
    "jwms-life": "JWMS Life",
    "current-events-pop-culture": "Current Events & Pop Culture",
    "reviews": "Reviews",
    "arts": "Art & Music",
    "advice": "Advice & How-To",
    "science-technology": "Science, Technology, & Nature",
    "health-wellbeing": "Health & Wellbeing",
    "creative-writing": "Creative Writing",
    "food-recipes": "Food & Recipes",
    "opinion-op-ed-pieces": "Opinion (Op-Ed) Pieces",
    "comics": "Comics",
    "interviews": "Interviews",
    "sports": "Sports and Recreation",
    "games": "Games",
    "the-country-series": "The Country Series",
    "history": "History",
}

session = requests.Session()
session.headers["User-Agent"] = "Mozilla/5.0 (compatible; RoaringGazetteMigrator/1.0)"


# --------------------------------------------------------------------------- HTTP helpers


def fetch(url: str, *, use_cache: bool = True, delay: float = 0.4) -> str | None:
    """GET a page as text, caching it on disk. Returns None on 404."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    key = CACHE_DIR / (hashlib.sha1(url.encode()).hexdigest() + ".html")
    if use_cache and key.exists():
        return key.read_text(encoding="utf-8")
    for attempt in range(3):
        try:
            resp = session.get(url, timeout=45)
        except requests.RequestException as exc:
            print(f"    ! {url}: {exc} (retry {attempt + 1})", file=sys.stderr)
            time.sleep(2 * (attempt + 1))
            continue
        if resp.status_code == 404:
            return None
        if resp.ok:
            key.write_text(resp.text, encoding="utf-8")
            time.sleep(delay)
            return resp.text
        print(f"    ! {url}: HTTP {resp.status_code} (retry {attempt + 1})", file=sys.stderr)
        time.sleep(2 * (attempt + 1))
    return None


WIX_MEDIA_RE = re.compile(r"static\.wixstatic\.com/media/([A-Za-z0-9_~.\-]+?\.(?:png|jpe?g|gif|webp))", re.I)


def wix_media_id(url: str) -> str | None:
    m = WIX_MEDIA_RE.search(url or "")
    return m.group(1) if m else None


def download_image(src: str, slug: str) -> str | None:
    """Download an image into public/images/articles/<slug>/ and return its public URL."""
    media_id = wix_media_id(src)
    if media_id:
        ext = media_id.rsplit(".", 1)[-1].lower()
        if ext == "gif":  # keep animation: fetch the original
            url = f"https://static.wixstatic.com/media/{media_id}"
        else:  # resized + re-encoded as WebP by Wix's CDN (much smaller than the original PNGs)
            ext = "webp"
            webp_name = media_id.rsplit(".", 1)[0] + ".webp"
            url = (
                f"https://static.wixstatic.com/media/{media_id}/v1/fit/"
                f"w_{IMAGE_MAX_PX},h_{IMAGE_MAX_PX},al_c,q_80/{webp_name}"
            )
        name = re.sub(r"[^a-z0-9_-]", "-", media_id.split("~")[0].split(".")[0].lower()) + "." + ext
    else:
        url = urljoin(BASE_URL, src)
        path = urlparse(url).path
        ext = Path(path).suffix.lower() or ".jpg"
        name = hashlib.sha1(url.encode()).hexdigest()[:16] + ext

    dest_dir = IMAGES_DIR / slug
    dest = dest_dir / name
    public_url = f"/images/articles/{slug}/{name}"
    if dest.exists():
        return public_url
    try:
        resp = session.get(url, timeout=60)
        resp.raise_for_status()
    except requests.RequestException as exc:
        print(f"    ! image failed {url}: {exc}", file=sys.stderr)
        return None
    if not resp.headers.get("Content-Type", "").startswith("image/"):
        print(f"    ! not an image: {url}", file=sys.stderr)
        return None
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(resp.content)
    return public_url


# --------------------------------------------------------------------------- discovery


def list_post_urls() -> list[str]:
    xml = fetch(f"{BASE_URL}/blog-posts-sitemap.xml", use_cache=False)
    if not xml:
        sys.exit("Could not read the blog sitemap.")
    return re.findall(r"<loc>(https://[^<]+/post/[^<]+)</loc>", xml)


def build_category_map() -> dict[str, list[str]]:
    """Map post slug -> category by crawling each category listing (and its /page/N pages)."""
    mapping: dict[str, list[str]] = {}
    for wix_slug, name in WIX_CATEGORIES.items():
        seen: set[str] = set()
        page = 1
        while True:
            url = f"{BASE_URL}/home/categories/{wix_slug}" + (f"/page/{page}" if page > 1 else "")
            html = fetch(url)
            if not html:
                break
            soup = BeautifulSoup(html, "html.parser")
            found = set()
            for item in soup.select('[data-hook="post-list-item"]'):
                for a in item.find_all("a", href=True):
                    if "/post/" in a["href"]:
                        found.add(a["href"].split("/post/", 1)[1].split("?")[0].strip("/"))
            new = found - seen
            if not new:
                break
            seen |= new
            page += 1
            if page > 60:
                break
        for post_slug in seen:
            mapping.setdefault(post_slug, []).append(name)  # a post can be in several categories
        print(f"  {name:<32} {len(seen):>4} posts")
    # Wix shows its newest posts on every category page, so a post listed under more than
    # three categories is noise: keep only the first.
    return {slug: cats if len(cats) <= 3 else cats[:1] for slug, cats in mapping.items()}


# --------------------------------------------------------------------------- HTML -> Markdown


def is_bold(tag: Tag) -> bool:
    style = (tag.get("style") or "").replace(" ", "").lower()
    return tag.name in ("strong", "b") or "font-weight:700" in style or "font-weight:bold" in style


def is_italic(tag: Tag) -> bool:
    style = (tag.get("style") or "").replace(" ", "").lower()
    return tag.name in ("em", "i") or "font-style:italic" in style


MD_ESCAPE_RE = re.compile(r"([\\`*_\[\]<>])")


def wrap(text: str, marker: str) -> str:
    """Wrap inline text in a Markdown marker, keeping surrounding whitespace outside."""
    if not text.strip():
        return text
    lead = text[: len(text) - len(text.lstrip())]
    trail = text[len(text.rstrip()) :]
    return f"{lead}{marker}{text.strip()}{marker}{trail}"


class Converter:
    def __init__(self, slug: str, download: bool):
        self.slug = slug
        self.download = download
        self.images: list[str] = []

    def image(self, el: Tag) -> str:
        img = el if el.name == "img" else el.find("img")
        candidates = []
        if img is not None:
            candidates += [img.get("data-pin-media"), img.get("src"), img.get("data-src")]
            srcset = img.get("srcset") or ""
            candidates += [s.strip().split(" ")[0] for s in srcset.split(",") if s.strip()]
        for a in el.find_all("a", href=True) if el.name != "img" else []:
            candidates.append(a["href"])
        src = next((c for c in candidates if c and wix_media_id(c)), None) or next((c for c in candidates if c), None)
        if not src:
            return ""
        local = download_image(src, self.slug) if self.download else src
        if not local:
            return ""
        self.images.append(local)
        alt = (img.get("alt") if img is not None else "") or ""
        caption_el = el.find("figcaption") if el.name != "img" else None
        caption = caption_el.get_text(" ", strip=True) if caption_el else ""
        out = f"![{alt.replace(']', '')}]({local})"
        if caption:
            out += f"\n*{caption}*"
        return out

    def inline(self, node) -> str:
        if isinstance(node, NavigableString):
            return MD_ESCAPE_RE.sub(r"\\\1", str(node).replace("\xa0", " "))
        if not isinstance(node, Tag):
            return ""
        if node.name in ("script", "style", "button", "svg"):
            return ""
        if node.name == "br":
            return "  \n"
        if node.name == "img":
            return self.image(node)
        text = "".join(self.inline(c) for c in node.children)
        if node.name == "a" and node.get("href"):
            href = node["href"]
            if "/hashtags/" in href:
                return text  # Wix turns "#1", "#tips" etc. into hashtag-page links; keep just the text
            for prefix in ("/post/", "/home/"):  # links to other Gazette posts → the new article URL
                if href.startswith(BASE_URL + prefix) and href.rstrip("/") != BASE_URL + prefix.rstrip("/"):
                    href = "/articles/" + href.split(prefix, 1)[1].strip("/") + "/"
                    break
            return f"[{text.strip()}]({href})" if text.strip() else ""
        if node.name == "code":
            return f"`{node.get_text()}`"
        if node.name in ("u", "ins"):
            return text  # Markdown has no underline; keep the text
        if node.name in ("s", "del", "strike"):
            return wrap(text, "~~")
        bold, italic = is_bold(node), is_italic(node)
        if bold and italic:
            return wrap(text, "***")
        if bold:
            return wrap(text, "**")
        if italic:
            return wrap(text, "*")
        return text

    def blocks(self, node: Tag, out: list[str]) -> None:
        for child in node.children:
            if isinstance(child, NavigableString):
                if child.strip():
                    out.append(self.inline(child).strip())
                continue
            if not isinstance(child, Tag):
                continue
            name = child.name
            hook = child.get("data-hook") or ""
            if name in ("script", "style", "button", "svg", "noscript"):
                continue
            if name == "figure" or hook.startswith("figure-") or hook == "imageViewer":
                if child.find("img"):
                    md = self.image(child)
                    if md:
                        out.append(md)
                    continue
                if child.find("iframe"):
                    self.blocks(child, out)
                    continue
            if name == "img":
                md = self.image(child)
                if md:
                    out.append(md)
            elif name == "iframe":
                src = child.get("src") or child.get("data-src") or ""
                if src:
                    out.append(f"[Watch the embedded video]({src})" if "youtu" in src else f"[View embedded content]({src})")
            elif re.fullmatch(r"h[1-6]", name):
                text = self.inline_clean(child)
                if text:
                    level = max(2, int(name[1]))  # the page title is the only <h1>
                    out.append("#" * level + " " + text.replace("**", ""))
            elif name == "p":
                if child.find(["img", "figure", "iframe"]):
                    self.blocks(child, out)
                    continue
                text = self.inline_clean(child)
                if text:
                    out.append(text)
            elif name in ("ul", "ol"):
                items = []
                for i, li in enumerate(child.find_all("li", recursive=False), 1):
                    bullet = f"{i}." if name == "ol" else "-"
                    text = self.inline_clean(li)
                    if text:
                        items.append(f"{bullet} {text}")
                if items:
                    out.append("\n".join(items))
            elif name == "blockquote":
                inner: list[str] = []
                self.blocks(child, inner)
                if not inner:
                    t = self.inline_clean(child)
                    inner = [t] if t else []
                if inner:
                    out.append("\n>\n".join("> " + b.replace("\n", "\n> ") for b in inner))
            elif name == "hr":
                out.append("---")
            elif name == "pre":
                out.append("```\n" + child.get_text() + "\n```")
            elif name == "table":
                rows = [[c.get_text(" ", strip=True).replace("|", "\\|") for c in tr.find_all(["td", "th"])] for tr in child.find_all("tr")]
                rows = [r for r in rows if any(r)]
                if rows:
                    width = max(len(r) for r in rows)
                    rows = [r + [""] * (width - len(r)) for r in rows]
                    lines = ["| " + " | ".join(rows[0]) + " |", "|" + " --- |" * width]
                    lines += ["| " + " | ".join(r) + " |" for r in rows[1:]]
                    out.append("\n".join(lines))
            else:
                self.blocks(child, out)

    def inline_clean(self, el: Tag) -> str:
        text = "".join(self.inline(c) for c in el.children)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\*\*\s*\*\*", "", text)
        return text.strip()

    def convert(self, root: Tag) -> str:
        out: list[str] = []
        self.blocks(root, out)
        md = "\n\n".join(b for b in out if b.strip())
        return re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"


# --------------------------------------------------------------------------- post parsing


@dataclass
class Post:
    slug: str
    title: str
    author: str
    pub_date: str
    categories: list[str]
    cover: str | None
    excerpt: str
    body: str


BYLINE_RE = re.compile(r"^(?P<title>.+?)[,:\-–—]?\s+(?:written\s+)?by\s+(?P<author>[^,]+?(?:,\s*[^,]+?)*)\.?\s*$", re.I)


def split_byline(raw_title: str) -> tuple[str, str]:
    title = re.sub(r"\s+", " ", raw_title).strip()
    m = BYLINE_RE.match(title)
    if m and len(m.group("author")) <= 80:
        author = m.group("author").strip().rstrip(".")
        if author.endswith(" "):
            author = author.strip()
        # Keep trailing initials' period (e.g. "Alex O.")
        if re.search(r"\b[A-Z]$", author):
            author += "."
        return m.group("title").strip().rstrip(",:-–—").strip(), author
    return title, DEFAULT_AUTHOR


def meta(soup: BeautifulSoup, key: str) -> str:
    tag = soup.find("meta", attrs={"property": key}) or soup.find("meta", attrs={"name": key})
    return (tag.get("content") or "").strip() if tag else ""


def make_excerpt(desc: str, body_md: str) -> str:
    """Build the excerpt from the converted body, paragraph by paragraph.

    Wix's og:description glues headings onto the next paragraph ("INTRODUCTIONMinecraft…"),
    so it is only a fallback.
    """
    paragraphs: list[str] = []
    for block in body_md.split("\n\n"):
        block = block.strip()
        if not block or block.startswith(("#", "![", "|", "---", "```", "*![")):
            continue
        plain = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", block)
        plain = re.sub(r"\\(.)", r"\1", re.sub(r"[>*_`~]", "", plain))
        plain = " ".join(plain.split())
        # Skip short all-caps section labels like "INTRODUCTION"
        if not paragraphs and (len(plain) < 25 or plain.isupper()):
            continue
        paragraphs.append(plain)
        if sum(len(p) for p in paragraphs) > 220:
            break
    text = " ".join(paragraphs) or desc
    text = " ".join(text.split())
    if len(text) > 220:
        text = text[:217].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return text


def parse_post(url: str, category_map: dict[str, list[str]], download: bool) -> Post | None:
    html = fetch(url)
    if not html:
        print(f"  ! could not fetch {url}", file=sys.stderr)
        return None
    soup = BeautifulSoup(html, "html.parser")
    slug = url.rstrip("/").rsplit("/post/", 1)[1]

    title_el = soup.find(attrs={"data-hook": "post-title"})
    raw_title = title_el.get_text(" ", strip=True) if title_el else meta(soup, "og:title")
    title, author = split_byline(raw_title)

    pub = meta(soup, "article:published_time")
    if not pub:
        for sc in soup.find_all("script", type="application/ld+json"):
            try:
                pub = json.loads(sc.string or "{}").get("datePublished", "")
            except json.JSONDecodeError:
                pass
            if pub:
                break
    pub_date = (pub or "1970-01-01")[:10]

    body_el = soup.select_one('[data-hook="post-description"] [data-id="content-viewer"]') or soup.find(
        attrs={"data-hook": "post-description"}
    )
    conv = Converter(slug, download)
    body = conv.convert(body_el) if body_el else ""

    og_image = meta(soup, "og:image")
    cover = None
    if og_image:
        cover = download_image(og_image, slug) if download else og_image
    # If the cover is also the first inline image, drop the duplicate from the body.
    if cover and conv.images and conv.images[0] == cover:
        body = re.sub(r"^!\[[^\]]*\]\(" + re.escape(cover) + r"\)\n(\*[^\n]*\*\n)?\n?", "", body, count=1)

    desc = meta(soup, "og:description") or meta(soup, "description")
    categories = category_map.get(slug) or [guess_category(slug)]
    return Post(slug, title, author, pub_date, categories, cover, make_excerpt(desc, body), body)


def yaml_str(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)  # JSON strings are valid YAML double-quoted scalars


def write_post(post: Post) -> Path:
    ARTICLES_DIR.mkdir(parents=True, exist_ok=True)
    lines = [
        "---",
        f"title: {yaml_str(post.title)}",
        f"author: {yaml_str(post.author)}",
        f"pubDate: {post.pub_date}",
        f"category: {json.dumps(post.categories, ensure_ascii=False)}",  # list; the first is the main one
    ]
    if post.cover:
        lines.append(f"coverImage: {yaml_str(post.cover)}")
    lines += [f"excerpt: {yaml_str(post.excerpt)}", "draft: false", "---", "", post.body]
    archived = ARCHIVE_DIR / f"{post.slug}.md"
    path = archived if archived.exists() else ARTICLES_DIR / f"{post.slug}.md"
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return path


# --------------------------------------------------------------------------- main


def main() -> None:
    # Windows consoles default to cp1252; slugs and titles can contain characters like "ć".
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limit", type=int, default=0, help="only migrate the first N posts")
    ap.add_argument("--only", nargs="*", default=[], help="only migrate these post slugs")
    ap.add_argument("--force", action="store_true", help="overwrite existing Markdown files")
    ap.add_argument("--no-images", action="store_true", help="link to Wix-hosted images instead of downloading")
    args = ap.parse_args()

    print("Reading sitemap…")
    urls = list_post_urls()
    print(f"  {len(urls)} posts listed")
    if args.only:
        urls = [u for u in urls if u.rstrip("/").rsplit("/", 1)[1] in set(args.only)]
    if args.limit:
        urls = urls[: args.limit]

    print("Mapping categories…")
    category_map = build_category_map()

    written = skipped = failed = 0
    uncategorized: list[str] = []
    for i, url in enumerate(urls, 1):
        slug = url.rstrip("/").rsplit("/post/", 1)[1]
        if ((ARTICLES_DIR / f"{slug}.md").exists() or (ARCHIVE_DIR / f"{slug}.md").exists()) and not args.force:
            skipped += 1
            continue
        print(f"[{i}/{len(urls)}] {slug}")
        try:
            post = parse_post(url, category_map, download=not args.no_images)
        except Exception as exc:  # keep going; report at the end
            print(f"  ! failed: {exc}", file=sys.stderr)
            post = None
        if not post:
            failed += 1
            continue
        if slug not in category_map:
            uncategorized.append(slug)
        write_post(post)
        written += 1

    print(f"\nDone: {written} written, {skipped} skipped (already exist), {failed} failed.")
    if uncategorized:
        print(f"{len(uncategorized)} posts were not found on any category page and were filed under "
              f"'{FALLBACK_CATEGORY}'. Review them in the /admin editor:")
        for s in uncategorized:
            print(f"  - {s}")


if __name__ == "__main__":
    main()
