"""Use Case별 비즈니스 로직 (Service 계층).

UI(NightreignApp)는 SQL을 직접 실행하지 않고 Service만 호출한다.
Service는 입력 검증·트랜잭션 순서를 담당하고, 실제 SQL은 Repository에 위임한다.
"""
import pandas as pd

from app.repositories.interfaces import (
    IBossRepository,
    IBuildItemRepository,
    IBuildQueryRepository,
    IBuildRelicSlotRepository,
    IBuildRepository,
    IItemRepository,
    IPlayItemRepository,
    IPlayLogQueryRepository,
    IPlayLogRepository,
    IPlayRelicSlotRepository,
    IPlayerRepository,
    IRelicStatRepository,
)


class PlayerService:
    """3.1.1 플레이 캐릭터·직업 조회."""

    def __init__(self, player_repo: IPlayerRepository):
        """IPlayerRepository를 주입받아 캐릭터 조회 Use Case를 처리한다."""
        # Repository Interface 주입 — DuckDB 구현체와 분리
        self._player_repo = player_repo

    def get_players_with_job(self) -> pd.DataFrame:
        """캐릭터 목록. player INNER JOIN job."""
        return self._player_repo.find_all_with_job()

    def get_player(self, player_id: int) -> dict | None:
        """선택 캐릭터 상세(이미지·스킬·스토리). 없으면 None."""
        return self._player_repo.find_by_id(player_id)


class BossService:
    """3.1.2 보스 목록 조회."""

    def __init__(self, boss_repo: IBossRepository):
        """IBossRepository를 주입받는다."""
        self._boss_repo = boss_repo

    def get_all_bosses(self) -> pd.DataFrame:
        """보스 마스터 전체 — 약점·메모·이미지 경로 포함."""
        return self._boss_repo.find_all()


class ItemService:
    """item 마스터(무기·유물). 빌드·기록 UI 드롭다운 데이터."""

    def __init__(self, item_repo: IItemRepository):
        """IItemRepository를 주입받는다."""
        self._item_repo = item_repo

    def get_items(
        self, category: str | None = None, relic_kind: str | None = None
    ) -> pd.DataFrame:
        """카테고리(WEAPON/RELIC 등)·유물 종류(일반/심도)로 필터."""
        return self._item_repo.find_all(category, relic_kind)

    def get_relics(self, relic_kind: str | None = None) -> pd.DataFrame:
        """유물만 조회 — category='RELIC' 고정."""
        return self._item_repo.find_all("RELIC", relic_kind)

    def add_relic(
        self,
        name: str,
        relic_kind: str,
        effect_text: str = "",
        description: str = "",
    ) -> int:
        """유물 신규 등록. 이름 중복·종류 검증 후 INSERT."""
        name = name.strip()
        if not name:
            raise ValueError("유물 이름을 입력하세요.")
        if relic_kind not in ("일반", "심도"):
            raise ValueError("유물 종류는 일반 또는 심도만 선택할 수 있습니다.")
        # UNIQUE(name) 대응 — 사전 검사
        if self._item_repo.exists_by_name(name):
            raise ValueError("이미 등록된 유물 이름입니다: " + name)
        df = pd.DataFrame(
            [
                {
                    "name": name,
                    "category": "RELIC",
                    "relic_kind": relic_kind,
                    "effect_text": effect_text.strip(),
                    "description": description.strip(),
                }
            ]
        )
        return self._item_repo.save(df)


class RelicStatService:
    """relic_stat 마스터 — 유물 체크박스(버프/디버프) 목록."""

    def __init__(self, stat_repo: IRelicStatRepository):
        """IRelicStatRepository를 주입받는다."""
        self._stat_repo = stat_repo

    def get_stats(
        self,
        stat_kind: str | None = None,
        category: str | None = None,
    ) -> pd.DataFrame:
        """stat_kind(버프/디버프)·category(공격/방어 등) 필터."""
        return self._stat_repo.find_all(stat_kind, category)

    def get_buff_stats(self) -> pd.DataFrame:
        """일반 유물 3칸 — 버프만 (칸당 최대 3개)."""
        return self._stat_repo.find_all("버프")

    def get_all_for_depth(self) -> pd.DataFrame:
        """심도 유물 3칸 — 버프+디버프 모두 선택 가능."""
        return self._stat_repo.find_all()


