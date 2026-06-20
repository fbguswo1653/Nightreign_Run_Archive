"""통계 화면(빌드 승률·목표무기·미플레이)용 추가 더미 play_log·play_item."""

import duckdb
import pandas as pd

from app.context import AppContext


def _stat_ids(conn: duckdb.DuckDBPyConnection, *effect_names: str) -> list[int]:
    ids: list[int] = []
    for name in effect_names:
        row = conn.execute(
            "SELECT stat_id FROM relic_stat WHERE effect_name = ? LIMIT 1",
            [name],
        ).fetchone()
        if row:
            ids.append(int(row[0]))
    return ids


def _weapon_item_id(conn: duckdb.DuckDBPyConnection, weapon_name: str) -> int | None:
    row = conn.execute(
        "SELECT item_id FROM item WHERE category = 'WEAPON' AND name = ?",
        [weapon_name],
    ).fetchone()
    return int(row[0]) if row else None


def _insert_play_item(conn: duckdb.DuckDBPyConnection, log_id: int, item_id: int) -> None:
    exists = conn.execute(
        "SELECT 1 FROM play_item WHERE log_id = ? AND item_id = ?",
        [log_id, item_id],
    ).fetchone()
    if exists:
        return
    next_id = conn.execute(
        "SELECT COALESCE(MAX(play_item_id), 0) + 1 FROM play_item"
    ).fetchone()[0]
    conn.execute(
        "INSERT INTO play_item (play_item_id, log_id, item_id) VALUES (?, ?, ?)",
        [int(next_id), log_id, item_id],
    )


def _add_log(
    ctx: AppContext,
    conn: duckdb.DuckDBPyConnection,
    player_id: int,
    boss_id: int,
    build_id: int | None,
    day: int,
    result: str,
    memo: str,
    relic_slots: list[dict],
    acquired_weapon_name: str | None = None,
) -> int:
    log_id = ctx.play_log_service.add_play_log(
        player_id,
        boss_id,
        build_id,
        day,
        result,
        "SOLO",
        1,
        memo,
        relic_slots,
    )
    if acquired_weapon_name:
        item_id = _weapon_item_id(conn, acquired_weapon_name)
        if item_id is not None:
            _insert_play_item(conn, log_id, item_id)
    return log_id


def seed_stats_demo_data(conn: duckdb.DuckDBPyConnection) -> int:
    """기존 DB에 통계용 play_log·play_item 추가. 추가된 log 건수 반환."""
    if conn.execute("SELECT COUNT(*) FROM build").fetchone()[0] == 0:
        raise RuntimeError("빌드가 없습니다. 먼저 python -m app.main 으로 DB를 초기화하세요.")

    marker = "[stats-demo]"
    already = conn.execute(
        "SELECT COUNT(*) FROM play_log WHERE memo LIKE ?",
        [f"{marker}%"],
    ).fetchone()[0]
    if already > 0:
        return 0

    ctx = AppContext(conn)
    hp_up = _stat_ids(conn, "최대 HP 상승")
    phys_atk = _stat_ids(conn, "물리 공격력 상승 +3")
    magic_up = _stat_ids(conn, "마술/기도 강화 +1")
    fp_up = _stat_ids(conn, "최대 FP 상승")

    slots_balanced = [
        {"relic_kind": "일반", "slot_no": 1, "stat_ids": hp_up},
        {"relic_kind": "일반", "slot_no": 2, "stat_ids": phys_atk},
    ]
    slots_magic = [{"relic_kind": "일반", "slot_no": 1, "stat_ids": magic_up}]

    builds = {
        row[1]: int(row[0])
        for row in conn.execute(
            "SELECT build_id, name FROM build"
        ).fetchall()
    }

    added = 0

    def log(
        player_id: int,
        boss_id: int,
        build_name: str | None,
        day: int,
        result: str,
        suffix: str,
        slots: list[dict],
        weapon: str | None = None,
    ) -> None:
        nonlocal added
        build_id = builds.get(build_name) if build_name else None
        _add_log(
            ctx,
            conn,
            player_id,
            boss_id,
            build_id,
            day,
            result,
            f"{marker} {suffix}",
            slots,
            weapon,
        )
        added += 1

    # 균형 추적 — 승률·목표무기 획득/미획득
    if "균형 추적" in builds:
        log(1, 1, "균형 추적", 3, "WIN", "글라디우스 재클리어", slots_balanced, "추적자의 대검")
        log(1, 4, "균형 추적", 2, "WIN", "리브라 승리", slots_balanced, "추적자의 대검")
        log(1, 2, "균형 추적", 1, "LOSE", "에델레 1일 패배", slots_balanced, None)
        log(1, 3, "균형 추적", 2, "LOSE", "그노스터 무기 미획득", slots_balanced, None)

    # 마술 단검
    if "마술 단검" in builds:
        log(4, 3, "마술 단검", 3, "WIN", "그노스터 3일", slots_magic, "레이디의 단검")
        log(4, 5, "마술 단검", 2, "LOSE", "리브라 패배", slots_magic, None)
        log(4, 1, "마술 단검", 1, "QUIT", "글라디우스 중도종료", slots_magic, None)

    # 사령 보조
    if "사령 보조" in builds:
        log(6, 5, "사령 보조", 3, "WIN", "리브라 클리어", [], "손가락의 성인")
        log(6, 4, "사령 보조", 1, "LOSE", "리브라 1일", [], None)

    # 수호자 전용 빌드 (없으면 생성)
    if "철벽 수호" not in builds:
        build_id = ctx.build_service.add_build(
            2,
            "철벽 수호",
            "통계 데모 — 수호자 방어 빌드",
            slots_balanced,
            "수호자의 도끼창",
        )
        builds["철벽 수호"] = build_id

    if "철벽 수호" in builds:
        log(2, 1, "철벽 수호", 2, "WIN", "수호자 글라디우스", slots_balanced, "수호자의 도끼창")
        log(2, 2, "철벽 수호", 3, "WIN", "수호자 에델레", slots_balanced, "수호자의 도끼창")
        log(2, 4, "철벽 수호", 1, "LOSE", "수호자 리브라", slots_balanced, None)

    # 빌드 없이 1판 (미플레이·무기 미설정 통계용은 다른 캐릭터 유지)
    log(5, 6, None, 2, "LOSE", "무뢰한 솔로", [], None)

    return added
