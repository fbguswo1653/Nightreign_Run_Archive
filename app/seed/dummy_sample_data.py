"""빌드·플레이 기록 더미 데이터."""

import duckdb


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


def seed_dummy_builds_and_logs(conn: duckdb.DuckDBPyConnection) -> None:
    if conn.execute("SELECT COUNT(*) FROM build").fetchone()[0] > 0:
        return

    from app.context import AppContext

    ctx = AppContext(conn)

    hp_up = _stat_ids(conn, "최대 HP 상승")
    phys_atk = _stat_ids(conn, "물리 공격력 상승 +3")
    fp_up = _stat_ids(conn, "최대 FP 상승")
    magic_up = _stat_ids(conn, "마술/기도 강화 +1")
    phys_def = _stat_ids(conn, "물리 경감률 상승 +1")
    arts_slow = _stat_ids(conn, "아츠 게이지 축적 둔화")
    hp_drain = _stat_ids(conn, "HP 지속 감소")
    rune_down = _stat_ids(conn, "획득 룬 감소")

    build1_slots = [
        {"relic_kind": "일반", "slot_no": 1, "stat_ids": hp_up},
        {"relic_kind": "일반", "slot_no": 2, "stat_ids": phys_atk},
        {"relic_kind": "일반", "slot_no": 3, "stat_ids": fp_up},
        {
            "relic_kind": "심도",
            "slot_no": 1,
            "stat_ids": phys_def + arts_slow[:1],
        },
        {"relic_kind": "심도", "slot_no": 2, "stat_ids": hp_drain[:1]},
    ]

    build1_id = ctx.build_service.add_build(
        1,
        "균형 추적",
        "HP와 공격력 위주 일반 유물, 심도는 경감+디버프",
        build1_slots,
        "추적자의 대검",
    )

    build2_slots = [
        {"relic_kind": "일반", "slot_no": 1, "stat_ids": magic_up},
        {"relic_kind": "일반", "slot_no": 2, "stat_ids": fp_up},
        {
            "relic_kind": "심도",
            "slot_no": 1,
            "stat_ids": magic_up + rune_down[:1],
        },
    ]

    build2_id = ctx.build_service.add_build(
        4,
        "마술 단검",
        "레이디 마술 강화 빌드",
        build2_slots,
        "레이디의 단검",
    )

    build3_id = ctx.build_service.add_build(
        6,
        "사령 보조",
        "유물 미설정 테스트용 빌드",
        [],
        "손가락의 성인",
    )

    log1_slots = [
        {"relic_kind": "일반", "slot_no": 1, "stat_ids": hp_up},
        {"relic_kind": "일반", "slot_no": 2, "stat_ids": phys_atk},
        {
            "relic_kind": "심도",
            "slot_no": 1,
            "stat_ids": phys_def + arts_slow[:1],
        },
    ]

    ctx.play_log_service.add_play_log(
        1,
        1,
        build1_id,
        3,
        "WIN",
        "SOLO",
        1,
        "글라디우스 3일차 클리어",
        log1_slots,
    )

    ctx.play_log_service.add_play_log(
        1,
        2,
        build1_id,
        2,
        "LOSE",
        "COOP",
        2,
        "에델레 2일차 패배",
        log1_slots,
    )

    log3_slots = [
        {"relic_kind": "일반", "slot_no": 1, "stat_ids": magic_up},
    ]

    ctx.play_log_service.add_play_log(
        4,
        3,
        build2_id,
        1,
        "QUIT",
        "SOLO",
        1,
        "그노스터 1일 중도 종료",
        log3_slots,
    )

    ctx.play_log_service.add_play_log(
        6,
        5,
        build3_id,
        2,
        "WIN",
        "SOLO",
        1,
        "유물 없이 2일차 승리",
        [],
    )

    _ = build3_id
