CREATE TABLE stock_levels (
    product_id INTEGER PRIMARY KEY REFERENCES products(id) ON DELETE RESTRICT,
    quantity INTEGER NOT NULL CHECK (typeof(quantity) = 'integer' AND quantity >= 0)
);

CREATE TABLE stock_movements (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    delta INTEGER NOT NULL CHECK (typeof(delta) = 'integer' AND delta <> 0),
    quantity_after INTEGER NOT NULL CHECK (typeof(quantity_after) = 'integer' AND quantity_after >= 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX stock_movements_product ON stock_movements(product_id, id DESC);
