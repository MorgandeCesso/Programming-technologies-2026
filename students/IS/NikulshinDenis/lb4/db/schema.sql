create extension if not exists vector;

create table if not exists batteries (
    id serial primary key,
    code text not null unique,
    equipment_code text not null,
    battery_type text not null,
    nominal_capacity double precision not null
        check (nominal_capacity > 0),
    nominal_voltage double precision not null
        check (nominal_voltage > 0)
);

create table if not exists measurements (
    id serial primary key,
    battery_id integer not null
        references batteries(id),
    measured_at timestamptz not null,
    voltage double precision,
    temperature double precision,
    soc double precision check (soc between 0 and 100),
    remaining_capacity double precision,
    full_charge_capacity double precision,
    data_valid boolean not null default true,
    unique (battery_id, measured_at)
);

create table if not exists documents (
    id serial primary key,
    filename text not null unique,
    content text not null
);

create table if not exists chunks (
    id serial primary key,
    document_id integer not null
        references documents(id) on delete cascade,
    chunk_index integer not null,
    content text not null,
    embedding vector(384) not null,
    unique (document_id, chunk_index)
);

create index if not exists idx_measurements_battery
on measurements (battery_id, measured_at desc);

create index if not exists idx_chunks_embedding
on chunks using hnsw (embedding vector_cosine_ops);