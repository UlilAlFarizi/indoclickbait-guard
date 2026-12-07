import html
import ipaddress
import re
import socket
import time
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

from backend.schemas import ErrorCode

DEFAULT_TIMEOUT_SECONDS = 8.0
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
MAX_REDIRECTS = 5
MAX_BODY_CHARS = 50000
EXCERPT_MAX_CHARS = 280

BROKEN_NBSP_RE = re.compile(r"(?:&?amp;)?nbsp;?", flags=re.IGNORECASE)
WHITESPACE_RE = re.compile(r"\s+")
TITLE_SUFFIX_SPLIT_RE = re.compile(r"\s+(?:\||—|–|-)\s+")
ARTICLE_CONTAINER_RE = re.compile(
    r"(article|content|detail|read|post|entry|story|berita)",
    flags=re.IGNORECASE,
)

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; IndoClickbaitGuard/1.0; +https://localhost)"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
}


class ScraperError(Exception):
    def __init__(self, status_code: int, code: ErrorCode, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


@dataclass(frozen=True)
class ScrapedArticle:
    source_url: str
    source_domain: str
    title: str
    body: str | None
    body_excerpt: str | None
    scrape_time_ms: float


def clean_portal_text(raw_text: str | None) -> str:
    if not raw_text:
        return ""
    unescaped = html.unescape(html.unescape(raw_text))
    without_nbsp = BROKEN_NBSP_RE.sub(" ", unescaped)
    without_nbsp = without_nbsp.replace("\xa0", " ").replace("\u200b", "")
    return WHITESPACE_RE.sub(" ", without_nbsp).strip()


def _is_disallowed_ip(
    ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address,
) -> bool:
    if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped is not None:
        if _is_disallowed_ip(ip_obj.ipv4_mapped):
            return True
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
        or not ip_obj.is_global
    )


def validate_public_url(raw_url: str) -> tuple[str, str]:
    cleaned_url = raw_url.strip()
    try:
        parsed = urlsplit(cleaned_url)
        port = parsed.port
    except ValueError as exc:
        raise ScraperError(
            422,
            "UNSUPPORTED_URL",
            "Format URL berita tidak valid.",
        ) from exc

    scheme = (parsed.scheme or "").lower()
    if scheme not in ("http", "https"):
        raise ScraperError(
            422,
            "UNSUPPORTED_URL",
            "Hanya URL publik dengan skema http:// atau https:// yang didukung.",
        )

    if parsed.username or parsed.password or not parsed.hostname:
        raise ScraperError(
            422,
            "UNSUPPORTED_URL",
            "URL tidak memiliki domain publik yang valid.",
        )

    hostname = parsed.hostname.lower().rstrip(".")
    if (
        not hostname
        or hostname in ("localhost", "localhost.localdomain")
        or hostname.endswith(".localhost")
        or hostname.endswith(".local")
    ):
        raise ScraperError(
            422,
            "UNSUPPORTED_URL",
            "Akses ke host lokal tidak diizinkan demi keamanan server.",
        )

    try:
        literal_ip = ipaddress.ip_address(hostname)
    except ValueError:
        literal_ip = None

    if literal_ip is not None:
        if _is_disallowed_ip(literal_ip):
            raise ScraperError(
                422,
                "UNSUPPORTED_URL",
                "Akses ke alamat IP lokal atau jaringan privat tidak diizinkan.",
            )
        return cleaned_url, hostname

    if "." not in hostname:
        raise ScraperError(
            422,
            "UNSUPPORTED_URL",
            "Hostname internal tanpa domain publik tidak diizinkan.",
        )

    target_port = port or (443 if scheme == "https" else 80)
    try:
        addr_infos = socket.getaddrinfo(
            hostname,
            target_port,
            type=socket.SOCK_STREAM,
        )
    except socket.gaierror as exc:
        raise ScraperError(
            502,
            "UPSTREAM_FETCH_ERROR",
            "Gagal menghubungi atau meresolusi domain portal berita tujuan.",
        ) from exc

    if not addr_infos:
        raise ScraperError(
            502,
            "UPSTREAM_FETCH_ERROR",
            "Domain portal berita tujuan tidak memiliki alamat IP aktif.",
        )

    for info in addr_infos:
        sockaddr = info[4]
        ip_raw = str(sockaddr[0]).split("%")[0]
        try:
            resolved_ip = ipaddress.ip_address(ip_raw)
        except ValueError as exc:
            raise ScraperError(
                422,
                "UNSUPPORTED_URL",
                "Resolusi alamat IP domain tidak didukung.",
            ) from exc

        if _is_disallowed_ip(resolved_ip):
            raise ScraperError(
                422,
                "UNSUPPORTED_URL",
                "Domain mengarah ke alamat IP lokal atau privat yang dilarang.",
            )

    return cleaned_url, hostname


def _strip_portal_suffix(raw_title: str) -> str:
    parts = TITLE_SUFFIX_SPLIT_RE.split(raw_title)
    if len(parts) >= 2 and len(parts[0].strip()) >= 15 and len(parts[-1].strip()) <= 35:
        return " - ".join(p.strip() for p in parts[:-1])
    return raw_title


