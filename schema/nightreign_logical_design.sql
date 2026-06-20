-- Nightreign Run Archive - Logical Design (DuckDB)
-- 설계서 6절 HWP 붙여넣기용 (샘플 MySQL Workbench DDL 형식에 맞춤)
-- DBMS: DuckDB  /  파일: data/nightreign.duckdb

-- -------------------------------------------------------
-- Table job
-- 직업 마스터
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS job (
    job_id          INTEGER PRIMARY KEY,          -- 직업 번호
    name            VARCHAR(20) NOT NULL UNIQUE   -- 직업 이름 (추적자, 수호자 등)
);

-- -------------------------------------------------------
-- Table player
-- 플레이 캐릭터(나이트farer) 정보
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS player (
    player_id       INTEGER PRIMARY KEY,          -- 캐릭터 번호
    name            VARCHAR(50) NOT NULL UNIQUE,  -- 캐릭터 이름
    job_id          INTEGER NOT NULL,             -- FK → job
    skill_summary   VARCHAR(200),               -- 스킬 요약
    description     TEXT,                         -- 캐릭터 설명·스토리
    image_path      VARCHAR(255),                 -- 캐릭터 이미지 경로
    CONSTRAINT fk_player_job FOREIGN KEY (job_id) REFERENCES job(job_id)
);

-- -------------------------------------------------------
-- Table boss
-- 보스(Nightlord) 정보
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS boss (
    boss_id         INTEGER PRIMARY KEY,          -- 보스 번호
    name            VARCHAR(50) NOT NULL UNIQUE,  -- 보스 이름
    weakness_hint   VARCHAR(200),                 -- 약점 속성
    notes           TEXT,                         -- 공략 메모
    image_path      VARCHAR(255)                  -- 보스 이미지 경로
);

-- -------------------------------------------------------
-- Table item
-- 아이템 마스터 (무기·유물·소모품)
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS item (
    item_id         INTEGER PRIMARY KEY,          -- 아이템 번호
    name            VARCHAR(80) NOT NULL UNIQUE,  -- 아이템 이름
    category        VARCHAR(20) NOT NULL,         -- RELIC / WEAPON / CONSUMABLE
    relic_kind      VARCHAR(10),                  -- 유물일 때 일반·심도
    effect_text     TEXT,                         -- 효과 한줄
    description     TEXT,                         -- 상세 설명
    CONSTRAINT chk_item_category
        CHECK (category IN ('RELIC', 'WEAPON', 'CONSUMABLE')),
    CONSTRAINT chk_relic_kind
        CHECK (category != 'RELIC' OR relic_kind IN ('일반', '심도'))
);

-- -------------------------------------------------------
-- Table relic_stat
-- 유물 버프·디버프 스탯 마스터
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS relic_stat (
    stat_id         INTEGER PRIMARY KEY,          -- 스탯 번호
    stat_kind       VARCHAR(10) NOT NULL,         -- 버프 / 디버프
    category        VARCHAR(40) NOT NULL,         -- 스탯 분류
    effect_name     VARCHAR(200) NOT NULL,        -- 효과 이름
    stackable       VARCHAR(10) NOT NULL,         -- 중첩 가능 여부
    detail          TEXT NOT NULL,                -- 상세 설명
    CONSTRAINT chk_stat_kind CHECK (stat_kind IN ('버프', '디버프')),
    CONSTRAINT chk_stackable CHECK (stackable IN ('가능', '불가능'))
);

-- -------------------------------------------------------
-- Table build
-- 캐릭터별 빌드(컨셉)
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS build (
    build_id        INTEGER PRIMARY KEY,          -- 빌드 번호
    player_id       INTEGER NOT NULL,             -- FK → player
    name            VARCHAR(80) NOT NULL,         -- 빌드 이름
    description     TEXT,                         -- 빌드 설명
    CONSTRAINT fk_build_player FOREIGN KEY (player_id) REFERENCES player(player_id),
    CONSTRAINT uk_build_player_name UNIQUE (player_id, name)
);

-- -------------------------------------------------------
-- Table build_item
-- 빌드 목표 무기 (role = '목표무기')
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS build_item (
    build_item_id   INTEGER PRIMARY KEY,          -- 연결 번호
    build_id        INTEGER NOT NULL,             -- FK → build
    item_id         INTEGER NOT NULL,             -- FK → item (무기)
    role            VARCHAR(20) NOT NULL,         -- 목표무기
    CONSTRAINT fk_bi_build FOREIGN KEY (build_id) REFERENCES build(build_id),
    CONSTRAINT fk_bi_item FOREIGN KEY (item_id) REFERENCES item(item_id),
    CONSTRAINT uk_build_item UNIQUE (build_id, item_id)
);

-- -------------------------------------------------------
-- Table build_relic_slot
-- 빌드 유물 칸 (일반·심도 각 3칸)
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS build_relic_slot (
    build_relic_slot_id INTEGER PRIMARY KEY,      -- 칸 번호
    build_id            INTEGER NOT NULL,         -- FK → build
    relic_kind          VARCHAR(10) NOT NULL,     -- 일반 / 심도
    slot_no             SMALLINT NOT NULL,        -- 1~3
    CONSTRAINT fk_brs_build FOREIGN KEY (build_id) REFERENCES build(build_id),
    CONSTRAINT chk_brs_kind CHECK (relic_kind IN ('일반', '심도')),
    CONSTRAINT chk_brs_slot CHECK (slot_no BETWEEN 1 AND 3),
    CONSTRAINT uk_build_kind_slot UNIQUE (build_id, relic_kind, slot_no)
);

