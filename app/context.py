"""DuckDB 연결과 Repository·Service 의존성 조립 (DI 컨테이너)."""
import duckdb

from app.db import ensure_database
from app.repositories.duckdb_repos import (
    DuckDBBossRepository,
    DuckDBBuildItemRepository,
    DuckDBBuildQueryRepository,
    DuckDBBuildRelicSlotRepository,
    DuckDBBuildRepository,
    DuckDBItemRepository,
    DuckDBPlayItemRepository,
    DuckDBPlayLogQueryRepository,
    DuckDBPlayLogRepository,
    DuckDBPlayRelicSlotRepository,
    DuckDBPlayerRepository,
    DuckDBRelicStatRepository,
)
from app.services import (
    BossService,
    BuildService,
    ItemService,
    PlayLogService,
    PlayerService,
    RelicStatService,
    StatsService,
)


class AppContext:
    """UI(NightreignApp)가 사용하는 Service 인스턴스를 한곳에 보관한다."""

    def __init__(self, conn: duckdb.DuckDBPyConnection | None = None):
        """DB 연결 확보 후 Repository 13개·Service 7개를 생성·할당한다."""
        # DB 없으면 schema/nightreign.duckdb.sql 로 생성·마이그레이션
        self.conn = conn or ensure_database()
        # --- Repository 13개 (Interface 구현체) ---
        player_repo = DuckDBPlayerRepository(self.conn)
        boss_repo = DuckDBBossRepository(self.conn)
        item_repo = DuckDBItemRepository(self.conn)
        build_repo = DuckDBBuildRepository(self.conn)
        build_item_repo = DuckDBBuildItemRepository(self.conn)
        build_relic_slot_repo = DuckDBBuildRelicSlotRepository(self.conn)
        log_repo = DuckDBPlayLogRepository(self.conn)
        play_item_repo = DuckDBPlayItemRepository(self.conn)
        relic_slot_repo = DuckDBPlayRelicSlotRepository(self.conn)
        relic_stat_repo = DuckDBRelicStatRepository(self.conn)
        build_query_repo = DuckDBBuildQueryRepository(self.conn)  # 승률 VIEW
        query_repo = DuckDBPlayLogQueryRepository(self.conn)  # JOIN 조회

        # --- Service (Use Case별 진입점) ---
        self.player_service = PlayerService(player_repo)
        self.boss_service = BossService(boss_repo)
        self.item_service = ItemService(item_repo)
        self.relic_stat_service = RelicStatService(relic_stat_repo)
        self.build_service = BuildService(
            build_repo, build_item_repo, build_relic_slot_repo, item_repo
        )
        self.play_log_service = PlayLogService(
            log_repo, play_item_repo, relic_slot_repo, query_repo
        )
        # 통계 화면 — VIEW·LEFT JOIN 전용
        self.stats_service = StatsService(build_query_repo, query_repo)
