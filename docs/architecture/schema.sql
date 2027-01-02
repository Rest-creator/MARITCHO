-- Maritcho Database Schema (reference snapshot)
--
-- This file mirrors the schema produced by the Alembic migrations under
-- backend/migrations/versions/. Alembic is the source of truth for schema
-- changes (see engineering_standards.md §3) — this file is kept in sync for
-- reference/onboarding only and must never be run directly against a
-- database.

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TYPE roleenum AS ENUM ('BUYER', 'WORKER', 'OPS', 'AGGREGATOR');
CREATE TYPE jobstatusenum AS ENUM ('REQUESTED', 'MATCHED', 'BOOKED', 'IN_PROGRESS', 'DISPUTED', 'COMPLETED', 'CANCELLED');
CREATE TYPE ledgerentrytypeenum AS ENUM ('DEPOSIT_HELD', 'BALANCE_COMMITTED', 'RELEASED', 'REFUNDED');
CREATE TYPE tradeenum AS ENUM ('PLUMBING', 'ELECTRICAL', 'SOLAR', 'WELDING', 'BUILDING', 'APPLIANCE_REPAIR',
    'GARDENING', 'CARPENTRY', 'PAINTING', 'TILING', 'ROOFING', 'GENERAL_MAINTENANCE',
    'FARM_WORK', 'TRENCHING', 'HOUSE_HELP', 'LAUNDRY', 'DOG_WALKING', 'MECHANIC', 'PANEL_BEATING', 'CAR_WASH');
CREATE TYPE disputestatusenum AS ENUM ('OPEN', 'RESOLVED_RETURN_VISIT');
CREATE TYPE creworderstatusenum AS ENUM ('REQUESTED', 'MATCHED', 'BOOKED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED');
CREATE TYPE gradeenum AS ENUM ('REGISTERED', 'IDENTIFIED', 'APPRENTICE', 'JOURNEYMAN', 'EXPERT');
CREATE TYPE currencyenum AS ENUM ('USD', 'ECOCASH', 'ZWG');

-- Approximate suburb centroids for MVP distance banding (Stage One pilot,
-- Bulawayo). Refine with surveyed coordinates before widening coverage.
CREATE TABLE suburbs (
    name VARCHAR(100) PRIMARY KEY,
    latitude DECIMAL(9,6) NOT NULL,
    longitude DECIMAL(9,6) NOT NULL
);

INSERT INTO suburbs (name, latitude, longitude) VALUES
    ('Nkulumane', -20.2050, 28.5300),
    ('Njube', -20.1970, 28.5420),
    ('Entumbane', -20.2200, 28.5500),
    ('Luveve', -20.1550, 28.5300),
    ('Hillside', -20.1850, 28.6300),
    ('Kumalo', -20.1750, 28.6450);

