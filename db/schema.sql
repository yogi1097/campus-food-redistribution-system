-- After Hours Food Service: MySQL 8 schema.
-- The app runs this automatically on start-up (every statement is IF NOT EXISTS), so you
-- normally don't need to run it yourself. It is safe to open and run in MySQL Workbench too.

CREATE TABLE IF NOT EXISTS users (
    id             INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    email          VARCHAR(255)  NOT NULL,
    name           VARCHAR(120)  NOT NULL,
    role           ENUM('student', 'staff', 'admin') NOT NULL,
    student_id     VARCHAR(20)   NULL,
    class_year     VARCHAR(20)   NULL,
    station        VARCHAR(60)   NULL COMMENT 'staff: default dining hall',
    password_hash  VARCHAR(255)  NOT NULL COMMENT 'pbkdf2_sha256$iterations$salt$hash',
    notify_status  TINYINT(1)    NOT NULL DEFAULT 1 COMMENT 'opt-in: order status updates',
    notify_ready   TINYINT(1)    NOT NULL DEFAULT 1 COMMENT 'opt-in: ready-for-pickup alert',
    created_at     DATETIME      NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- One row per surplus item a staff member posts for one service night.
CREATE TABLE IF NOT EXISTS postings (
    id            INT UNSIGNED   NOT NULL AUTO_INCREMENT,
    service_date  DATE           NOT NULL,
    hall          VARCHAR(60)    NOT NULL,
    name          VARCHAR(120)   NOT NULL,
    price         DECIMAL(6, 2)  NOT NULL,
    qty_posted    INT            NOT NULL,
    remaining     INT            NOT NULL,
    pickup_start  TIME           NOT NULL,
    pickup_end    TIME           NOT NULL,
    allergens     VARCHAR(255)   NOT NULL DEFAULT '' COMMENT 'comma separated',
    image         VARCHAR(255)   NULL COMMENT 'file name (no extension) in assets/images/foods',
    status        ENUM('open', 'closed') NOT NULL DEFAULT 'open',
    created_by    INT UNSIGNED   NULL,
    created_at    DATETIME       NOT NULL,
    PRIMARY KEY (id),
    KEY ix_postings_date (service_date, hall),
    CONSTRAINT fk_postings_user FOREIGN KEY (created_by) REFERENCES users (id),
    CONSTRAINT ck_postings_price CHECK (price >= 0),
    CONSTRAINT ck_postings_qty CHECK (qty_posted >= 0),
    CONSTRAINT ck_postings_remaining CHECK (remaining >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- A student's claim on a posting. Item details are copied in so history survives later edits.
CREATE TABLE IF NOT EXISTS orders (
    id            INT UNSIGNED   NOT NULL AUTO_INCREMENT COMMENT 'shown to people as AHF-<id>',
    user_id       INT UNSIGNED   NULL,
    student_name  VARCHAR(120)   NOT NULL,
    posting_id    INT UNSIGNED   NULL,
    item_name     VARCHAR(120)   NOT NULL,
    hall          VARCHAR(60)    NOT NULL,
    service_date  DATE           NOT NULL,
    pickup_start  TIME           NOT NULL,
    pickup_end    TIME           NOT NULL,
    qty           INT            NOT NULL,
    unit_price    DECIMAL(6, 2)  NOT NULL,
    total         DECIMAL(8, 2)  NOT NULL,
    note          VARCHAR(255)   NULL,
    status        ENUM('preparing', 'ready', 'picked_up', 'expired', 'cancelled') NOT NULL,
    issue         VARCHAR(40)    NULL COMMENT 'e.g. out_of_stock when staff must act',
    placed_at     DATETIME       NOT NULL,
    paid_at       DATETIME       NULL,
    ready_at      DATETIME       NULL,
    picked_up_at  DATETIME       NULL,
    closed_at     DATETIME       NULL,
    card_brand    VARCHAR(20)    NULL COMMENT 'dummy payment: brand and last 4 digits only',
    card_last4    CHAR(4)        NULL,
    txn_id        VARCHAR(20)    NULL,
    PRIMARY KEY (id),
    KEY ix_orders_date (service_date, hall),
    KEY ix_orders_user (user_id),
    KEY ix_orders_posting (posting_id),
    CONSTRAINT fk_orders_user FOREIGN KEY (user_id) REFERENCES users (id),
    CONSTRAINT fk_orders_posting FOREIGN KEY (posting_id) REFERENCES postings (id),
    CONSTRAINT ck_orders_qty CHECK (qty > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS activity (
    id        INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    ts        DATETIME      NOT NULL,
    kind      VARCHAR(20)   NOT NULL COMMENT 'placed | ready | picked_up | released | reminder | modified | cancelled',
    hall      VARCHAR(60)   NULL,
    order_id  INT UNSIGNED  NULL,
    actor     VARCHAR(120)  NULL,
    detail    VARCHAR(255)  NULL,
    PRIMARY KEY (id),
    KEY ix_activity_ts (ts),
    KEY ix_activity_order (order_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Sign-in sessions behind the browser cookie. Only a SHA-256 hash of the token is stored.
CREATE TABLE IF NOT EXISTS sessions (
    token_hash  CHAR(64)      NOT NULL,
    user_id     INT UNSIGNED  NOT NULL,
    created_at  DATETIME      NOT NULL,
    expires_at  DATETIME      NOT NULL,
    PRIMARY KEY (token_hash),
    KEY ix_sessions_expiry (expires_at),
    CONSTRAINT fk_sessions_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- App bookkeeping (e.g. the last day demo data was generated).
CREATE TABLE IF NOT EXISTS app_meta (
    meta_key    VARCHAR(60)   NOT NULL,
    meta_value  VARCHAR(255)  NULL,
    PRIMARY KEY (meta_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
