CREATE OR REPLACE VIEW latest_snapshots AS
SELECT DISTINCT ON (device_id)
    id,
    device_id,
    measured_at,
    operating_hours,
    uptime_hours,
    bcc_state,
    bat_error,
    on_battery,
    bat_low
FROM snapshots
ORDER BY device_id, measured_at DESC, id DESC;

GRANT SELECT ON latest_snapshots TO rag_reader;