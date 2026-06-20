"""DuckDB Repository 구현 — Interface별 SQL·INSERT·DELETE (3.6절·4절)."""
import duckdb
import pandas as pd

from app.repositories.interfaces import (
    IBossRepository,
    IBuildItemRepository,
    IBuildQueryRepository,
    IBuildRelicSlotRepository,
    IBuildRepository,
    IItemRepository,
    IJobRepository,
    IPlayItemRepository,
    IPlayLogQueryRepository,
    IPlayLogRepository,
    IPlayRelicSlotRepository,
    IPlayerRepository,
    IRelicStatRepository,
)


def _normalize_stat_ids(raw) -> list[int]:
    """UI 체크박스 값 → stat_id 리스트 (단일·리스트·NaN 처리)."""
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return []
    if isinstance(raw, (list, tuple)):
        return [int(x) for x in raw]
    return [int(raw)]


class DuckDBJobRepository(IJobRepository):
    """job 마스터."""

    def __init__(self, conn: duckdb.DuckDBPyConnection):
        """DuckDB connection을 보관하고 SQL을 실행한다."""
        self._conn = conn

    def find_all(self) -> pd.DataFrame:
        """job 테이블 전체."""
        return self._conn.execute("SELECT job_id, name FROM job ORDER BY job_id").df()


class DuckDBPlayerRepository(IPlayerRepository):
    """3.1.1 — player JOIN job."""

    def __init__(self, conn: duckdb.DuckDBPyConnection):
        """DuckDB connection을 보관하고 SQL을 실행한다."""
        self._conn = conn

    def find_all_with_job(self) -> pd.DataFrame:
        """player INNER JOIN job — 목록 화면."""
        sql = """
            SELECT p.player_id, p.name AS player_name, j.name AS job_name,
                   p.skill_summary, p.description, p.image_path
            FROM player p
            JOIN job j ON j.job_id = p.job_id
            ORDER BY p.player_id
        """
        return self._conn.execute(sql).df()

    def find_by_id(self, player_id: int) -> dict | None:
        """PK 1건 → dict (상세 패널)."""
        sql = """
            SELECT p.player_id, p.name AS player_name, j.name AS job_name,
                   p.skill_summary, p.description, p.image_path
            FROM player p
            JOIN job j ON j.job_id = p.job_id
            WHERE p.player_id = ?
        """
        row = self._conn.execute(sql, [player_id]).fetchone()
        if row is None:
            return None
        cols = [
            "player_id",
            "player_name",
            "job_name",
            "skill_summary",
            "description",
            "image_path",
        ]
        return dict(zip(cols, row))


class DuckDBBossRepository(IBossRepository):
    """3.1.2 — boss 마스터 조회."""

    def __init__(self, conn: duckdb.DuckDBPyConnection):
        """DuckDB connection을 보관하고 SQL을 실행한다."""
        self._conn = conn

    def find_all(self) -> pd.DataFrame:
        """boss 마스터 — weakness_hint, notes 포함."""
        return self._conn.execute(
            "SELECT boss_id, name, weakness_hint, notes, image_path FROM boss ORDER BY boss_id"
        ).df()

    def find_by_id(self, boss_id: int) -> dict | None:
        """보스 1건 상세."""
        row = self._conn.execute(
            "SELECT boss_id, name, weakness_hint, notes FROM boss WHERE boss_id = ?",
            [boss_id],
        ).fetchone()
        if row is None:
            return None
        cols = ["boss_id", "name", "weakness_hint", "notes"]
        return dict(zip(cols, row))


