ALTER TABLE stock_movements ADD COLUMN request_id TEXT;
CREATE UNIQUE INDEX stock_movements_request_id ON stock_movements(request_id) WHERE request_id IS NOT NULL;