def _extract_title(soup: BeautifulSoup) -> str:
    candidates: list[str] = []

    for meta_attr, meta_val in (
        ("property", "og:title"),
        ("name", "twitter:title"),
        ("name", "title"),
    ):
        tag = soup.find("meta", attrs={meta_attr: meta_val})
        if tag and tag.get("content"):
            candidates.append(clean_portal_text(str(tag.get("content"))))

    article_h1 = soup.select_one("article h1, main h1")
    if article_h1:
        candidates.append(clean_portal_text(article_h1.get_text(" ", strip=True)))

    first_h1 = soup.find("h1")
    if first_h1:
        candidates.append(clean_portal_text(first_h1.get_text(" ", strip=True)))

    if soup.title and soup.title.string:
        cleaned_doc_title = clean_portal_text(soup.title.get_text(" ", strip=True))
        candidates.append(_strip_portal_suffix(cleaned_doc_title))

    for candidate in candidates:
        if len(candidate) >= 3:
            return candidate

    raise ScraperError(
        422,
        "EXTRACTION_FAILED",
        "Halaman web berhasil diunduh tetapi judul berita yang valid gagal diekstrak.",
    )


def _extract_body(soup: BeautifulSoup) -> tuple[str | None, str | None]:
    for noisy in soup.find_all(
        ["script", "style", "noscript", "nav", "footer", "header", "aside", "form", "iframe"]
    ):
        noisy.decompose()

    containers = []
    for selector in ("article", "main"):
        found = soup.find(selector)
        if found:
            containers.append(found)

    for div in soup.find_all(["div", "section"]):
        ident = f"{' '.join(div.get('class', []))} {div.get('id', '')}"
        if ARTICLE_CONTAINER_RE.search(ident):
            containers.append(div)

    containers.append(soup)

    paragraphs: list[str] = []
    for container in containers:
        extracted = [
            clean_portal_text(p.get_text(" ", strip=True))
            for p in container.find_all("p")
        ]
        meaningful = [text for text in extracted if len(text) >= 25]
        if meaningful:
            paragraphs = meaningful
            break

    if not paragraphs:
        return None, None

    full_body = " ".join(paragraphs)[:MAX_BODY_CHARS].strip()
    if not full_body:
        return None, None

    if len(full_body) <= EXCERPT_MAX_CHARS:
        excerpt = full_body
    else:
        excerpt = full_body[: EXCERPT_MAX_CHARS - 3].rstrip() + "..."

    return full_body, excerpt


def scrape_article(
    url: str,
    *,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> ScrapedArticle:
    t0 = time.perf_counter()
    current_url = url.strip()
    final_domain = ""
    raw_bytes = b""
    encoding = "utf-8"

    for _hop in range(MAX_REDIRECTS + 1):
        current_url, final_domain = validate_public_url(current_url)
        resp = None
        try:
            resp = requests.get(
                current_url,
                headers=DEFAULT_HEADERS,
                timeout=timeout,
                allow_redirects=False,
                stream=True,
            )

            if resp.status_code in (301, 302, 303, 307, 308):
                location = resp.headers.get("Location")
                if not location:
                    raise ScraperError(
                        502,
                        "UPSTREAM_FETCH_ERROR",
                        "Portal berita mengembalikan pengalihan URL tanpa tujuan.",
                    )
                current_url = urljoin(current_url, location.strip())
                continue

            if resp.status_code >= 400:
                raise ScraperError(
                    502,
                    "UPSTREAM_FETCH_ERROR",
                    f"Portal berita sumber mengembalikan status HTTP {resp.status_code}.",
                )

            chunks: list[bytes] = []
            downloaded = 0
            for chunk in resp.iter_content(chunk_size=16384):
                if not chunk:
                    continue
                remaining = MAX_RESPONSE_BYTES - downloaded
                if remaining <= 0:
                    break
                chunks.append(chunk[:remaining])
                downloaded += min(len(chunk), remaining)
                if downloaded >= MAX_RESPONSE_BYTES:
                    break

            raw_bytes = b"".join(chunks)
            encoding = resp.encoding or getattr(resp, "apparent_encoding", None) or "utf-8"
            break
        except requests.Timeout as exc:
            raise ScraperError(
                504,
                "UPSTREAM_TIMEOUT",
                "Pengambilan halaman berita melampaui batas waktu unduhan.",
            ) from exc
        except requests.RequestException as exc:
            raise ScraperError(
                502,
                "UPSTREAM_FETCH_ERROR",
                "Gagal mengunduh halaman dari portal berita tujuan.",
            ) from exc
        finally:
            if resp is not None:
                resp.close()
    else:
        raise ScraperError(
            502,
            "UPSTREAM_FETCH_ERROR",
            "Terlalu banyak pengalihan URL pada halaman portal berita.",
        )

    try:
        html_text = raw_bytes.decode(encoding, errors="replace")
    except LookupError:
        html_text = raw_bytes.decode("utf-8", errors="replace")

    soup = BeautifulSoup(html_text, "html.parser")
    title = _extract_title(soup)
    body, excerpt = _extract_body(soup)
    scrape_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    return ScrapedArticle(
        source_url=current_url,
        source_domain=final_domain,
        title=title,
        body=body,
        body_excerpt=excerpt,
        scrape_time_ms=scrape_ms,
    )
