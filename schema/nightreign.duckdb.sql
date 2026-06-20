-- Nightreign Run Archive - DuckDB Schema

CREATE TABLE IF NOT EXISTS job (
    job_id          INTEGER PRIMARY KEY,
    name            VARCHAR(20) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS player (
    player_id       INTEGER PRIMARY KEY,
    name            VARCHAR(50) NOT NULL UNIQUE,
    job_id          INTEGER NOT NULL,
    skill_summary   VARCHAR(200),
    description     TEXT,
    image_path      VARCHAR(255),
    CONSTRAINT fk_player_job FOREIGN KEY (job_id) REFERENCES job(job_id)
);

CREATE TABLE IF NOT EXISTS boss (
    boss_id         INTEGER PRIMARY KEY,
    name            VARCHAR(50) NOT NULL UNIQUE,
    weakness_hint   VARCHAR(200),
    notes           TEXT,
    image_path      VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS item (
    item_id         INTEGER PRIMARY KEY,
    name            VARCHAR(80) NOT NULL UNIQUE,
    category        VARCHAR(20) NOT NULL,
    relic_kind      VARCHAR(10),
    effect_text     TEXT,
    description     TEXT,
    CONSTRAINT chk_item_category
        CHECK (category IN ('RELIC', 'WEAPON', 'CONSUMABLE')),
    CONSTRAINT chk_relic_kind
        CHECK (category != 'RELIC' OR relic_kind IN ('일반', '심도'))
);

CREATE TABLE IF NOT EXISTS relic_stat (
    stat_id         INTEGER PRIMARY KEY,
    stat_kind       VARCHAR(10) NOT NULL,
    category        VARCHAR(40) NOT NULL,
    effect_name     VARCHAR(200) NOT NULL,
    stackable       VARCHAR(10) NOT NULL,
    detail          TEXT NOT NULL,
    CONSTRAINT chk_stat_kind CHECK (stat_kind IN ('버프', '디버프')),
    CONSTRAINT chk_stackable CHECK (stackable IN ('가능', '불가능'))
);

CREATE TABLE IF NOT EXISTS build (
    build_id        INTEGER PRIMARY KEY,
    player_id       INTEGER NOT NULL,
    name            VARCHAR(80) NOT NULL,
    description     TEXT,
    CONSTRAINT fk_build_player FOREIGN KEY (player_id) REFERENCES player(player_id),
    CONSTRAINT uk_build_player_name UNIQUE (player_id, name)
);

CREATE TABLE IF NOT EXISTS build_item (
    build_item_id   INTEGER PRIMARY KEY,
    build_id        INTEGER NOT NULL,
    item_id         INTEGER NOT NULL,
    role            VARCHAR(20) NOT NULL,
    CONSTRAINT fk_bi_build FOREIGN KEY (build_id) REFERENCES build(build_id),
    CONSTRAINT fk_bi_item FOREIGN KEY (item_id) REFERENCES item(item_id),
    CONSTRAINT uk_build_item UNIQUE (build_id, item_id)
);

CREATE TABLE IF NOT EXISTS build_relic_slot (
    build_relic_slot_id INTEGER PRIMARY KEY,
    build_id            INTEGER NOT NULL,
    relic_kind          VARCHAR(10) NOT NULL,
    slot_no             SMALLINT NOT NULL,
    CONSTRAINT fk_brs_build FOREIGN KEY (build_id) REFERENCES build(build_id),
    CONSTRAINT chk_brs_kind CHECK (relic_kind IN ('일반', '심도')),
    CONSTRAINT chk_brs_slot CHECK (slot_no BETWEEN 1 AND 3),
    CONSTRAINT uk_build_kind_slot UNIQUE (build_id, relic_kind, slot_no)
);

CREATE TABLE IF NOT EXISTS build_relic_slot_stat (
    build_relic_slot_stat_id INTEGER PRIMARY KEY,
    build_relic_slot_id      INTEGER NOT NULL,
    stat_id                  INTEGER NOT NULL,
    CONSTRAINT fk_brss_slot FOREIGN KEY (build_relic_slot_id)
        REFERENCES build_relic_slot(build_relic_slot_id),
    CONSTRAINT fk_brss_stat FOREIGN KEY (stat_id) REFERENCES relic_stat(stat_id),
    CONSTRAINT uk_build_slot_stat UNIQUE (build_relic_slot_id, stat_id)
);

CREATE TABLE IF NOT EXISTS play_log (
    log_id          INTEGER PRIMARY KEY,
    played_at       TIMESTAMP NOT NULL DEFAULT current_timestamp,
    player_id       INTEGER NOT NULL,
    boss_id         INTEGER NOT NULL,
    build_id        INTEGER,
    day_reached     SMALLINT NOT NULL,
    result          VARCHAR(10) NOT NULL,
    mode            VARCHAR(10) NOT NULL,
    party_size      SMALLINT DEFAULT 1,
    memo            TEXT,
    CONSTRAINT fk_log_player FOREIGN KEY (player_id) REFERENCES player(player_id),
    CONSTRAINT fk_log_boss FOREIGN KEY (boss_id) REFERENCES boss(boss_id),
    CONSTRAINT fk_log_build FOREIGN KEY (build_id) REFERENCES build(build_id),
    CONSTRAINT chk_result CHECK (result IN ('WIN', 'LOSE', 'QUIT')),
    CONSTRAINT chk_mode CHECK (mode IN ('SOLO', 'COOP')),
    CONSTRAINT chk_day CHECK (day_reached BETWEEN 1 AND 3)
);

CREATE TABLE IF NOT EXISTS play_relic_slot (
    play_relic_slot_id  INTEGER PRIMARY KEY,
    log_id              INTEGER NOT NULL,
    relic_kind          VARCHAR(10) NOT NULL,
    slot_no             SMALLINT NOT NULL,
    item_id             INTEGER,
    CONSTRAINT fk_prs_log FOREIGN KEY (log_id) REFERENCES play_log(log_id),
    CONSTRAINT fk_prs_item FOREIGN KEY (item_id) REFERENCES item(item_id),
    CONSTRAINT chk_prs_kind CHECK (relic_kind IN ('일반', '심도')),
    CONSTRAINT chk_prs_slot CHECK (slot_no BETWEEN 1 AND 3),
    CONSTRAINT uk_log_kind_slot UNIQUE (log_id, relic_kind, slot_no)
);

CREATE TABLE IF NOT EXISTS play_relic_slot_stat (
    play_relic_slot_stat_id INTEGER PRIMARY KEY,
    play_relic_slot_id      INTEGER NOT NULL,
    stat_id                 INTEGER NOT NULL,
    CONSTRAINT fk_prss_slot FOREIGN KEY (play_relic_slot_id)
        REFERENCES play_relic_slot(play_relic_slot_id),
    CONSTRAINT fk_prss_stat FOREIGN KEY (stat_id) REFERENCES relic_stat(stat_id),
    CONSTRAINT uk_slot_stat UNIQUE (play_relic_slot_id, stat_id)
);

CREATE TABLE IF NOT EXISTS play_item (
    play_item_id    INTEGER PRIMARY KEY,
    log_id          INTEGER NOT NULL,
    item_id         INTEGER NOT NULL,
    CONSTRAINT fk_pi_log FOREIGN KEY (log_id) REFERENCES play_log(log_id),
    CONSTRAINT fk_pi_item FOREIGN KEY (item_id) REFERENCES item(item_id),
    CONSTRAINT uk_log_item UNIQUE (log_id, item_id)
);

CREATE OR REPLACE VIEW v_play_log_detail AS
SELECT
    pl.log_id,
    pl.played_at,
    p.name AS player_name,
    j.name AS job_name,
    b.name AS boss_name,
    bd.name AS build_name,
    pl.day_reached,
    pl.result,
    pl.memo
FROM play_log pl
JOIN player p ON p.player_id = pl.player_id
JOIN job j ON j.job_id = p.job_id
JOIN boss b ON b.boss_id = pl.boss_id
LEFT JOIN build bd ON bd.build_id = pl.build_id;

CREATE OR REPLACE VIEW v_play_relic_detail AS
SELECT
    prs.log_id,
    prs.play_relic_slot_id,
    prs.relic_kind,
    prs.slot_no,
    i.name AS item_name,
    rs.stat_id,
    rs.stat_kind,
    rs.category AS stat_category,
    rs.effect_name,
    rs.stackable,
    rs.detail AS stat_detail
FROM play_relic_slot prs
LEFT JOIN item i ON i.item_id = prs.item_id
LEFT JOIN play_relic_slot_stat prss ON prss.play_relic_slot_id = prs.play_relic_slot_id
LEFT JOIN relic_stat rs ON rs.stat_id = prss.stat_id;

CREATE OR REPLACE VIEW v_build_win_rate AS
SELECT
    p.name AS player_name,
    bd.build_id,
    bd.name AS build_name,
    COUNT(pl.log_id) AS total_runs,
    SUM(CASE WHEN pl.result = 'WIN' THEN 1 ELSE 0 END) AS wins,
    ROUND(
        100.0 * SUM(CASE WHEN pl.result = 'WIN' THEN 1 ELSE 0 END)
        / NULLIF(COUNT(pl.log_id), 0), 1
    ) AS win_rate_pct
FROM build bd
JOIN player p ON p.player_id = bd.player_id
LEFT JOIN play_log pl ON pl.build_id = bd.build_id
GROUP BY p.name, bd.build_id, bd.name;

CREATE OR REPLACE VIEW v_target_weapon_win_rate AS
SELECT
    bd.name AS build_name,
    CASE
        WHEN tw.item_id IS NULL THEN '목표무기_미설정'
        WHEN got.log_id IS NOT NULL THEN '목표무기_획득'
        ELSE '목표무기_미획득'
    END AS weapon_status,
    COUNT(pl.log_id) AS total_runs,
    SUM(CASE WHEN pl.result = 'WIN' THEN 1 ELSE 0 END) AS wins,
    ROUND(
        100.0 * SUM(CASE WHEN pl.result = 'WIN' THEN 1 ELSE 0 END)
        / NULLIF(COUNT(pl.log_id), 0), 1
    ) AS win_rate_pct
FROM play_log pl
JOIN build bd ON bd.build_id = pl.build_id
LEFT JOIN build_item tw
    ON tw.build_id = bd.build_id AND tw.role = '목표무기'
LEFT JOIN play_item got
    ON got.log_id = pl.log_id AND got.item_id = tw.item_id
GROUP BY bd.name, weapon_status;
