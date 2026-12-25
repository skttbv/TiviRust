-- 0002_channel_sort_name.sql — migración v1→v2 SINTÉTICA para el spike de rendimiento.
-- No forma parte de la propuesta AG-007: simula una evolución realista de esquema
-- (columna nueva + backfill de canales + índice parcial) para medir el runner con
-- 3.000 canales / 50.000 programas ya cargados.
ALTER TABLE channels ADD COLUMN sort_name TEXT;
UPDATE channels SET sort_name = name_key WHERE sort_name IS NULL;
CREATE INDEX channels_active_by_sort ON channels (source_id, sort_name) WHERE removed_at_utc IS NULL;