CREATE TABLE persons (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    phone VARCHAR(20) UNIQUE NOT NULL,
    role roleenum NOT NULL,
    next_of_kin_phone VARCHAR(20),
    guarantor_id UUID REFERENCES persons(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE skills (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    worker_id UUID NOT NULL REFERENCES persons(id) ON DELETE CASCADE,
    trade tradeenum NOT NULL,
    grade gradeenum,
    proof_url VARCHAR(255),
    CONSTRAINT uq_skills_worker_trade UNIQUE (worker_id, trade)
);

CREATE TABLE service_areas (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    worker_id UUID NOT NULL REFERENCES persons(id) ON DELETE CASCADE,
    suburb VARCHAR(100) NOT NULL REFERENCES suburbs(name),
    travel_means VARCHAR(50), -- BICYCLE, BAKKIE, WALKING
    CONSTRAINT uq_service_areas_worker_suburb UNIQUE (worker_id, suburb)
);

CREATE TABLE standings (
    worker_id UUID PRIMARY KEY REFERENCES persons(id) ON DELETE CASCADE,
    grade gradeenum DEFAULT 'REGISTERED',
    on_time_rate DECIMAL(5,2) DEFAULT 100.00,
    dispute_rate DECIMAL(5,2) DEFAULT 0.00,
    fill_rate DECIMAL(5,2) DEFAULT 0.00,
    jobs_completed INTEGER DEFAULT 0
);

-- Progressive vetting tiers (ADR-005, database_schema_design.md §9). Feeds
-- app/vetting.py::recompute_grade(), which sets standings.grade above.
CREATE TABLE worker_vetting (
    worker_id UUID PRIMARY KEY REFERENCES persons(id) ON DELETE CASCADE,
    id_photo_url VARCHAR(255),
    id_submitted_at TIMESTAMP WITH TIME ZONE,
    police_clearance_url VARCHAR(255),
    police_clearance_submitted_at TIMESTAMP WITH TIME ZONE,
    -- Review results (ADR-010, database_schema_design.md §18). The photos
    -- above are private (owner + OPS); badges follow these columns.
    id_status VARCHAR(20),                      -- PENDING | VERIFIED | REJECTED
    id_reviewed_at TIMESTAMP WITH TIME ZONE,
    id_reviewed_by UUID REFERENCES persons(id) ON DELETE SET NULL,
    id_rejection_reason VARCHAR(255),
    id_verified_name VARCHAR(120),
    id_number_hash VARCHAR(64),                 -- HMAC-SHA256; the number is never stored
    police_clearance_status VARCHAR(20),        -- PENDING | VERIFIED | REJECTED
    police_clearance_reviewed_at TIMESTAMP WITH TIME ZONE,
    police_clearance_reviewed_by UUID REFERENCES persons(id) ON DELETE SET NULL,
    police_clearance_rejection_reason VARCHAR(255),
    police_clearance_issued_on DATE,
    police_clearance_expires_on DATE,           -- issued_on + 365 days
    CONSTRAINT uq_worker_vetting_id_number_hash UNIQUE (id_number_hash)
);

CREATE TABLE worker_references (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    worker_id UUID NOT NULL REFERENCES persons(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE worker_vouches (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    worker_id UUID NOT NULL REFERENCES persons(id) ON DELETE CASCADE, -- vouched for
    voucher_id UUID NOT NULL REFERENCES persons(id) ON DELETE CASCADE, -- the voucher
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_worker_vouches_worker_voucher UNIQUE (worker_id, voucher_id),
    CONSTRAINT check_worker_vouches_no_self_vouch CHECK (worker_id != voucher_id)
);

CREATE TABLE crews (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    lead_id UUID NOT NULL UNIQUE REFERENCES persons(id) ON DELETE CASCADE,
    name VARCHAR(100)
);

CREATE TABLE crew_members (
    crew_id UUID NOT NULL REFERENCES crews(id) ON DELETE CASCADE,
    worker_id UUID NOT NULL REFERENCES persons(id) ON DELETE CASCADE,
    accepted_at TIMESTAMP WITH TIME ZONE, -- null while only invited (ADR-015)
    PRIMARY KEY (crew_id, worker_id)
);

CREATE TABLE jobs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    buyer_id UUID NOT NULL REFERENCES persons(id),
    worker_id UUID REFERENCES persons(id),
    status jobstatusenum NOT NULL,
    trade tradeenum NOT NULL,
    suburb VARCHAR(100) NOT NULL REFERENCES suburbs(name),
    address TEXT NOT NULL, -- hidden from workers until booking (see database_schema_design.md §4)
    landmark_narrative TEXT, -- additive geo-grounding, see §2.10
    latitude DECIMAL(9,6), -- additive GPS pin, see §2.10
    longitude DECIMAL(9,6), -- additive GPS pin, see §2.10
    problem_description TEXT,
    problem_photo_url VARCHAR(255),
    -- Buyer's optional stated budget at request time (see §2.12) — informational
    -- only, never enforced against the eventual deposit/quote amounts.
    budget_amount DECIMAL(10,2),
    pricing_mode VARCHAR(20) NOT NULL DEFAULT 'NEGOTIABLE', -- FIXED, NEGOTIABLE, AFTER_VISIT
    -- Set once at booking (ADR-002, see database_schema_design.md §10).
    -- Every ledger entry written afterward reuses this value.
    currency currencyenum,
    -- Two-tier quote breakdown (ADR-003, see database_schema_design.md §2.11).
    -- Set together by POST /jobs/{id}/quote; quote_amount is server-computed,
    -- never accepted directly from the client.
    labor_amount DECIMAL(10,2),
    materials_amount DECIMAL(10,2),
    quote_amount DECIMAL(10,2),
    closed_by_id UUID REFERENCES persons(id), -- staff ended it, ADR-014
    closed_at TIMESTAMP WITH TIME ZONE,
    staff_note VARCHAR(500),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT check_job_quote_equals_labor_plus_materials CHECK (
        (quote_amount IS NULL AND labor_amount IS NULL AND materials_amount IS NULL)
        OR (quote_amount IS NOT NULL AND labor_amount IS NOT NULL
            AND materials_amount IS NOT NULL
            AND quote_amount = labor_amount + materials_amount)
    )
);

-- A worker's own price + availability for a specific job, submitted before any
-- booking (see §2.12) — distinct from jobs.labor_amount/materials_amount/
-- quote_amount above, which are set once by the single already-booked worker.
-- Resubmitting upserts the existing row rather than erroring.
CREATE TABLE job_offers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID NOT NULL REFERENCES jobs(id),
    worker_id UUID NOT NULL REFERENCES persons(id),
    quoted_amount DECIMAL(10,2) NOT NULL CHECK (quoted_amount > 0),
    availability_note TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_job_offers_job_worker UNIQUE (job_id, worker_id)
);

CREATE TABLE ledger_entries (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID NOT NULL REFERENCES jobs(id),
    amount DECIMAL(10,2) NOT NULL CHECK (amount > 0),
    entry_type ledgerentrytypeenum NOT NULL,
    currency currencyenum NOT NULL DEFAULT 'USD', -- see database_schema_design.md §10
    external_reference VARCHAR(100), -- gateway transaction ref, nullable, see §10
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- worker_id is denormalized from jobs.worker_id (via job_id) for
-- worker-scoped record queries without a join; see
-- database_schema_design.md §2.9. Kept in sync by the
-- check_record_entry_worker_matches_job() trigger below.
CREATE TABLE record_entries (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID UNIQUE NOT NULL REFERENCES jobs(id),
    worker_id UUID NOT NULL REFERENCES persons(id),
    what_was_done TEXT NOT NULL,
    client_words TEXT,
    before_photo_url VARCHAR(255),
    after_photo_url VARCHAR(255),
    signed_off_at TIMESTAMP WITH TIME ZONE NOT NULL
);

CREATE TABLE disputes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID NOT NULL REFERENCES jobs(id),
    raised_by_id UUID NOT NULL REFERENCES persons(id), -- the buyer
    reason TEXT NOT NULL,
    status disputestatusenum NOT NULL,
    worker_response TEXT, -- nullable until the worker answers
    before_photo_url VARCHAR(255),
    after_photo_url VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    responded_at TIMESTAMP WITH TIME ZONE
);

-- Crew Hire (Stage Two scope, built ahead of schedule — see
-- database_schema_design.md §6). A parallel booking/ledger structure to
-- jobs/ledger_entries, kept separate rather than overloading them.
CREATE TABLE crew_orders (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    buyer_id UUID NOT NULL REFERENCES persons(id), -- the organization
    crew_id UUID REFERENCES crews(id), -- nullable until booked
    status creworderstatusenum NOT NULL,
    trade tradeenum NOT NULL,
    suburb VARCHAR(100) NOT NULL REFERENCES suburbs(name),
    address TEXT NOT NULL, -- hidden from the crew until booking
    landmark_narrative TEXT, -- additive geo-grounding, see §2.10
    latitude DECIMAL(9,6), -- additive GPS pin, see §2.10
    longitude DECIMAL(9,6), -- additive GPS pin, see §2.10
    workers_needed INTEGER NOT NULL CHECK (workers_needed > 0),
    problem_description TEXT,
    -- Set once at booking (ADR-002, see database_schema_design.md §10).
    currency currencyenum,
    -- Two-tier quote breakdown (ADR-003, see database_schema_design.md §2.11).
    labor_amount DECIMAL(10,2),
    materials_amount DECIMAL(10,2),
    quote_amount DECIMAL(10,2),
    completion_note TEXT, -- no per-worker RecordEntry analog exists for crews
    declined_at TIMESTAMP WITH TIME ZONE, -- a crew last turned it down
    closed_by_id UUID REFERENCES persons(id), -- staff ended it, ADR-014
    closed_at TIMESTAMP WITH TIME ZONE,
    staff_note VARCHAR(500),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT check_crew_order_quote_equals_labor_plus_materials CHECK (
        (quote_amount IS NULL AND labor_amount IS NULL AND materials_amount IS NULL)
        OR (quote_amount IS NOT NULL AND labor_amount IS NOT NULL
            AND materials_amount IS NOT NULL
            AND quote_amount = labor_amount + materials_amount)
    )
);

-- Every time a crew was hired; kept when its leader declines (ADR-016).
CREATE TABLE crew_bookings (
    id UUID PRIMARY KEY,
    crew_order_id UUID NOT NULL REFERENCES crew_orders(id),
    crew_id UUID NOT NULL REFERENCES crews(id),
    lead_id UUID NOT NULL REFERENCES persons(id),
    booked_at TIMESTAMP WITH TIME ZONE NOT NULL,
    declined_at TIMESTAMP WITH TIME ZONE
);
CREATE INDEX ix_crew_bookings_crew_order_id ON crew_bookings (crew_order_id);

CREATE TABLE crew_order_ledger_entries (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    crew_order_id UUID NOT NULL REFERENCES crew_orders(id),
    amount DECIMAL(10,2) NOT NULL CHECK (amount > 0),
    entry_type ledgerentrytypeenum NOT NULL,
    currency currencyenum NOT NULL DEFAULT 'USD', -- see database_schema_design.md §10
    external_reference VARCHAR(100), -- gateway transaction ref, nullable, see §10
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Immutability: ledger_entries, record_entries, and crew_order_ledger_entries
-- may only be inserted, never updated or deleted, per the immutable-record
-- design principle.
CREATE OR REPLACE FUNCTION prevent_mutation()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION '% is immutable: % not permitted on table %', TG_TABLE_NAME, TG_OP, TG_TABLE_NAME;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER ledger_entries_immutable
    BEFORE UPDATE OR DELETE ON ledger_entries
    FOR EACH ROW EXECUTE FUNCTION prevent_mutation();

CREATE TRIGGER record_entries_immutable
    BEFORE UPDATE OR DELETE ON record_entries
    FOR EACH ROW EXECUTE FUNCTION prevent_mutation();

-- Enforces record_entries.worker_id (see the comment on that table above)
-- stays in sync with jobs.worker_id. INSERT-only guard: record_entries is
-- already immutable, so no UPDATE path needs the same protection.
CREATE OR REPLACE FUNCTION check_record_entry_worker_matches_job()
RETURNS TRIGGER AS $$
DECLARE
    job_worker_id UUID;
BEGIN
    SELECT worker_id INTO job_worker_id FROM jobs WHERE id = NEW.job_id;
    IF job_worker_id IS NULL OR job_worker_id != NEW.worker_id THEN
        RAISE EXCEPTION
            'record_entries.worker_id (%) does not match jobs.worker_id (%) for job_id %',
            NEW.worker_id, job_worker_id, NEW.job_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER record_entries_worker_matches_job
    BEFORE INSERT ON record_entries
    FOR EACH ROW EXECUTE FUNCTION check_record_entry_worker_matches_job();

CREATE TRIGGER crew_order_ledger_entries_immutable
    BEFORE UPDATE OR DELETE ON crew_order_ledger_entries
    FOR EACH ROW EXECUTE FUNCTION prevent_mutation();

-- Admin-editable EcoCash merchant credentials (ADR-002, see
-- database_schema_design.md §10). Entered/rotated from the running system
-- (OPS-only endpoints), never env vars. api_key is plaintext today — a
-- known, documented limitation, not an oversight.
CREATE TABLE payment_gateway_configs (
    provider VARCHAR(20) PRIMARY KEY, -- e.g. 'ECOCASH'
    merchant_code VARCHAR(100),
    api_key VARCHAR(255),
    base_url VARCHAR(255),
    is_sandbox BOOLEAN NOT NULL DEFAULT TRUE,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Append-only audit trail of every EcoCash webhook call received.
-- Deliberately not reconciled back into the immutable ledger tables above
-- by mutation — see database_schema_design.md §10.
CREATE TABLE ecocash_callback_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    external_reference VARCHAR(100) NOT NULL,
    raw_payload TEXT NOT NULL,
    received_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX ix_ecocash_callback_logs_external_reference
    ON ecocash_callback_logs (external_reference);

CREATE TRIGGER ecocash_callback_logs_immutable
    BEFORE UPDATE OR DELETE ON ecocash_callback_logs
    FOR EACH ROW EXECUTE FUNCTION prevent_mutation();

-- Per-job chat between a job's buyer and its assigned worker (ADR-008).
-- media_url is a client-supplied URL string, same as problem_photo_url /
-- before_photo_url / after_photo_url elsewhere — no upload storage exists
-- anywhere in this backend.
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID NOT NULL REFERENCES jobs(id),
    sender_id UUID NOT NULL REFERENCES persons(id),
    message_type messagetypeenum NOT NULL, -- TEXT, VOICE_NOTE, PHOTO, LOCATION
    body TEXT,
    media_url VARCHAR(255),
    duration_seconds INTEGER, -- VOICE_NOTE only
    latitude DECIMAL(9,6), -- LOCATION only
    longitude DECIMAL(9,6), -- LOCATION only
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    read_at TIMESTAMP WITH TIME ZONE
);
CREATE INDEX ix_messages_job_id ON messages (job_id);
CREATE INDEX ix_messages_sender_id ON messages (sender_id);

-- Two-way, double-blind reviews after sign-off (ADR-011, database_schema_design.md §19).
CREATE TABLE reviews (
    id UUID PRIMARY KEY,
    job_id UUID REFERENCES jobs(id),                    -- exactly one of these two
    crew_order_id UUID REFERENCES crew_orders(id),
    buyer_id UUID NOT NULL REFERENCES persons(id),      -- the work's two parties,
    worker_id UUID NOT NULL REFERENCES persons(id),     -- whatever the direction
    direction VARCHAR(20) NOT NULL DEFAULT 'BUYER_TO_WORKER', -- or WORKER_TO_BUYER
    author_id UUID NOT NULL REFERENCES persons(id),
    subject_id UUID NOT NULL REFERENCES persons(id),
    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    tags reviewtagenum[] NOT NULL DEFAULT '{}',
    comment TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    visible_after TIMESTAMP WITH TIME ZONE NOT NULL,    -- sign-off + 14 days
    published_at TIMESTAMP WITH TIME ZONE,              -- both sides in
    had_dispute BOOLEAN NOT NULL DEFAULT false,
    reply TEXT,
    replied_at TIMESTAMP WITH TIME ZONE,
    reported_at TIMESTAMP WITH TIME ZONE,
    reported_by UUID REFERENCES persons(id) ON DELETE SET NULL,
    report_reason VARCHAR(255),
    hidden_at TIMESTAMP WITH TIME ZONE,                 -- removed by OPS
    moderated_by UUID REFERENCES persons(id) ON DELETE SET NULL,
    moderated_at TIMESTAMP WITH TIME ZONE,
    CONSTRAINT uq_reviews_job_direction UNIQUE (job_id, direction),
    CONSTRAINT uq_reviews_crew_order_direction UNIQUE (crew_order_id, direction),
    CONSTRAINT check_review_one_work CHECK ((job_id IS NULL) <> (crew_order_id IS NULL))
);
CREATE INDEX ix_reviews_subject_direction ON reviews (subject_id, direction);

-- One person reporting the other party to a job or crew order (ADR-016).
CREATE TABLE person_reports (
    id UUID PRIMARY KEY,
    job_id UUID REFERENCES jobs(id),                    -- exactly one of these two
    crew_order_id UUID REFERENCES crew_orders(id),
    reporter_id UUID NOT NULL REFERENCES persons(id),
    subject_id UUID NOT NULL REFERENCES persons(id),
    reason VARCHAR(20) NOT NULL,
    details TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    closed_at TIMESTAMP WITH TIME ZONE,
    closed_by UUID REFERENCES persons(id) ON DELETE SET NULL,
    outcome VARCHAR(20),                                -- UPHELD or DISMISSED
    staff_note VARCHAR(500),
    CONSTRAINT check_person_report_one_work CHECK ((job_id IS NULL) <> (crew_order_id IS NULL))
);
CREATE INDEX ix_person_reports_subject_id ON person_reports (subject_id);
CREATE UNIQUE INDEX uq_person_reports_open_job
    ON person_reports (reporter_id, job_id) WHERE closed_at IS NULL;
CREATE UNIQUE INDEX uq_person_reports_open_crew_order
    ON person_reports (reporter_id, crew_order_id, subject_id) WHERE closed_at IS NULL;

CREATE TABLE media_files (
    id UUID PRIMARY KEY,
    owner_id UUID NOT NULL REFERENCES persons(id),
    idempotency_key VARCHAR(128) NOT NULL,
    storage_name VARCHAR(255) NOT NULL,
    content_type VARCHAR(100) NOT NULL,
    size_bytes INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    CONSTRAINT uq_media_owner_idempotency UNIQUE (owner_id, idempotency_key)
);

-- Evidence of works completed: at most 10 per worker, each under 1 MB (enforced in the app).
CREATE TABLE worker_work_photos (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    worker_id UUID NOT NULL REFERENCES persons(id) ON DELETE CASCADE,
    media_id UUID NOT NULL REFERENCES media_files(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    CONSTRAINT uq_worker_work_photos_media_id UNIQUE (media_id)
);
CREATE INDEX ix_worker_work_photos_worker_id ON worker_work_photos(worker_id);

-- Account freeze (ADR-014)
ALTER TABLE persons ADD COLUMN frozen_at TIMESTAMP WITH TIME ZONE;
CREATE TABLE account_actions (
    id UUID PRIMARY KEY,
    person_id UUID NOT NULL REFERENCES persons(id),
    actor_id UUID NOT NULL REFERENCES persons(id),
    action VARCHAR(20) NOT NULL,
    reason VARCHAR(500) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL
);
CREATE INDEX ix_account_actions_person_id ON account_actions(person_id);

-- Visits and staff-closed disputes (ADR-014)
CREATE TABLE activity_days (
    person_id UUID NOT NULL REFERENCES persons(id),
    day DATE NOT NULL,
    logins INTEGER NOT NULL,
    PRIMARY KEY (person_id, day)
);
CREATE INDEX ix_activity_days_day ON activity_days(day);
ALTER TABLE disputes ADD COLUMN closed_by_id UUID REFERENCES persons(id);
ALTER TABLE disputes ADD COLUMN closed_at TIMESTAMP WITH TIME ZONE;
ALTER TABLE disputes ADD COLUMN staff_note VARCHAR(500);

-- Commission and Premium (ADR-017)
ALTER TABLE jobs ADD COLUMN required_check VARCHAR(20); -- ID, POLICE
ALTER TABLE jobs ADD COLUMN commission_percent NUMERIC(5, 2); -- fixed at hire; null = not charged
ALTER TABLE crew_orders ADD COLUMN commission_percent NUMERIC(5, 2);
CREATE TABLE billing_settings ( -- the newest row applies
    id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    commission_percent NUMERIC(5, 2) NOT NULL,
    owing_limit NUMERIC(10, 2) NOT NULL,
    premium_price NUMERIC(10, 2) NOT NULL,
    pay_to_phone VARCHAR(20), -- null = nothing is charged
    pay_to_name VARCHAR(100),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_by UUID REFERENCES persons(id) ON DELETE SET NULL
);
CREATE TABLE commission_entries (
    id UUID PRIMARY KEY,
    worker_id UUID NOT NULL REFERENCES persons(id),
    kind VARCHAR(20) NOT NULL, -- CHARGE, PAYMENT, WAIVER, CORRECTION
    amount NUMERIC(10, 2) NOT NULL, -- adds to what the worker owes
    job_id UUID REFERENCES jobs(id),
    crew_order_id UUID REFERENCES crew_orders(id),
    price NUMERIC(10, 2),
    percent NUMERIC(5, 2),
    note VARCHAR(200),
    recorded_by UUID REFERENCES persons(id),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    CONSTRAINT check_commission_amount_sign CHECK (
        (kind IN ('CHARGE', 'CORRECTION') AND amount > 0)
        OR (kind IN ('PAYMENT', 'WAIVER') AND amount < 0)
    ),
    CONSTRAINT check_commission_charge_has_work CHECK (
        (kind = 'CHARGE') = ((job_id IS NULL) <> (crew_order_id IS NULL))
    )
);
CREATE INDEX ix_commission_entries_worker_id ON commission_entries(worker_id);
CREATE UNIQUE INDEX uq_commission_entries_job ON commission_entries(job_id);
CREATE UNIQUE INDEX uq_commission_entries_crew_order ON commission_entries(crew_order_id);
CREATE UNIQUE INDEX uq_commission_entries_payment ON commission_entries(note) WHERE kind = 'PAYMENT';
CREATE TRIGGER commission_entries_immutable
    BEFORE UPDATE OR DELETE ON commission_entries
    FOR EACH ROW EXECUTE FUNCTION prevent_mutation();
CREATE TABLE premium_periods (
    id UUID PRIMARY KEY,
    person_id UUID NOT NULL REFERENCES persons(id),
    starts_at TIMESTAMP WITH TIME ZONE NOT NULL,
    ends_at TIMESTAMP WITH TIME ZONE NOT NULL,
    amount NUMERIC(10, 2) NOT NULL,
    reference VARCHAR(200) NOT NULL,
    recorded_by UUID NOT NULL REFERENCES persons(id),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    cancelled_at TIMESTAMP WITH TIME ZONE,
    cancelled_by UUID REFERENCES persons(id),
    CONSTRAINT check_premium_period_order CHECK (ends_at > starts_at)
);
CREATE INDEX ix_premium_periods_person_id ON premium_periods(person_id);
CREATE UNIQUE INDEX uq_premium_periods_reference ON premium_periods(reference) WHERE cancelled_at IS NULL;

-- Deleted accounts (ADR-018).
ALTER TABLE persons ADD COLUMN deleted_at TIMESTAMP WITH TIME ZONE;
ALTER TABLE person_reports ADD COLUMN subject_name VARCHAR(100);
ALTER TABLE person_reports ADD COLUMN subject_phone VARCHAR(20);
