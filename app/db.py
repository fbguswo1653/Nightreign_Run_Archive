"""DuckDB 초기화 — 스키마 적용·마이그레이션·마스터 시드."""
import duckdb

from app.config import DB_PATH, SCHEMA_DIR
from app.image_paths import sync_image_paths
from app.seed.dummy_sample_data import seed_dummy_builds_and_logs
from app.seed.load_master_data import (
    remove_invalid_relics,
    seed_all_master_data,
    upsert_boss_notes,
    upsert_players,
)

DATA_VERSION = 10  # app_meta.data_version — 스키마·시드 마이그레이션 기준

PLAYER_NAMES = [
    "추적자",
    "수호자",
    "철의 눈",
    "레이디",
    "무뢰한",
    "복수자",
    "은둔자",
    "집행자",
    "학자",
    "장의사",
]


def ensure_database() -> duckdb.DuckDBPyConnection:
    """DB 파일 생성, 스키마·VIEW·시드 데이터를 버전에 맞게 갱신."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = duckdb.connect(str(DB_PATH))
    tables = {row[0] for row in conn.execute("SHOW TABLES").fetchall()}
    # 최초 실행: DDL + sample_data + 마스터 시드
    if "job" not in tables:
        _run_sql_file(conn, SCHEMA_DIR / "nightreign.duckdb.sql")
        _run_sql_file(conn, SCHEMA_DIR / "sample_data.sql")
        seed_all_master_data(conn)
        seed_dummy_builds_and_logs(conn)
        _set_data_version(conn, DATA_VERSION)
    else:
        # 이미 job 테이블 있음 → 증분 마이그레이션
        _migrate(conn)
    return conn


def _migrate(conn: duckdb.DuckDBPyConnection) -> None:
    """스키마 보강 후 data_version v3~v10 패치를 순차 적용한다."""
    # 기존 DB — 컬럼·테이블 추가 후 버전별 데이터 갱신
    _ensure_relic_kind_schema(conn)
    _ensure_relic_stat_schema(conn)
    _ensure_play_relic_slot(conn)
    _ensure_play_relic_slot_stat(conn)
    _ensure_build_relic_slot(conn)
    version = _get_data_version(conn)
    if version < 3:
        _apply_data_v3(conn)
    if version < 4:
        _apply_data_v4(conn)
    if version < 5:
        _apply_data_v5(conn)
    if version < DATA_VERSION:
        if version < 6:
            _apply_data_v6(conn)
        if version < 7:
            _apply_data_v7(conn)
        if version < 8:
            _apply_data_v8(conn)
        if version < 9:
            _apply_data_v9(conn)
        if version < 10:
            _apply_data_v10(conn)
    if version < DATA_VERSION:
        _set_data_version(conn, DATA_VERSION)


def _ensure_relic_kind_schema(conn: duckdb.DuckDBPyConnection) -> None:
    """item.relic_kind 컬럼 추가 및 구 relic_size 값 이전."""
    cols = {row[0] for row in conn.execute("DESCRIBE item").fetchall()}
    if "relic_kind" not in cols:
        conn.execute("ALTER TABLE item ADD COLUMN relic_kind VARCHAR(10)")
    if "relic_size" in cols:
        conn.execute(
            """
            UPDATE item SET relic_kind = '일반'
            WHERE category = 'RELIC' AND relic_kind IS NULL
            """
        )


def _ensure_relic_stat_schema(conn: duckdb.DuckDBPyConnection) -> None:
    """relic_stat 테이블이 없으면 CREATE."""
    # relic_stat 마스터 + play/build 슬롯 스탯 FK 대상
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS relic_stat (
            stat_id         INTEGER PRIMARY KEY,
            stat_kind       VARCHAR(10) NOT NULL,
            category        VARCHAR(40) NOT NULL,
            effect_name     VARCHAR(200) NOT NULL,
            stackable       VARCHAR(10) NOT NULL,
            detail          TEXT NOT NULL
        )
        """
    )


