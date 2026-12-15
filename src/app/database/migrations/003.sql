ALTER TABLE scan_history RENAME TO scan_history_v2;

CREATE TABLE scan_history (
    id INTEGER PRIMARY KEY,
    barcode TEXT NOT NULL,
    product_id INTEGER REFERENCES products(id) ON DELETE SET NULL,
    is_successful INTEGER NOT NULL CHECK (is_successful IN (0, 1)),
    scanned_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    product_name TEXT,
    CHECK (is_successful = 1 OR product_id IS NULL)
);

INSERT INTO scan_history(id, barcode, product_id, is_successful, scanned_at, product_name)
SELECT h.id, h.barcode, h.product_id, h.is_successful, h.scanned_at, p.name
FROM scan_history_v2 h LEFT JOIN products p ON p.id = h.product_id;

DROP TABLE scan_history_v2;
CREATE INDEX history_product ON scan_history(product_id);
CREATE INDEX history_success_product ON scan_history(is_successful, product_id);