class BuildService:
    """3.1.6 빌드(컨셉) 등록·조회·삭제."""

    def __init__(
        self,
        build_repo: IBuildRepository,
        build_item_repo: IBuildItemRepository,
        build_relic_slot_repo: IBuildRelicSlotRepository,
        item_repo: IItemRepository,
    ):
        """빌드·빌드아이템·빌드슬롯·item Repository 4개를 주입받는다."""
        self._build_repo = build_repo
        self._build_item_repo = build_item_repo
        self._build_relic_slot_repo = build_relic_slot_repo
        self._item_repo = item_repo  # 목표 무기 item_id 조회용

    def get_all_builds(self) -> pd.DataFrame:
        """빌드 목록 — build JOIN player."""
        return self._build_repo.find_all()

    def get_builds_by_player(self, player_id: int) -> pd.DataFrame:
        """기록 추가 화면 — 선택 캐릭터의 빌드 드롭다운."""
        return self._build_repo.find_by_player(player_id)

    def get_build_items(self, build_id: int) -> pd.DataFrame:
        """build_item JOIN item — 목표 무기 등."""
        return self._build_item_repo.find_by_build_id(build_id)

    def get_build_relic_slots(self, build_id: int) -> pd.DataFrame:
        """build_relic_slot + build_relic_slot_stat + relic_stat."""
        return self._build_relic_slot_repo.find_by_build_id(build_id)

    def get_build_target_weapon(self, build_id: int) -> str | None:
        """빌드에 연결된 목표 무기 이름. 없으면 None."""
        items = self._build_item_repo.find_by_build_id(build_id)
        if items.empty:
            return None
        weapons = items[items["category"] == "WEAPON"]
        if weapons.empty:
            return None
        return str(weapons.iloc[0]["item_name"])

    def add_build(
        self,
        player_id: int,
        name: str,
        description: str,
        relic_slots: list[dict],
        target_weapon_name: str,
    ) -> int:
        """빌드 1건 저장 — build → build_relic_slot → build_item 순."""
        # (player_id, name) UNIQUE 제약 — 중복 이름 방지
        dup = self._build_repo.find_by_player_and_name(player_id, name.strip())
        if dup is not None:
            raise ValueError("같은 캐릭터에 동일한 빌드 이름이 이미 있습니다.")
        weapon_id = None
        weapon_name = target_weapon_name.strip()
        if weapon_name:
            weapon_id = self._lookup_weapon(weapon_name)
            if weapon_id is None:
                raise ValueError("등록되지 않은 무기: " + weapon_name)
        # 1) build 헤더 INSERT
        build_df = pd.DataFrame(
            [{"player_id": player_id, "name": name, "description": description}]
        )
        build_id = self._build_repo.save(build_df)
        # 2) 유물 슬롯·스탯 (빈 칸은 건너뜀)
        rows = []
        for slot in relic_slots:
            if not _slot_has_content(slot):
                continue
            rows.append({"build_id": build_id, **slot})
        if rows:
            self._build_relic_slot_repo.save(pd.DataFrame(rows))
        # 3) 목표 무기 (선택 시)
        if weapon_id is not None:
            self._build_item_repo.save(
                pd.DataFrame(
                    [
                        {
                            "build_id": build_id,
                            "item_id": weapon_id,
                            "role": "목표무기",
                        }
                    ]
                )
            )
        return build_id

    def delete_build(self, build_id: int) -> None:
        """자식 테이블 먼저 삭제. play_log 참조는 Repository에서 검사."""
        self._build_relic_slot_repo.delete_by_build_id(build_id)
        self._build_item_repo.delete_by_build_id(build_id)
        self._build_repo.delete_by_id(build_id)

    def _lookup_weapon(self, name: str) -> int | None:
        """item 마스터에서 WEAPON category 이름으로 item_id 검색."""
        df = self._item_repo.find_all("WEAPON")
        for _, row in df.iterrows():
            if str(row["name"]) == name:
                return int(row["item_id"])
        return None


