CREATE ROLE rag_reader
WITH LOGIN PASSWORD 'reader_password';

GRANT CONNECT ON DATABASE urpt_rag TO rag_reader;

GRANT USAGE ON SCHEMA public TO rag_reader;

GRANT SELECT ON devices, snapshots, register_values
TO rag_reader;

ALTER ROLE rag_reader
SET default_transaction_read_only = on;

ALTER ROLE rag_reader
SET statement_timeout = '5s';