class DuckDBItemRepository(IItemRepository):
    """item 등록·카테고리별 조회."""

    def __init__(self, conn: duckdb.DuckDBPyConnection):
        """DuckDB connection을 보관하고 SQL을 실행한다."""
        self._conn = conn

    def find_all(
        self, category: str | None = None, relic_kind: str | None = None
    ) -> pd.DataFrame:
        """동적 WHERE — category·relic_kind 필터."""
        sql = """
            SELECT item_id, name, category, relic_kind, effect_text, description
            FROM item WHERE 1=1
        """
        params: list = []
        if category:
            sql += " AND category = ?"
            params.append(category)
        if relic_kind:
            sql += " AND relic_kind = ?"
            params.append(relic_kind)
        sql += " ORDER BY category, relic_kind, item_id"
        return self._conn.execute(sql, params).df()

    def save(self, df: pd.DataFrame) -> int:
        """MAX+1 PK 수동 할당 후 INSERT."""
        row = df.iloc[0]
        next_id = self._conn.execute(
            "SELECT COALESCE(MAX(item_id), 0) + 1 FROM item"
        ).fetchone()[0]
        self._conn.execute(
            """
            INSERT INTO item (item_id, name, category, relic_kind, effect_text, description)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                int(next_id),
                str(row["name"]).strip(),
                str(row.get("category", "RELIC")),
                str(row["relic_kind"]),
                row.get("effect_text") or "",
                row.get("description") or "",
            ],
        )
        return int(next_id)

    def exists_by_name(self, name: str) -> bool:
        """이름 중복 검사 (유물 등록 전)."""
        row = self._conn.execute(
            "SELECT 1 FROM item WHERE name = ? LIMIT 1", [name.strip()]
        ).fetchone()
        return row is not None


class DuckDBRelicStatRepository(IRelicStatRepository):
    """relic_stat 마스터 — 유물·무기 스탯 선택용."""

    def __init__(self, conn: duckdb.DuckDBPyConnection):
        """DuckDB connection을 보관하고 SQL을 실행한다."""
        self._conn = conn

    def find_all(
        self,
        stat_kind: str | None = None,
        category: str | None = None,
    ) -> pd.DataFrame:
        """relic_stat — 체크박스 UI용."""
        sql = """
            SELECT stat_id, stat_kind, category, effect_name, stackable, detail
            FROM relic_stat WHERE 1=1
        """
        params: list = []
        if stat_kind:
            sql += " AND stat_kind = ?"
            params.append(stat_kind)
        if category:
            sql += " AND category = ?"
            params.append(category)
        sql += " ORDER BY stat_kind, category, stat_id"
        return self._conn.execute(sql, params).df()


class DuckDBPlayRelicSlotRepository:
    """3.1.4·3.1.5 — play_relic_slot + play_relic_slot_stat CRUD."""

    def __init__(self, conn: duckdb.DuckDBPyConnection):
        """DuckDB connection을 보관하고 SQL을 실행한다."""
        self._conn = conn

    def save(self, df: pd.DataFrame) -> None:
        """칸마다 play_relic_slot INSERT → stat_ids마다 play_relic_slot_stat INSERT."""
        for _, row in df.iterrows():
            next_id = self._conn.execute(
                "SELECT COALESCE(MAX(play_relic_slot_id), 0) + 1 FROM play_relic_slot"
            ).fetchone()[0]
            item_id = row.get("item_id")
            if pd.isna(item_id) or item_id is None or item_id == "":
                item_id = None
            else:
                item_id = int(item_id)
            self._conn.execute(
                """
                INSERT INTO play_relic_slot (
                    play_relic_slot_id, log_id, relic_kind, slot_no, item_id
                ) VALUES (?, ?, ?, ?, ?)
                """,
                [
                    int(next_id),
                    int(row["log_id"]),
                    str(row["relic_kind"]),
                    int(row["slot_no"]),
                    item_id,
                ],
            )
            stat_ids = _normalize_stat_ids(row.get("stat_ids"))
            for stat_id in stat_ids:
                link_id = self._conn.execute(
                    "SELECT COALESCE(MAX(play_relic_slot_stat_id), 0) + 1 FROM play_relic_slot_stat"
                ).fetchone()[0]
                self._conn.execute(
                    """
                    INSERT INTO play_relic_slot_stat (
                        play_relic_slot_stat_id, play_relic_slot_id, stat_id
                    ) VALUES (?, ?, ?)
                    """,
                    [int(link_id), int(next_id), int(stat_id)],
                )

    def delete_by_log_id(self, log_id: int) -> bool:
        """자식 play_relic_slot_stat 먼저, 이후 play_relic_slot."""
        slot_ids = self._conn.execute(
            "SELECT play_relic_slot_id FROM play_relic_slot WHERE log_id = ?",
            [log_id],
        ).fetchall()
        for (slot_id,) in slot_ids:
            self._conn.execute(
                "DELETE FROM play_relic_slot_stat WHERE play_relic_slot_id = ?",
                [slot_id],
            )
        self._conn.execute("DELETE FROM play_relic_slot WHERE log_id = ?", [log_id])
        return True

    def find_by_log_id(self, log_id: int) -> pd.DataFrame:
        """4-way LEFT JOIN — item·relic_stat 포함."""
        return self._conn.execute(
            """
            SELECT prs.relic_kind, prs.slot_no, i.name AS item_name,
                   rs.stat_id, rs.stat_kind, rs.effect_name, rs.detail AS stat_detail
            FROM play_relic_slot prs
            LEFT JOIN item i ON i.item_id = prs.item_id
            LEFT JOIN play_relic_slot_stat prss ON prss.play_relic_slot_id = prs.play_relic_slot_id
            LEFT JOIN relic_stat rs ON rs.stat_id = prss.stat_id
            WHERE prs.log_id = ?
            ORDER BY prs.relic_kind, prs.slot_no, rs.stat_id
            """,
            [log_id],
        ).df()


class DuckDBPlayLogRepository(IPlayLogRepository):
    """3.1.4·3.1.5 — play_log INSERT·DELETE."""

    def __init__(self, conn: duckdb.DuckDBPyConnection):
        """DuckDB connection을 보관하고 SQL을 실행한다."""
        self._conn = conn

    def save(self, df: pd.DataFrame) -> int:
        """play_log 1행 INSERT, log_id 반환."""
        row = df.iloc[0]
        next_id = self._conn.execute(
            "SELECT COALESCE(MAX(log_id), 0) + 1 FROM play_log"
        ).fetchone()[0]
        build_id = row.get("build_id")
        if pd.isna(build_id):
            build_id = None
        self._conn.execute(
            """
            INSERT INTO play_log (
                log_id, player_id, boss_id, build_id, day_reached,
                result, mode, party_size, memo
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                int(next_id),
                int(row["player_id"]),
                int(row["boss_id"]),
                int(build_id) if build_id is not None else None,
                int(row["day_reached"]),
                str(row["result"]),
                str(row["mode"]),
                int(row.get("party_size", 1)),
                row.get("memo") or "",
            ],
        )
        return int(next_id)

    def delete_by_id(self, log_id: int) -> bool:
        """play_log PK 삭제 (자식은 Service에서 선삭제)."""
        self._conn.execute("DELETE FROM play_log WHERE log_id = ?", [log_id])
        return True


