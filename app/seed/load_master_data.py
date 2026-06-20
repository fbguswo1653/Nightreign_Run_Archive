"""마스터 데이터 시드 로더."""

import duckdb

from app.seed.bosses_data import BOSSES
from app.seed.players_data import PLAYERS
from app.seed.relic_stats_data import RELIC_STATS
from app.seed.weapons_data import WEAPONS
from app.image_paths import resolve_boss_image, resolve_player_image

GRADE_LABEL = {
    "": "",
    "UNCOMMON": "언커먼",
    "RARE": "레어",
    "LEGEND": "전설",
}

SAMPLE_RELICS: list[tuple] = []


def upsert_players(conn: duckdb.DuckDBPyConnection) -> None:
    """play_log·build 참조가 있어도 skill_summary·description만 갱신.

    DuckDB FK 제한으로 참조 중인 player의 name·job_id는 UPDATE 불가.
    """
    for player_id, name, job_id, skill_summary, description in PLAYERS:
        exists = conn.execute(
            "SELECT 1 FROM player WHERE player_id = ?", [player_id]
        ).fetchone()
        if exists:
            conn.execute(
                """
                UPDATE player
                SET skill_summary = ?, description = ?, image_path = ?
                WHERE player_id = ?
                """,
                [skill_summary, description, resolve_player_image(name), player_id],
            )
        else:
            conn.execute(
                """
                INSERT INTO player (
                    player_id, name, job_id, skill_summary, description, image_path
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    player_id,
                    name,
                    job_id,
                    skill_summary,
                    description,
                    resolve_player_image(name),
                ],
            )


def seed_all_master_data(conn: duckdb.DuckDBPyConnection) -> None:
    _seed_relic_stats(conn)
    _seed_players(conn)
    _seed_bosses(conn)
    _seed_weapons(conn)
    _seed_sample_relics(conn)


def _seed_relic_stats(conn: duckdb.DuckDBPyConnection) -> None:
    conn.execute("DELETE FROM play_relic_slot_stat")
    conn.execute("DELETE FROM relic_stat")
    stat_id = 1
    for stat_kind, category, effect_name, stackable, detail in RELIC_STATS:
        conn.execute(
            """
            INSERT INTO relic_stat (
                stat_id, stat_kind, category, effect_name, stackable, detail
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            [stat_id, stat_kind, category, effect_name, stackable, detail],
        )
        stat_id += 1


def _seed_players(conn: duckdb.DuckDBPyConnection) -> None:
    upsert_players(conn)


def _seed_bosses(conn: duckdb.DuckDBPyConnection) -> None:
    conn.execute("DELETE FROM boss")
    boss_id = 1
    for name, weakness, notes in BOSSES:
        conn.execute(
            """
            INSERT INTO boss (boss_id, name, weakness_hint, notes, image_path)
            VALUES (?, ?, ?, ?, ?)
            """,
            [boss_id, name, weakness, notes, resolve_boss_image(name)],
        )
        boss_id += 1


def upsert_boss_notes(conn: duckdb.DuckDBPyConnection) -> None:
    for name, weakness, notes in BOSSES:
        conn.execute(
            """
            UPDATE boss
            SET weakness_hint = ?, notes = ?, image_path = ?
            WHERE name = ?
            """,
            [weakness, notes, resolve_boss_image(name), name],
        )


def _seed_weapons(conn: duckdb.DuckDBPyConnection) -> None:
    conn.execute("DELETE FROM item WHERE category = 'WEAPON'")
    next_id = conn.execute(
        "SELECT COALESCE(MAX(item_id), 0) + 1 FROM item"
    ).fetchone()[0]
    for name, grade, weapon_group in WEAPONS:
        grade_label = GRADE_LABEL.get(grade, grade)
        effect_text = grade_label
        description = weapon_group
        conn.execute(
            """
            INSERT INTO item (item_id, name, category, relic_kind, effect_text, description)
            VALUES (?, ?, 'WEAPON', NULL, ?, ?)
            """,
            [next_id, name, effect_text, description],
        )
        next_id += 1


def remove_invalid_relics(conn: duckdb.DuckDBPyConnection) -> None:
    names = [
        "단정한",
        "촉촉한 혼경",
        "부패의종",
        "부패의 종",
        "맹약의 반지",
        "재생의 비약",
        "맹세의 징표",
        "심연의 거울",
        "밤의 인장",
        "통치자의 잔영",
    ]
    for name in names:
        row = conn.execute(
            "SELECT item_id FROM item WHERE name = ? AND category = 'RELIC'",
            [name],
        ).fetchone()
        if row is None:
            continue
        item_id = row[0]
        conn.execute("DELETE FROM build_item WHERE item_id = ?", [item_id])
        conn.execute("DELETE FROM item WHERE item_id = ?", [item_id])


def _seed_sample_relics(conn: duckdb.DuckDBPyConnection) -> None:
    if not SAMPLE_RELICS:
        return
    next_id = conn.execute(
        "SELECT COALESCE(MAX(item_id), 0) + 1 FROM item"
    ).fetchone()[0]
    for name, relic_kind, effect_text, description in SAMPLE_RELICS:
        conn.execute(
            """
            INSERT INTO item (item_id, name, category, relic_kind, effect_text, description)
            VALUES (?, ?, 'RELIC', ?, ?, ?)
            """,
            [next_id, name, relic_kind, effect_text, description],
        )
        next_id += 1
