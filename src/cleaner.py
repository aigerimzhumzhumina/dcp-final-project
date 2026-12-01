"""Cleaning of raw flip.kz records. In: data/raw.json -> Out: data/clean.csv"""
import json
import logging
import re
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "data" / "raw.json"
CLEAN_PATH = ROOT / "data" / "clean.csv"
BASE = "https://www.flip.kz"
MIN_RECORDS = 200

log = logging.getLogger("cleaner")


def norm_text(s):
    """NFKC + collapse whitespace; empty -> None."""
    if s is None or (isinstance(s, float) and pd.isna(s)):
        return None
    s = unicodedata.normalize("NFKC", str(s))
    s = re.sub(r"\s+", " ", s).strip()
    return s or None


def to_int_price(s):
    """'2\u202f683\u202f₸' -> 2683"""
    s = norm_text(s)
    if not s:
        return None
    digits = re.sub(r"\D", "", s)
    return int(digits) if digits else None


def split_top_level(s):
    """Split by commas that are NOT inside parentheses."""
    parts, depth, cur = [], 0, ""
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        if ch == "," and depth == 0:
            parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
    parts.append(cur.strip())
    return [p for p in parts if p]


def parse_binding_year(s):
    """'мягкая обложка, 2025' -> ('мягкая обложка', 2025); '36 листов, 2024' -> (None, 2024)"""
    s = norm_text(s)
    if not s:
        return None, None
    m = re.search(r"\b(19|20)\d{2}\b", s)
    year = int(m.group(0)) if m else None
    binding = norm_text(re.sub(r",?\s*\b(19|20)\d{2}\b", "", s))
    if binding and re.match(r"^\d+\s*лист", binding):  
        binding = None
    return (binding.lower() if binding else None), year


def parse_publisher_series(s):
    """First top-level segment = publisher, the rest = series."""
    s = norm_text(s)
    if not s:
        return None, None
    parts = split_top_level(s)
    return parts[0], (", ".join(parts[1:]) or None)


def clean(raw_path: Path = RAW_PATH, out_path: Path = CLEAN_PATH) -> pd.DataFrame:
    raw = json.loads(Path(raw_path).read_text(encoding="utf-8"))
    df = pd.DataFrame(raw)
    n0 = len(df)
    log.info("raw records: %s", n0)

    df["product_id"] = pd.to_numeric(df["url"].str.extract(r"prod=(\d+)")[0], errors="coerce")
    df = df.dropna(subset=["product_id"])
    df["product_id"] = df["product_id"].astype(int)
    before = len(df)
    df = df.drop_duplicates(subset="product_id", keep="first")
    log.info("duplicates removed: %s", before - len(df))

    df["title"] = df["title"].map(norm_text)
    df["url"] = BASE + df["url"].str.strip()

    df["price_kzt"] = df["price_raw"].map(to_int_price)
    df["old_price_kzt"] = df["old_price_raw"].map(to_int_price)

    before = len(df)
    df = df.dropna(subset=["title", "price_kzt"])
    log.info("dropped (no title/price): %s", before - len(df))

    def discount(row):
        for l in row["labels"] or []:
            m = re.fullmatch(r"-(\d+)%", l.strip())
            if m:
                return int(m.group(1))
        if pd.notna(row["old_price_kzt"]) and row["old_price_kzt"] > row["price_kzt"]:
            return round((1 - row["price_kzt"] / row["old_price_kzt"]) * 100)
        return 0

    df["discount_pct"] = df.apply(discount, axis=1).astype(int)

    df["rating"] = pd.to_numeric(df["rating_raw"].map(norm_text), errors="coerce")
    df["reviews_count"] = pd.to_numeric(df["reviews_raw"].map(norm_text), errors="coerce").fillna(0).astype(int)

    by = df["binding_year_raw"].map(parse_binding_year)
    df["binding"] = by.map(lambda t: t[0])
    df["year"] = by.map(lambda t: t[1]).astype("Int64")
    ps = df["publisher_raw"].map(parse_publisher_series)
    df["publisher"] = ps.map(lambda t: t[0])
    df["series"] = ps.map(lambda t: t[1])

    labels = df["labels"].map(lambda x: [norm_text(l) for l in (x or [])])
    df["is_new"] = labels.map(lambda x: "новинка" in x).astype(int)
    df["is_ad"] = labels.map(lambda x: "реклама" in x).astype(int)
    df["installment"] = labels.map(lambda x: "0-0-4" in x).astype(int)
    df["available"] = (df["available_raw"].astype(str) == "1").astype(int)

    cols = ["product_id", "title", "price_kzt", "old_price_kzt", "discount_pct", "rating",
            "reviews_count", "binding", "year", "publisher", "series", "is_new", "is_ad",
            "installment", "available", "page", "url", "scraped_at"]
    df = df[cols].reset_index(drop=True)

    if len(df) < MIN_RECORDS:
        raise ValueError(f"only {len(df)} clean records, need >= {MIN_RECORDS}")

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False, encoding="utf-8")
    log.info("clean records: %s (from %s raw) -> %s", len(df), n0, out_path)
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    d = clean()
    print(d.dtypes)
    print(d.isna().sum())
    print(d.head(5).to_string())