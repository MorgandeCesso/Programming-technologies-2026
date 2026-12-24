begin;

insert into batteries
    (code, equipment_code, battery_type,
     nominal_capacity, nominal_voltage)
values
    ('АКБ-001', 'УРПТ-001', 'Pb', 12, 12),
    ('АКБ-002', 'УРПТ-002', 'LiPo', 9, 12),
    ('АКБ-003', 'УРПТ-003', 'Pb', 7, 12),
    ('АКБ-004', 'УРПТ-004', 'Pb', 12, 12)
on conflict (code) do nothing;


insert into measurements (
    battery_id,
    measured_at,
    voltage,
    temperature,
    soc,
    remaining_capacity,
    full_charge_capacity,
    data_valid
)
select
    b.id,
    v.measured_at::timestamptz,
    v.voltage,
    v.temperature,
    v.soc,
    v.remaining_capacity,
    v.full_charge_capacity,
    v.data_valid
from (
    values
    ('АКБ-001', '2026-12-01 10:00:00+00', 12.5, 24, 80, 8.00, 10.0, true),
    ('АКБ-001', '2026-12-07 10:00:00+00', 12.4, 25, 80, 7.68, 9.6, true),
    ('АКБ-001', '2026-12-14 10:00:00+00', 12.3, 26, 75, 6.90, 9.2, true),
    ('АКБ-001', '2026-12-21 10:00:00+00', 12.2, 27, 70, 6.30, 9.0, true),

    ('АКБ-002', '2026-12-01 10:00:00+00', 12.5, 23, 80, 6.72, 8.4, true),
    ('АКБ-002', '2026-12-07 10:00:00+00', 12.4, 24, 80, 6.64, 8.3, true),
    ('АКБ-002', '2026-12-14 10:00:00+00', 12.5, 23, 90, 7.38, 8.2, true),
    ('АКБ-002', '2026-12-21 10:00:00+00', 12.4, 24, 80, 6.48, 8.1, true),

    ('АКБ-003', '2026-12-01 10:00:00+00', 12.3, 25, 80, 4.00, 5.0, true),
    ('АКБ-003', '2026-12-07 10:00:00+00', 12.1, 28, 75, 3.60, 4.8, true),
    ('АКБ-003', '2026-12-14 10:00:00+00', 11.9, 30, 60, 2.70, 4.5, true),
    ('АКБ-003', '2026-12-21 10:00:00+00', 11.7, 32, 50, 2.10, 4.2, true),

    ('АКБ-004', '2026-12-01 10:00:00+00', 12.5, 23, 80, 8.64, 10.8, true),
    ('АКБ-004', '2026-12-07 10:00:00+00', 12.4, 24, 80, 8.48, 10.6, true),
    ('АКБ-004', '2026-12-14 10:00:00+00', 12.3, 25, 70, 7.35, 10.5, true),
    ('АКБ-004', '2026-12-21 10:00:00+00', null, null, null, null, null, false)

) as v(
    code,
    measured_at,
    voltage,
    temperature,
    soc,
    remaining_capacity,
    full_charge_capacity,
    data_valid
)
join batteries b on b.code = v.code
on conflict (battery_id, measured_at) do nothing;

commit;