-- -------------------------------------------------------
-- Table build_relic_slot_stat
-- 빌드 칸에 선택한 유물 스탯 (M:N 연결)
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS build_relic_slot_stat (
    build_relic_slot_stat_id INTEGER PRIMARY KEY, -- 연결 번호
    build_relic_slot_id      INTEGER NOT NULL,    -- FK → build_relic_slot
    stat_id                  INTEGER NOT NULL,    -- FK → relic_stat
    CONSTRAINT fk_brss_slot FOREIGN KEY (build_relic_slot_id)
        REFERENCES build_relic_slot(build_relic_slot_id),
    CONSTRAINT fk_brss_stat FOREIGN KEY (stat_id) REFERENCES relic_stat(stat_id),
    CONSTRAINT uk_build_slot_stat UNIQUE (build_relic_slot_id, stat_id)
);

-- -------------------------------------------------------
-- Table play_log
-- 한 판 플레이 기록
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS play_log (
    log_id          INTEGER PRIMARY KEY,          -- 판 번호
    played_at       TIMESTAMP NOT NULL DEFAULT current_timestamp,  -- 플레이 시각
    player_id       INTEGER NOT NULL,             -- FK → player
    boss_id         INTEGER NOT NULL,             -- FK → boss
    build_id        INTEGER,                      -- FK → build (NULL 가능)
    day_reached     SMALLINT NOT NULL,            -- 도달 일차 (1~3)
    result          VARCHAR(10) NOT NULL,         -- WIN / LOSE / QUIT
    mode            VARCHAR(10) NOT NULL,         -- SOLO / COOP
    party_size      SMALLINT DEFAULT 1,           -- 협동 인원
    memo            TEXT,                           -- 플레이 메모
    CONSTRAINT fk_log_player FOREIGN KEY (player_id) REFERENCES player(player_id),
    CONSTRAINT fk_log_boss FOREIGN KEY (boss_id) REFERENCES boss(boss_id),
    CONSTRAINT fk_log_build FOREIGN KEY (build_id) REFERENCES build(build_id),
    CONSTRAINT chk_result CHECK (result IN ('WIN', 'LOSE', 'QUIT')),
    CONSTRAINT chk_mode CHECK (mode IN ('SOLO', 'COOP')),
    CONSTRAINT chk_day CHECK (day_reached BETWEEN 1 AND 3)
);

-- -------------------------------------------------------
-- Table play_relic_slot
-- 그 판 유물 칸
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS play_relic_slot (
    play_relic_slot_id  INTEGER PRIMARY KEY,      -- 칸 번호
    log_id              INTEGER NOT NULL,         -- FK → play_log
    relic_kind          VARCHAR(10) NOT NULL,     -- 일반 / 심도
    slot_no             SMALLINT NOT NULL,        -- 1~3
    item_id             INTEGER,                  -- FK → item (선택)
    CONSTRAINT fk_prs_log FOREIGN KEY (log_id) REFERENCES play_log(log_id),
    CONSTRAINT fk_prs_item FOREIGN KEY (item_id) REFERENCES item(item_id),
    CONSTRAINT chk_prs_kind CHECK (relic_kind IN ('일반', '심도')),
    CONSTRAINT chk_prs_slot CHECK (slot_no BETWEEN 1 AND 3),
    CONSTRAINT uk_log_kind_slot UNIQUE (log_id, relic_kind, slot_no)
);

-- -------------------------------------------------------
-- Table play_relic_slot_stat
-- 그 판 칸에 장착한 유물 스탯 (M:N 연결)
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS play_relic_slot_stat (
    play_relic_slot_stat_id INTEGER PRIMARY KEY,  -- 연결 번호
    play_relic_slot_id      INTEGER NOT NULL,     -- FK → play_relic_slot
    stat_id                 INTEGER NOT NULL,     -- FK → relic_stat
    CONSTRAINT fk_prss_slot FOREIGN KEY (play_relic_slot_id)
        REFERENCES play_relic_slot(play_relic_slot_id),
    CONSTRAINT fk_prss_stat FOREIGN KEY (stat_id) REFERENCES relic_stat(stat_id),
    CONSTRAINT uk_slot_stat UNIQUE (play_relic_slot_id, stat_id)
);

-- -------------------------------------------------------
-- Table play_item
-- 그 판 획득 아이템 (목표 무기 획득 여부 등)
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS play_item (
    play_item_id    INTEGER PRIMARY KEY,          -- 연결 번호
    log_id          INTEGER NOT NULL,             -- FK → play_log
    item_id         INTEGER NOT NULL,             -- FK → item
    CONSTRAINT fk_pi_log FOREIGN KEY (log_id) REFERENCES play_log(log_id),
    CONSTRAINT fk_pi_item FOREIGN KEY (item_id) REFERENCES item(item_id),
    CONSTRAINT uk_log_item UNIQUE (log_id, item_id)
);
