CREATE TABLE IF NOT EXISTS devices (
    id INTEGER PRIMARY KEY,
    device_type TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS snapshots (
    id INTEGER PRIMARY KEY,
    device_id INTEGER NOT NULL
        REFERENCES devices(id),
    measured_at TIMESTAMP NOT NULL,
    operating_hours INTEGER,
    uptime_hours INTEGER,
    bcc_state INTEGER,
    bat_error INTEGER,
    on_battery INTEGER,
    bat_low INTEGER
);

CREATE TABLE IF NOT EXISTS register_values (
    snapshot_id INTEGER NOT NULL
        REFERENCES snapshots(id) ON DELETE CASCADE,
    address INTEGER NOT NULL,
    name TEXT,
    raw_value BIGINT NOT NULL,
    PRIMARY KEY (snapshot_id, address)
);

CREATE INDEX IF NOT EXISTS idx_snapshots_device_time
ON snapshots(device_id, measured_at);