class PlayLogService:
    """3.1.3~3.1.5 플레이 기록 조회·추가·삭제."""

    def __init__(
        self,
        log_repo: IPlayLogRepository,
        play_item_repo: IPlayItemRepository,
        relic_slot_repo: IPlayRelicSlotRepository,
        query_repo: IPlayLogQueryRepository,
    ):
        """play_log·play_item·relic_slot·query Repository 4개를 주입받는다."""
        self._log_repo = log_repo
        self._play_item_repo = play_item_repo
        self._relic_slot_repo = relic_slot_repo
        self._query_repo = query_repo  # JOIN·VIEW 조회 전용

    def get_integrated_logs(
        self,
        player_id: int | None = None,
        boss_id: int | None = None,
        result: str | None = None,
    ) -> pd.DataFrame:
        """3.1.3 — play_log JOIN player, job, boss LEFT JOIN build."""
        return self._query_repo.find_integrated_logs(player_id, boss_id, result)

    def get_log_detail(self, log_id: int) -> pd.DataFrame:
        """v_play_log_detail VIEW — 판 상세 헤더."""
        return self._query_repo.find_log_detail(log_id)

    def get_relic_slots(self, log_id: int) -> pd.DataFrame:
        """v_play_relic_detail VIEW — 해당 판 유물·스탯."""
        return self._query_repo.find_relic_slots(log_id)

    def add_play_log(
        self,
        player_id: int,
        boss_id: int,
        build_id: int | None,
        day_reached: int,
        result: str,
        mode: str,
        party_size: int,
        memo: str,
        relic_slots: list[dict],
    ) -> int:
        """3.1.4·3.1.5 — play_log INSERT 후 play_relic_slot·stat 저장."""
        log_df = pd.DataFrame(
            [
                {
                    "player_id": player_id,
                    "boss_id": boss_id,
                    "build_id": build_id,  # NULL 허용 — 빌드 미선택 가능
                    "day_reached": day_reached,
                    "result": result,  # WIN / LOSE / QUIT
                    "mode": mode,  # SOLO / COOP
                    "party_size": party_size,
                    "memo": memo,
                }
            ]
        )
        log_id = self._log_repo.save(log_df)
        rows = []
        for slot in relic_slots:
            if not _slot_has_content(slot):
                continue
            rows.append({"log_id": log_id, **slot})
        if rows:
            self._relic_slot_repo.save(pd.DataFrame(rows))
        return log_id

    def delete_play_log(self, log_id: int) -> None:
        """FK 의존 순서: play_relic_slot_stat → play_relic_slot → play_item → play_log."""
        self._relic_slot_repo.delete_by_log_id(log_id)
        self._play_item_repo.delete_by_log_id(log_id)
        self._log_repo.delete_by_id(log_id)


def _slot_has_content(slot: dict) -> bool:
    """유물 칸에 item_id 또는 stat_ids가 하나라도 있으면 저장 대상."""
    if slot.get("item_id"):
        return True
    stat_ids = slot.get("stat_ids") or []
    return len(stat_ids) > 0


class StatsService:
    """3.1.7~3.1.8 통계 — VIEW·LEFT JOIN 조회."""

    def __init__(
        self, build_query_repo: IBuildQueryRepository, query_repo: IPlayLogQueryRepository
    ):
        """빌드 통계 VIEW·플레이 로그 조회 Repository를 주입받는다."""
        self._build_query_repo = build_query_repo
        self._query_repo = query_repo

    def get_build_win_rates(self, player_id: int | None = None) -> pd.DataFrame:
        """v_build_win_rate — 캐릭터 필터 선택 시 해당 player 빌드만."""
        return self._build_query_repo.find_win_rate_by_build(player_id)

    def get_target_weapon_win_rates(self) -> pd.DataFrame:
        """v_target_weapon_win_rate — 목표무기 획득/미획득/미설정별 승률."""
        return self._build_query_repo.find_target_weapon_win_rate()

    def get_unplayed_players(self) -> pd.DataFrame:
        """3.1.8 — play_log에 한 번도 없는 캐릭터 (LEFT JOIN + IS NULL)."""
        return self._query_repo.find_unplayed_players()
