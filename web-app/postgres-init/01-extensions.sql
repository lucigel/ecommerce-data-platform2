-- Enable extensions needed by the application
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- pgvector for AI semantic search (will be available once pgvector image is used)
-- CREATE EXTENSION IF NOT EXISTS "vector";

-- Set WAL level for CDC (Debezium)
ALTER SYSTEM SET wal_level = 'logical';
ALTER SYSTEM SET max_replication_slots = 4;
ALTER SYSTEM SET max_wal_senders = 4;
