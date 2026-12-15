CREATE TABLE categories (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    barcode TEXT NOT NULL UNIQUE CHECK (
        length(barcode) BETWEEN 4 AND 24 AND barcode NOT GLOB '*[^0-9]*'
    ),
    name TEXT NOT NULL,
    brand TEXT,
    category_id INTEGER REFERENCES categories(id),
    price INTEGER CHECK (price >= 0),
    description TEXT,
    manufacturer TEXT,
    country TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE scan_history (
    id INTEGER PRIMARY KEY,
    barcode TEXT NOT NULL,
    product_id INTEGER REFERENCES products(id),
    is_successful INTEGER NOT NULL CHECK (is_successful IN (0, 1)),
    scanned_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (is_successful = (product_id IS NOT NULL))
);
CREATE TABLE favorites (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL UNIQUE REFERENCES products(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE settings (
    key TEXT PRIMARY KEY NOT NULL,
    value TEXT NOT NULL
);
CREATE INDEX products_name ON products(name COLLATE NOCASE);
CREATE INDEX products_brand ON products(brand COLLATE NOCASE);
CREATE INDEX products_category ON products(category_id);
CREATE INDEX products_price ON products(price);
CREATE INDEX history_product ON scan_history(product_id);