class DuckDBPlayItemRepository(IPlayItemRepository):
    """play_item — 기록별 획득 아이템."""

    def __init__(self, conn: duckdb.DuckDBPyConnection):
        """DuckDB connection을 보관하고 SQL을 실행한다."""
        self._conn = conn

    def save(self, df: pd.DataFrame) -> None:
        """play_item 다건 INSERT."""
        for _, row in df.iterrows():
            next_id = self._conn.execute(
                "SELECT COALESCE(MAX(play_item_id), 0) + 1 FROM play_item"
            ).fetchone()[0]
            self._conn.execute(
                "INSERT INTO play_item (play_item_id, log_id, item_id) VALUES (?, ?, ?)",
                [int(next_id), int(row["log_id"]), int(row["item_id"])],
            )

    def delete_by_log_id(self, log_id: int) -> bool:
        """해당 log_id의 play_item 전부 삭제."""
        self._conn.execute("DELETE FROM play_item WHERE log_id = ?", [log_id])
        return True

    def find_by_log_id(self, log_id: int) -> pd.DataFrame:
        """play_item JOIN item."""
        sql = """
            SELECT pi.play_item_id, pi.log_id, pi.item_id, i.name, i.category
            FROM play_item pi
            JOIN item i ON i.item_id = pi.item_id
            WHERE pi.log_id = ?
            ORDER BY i.category, i.name
        """
        return self._conn.execute(sql, [log_id]).df()


