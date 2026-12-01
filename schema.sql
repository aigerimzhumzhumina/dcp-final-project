-- SQLite schema for flip.kz books pipeline
CREATE TABLE IF NOT EXISTS books (
    product_id     INTEGER PRIMARY KEY,           
    title          TEXT    NOT NULL,
    price_kzt      INTEGER NOT NULL CHECK (price_kzt > 0),
    old_price_kzt  INTEGER,                      
    discount_pct   INTEGER NOT NULL DEFAULT 0 CHECK (discount_pct BETWEEN 0 AND 100),
    rating         REAL    CHECK (rating BETWEEN 0 AND 5),  
    reviews_count  INTEGER NOT NULL DEFAULT 0,
    binding        TEXT,
    year           INTEGER,
    publisher      TEXT,
    series         TEXT,
    is_new         INTEGER NOT NULL DEFAULT 0 CHECK (is_new IN (0, 1)),
    is_ad          INTEGER NOT NULL DEFAULT 0 CHECK (is_ad IN (0, 1)),
    installment    INTEGER NOT NULL DEFAULT 0 CHECK (installment IN (0, 1)),
    available      INTEGER NOT NULL DEFAULT 1 CHECK (available IN (0, 1)),
    page           INTEGER,                       
    url            TEXT    NOT NULL,
    scraped_at     TEXT    NOT NULL,             
    loaded_at      TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_books_publisher ON books (publisher);
CREATE INDEX IF NOT EXISTS idx_books_year      ON books (year);