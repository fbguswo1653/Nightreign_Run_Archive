"""Repository Interface — Service가 의존하는 추상 계층 (3.6절).

각 Interface는 Use Case·테이블 단위로 분리되어 있으며,
DuckDB 구현체(duckdb_repos.py)가 SQL을 담당한다.
"""
from abc import ABC, abstractmethod

import pandas as pd


class IJobRepository(ABC):
    """직업(job) 마스터 조회."""

    @abstractmethod
    def find_all(self) -> pd.DataFrame:
        """job_id, name 목록."""
        pass


class IPlayerRepository(ABC):
    """캐릭터(player) — job JOIN 조회."""

    @abstractmethod
    def find_all_with_job(self) -> pd.DataFrame:
        """목록 화면 — player INNER JOIN job."""
        pass

    @abstractmethod
    def find_by_id(self, player_id: int) -> dict | None:
        """PK 1건 상세. 없으면 None."""
        pass


class IBossRepository(ABC):
    """보스(boss) 마스터 조회."""

    @abstractmethod
    def find_all(self) -> pd.DataFrame:
        """보스 전체 — weakness_hint, notes, image_path."""
        pass

    @abstractmethod
    def find_by_id(self, boss_id: int) -> dict | None:
        """보스 1건."""
        pass


class IItemRepository(ABC):
    """아이템(item) — 무기·유물 등록·중복 검사."""

    @abstractmethod
    def find_all(
        self, category: str | None = None, relic_kind: str | None = None
    ) -> pd.DataFrame:
        """category(WEAPON/RELIC)·relic_kind(일반/심도) 필터."""
        pass

    @abstractmethod
    def save(self, df: pd.DataFrame) -> int:
        """INSERT 후 item_id 반환."""
        pass

    @abstractmethod
    def exists_by_name(self, name: str) -> bool:
        """이름 UNIQUE 검사."""
        pass


class IRelicStatRepository(ABC):
    """유물 스탯(relic_stat) 마스터."""

    @abstractmethod
    def find_all(
        self,
        stat_kind: str | None = None,
        category: str | None = None,
    ) -> pd.DataFrame:
        """stat_kind(버프/디버프)·category 필터."""
        pass


class IPlayRelicSlotRepository(ABC):
    """플레이 기록별 유물 슬롯·스탯 연결 (play_relic_slot, play_relic_slot_stat)."""

    @abstractmethod
    def save(self, df: pd.DataFrame) -> None:
        """슬롯 INSERT + stat_ids마다 연결 테이블 INSERT."""
        pass

    @abstractmethod
    def delete_by_log_id(self, log_id: int) -> bool:
        """log_id에 속한 슬롯·스탯 전부 삭제."""
        pass

    @abstractmethod
    def find_by_log_id(self, log_id: int) -> pd.DataFrame:
        """item·relic_stat JOIN 조회."""
        pass


class IPlayLogRepository(ABC):
    """플레이 기록(play_log) INSERT·DELETE."""

    @abstractmethod
    def save(self, df: pd.DataFrame) -> int:
        """play_log 1행 INSERT, log_id 반환."""
        pass

    @abstractmethod
    def delete_by_id(self, log_id: int) -> bool:
        """play_log PK 삭제 (자식은 선삭제 필요)."""
        pass


class IPlayItemRepository(ABC):
    """플레이 기록에 연결된 아이템(play_item)."""

    @abstractmethod
    def save(self, df: pd.DataFrame) -> None:
        """획득 아이템 다건 INSERT."""
        pass

    @abstractmethod
    def delete_by_log_id(self, log_id: int) -> bool:
        """해당 판 play_item 전부 삭제."""
        pass

    @abstractmethod
    def find_by_log_id(self, log_id: int) -> pd.DataFrame:
        """play_item JOIN item."""
        pass


class IBuildRepository(ABC):
    """빌드(build) CRUD — play_log 참조 시 삭제 차단."""

    @abstractmethod
    def find_all(self) -> pd.DataFrame:
        """build JOIN player 목록."""
        pass

    @abstractmethod
    def find_by_player(self, player_id: int) -> pd.DataFrame:
        """캐릭터별 빌드."""
        pass

    @abstractmethod
    def find_by_player_and_name(self, player_id: int, name: str) -> dict | None:
        """(player_id, name) 중복 검사."""
        pass

    @abstractmethod
    def save(self, df: pd.DataFrame) -> int:
        """build INSERT, build_id 반환."""
        pass

    @abstractmethod
    def delete_by_id(self, build_id: int) -> bool:
        """play_log FK 있으면 예외."""
        pass


class IBuildRelicSlotRepository(ABC):
    """빌드 유물 슬롯·스탯(build_relic_slot, build_relic_slot_stat)."""

    @abstractmethod
    def save(self, df: pd.DataFrame) -> None:
        """슬롯 + 스탯 연결 저장."""
        pass

    @abstractmethod
    def find_by_build_id(self, build_id: int) -> pd.DataFrame:
        """relic_stat JOIN."""
        pass

    @abstractmethod
    def delete_by_build_id(self, build_id: int) -> bool:
        """빌드의 슬롯·스탯 전부 삭제."""
        pass


class IBuildItemRepository(ABC):
    """빌드에 연결된 아이템(build_item)."""

    @abstractmethod
    def save(self, df: pd.DataFrame) -> None:
        """목표무기 등 INSERT."""
        pass

    @abstractmethod
    def find_by_build_id(self, build_id: int) -> pd.DataFrame:
        """build_item JOIN item."""
        pass

    @abstractmethod
    def delete_by_build_id(self, build_id: int) -> bool:
        """빌드의 build_item 전부 삭제."""
        pass


class IBuildQueryRepository(ABC):
    """빌드 승률·목표무기 통계 VIEW 조회."""

    @abstractmethod
    def find_win_rate_by_build(self, player_id: int | None = None) -> pd.DataFrame:
        """v_build_win_rate — player_id 선택 시 필터."""
        pass

    @abstractmethod
    def find_target_weapon_win_rate(self) -> pd.DataFrame:
        """v_target_weapon_win_rate."""
        pass


class IPlayLogQueryRepository(ABC):
    """플레이 기록 통합 조회·미플레이 캐릭터·유물 슬롯."""

    @abstractmethod
    def find_integrated_logs(
        self,
        player_id: int | None = None,
        boss_id: int | None = None,
        result: str | None = None,
    ) -> pd.DataFrame:
        """play_log 4테이블 JOIN + 동적 WHERE."""
        pass

    @abstractmethod
    def find_unplayed_players(self) -> pd.DataFrame:
        """LEFT JOIN play_log WHERE log_id IS NULL."""
        pass

    @abstractmethod
    def find_log_detail(self, log_id: int) -> pd.DataFrame:
        """v_play_log_detail VIEW."""
        pass

    @abstractmethod
    def find_relic_slots(self, log_id: int) -> pd.DataFrame:
        """v_play_relic_detail VIEW."""
        pass