def _ensure_play_relic_slot(conn: duckdb.DuckDBPyConnection) -> None:
    """play_relic_slot 테이블 생성·구 stat1~3 컬럼 제거."""
    # play_relic_slot — 구 stat1~3 컬럼 제거
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS play_relic_slot (
            play_relic_slot_id  INTEGER PRIMARY KEY,
            log_id              INTEGER NOT NULL,
            relic_kind          VARCHAR(10) NOT NULL,
            slot_no             SMALLINT NOT NULL,
            item_id             INTEGER,
            CONSTRAINT fk_prs_log FOREIGN KEY (log_id) REFERENCES play_log(log_id),
            CONSTRAINT fk_prs_item FOREIGN KEY (item_id) REFERENCES item(item_id),
            CONSTRAINT uk_log_kind_slot UNIQUE (log_id, relic_kind, slot_no)
        )
        """
    )
    cols = {row[0] for row in conn.execute("DESCRIBE play_relic_slot").fetchall()}
    for col in ("stat1", "stat2", "stat3"):
        if col in cols:
            conn.execute(f"ALTER TABLE play_relic_slot DROP COLUMN {col}")


def _ensure_play_relic_slot_stat(conn: duckdb.DuckDBPyConnection) -> None:
    """play_relic_slot ↔ relic_stat N:M 연결 테이블 생성."""
    # N:M play_relic_slot ↔ relic_stat
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS play_relic_slot_stat (
            play_relic_slot_stat_id INTEGER PRIMARY KEY,
            play_relic_slot_id      INTEGER NOT NULL,
            stat_id                 INTEGER NOT NULL,
            CONSTRAINT fk_prss_slot FOREIGN KEY (play_relic_slot_id)
                REFERENCES play_relic_slot(play_relic_slot_id),
            CONSTRAINT fk_prss_stat FOREIGN KEY (stat_id) REFERENCES relic_stat(stat_id),
            CONSTRAINT uk_slot_stat UNIQUE (play_relic_slot_id, stat_id)
        )
        """
    )


def _ensure_build_relic_slot(conn: duckdb.DuckDBPyConnection) -> None:
    """build_relic_slot·build_relic_slot_stat 테이블 생성."""
    # build_relic_slot + build_relic_slot_stat
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS build_relic_slot (
            build_relic_slot_id INTEGER PRIMARY KEY,
            build_id            INTEGER NOT NULL,
            relic_kind          VARCHAR(10) NOT NULL,
            slot_no             SMALLINT NOT NULL,
            CONSTRAINT fk_brs_build FOREIGN KEY (build_id) REFERENCES build(build_id),
            CONSTRAINT uk_build_kind_slot UNIQUE (build_id, relic_kind, slot_no)
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS build_relic_slot_stat (
            build_relic_slot_stat_id INTEGER PRIMARY KEY,
            build_relic_slot_id      INTEGER NOT NULL,
            stat_id                  INTEGER NOT NULL,
            CONSTRAINT fk_brss_slot FOREIGN KEY (build_relic_slot_id)
                REFERENCES build_relic_slot(build_relic_slot_id),
            CONSTRAINT fk_brss_stat FOREIGN KEY (stat_id) REFERENCES relic_stat(stat_id),
            CONSTRAINT uk_build_slot_stat UNIQUE (build_relic_slot_id, stat_id)
        )
        """
    )


def _get_data_version(conn: duckdb.DuckDBPyConnection) -> int:
    """app_meta에서 data_version 정수값을 읽는다. 없으면 0."""
    # app_meta 테이블에서 data_version 읽기
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS app_meta (
            meta_key VARCHAR PRIMARY KEY,
            meta_value VARCHAR NOT NULL
        )
        """
    )
    row = conn.execute(
        "SELECT meta_value FROM app_meta WHERE meta_key = 'data_version'"
    ).fetchone()
    if row is None:
        return 0
    return int(row[0])


def _set_data_version(conn: duckdb.DuckDBPyConnection, version: int) -> None:
    """app_meta.data_version을 갱신한다."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS app_meta (
            meta_key VARCHAR PRIMARY KEY,
            meta_value VARCHAR NOT NULL
        )
        """
    )
    conn.execute("DELETE FROM app_meta WHERE meta_key = 'data_version'")
    conn.execute(
        "INSERT INTO app_meta (meta_key, meta_value) VALUES ('data_version', ?)",
        [str(version)],
    )