class DuckDBBuildRelicSlotRepository(IBuildRelicSlotRepository):
    """3.1.6 — build_relic_slot + build_relic_slot_stat."""

    def __init__(self, conn: duckdb.DuckDBPyConnection):
        """DuckDB connection을 보관하고 SQL을 실행한다."""
        self._conn = conn

    def save(self, df: pd.DataFrame) -> None:
        """build_relic_slot + build_relic_slot_stat 저장."""
        for _, row in df.iterrows():
            next_id = self._conn.execute(
                "SELECT COALESCE(MAX(build_relic_slot_id), 0) + 1 FROM build_relic_slot"
            ).fetchone()[0]
            self._conn.execute(
                """
                INSERT INTO build_relic_slot (
                    build_relic_slot_id, build_id, relic_kind, slot_no
                ) VALUES (?, ?, ?, ?)
                """,
                [
                    int(next_id),
                    int(row["build_id"]),
                    str(row["relic_kind"]),
                    int(row["slot_no"]),
                ],
            )
            stat_ids = _normalize_stat_ids(row.get("stat_ids"))
            for stat_id in stat_ids:
                link_id = self._conn.execute(
                    "SELECT COALESCE(MAX(build_relic_slot_stat_id), 0) + 1 FROM build_relic_slot_stat"
                ).fetchone()[0]
                self._conn.execute(
                    """
                    INSERT INTO build_relic_slot_stat (
                        build_relic_slot_stat_id, build_relic_slot_id, stat_id
                    ) VALUES (?, ?, ?)
                    """,
                    [int(link_id), int(next_id), int(stat_id)],
                )

    def delete_by_build_id(self, build_id: int) -> bool:
        """build_relic_slot_stat → build_relic_slot 순 삭제."""
        slot_ids = self._conn.execute(
            "SELECT build_relic_slot_id FROM build_relic_slot WHERE build_id = ?",
            [build_id],
        ).fetchall()
        for (slot_id,) in slot_ids:
            self._conn.execute(
                "DELETE FROM build_relic_slot_stat WHERE build_relic_slot_id = ?",
                [slot_id],
            )
        self._conn.execute("DELETE FROM build_relic_slot WHERE build_id = ?", [build_id])
        return True

    def find_by_build_id(self, build_id: int) -> pd.DataFrame:
        """빌드 유물 슬롯 + relic_stat JOIN."""
        return self._conn.execute(
            """
            SELECT brs.relic_kind, brs.slot_no,
                   rs.stat_id, rs.stat_kind, rs.effect_name, rs.detail AS stat_detail
            FROM build_relic_slot brs
            LEFT JOIN build_relic_slot_stat brss ON brss.build_relic_slot_id = brs.build_relic_slot_id
            LEFT JOIN relic_stat rs ON rs.stat_id = brss.stat_id
            WHERE brs.build_id = ?
            ORDER BY brs.relic_kind, brs.slot_no, rs.stat_id
            """,
            [build_id],
        ).df()


