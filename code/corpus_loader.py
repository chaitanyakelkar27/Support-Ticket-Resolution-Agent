"""
corpus_loader.py — Load and chunk the real support corpus from data/.

Each markdown article becomes one or more chunks:
    {text, domain, source_file, title, product_area}

product_area is derived from the folder layout, matching the labels used in
the sample tickets (e.g. "screen", "community", "privacy",
"conversation_management", "travel_support").
"""
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

from config import (
    DATA_DIR, CHUNK_SIZE, MIN_CHUNK_CHARS,
    DOMAIN_HACKERRANK, DOMAIN_CLAUDE, DOMAIN_VISA,
)

logger = logging.getLogger(__name__)

_DOMAIN_BY_DIR = {
    "hackerrank": DOMAIN_HACKERRANK,
    "claude": DOMAIN_CLAUDE,
    "visa": DOMAIN_VISA,
}
_AREA_ALIASES = {
    "hackerrank_community": "community",
    "privacy_and_legal": "privacy",
    "travelers_cheques": "travel_support",  # cheques pages sit in Visa's travel category
}
_VISA_GENERIC_PAGES = {"support", "consumer", "merchant", "small_business"}


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def derive_product_area(rel_parts: Tuple[str, ...]) -> str:
    """Map a path relative to data/ (e.g. ('claude','privacy-and-legal','x.md')) to an area label."""
    domain_dir = rel_parts[0]
    inner = list(rel_parts[1:])
    if not inner:
        return "general_support"

    if domain_dir == "visa":
        # support.md / support/consumer.md etc. are generic landing pages;
        # support/consumer/travel-support[.md|/...] -> travel_support
        stem = _norm(Path(inner[-1]).stem)
        dirs = [_norm(d) for d in inner[:-1] if _norm(d) not in _VISA_GENERIC_PAGES]
        if dirs:
            return _AREA_ALIASES.get(dirs[0], dirs[0])
        if stem in _VISA_GENERIC_PAGES or stem == "index":
            return "general_support"
        return _AREA_ALIASES.get(stem, stem)

    if domain_dir == "claude" and len(inner) > 2 and _norm(inner[0]) == "claude":
        area = _norm(inner[1])
    else:
        area = _norm(inner[0]) if len(inner) > 1 else "general_support"
    return _AREA_ALIASES.get(area, area)


def _split_front_matter(raw: str) -> Tuple[str, str, str]:
    """Return (title, breadcrumbs, body) with YAML front matter removed."""
    title = ""
    crumbs = ""
    body = raw
    if raw.startswith("---"):
        end = raw.find("\n---", 3)
        if end != -1:
            front = raw[3:end]
            m = re.search(r'^title:\s*"?(.*?)"?\s*$', front, re.MULTILINE)
            if m:
                title = m.group(1).strip()
            items = re.findall(r'^\s+-\s+"?(.*?)"?\s*$', front, re.MULTILINE)
            crumbs = " > ".join(i for i in items if i)
            body = raw[end + 4:]
    return title, crumbs, body.strip()


def _chunk_body(body: str, size: int) -> List[str]:
    """Greedily pack paragraphs into chunks of roughly `size` characters."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    chunks, cur = [], ""
    for p in paragraphs:
        # Hard-split a single oversized paragraph
        while len(p) > size * 1.5:
            cut = p.rfind(" ", 0, size)
            cut = cut if cut > 0 else size
            if cur:
                chunks.append(cur)
                cur = ""
            chunks.append(p[:cut])
            p = p[cut:].strip()
        if cur and len(cur) + len(p) + 2 > size:
            chunks.append(cur)
            cur = p
        else:
            cur = f"{cur}\n\n{p}" if cur else p
    if cur:
        chunks.append(cur)
    return chunks


def load_corpus(data_dir: Path = DATA_DIR) -> List[Dict[str, Any]]:
    """Walk data/ and return all chunks. Returns [] if the corpus is missing."""
    chunks: List[Dict[str, Any]] = []
    if not data_dir.exists():
        return chunks

    for path in sorted(data_dir.rglob("*.md")):
        rel = path.relative_to(data_dir)
        domain = _DOMAIN_BY_DIR.get(rel.parts[0])
        if domain is None or path.name == "index.md":
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            logger.warning(f"Skipping unreadable file {rel}: {e}")
            continue

        title, crumbs, body = _split_front_matter(raw)
        title = title or path.stem.replace("-", " ")
        area = derive_product_area(rel.parts)
        for piece in _chunk_body(body, CHUNK_SIZE):
            if len(piece) < MIN_CHUNK_CHARS:
                continue
            chunks.append({
                # Title and breadcrumbs are prepended so they contribute to TF-IDF matching
                "text": f"{title}\n{crumbs}\n\n{piece}" if crumbs else f"{title}\n\n{piece}",
                "domain": domain,
                "source_file": rel.as_posix(),
                "title": title,
                "product_area": area,
            })
    logger.info(f"Loaded {len(chunks)} chunks from {data_dir}")
    return chunks