def _apply_data_v3(conn: duckdb.DuckDBPyConnection) -> None:
    """v3 — 플레이·빌드·무기 데이터 초기화, 캐릭터 10명 재삽입."""
    for table in ("play_item", "play_log", "build_item", "build"):
        conn.execute(f"DELETE FROM {table}")
    conn.execute("DELETE FROM item WHERE category IN ('WEAPON', 'CONSUMABLE')")
    conn.execute("DELETE FROM boss WHERE name = '흉조'")
    conn.execute(
        "UPDATE boss SET weakness_hint = NULL, notes = NULL WHERE name = '글라디우스'"
    )
    conn.execute("DELETE FROM player")
    conn.execute(
        """
        INSERT INTO player (player_id, name, job_id, skill_summary, description) VALUES
        (1, '추적자', 4, '', ''),
        (2, '수호자', 2, '', ''),
        (3, '철의 눈', 2, '', ''),
        (4, '레이디', 3, '', ''),
        (5, '무뢰한', 1, '', ''),
        (6, '복수자', 1, '', ''),
        (7, '은둔자', 4, '', ''),
        (8, '집행자', 1, '', ''),
        (9, '학자', 3, '', 'DLC'),
        (10, '장의사', 4, '', 'DLC')
        """
    )
    if conn.execute("SELECT COUNT(*) FROM boss").fetchone()[0] == 0:
        conn.execute(
            "INSERT INTO boss (boss_id, name, weakness_hint, notes) VALUES (1, '글라디우스', NULL, NULL)"
        )


def _apply_data_v4(conn: duckdb.DuckDBPyConnection) -> None:
    """v4 — play_relic_slot·play_log 등 기록 삭제 후 VIEW 갱신."""
    conn.execute("DELETE FROM play_relic_slot")
    conn.execute("DELETE FROM play_item")
    conn.execute("DELETE FROM play_log")
    _refresh_views(conn)


def _apply_data_v5(conn: duckdb.DuckDBPyConnection) -> None:
    """v5 — 기록 삭제 후 relic_stat·무기·보스 마스터 재시드."""
    conn.execute("DELETE FROM play_relic_slot_stat")
    conn.execute("DELETE FROM play_relic_slot")
    conn.execute("DELETE FROM play_item")
    conn.execute("DELETE FROM play_log")
    seed_all_master_data(conn)
    _refresh_views(conn)


def _apply_data_v6(conn: duckdb.DuckDBPyConnection) -> None:
    """v6 — build_relic_slot 도입, RELIC build_item 제거, 캐릭터 upsert."""
    conn.execute("DELETE FROM build_relic_slot_stat")
    conn.execute("DELETE FROM build_relic_slot")
    conn.execute(
        """
        DELETE FROM build_item
        WHERE item_id IN (SELECT item_id FROM item WHERE category = 'RELIC')
        """
    )
    remove_invalid_relics(conn)
    upsert_players(conn)
    _refresh_views(conn)


def _apply_data_v7(conn: duckdb.DuckDBPyConnection) -> None:
    """v7 — 캐릭터 설명·스토리 upsert."""
    upsert_players(conn)


def _apply_data_v8(conn: duckdb.DuckDBPyConnection) -> None:
    """v8 — 샘플 빌드·플레이 기록 더미 데이터 삽입."""
    seed_dummy_builds_and_logs(conn)


def _apply_data_v9(conn: duckdb.DuckDBPyConnection) -> None:
    """v9 — player·boss image_path 동기화."""
    sync_image_paths(conn)


def _apply_data_v10(conn: duckdb.DuckDBPyConnection) -> None:
    """v10 — boss notes(공략 메모) upsert."""
    upsert_boss_notes(conn)


def _refresh_views(conn: duckdb.DuckDBPyConnection) -> None:
    """nightreign.duckdb.sql에서 4개 VIEW DDL만 재실행."""
    # nightreign.duckdb.sql 에서 VIEW DDL만 재실행
    ddl = (SCHEMA_DIR / "nightreign.duckdb.sql").read_text(encoding="utf-8")
    for marker in (
        "CREATE OR REPLACE VIEW v_play_log_detail",
        "CREATE OR REPLACE VIEW v_play_relic_detail",
        "CREATE OR REPLACE VIEW v_build_win_rate",
        "CREATE OR REPLACE VIEW v_target_weapon_win_rate",
    ):
        start = ddl.find(marker)
        if start < 0:
            continue
        end = ddl.find(";", start) + 1
        conn.execute(ddl[start:end])


def _run_sql_file(conn: duckdb.DuckDBPyConnection, path) -> None:
    """SQL 파일 전체를 DuckDB connection에 execute."""
    # schema/*.sql 파일 전체 execute
    sql = path.read_text(encoding="utf-8")
    conn.execute(sql)