class DuckDBBuildRepository(IBuildRepository):
    """3.1.6 — build CRUD, 삭제 시 play_log 참조 검사."""

    def __init__(self, conn: duckdb.DuckDBPyConnection):
        """DuckDB connection을 보관하고 SQL을 실행한다."""
        self._conn = conn

    def find_all(self) -> pd.DataFrame:
        """build JOIN player — 목록."""
        sql = """
            SELECT b.build_id, b.player_id, p.name AS player_name,
                   b.name AS build_name, b.description
            FROM build b
            JOIN player p ON p.player_id = b.player_id
            ORDER BY p.name, b.name
        """
        return self._conn.execute(sql).df()

    def find_by_player(self, player_id: int) -> pd.DataFrame:
        """캐릭터별 빌드 드롭다운."""
        return self._conn.execute(
            """
            SELECT build_id, player_id, name AS build_name, description
            FROM build WHERE player_id = ? ORDER BY name
            """,
            [player_id],
        ).df()

    def find_by_player_and_name(self, player_id: int, name: str) -> dict | None:
        """UNIQUE (player_id, name) 중복 검사용."""
        row = self._conn.execute(
            """
            SELECT build_id, player_id, name AS build_name, description
            FROM build WHERE player_id = ? AND name = ?
            """,
            [player_id, name],
        ).fetchone()
        if row is None:
            return None
        cols = ["build_id", "player_id", "build_name", "description"]
        return dict(zip(cols, row))

    def save(self, df: pd.DataFrame) -> int:
        """build 헤더 INSERT."""
        row = df.iloc[0]
        next_id = self._conn.execute(
            "SELECT COALESCE(MAX(build_id), 0) + 1 FROM build"
        ).fetchone()[0]
        self._conn.execute(
            """
            INSERT INTO build (build_id, player_id, name, description)
            VALUES (?, ?, ?, ?)
            """,
            [
                int(next_id),
                int(row["player_id"]),
                str(row["name"]),
                row.get("description") or "",
            ],
        )
        return int(next_id)

    def delete_by_id(self, build_id: int) -> bool:
        """play_log FK 참조 시 ValueError — 기록 선삭제 필요."""
        # play_log에 build_id가 남아 있으면 삭제 불가
        refs = self._conn.execute(
            "SELECT COUNT(*) FROM play_log WHERE build_id = ?",
            [build_id],
        ).fetchone()[0]
        if refs > 0:
            raise ValueError(
                f"이 빌드를 지정한 플레이 기록이 {refs}건 있어 삭제할 수 없습니다. "
                "해당 기록을 먼저 삭제한 뒤 다시 시도하세요."
            )
        self._conn.execute("DELETE FROM build WHERE build_id = ?", [build_id])
        return True


class DuckDBBuildItemRepository(IBuildItemRepository):
    """build_item — 빌드별 장착 아이템."""

    def __init__(self, conn: duckdb.DuckDBPyConnection):
        """DuckDB connection을 보관하고 SQL을 실행한다."""
        self._conn = conn

    def save(self, df: pd.DataFrame) -> None:
        """build_item INSERT (role=목표무기 등)."""
        for _, row in df.iterrows():
            next_id = self._conn.execute(
                "SELECT COALESCE(MAX(build_item_id), 0) + 1 FROM build_item"
            ).fetchone()[0]
            self._conn.execute(
                """
                INSERT INTO build_item (build_item_id, build_id, item_id, role)
                VALUES (?, ?, ?, ?)
                """,
                [
                    int(next_id),
                    int(row["build_id"]),
                    int(row["item_id"]),
                    str(row["role"]),
                ],
            )

    def find_by_build_id(self, build_id: int) -> pd.DataFrame:
        """build_item JOIN item."""
        sql = """
            SELECT bi.build_item_id, bi.build_id, bi.item_id, bi.role,
                   i.name AS item_name, i.category
            FROM build_item bi
            JOIN item i ON i.item_id = bi.item_id
            WHERE bi.build_id = ?
            ORDER BY bi.role, i.name
        """
        return self._conn.execute(sql, [build_id]).df()

    def delete_by_build_id(self, build_id: int) -> bool:
        """빌드에 연결된 build_item 전부 삭제."""
        self._conn.execute("DELETE FROM build_item WHERE build_id = ?", [build_id])
        return True


