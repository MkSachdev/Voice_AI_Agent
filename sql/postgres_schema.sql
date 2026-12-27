-- PostgreSQL schema for the Shramii voice AI agent demo.
-- Run with: psql "$DATABASE_URL" -f sql/postgres_schema.sql

CREATE TABLE IF NOT EXISTS customers (
    customer_id   VARCHAR(20) PRIMARY KEY,
    name          VARCHAR(200) NOT NULL,
    phone         VARCHAR(40) UNIQUE NOT NULL,
    language      VARCHAR(10) NOT NULL DEFAULT 'en',
    do_not_call   BOOLEAN NOT NULL DEFAULT FALSE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS technicians (
    technician_id VARCHAR(20) PRIMARY KEY,
    name          VARCHAR(200) NOT NULL,
    skills        TEXT[] NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS visits (
    visit_id          VARCHAR(20) PRIMARY KEY,
    customer_id       VARCHAR(20) NOT NULL REFERENCES customers(customer_id),
    technician_id     VARCHAR(20) REFERENCES technicians(technician_id),
    scheduled_date    DATE NOT NULL,
    slot              VARCHAR(20) NOT NULL,
    appliance         VARCHAR(100),
    status            VARCHAR(30) NOT NULL DEFAULT 'booked'
                      CHECK (status IN ('booked', 'confirmed', 'rescheduled', 'cancelled', 'completed')),
    source_waitlist_id VARCHAR(20),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- A cancelled visit releases its technician slot. Only active statuses participate
-- in this uniqueness guard, so backfill can safely reuse a freed slot.
CREATE UNIQUE INDEX IF NOT EXISTS visits_one_active_technician_slot
    ON visits (technician_id, scheduled_date, slot)
    WHERE technician_id IS NOT NULL
      AND status IN ('booked', 'confirmed', 'rescheduled');

CREATE TABLE IF NOT EXISTS waiting_list (
    waitlist_id     VARCHAR(20) PRIMARY KEY,
    customer_id     VARCHAR(20) NOT NULL REFERENCES customers(customer_id),
    appliance       VARCHAR(100),
    preferred_slot  VARCHAR(20) NOT NULL,
    status          VARCHAR(30) NOT NULL DEFAULT 'waiting'
                    CHECK (status IN ('waiting', 'scheduled', 'contacted', 'expired')),
    assigned_visit_id VARCHAR(20) REFERENCES visits(visit_id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS call_responses (
    call_response_id BIGSERIAL PRIMARY KEY,
    call_id          VARCHAR(50) NOT NULL,
    visit_id         VARCHAR(20) REFERENCES visits(visit_id),
    customer_id      VARCHAR(20) NOT NULL REFERENCES customers(customer_id),
    event_type       VARCHAR(30) NOT NULL,
    response_text    TEXT,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS final_schedule (
    schedule_id    BIGSERIAL PRIMARY KEY,
    visit_id       VARCHAR(20) UNIQUE NOT NULL REFERENCES visits(visit_id),
    customer_id    VARCHAR(20) NOT NULL REFERENCES customers(customer_id),
    technician_id  VARCHAR(20) NOT NULL REFERENCES technicians(technician_id),
    scheduled_date DATE NOT NULL,
    slot           VARCHAR(20) NOT NULL,
    status         VARCHAR(30) NOT NULL DEFAULT 'booked',
    reason         TEXT,
    -- This constraint is the second line of defense against double booking.
    UNIQUE (technician_id, scheduled_date, slot)
);

CREATE INDEX IF NOT EXISTS idx_call_responses_call_id ON call_responses(call_id);
CREATE INDEX IF NOT EXISTS idx_final_schedule_date ON final_schedule(scheduled_date, technician_id);