class DuckDBBuildQueryRepository(IBuildQueryRepository):
    """3.1.7·3.1.8 — v_build_win_rate, v_target_weapon_win_rate VIEW."""

    def __init__(self, conn: duckdb.DuckDBPyConnection):
        """DuckDB connection을 보관하고 SQL을 실행한다."""
        self._conn = conn

    def find_win_rate_by_build(self, player_id: int | None = None) -> pd.DataFrame:
        """v_build_win_rate VIEW — player_id 서브쿼리 필터."""
        sql = """
            SELECT player_name, build_name, total_runs, wins, win_rate_pct
            FROM v_build_win_rate
        """
        params: list = []
        if player_id is not None:
            sql = """
                SELECT player_name, build_name, total_runs, wins, win_rate_pct
                FROM v_build_win_rate
                WHERE build_id IN (SELECT build_id FROM build WHERE player_id = ?)
                ORDER BY win_rate_pct DESC
            """
            params = [player_id]
        else:
            sql += " ORDER BY player_name, win_rate_pct DESC"
        return self._conn.execute(sql, params).df()

    def find_target_weapon_win_rate(self) -> pd.DataFrame:
        """v_target_weapon_win_rate VIEW."""
        return self._conn.execute(
            """
            SELECT build_name, weapon_status, total_runs, wins, win_rate_pct
            FROM v_target_weapon_win_rate
            ORDER BY build_name, weapon_status
            """
        ).df()


class DuckDBPlayLogQueryRepository(IPlayLogQueryRepository):
    """3.1.3·3.1.7 — JOIN 통합 조회, LEFT JOIN 미플레이 캐릭터."""

    def __init__(self, conn: duckdb.DuckDBPyConnection):
        """DuckDB connection을 보관하고 SQL을 실행한다."""
        self._conn = conn

    def find_integrated_logs(
        self,
        player_id: int | None = None,
        boss_id: int | None = None,
        result: str | None = None,
    ) -> pd.DataFrame:
        """3.1.3 — 4테이블 JOIN + 동적 WHERE."""
        sql = """
            SELECT pl.log_id, pl.played_at, p.name AS player_name,
                   j.name AS job_name, b.name AS boss_name,
                   bd.name AS build_name, pl.day_reached, pl.result, pl.mode, pl.memo
            FROM play_log pl
            JOIN player p ON p.player_id = pl.player_id
            JOIN job j ON j.job_id = p.job_id
            JOIN boss b ON b.boss_id = pl.boss_id
            LEFT JOIN build bd ON bd.build_id = pl.build_id
            WHERE 1=1
        """
        params: list = []
        if player_id is not None:
            sql += " AND pl.player_id = ?"
            params.append(player_id)
        if boss_id is not None:
            sql += " AND pl.boss_id = ?"
            params.append(boss_id)
        if result is not None:
            sql += " AND pl.result = ?"
            params.append(result)
        sql += " ORDER BY pl.played_at DESC"
        return self._conn.execute(sql, params).df()

    def find_unplayed_players(self) -> pd.DataFrame:
        """3.1.8 — LEFT JOIN play_log WHERE log_id IS NULL."""
        sql = """
            SELECT p.name AS player_name, j.name AS job_name
            FROM player p
            JOIN job j ON j.job_id = p.job_id
            LEFT JOIN play_log pl ON pl.player_id = p.player_id
            WHERE pl.log_id IS NULL
            ORDER BY p.name
        """
        return self._conn.execute(sql).df()

    def find_log_detail(self, log_id: int) -> pd.DataFrame:
        """v_play_log_detail VIEW."""
        return self._conn.execute(
            "SELECT * FROM v_play_log_detail WHERE log_id = ?",
            [log_id],
        ).df()

    def find_relic_slots(self, log_id: int) -> pd.DataFrame:
        """v_play_relic_detail VIEW."""
        return self._conn.execute(
            "SELECT * FROM v_play_relic_detail WHERE log_id = ? ORDER BY relic_kind, slot_no",
            [log_id],
        ).df()
