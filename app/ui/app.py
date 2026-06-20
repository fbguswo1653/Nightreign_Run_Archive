"""Flet UI — Use Case별 화면(show_*)과 Service 호출."""
import flet as ft
import pandas as pd

from app.context import AppContext
from app.ui.helpers import (
    RelicLoadoutForm,
    WeaponPicker,
    back_button,
    boss_list_view,
    dropdown_from_df,
    entity_image,
    format_relic_slot_lines,
    player_detail_controls,
    result_label,
    show_message,
    weapon_status_label,
)


class NightreignApp:
    """사이드바 메뉴 + 콘텐츠 영역을 전환하는 메인 UI."""

    MENU = [
        ("캐릭터", "players", "show_players"),
        ("보스", "bosses", "show_bosses"),
        ("빌드", "builds", "show_builds"),
        ("플레이 기록", "logs", "show_logs"),
        ("기록 추가", "log_add", "show_log_add"),
        ("통계", "stats", "show_stats"),
    ]

    def __init__(self, page: ft.Page, ctx: AppContext):
        """Flet Page와 AppContext를 받아 사이드바·콘텐츠 레이아웃을 구성한다."""
        # Page·AppContext — UI는 ctx.xxx_service 만 사용
        self.page = page
        self.ctx = ctx
        self.page.title = "Nightreign Run Archive"
        self._active_key: str | None = None
        self._nav_wraps: dict[str, ft.Container] = {}
        self.content = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=8)
        sidebar = self._build_sidebar()
        self.page.add(
            ft.Row(
                [
                    sidebar,
                    ft.VerticalDivider(width=1),
                    ft.Container(
                        content=self.content,
                        expand=True,
                        padding=ft.Padding.only(left=16, top=4, right=4),
                    ),
                ],
                expand=True,
                vertical_alignment=ft.CrossAxisAlignment.STRETCH,
            )
        )

    def _build_sidebar(self) -> ft.Container:
        """좌측 6개 메뉴 버튼과 show_* 핸들러를 생성한다."""
        # 좌측 MENU 항목 → show_* 핸들러 연결
        nav_col = ft.Column(spacing=4, tight=True)
        nav_col.controls.append(
            ft.Text("Nightreign Run Archive", size=15, weight=ft.FontWeight.BOLD)
        )
        nav_col.controls.append(ft.Text("밤의 통치자 플레이 로그", size=11))
        nav_col.controls.append(ft.Divider())
        for label, key, method_name in self.MENU:
            handler = getattr(self, method_name)
            btn = ft.TextButton(
                label,
                on_click=lambda e, k=key, h=handler: self._navigate(k, h),
                width=168,
            )
            wrap = ft.Container(content=btn, border_radius=8)
            self._nav_wraps[key] = wrap
            nav_col.controls.append(wrap)
        return ft.Container(width=200, content=nav_col, padding=12)

    def _update_nav_style(self) -> None:
        """현재 선택된 메뉴 버튼 배경색을 강조 표시한다."""
        for key, wrap in self._nav_wraps.items():
            wrap.bgcolor = (
                ft.Colors.PRIMARY_CONTAINER
                if key == self._active_key
                else None
            )

    def _navigate(self, key: str, handler) -> None:
        """메뉴 key 저장 → 스타일 갱신 → 해당 show_* 화면 호출."""
        # 사이드바 하이라이트 + 화면 전환
        self._active_key = key
        self._update_nav_style()
        handler()

    def _set_content(self, controls: list[ft.Control]) -> None:
        """우측 콘텐츠 영역을 controls 리스트로 교체·갱신한다."""
        self.content.controls.clear()
        self.content.controls.extend(controls)
        self.page.update()

    def show_home(self, _=None) -> None:
        """앱 시작 시 캐릭터 목록으로 이동."""
        self._navigate("players", self.show_players)

    def show_players(self, _=None) -> None:
        """3.1.1 — 캐릭터·직업 목록 및 상세(스토리 분리)."""
        # Service → player JOIN job DataFrame
        df = self.ctx.player_service.get_players_with_job()
        detail = ft.Column(spacing=8)

        def on_row_click(player_id: int):
            """ListTile 클릭 — PlayerService.get_player로 하단 상세 패널을 갱신한다."""
            # ListTile 클릭 → 하단 상세 패널 갱신
            info = self.ctx.player_service.get_player(player_id)
            if not info:
                return
            detail.controls.clear()
            detail.controls.extend(player_detail_controls(info))
            self.page.update()

        rows = []
        for _, row in df.iterrows():
            pid = int(row["player_id"])
            rows.append(
                ft.ListTile(
                    leading=entity_image(row.get("image_path"), 44),
                    title=ft.Text(str(row["player_name"])),
                    on_click=lambda e, p=pid: on_row_click(p),
                )
            )

        self._set_content(
            [
                ft.Text("캐릭터 목록", size=20),
                ft.ListView(controls=rows, expand=True, height=280),
                ft.Divider(),
                ft.Text("상세", size=16),
                detail,
            ]
        )

    def show_bosses(self, _=None) -> None:
        """3.1.2 — 보스 목록·메모 표시."""
        df = self.ctx.boss_service.get_all_bosses()
        self._set_content(
            [
                ft.Text("보스 목록", size=20),
                boss_list_view(df),
            ]
        )

    def show_builds(self, _=None) -> None:
        """3.1.6 — 빌드 목록·상세·삭제(play_log 참조 시 Service에서 차단)."""
        df = self.ctx.build_service.get_all_builds()
        detail = ft.Column(spacing=4)

        def show_build_detail(build_id: int, build_name: str):
            """빌드 행 클릭 — 유물 슬롯·목표 무기를 하단 detail에 표시한다."""
            # build_item·build_relic_slot 조회 → 유물·목표무기 표시
            items = self.ctx.build_service.get_build_items(build_id)
            slots = self.ctx.build_service.get_build_relic_slots(build_id)
            detail.controls.clear()
            detail.controls.append(ft.Text(f"빌드: {build_name}", size=16))
            slot_lines = format_relic_slot_lines(slots)
            if slot_lines:
                detail.controls.append(ft.Text("유물 구성"))
                for line in slot_lines:
                    detail.controls.append(ft.Text(line))
            else:
                detail.controls.append(ft.Text("유물 스탯 없음"))
            if items.empty:
                detail.controls.append(ft.Text("목표 무기: 미설정"))
            else:
                for _, it in items.iterrows():
                    if str(it.get("category")) == "WEAPON":
                        detail.controls.append(
                            ft.Text(f"목표 무기: {it['item_name']}")
                        )
            self.page.update()

        def delete_build(build_id: int, build_name: str):
            """빌드 삭제 버튼 — BuildService.delete_build 호출, 참조 시 SnackBar 오류."""
            # play_log 참조 시 Repository ValueError → SnackBar
            try:
                self.ctx.build_service.delete_build(build_id)
            except Exception as ex:
                show_message(self.page, str(ex))
                return
            show_message(self.page, f"빌드 '{build_name}' 삭제되었습니다.")
            self.show_builds()

        rows = []
        for _, row in df.iterrows():
            bid = int(row["build_id"])
            bname = str(row["build_name"])
            rows.append(
                ft.Row(
                    [
                        ft.ListTile(
                            title=ft.Text(bname),
                            subtitle=ft.Text(f"캐릭터: {row['player_name']}"),
                            expand=True,
                            on_click=lambda e, b=bid, n=bname: show_build_detail(b, n),
                        ),
                        ft.ElevatedButton(
                            "삭제",
                            on_click=lambda e, b=bid, n=bname: delete_build(b, n),
                        ),
                    ]
                )
            )

        self._set_content(
            [
                ft.Text("빌드 목록", size=20),
                ft.ElevatedButton("빌드 추가", on_click=self.show_build_add),
                ft.ListView(controls=rows, expand=True, height=240),
                ft.Divider(),
                ft.Text("빌드 구성", size=16),
                detail,
            ]
        )

    def show_build_add(self, _=None) -> None:
        """3.1.6 — 빌드 등록(유물 슬롯·목표 무기)."""
        players = self.ctx.player_service.get_players_with_job()

        player_dd = dropdown_from_df(players, "player_id", "player_name", "캐릭터")
        name_field = ft.TextField(label="빌드 이름")
        desc_field = ft.TextField(label="설명")
        weapons_df = self.ctx.item_service.get_items("WEAPON")
        weapon_picker = WeaponPicker(weapons_df, self.page)

        normal_form = RelicLoadoutForm(
            "일반",
            self.ctx.relic_stat_service.get_buff_stats(),
            self.page,
        )
        depth_form = RelicLoadoutForm(
            "심도",
            self.ctx.relic_stat_service.get_all_for_depth(),
            self.page,
        )

        def save_build(_):
            """저장 버튼 — 입력 검증 후 BuildService.add_build, 빌드 목록으로 이동."""
            if not player_dd.value:
                show_message(self.page, "캐릭터를 선택하세요.")
                return
            if not name_field.value:
                show_message(self.page, "빌드 이름을 입력하세요.")
                return
            # RelicLoadoutForm → {relic_kind, slot_no, stat_ids}[]
            relic_slots = normal_form.collect() + depth_form.collect()
            try:
                self.ctx.build_service.add_build(
                    int(player_dd.value),
                    name_field.value.strip(),
                    desc_field.value.strip(),
                    relic_slots,
                    weapon_picker.selected_name(),
                )
                self._navigate("builds", self.show_builds)
                show_message(self.page, "빌드가 저장되었습니다.")
            except Exception as ex:
                show_message(self.page, str(ex))

        self._set_content(
            [
                back_button(self.show_builds),
                ft.Text("빌드 추가", size=20),
                player_dd,
                name_field,
                desc_field,
                ft.Text("일반 유물 (3칸)", size=16, weight=ft.FontWeight.BOLD),
                normal_form.column,
                ft.Divider(),
                ft.Text("심도 유물 (3칸)", size=16, weight=ft.FontWeight.BOLD),
                depth_form.column,
                weapon_picker.controls,
                ft.ElevatedButton("저장", on_click=save_build),
            ]
        )

    def show_logs(self, _=None) -> None:
        """3.1.3·3.1.7 — 필터 조회·상세·삭제."""
        players = self.ctx.player_service.get_players_with_job()
        bosses = self.ctx.boss_service.get_all_bosses()

        player_filter = dropdown_from_df(
            players, "player_id", "player_name", "캐릭터 필터", allow_empty=True
        )
        boss_filter = dropdown_from_df(
            bosses, "boss_id", "name", "보스 필터", allow_empty=True
        )
        result_filter = ft.Dropdown(
            label="결과 필터",
            options=[
                ft.dropdown.Option(key="", text="전체"),
                ft.dropdown.Option(key="WIN", text="승리"),
                ft.dropdown.Option(key="LOSE", text="패배"),
                ft.dropdown.Option(key="QUIT", text="중도종료"),
            ],
        )
        log_list = ft.Column(spacing=4)
        detail = ft.Column(spacing=4)

        def load_logs(_=None):
            """조회 버튼 — 필터값으로 get_integrated_logs 호출 후 목록 UI 갱신."""
            # 필터 3종 → PlayLogService.get_integrated_logs
            pid = int(player_filter.value) if player_filter.value else None
            bid = int(boss_filter.value) if boss_filter.value else None
            res = result_filter.value or None
            df = self.ctx.play_log_service.get_integrated_logs(pid, bid, res)
            log_list.controls.clear()
            if df.empty:
                log_list.controls.append(ft.Text("기록 없음"))
            else:
                for _, row in df.iterrows():
                    lid = int(row["log_id"])
                    log_list.controls.append(
                        ft.Row(
                            [
                                ft.Text(
                                    f"{row['played_at']} | {row['player_name']} | "
                                    f"{row['boss_name']} | {row.get('build_name') or '-'} | "
                                    f"{row['day_reached']}일 | {result_label(str(row['result']))}",
                                    expand=True,
                                ),
                                ft.ElevatedButton(
                                    "상세",
                                    on_click=lambda e, l=lid: show_detail(l),
                                ),
                                ft.ElevatedButton(
                                    "삭제",
                                    on_click=lambda e, l=lid: delete_log(l),
                                ),
                            ]
                        )
                    )
            self.page.update()

        def show_detail(log_id: int):
            """상세 버튼 — v_play_log_detail·v_play_relic_detail로 판 정보 표시."""
            # VIEW v_play_log_detail + v_play_relic_detail
            header = self.ctx.play_log_service.get_log_detail(log_id)
            slots = self.ctx.play_log_service.get_relic_slots(log_id)
            detail.controls.clear()
            if header.empty:
                detail.controls.append(ft.Text("상세 없음"))
            else:
                first = header.iloc[0]
                detail.controls.append(
                    ft.Text(
                        f"판 {log_id}: {first['player_name']} vs {first['boss_name']} "
                        f"({result_label(str(first['result']))})"
                    )
                )
                slot_lines = format_relic_slot_lines(slots)
                if slot_lines:
                    detail.controls.append(ft.Text("장착 유물"))
                    for line in slot_lines:
                        detail.controls.append(ft.Text(line))
                else:
                    detail.controls.append(ft.Text("유물 기록 없음"))
                memo = first.get("memo")
                if memo and str(memo).strip():
                    detail.controls.append(ft.Text("메모: " + str(memo)))
            self.page.update()

        def delete_log(log_id: int):
            """삭제 버튼 — delete_play_log 후 목록 재조회."""
            # FK 순서 삭제는 Service·Repository에서 처리
            self.ctx.play_log_service.delete_play_log(log_id)
            show_message(self.page, "삭제되었습니다.")
            load_logs()

        load_logs()
        self._set_content(
            [
                ft.Text("플레이 기록", size=20),
                ft.Row(
                    [player_filter, boss_filter, result_filter],
                    wrap=True,
                ),
                ft.ElevatedButton("조회", on_click=load_logs),
                log_list,
                ft.Divider(),
                ft.Text("선택 판 상세", size=16),
                detail,
            ]
        )

    def show_log_add(self, _=None) -> None:
        """3.1.4·3.1.5 — 플레이 기록·유물 슬롯 저장, 빌드 선택 시 구성 복사."""
        players = self.ctx.player_service.get_players_with_job()
        bosses = self.ctx.boss_service.get_all_bosses()

        build_dd = ft.Dropdown(
            label="빌드", options=[ft.dropdown.Option(key="", text="선택 안함")]
        )

        normal_form = RelicLoadoutForm(
            "일반",
            self.ctx.relic_stat_service.get_buff_stats(),
            self.page,
        )
        depth_form = RelicLoadoutForm(
            "심도",
            self.ctx.relic_stat_service.get_all_for_depth(),
            self.page,
        )

        def apply_build_loadout(build_id: int | None) -> None:
            """빌드 유물 구성을 RelicLoadoutForm 체크박스에 반영하거나 초기화한다."""
            # 빌드 선택 시 build_relic_slot → 체크박스에 반영
            if build_id is None:
                normal_form.clear_selection()
                depth_form.clear_selection()
            else:
                slots_df = self.ctx.build_service.get_build_relic_slots(build_id)
                normal_form.load_from_slots_df(slots_df)
                depth_form.load_from_slots_df(slots_df)
            self.page.update()

        def on_build_change(_):
            """빌드 드롭다운 변경 — 선택 빌드의 유물 구성을 폼에 로드."""
            if build_dd.value:
                apply_build_loadout(int(build_dd.value))
            else:
                apply_build_loadout(None)

        def on_player_change(e):
            """캐릭터 변경 — 해당 캐릭터 빌드 목록을 build_dd에 채운다."""
            # 캐릭터 변경 → 해당 캐릭터 빌드 목록 재구성
            if not player_dd.value:
                build_dd.options = [ft.dropdown.Option(key="", text="선택 안함")]
            else:
                builds = self.ctx.build_service.get_builds_by_player(int(player_dd.value))
                opts = [ft.dropdown.Option(key="", text="선택 안함")]
                for _, row in builds.iterrows():
                    opts.append(
                        ft.dropdown.Option(
                            key=str(row["build_id"]), text=str(row["build_name"])
                        )
                    )
                build_dd.options = opts
            build_dd.value = ""
            apply_build_loadout(None)

        player_dd = dropdown_from_df(
            players, "player_id", "player_name", "캐릭터", on_change=on_player_change
        )
        build_dd.on_select = on_build_change
        boss_dd = dropdown_from_df(bosses, "boss_id", "name", "보스")
        day_dd = ft.Dropdown(
            label="도달 일차",
            value="1",
            options=[
                ft.dropdown.Option("1", "1일차"),
                ft.dropdown.Option("2", "2일차"),
                ft.dropdown.Option("3", "3일차"),
            ],
        )
        result_dd = ft.Dropdown(
            label="결과",
            value="LOSE",
            options=[
                ft.dropdown.Option("WIN", "승리"),
                ft.dropdown.Option("LOSE", "패배"),
                ft.dropdown.Option("QUIT", "중도종료"),
            ],
        )
        party_dd = ft.Dropdown(
            label="협동 인원",
            value="2",
            visible=False,
            options=[
                ft.dropdown.Option("2", "2인"),
                ft.dropdown.Option("3", "3인"),
            ],
        )
        mode_dd = ft.Dropdown(
            label="모드",
            value="SOLO",
            options=[
                ft.dropdown.Option("SOLO", "솔로"),
                ft.dropdown.Option("COOP", "협동"),
            ],
        )
        memo_field = ft.TextField(label="메모")

        def on_mode_change(_):
            """모드(SOLO/COOP) 변경 — 협동일 때만 party_size 드롭다운 표시."""
            # COOP일 때만 party_size 드롭다운 표시
            is_coop = mode_dd.value == "COOP"
            party_dd.visible = is_coop
            self.page.update()

        mode_dd.on_select = on_mode_change

        def save_log(_):
            """저장 버튼 — play_log·play_relic_slot 저장 후 기록 목록으로 이동."""
            # play_log + play_relic_slot·stat 일괄 저장
            if not player_dd.value or not boss_dd.value:
                show_message(self.page, "캐릭터와 보스를 선택하세요.")
                return
            day = int(day_dd.value or "1")
            build_id = int(build_dd.value) if build_dd.value else None
            if mode_dd.value == "COOP":
                party_size = int(party_dd.value or "2")
            else:
                party_size = 1
            relic_slots = normal_form.collect() + depth_form.collect()
            try:
                self.ctx.play_log_service.add_play_log(
                    int(player_dd.value),
                    int(boss_dd.value),
                    build_id,
                    day,
                    result_dd.value,
                    mode_dd.value,
                    party_size,
                    memo_field.value.strip(),
                    relic_slots,
                )
                self._navigate("logs", self.show_logs)
                show_message(self.page, "기록이 저장되었습니다.")
            except Exception as ex:
                show_message(self.page, str(ex))

        self._set_content(
            [
                ft.Text("기록 추가", size=20),
                player_dd,
                build_dd,
                boss_dd,
                day_dd,
                result_dd,
                mode_dd,
                party_dd,
                ft.Text("일반 유물 (3칸)", size=16, weight=ft.FontWeight.BOLD),
                normal_form.column,
                ft.Divider(),
                ft.Text("심도 유물 (3칸)", size=16, weight=ft.FontWeight.BOLD),
                depth_form.column,
                memo_field,
                ft.ElevatedButton("저장", on_click=save_log),
            ]
        )

    def show_stats(self, _=None) -> None:
        """3.1.7·3.1.8 — 빌드 승률·목표무기·미플레이 캐릭터 통계."""
        players = self.ctx.player_service.get_players_with_job()
        player_filter = dropdown_from_df(
            players, "player_id", "player_name", "캐릭터 필터", allow_empty=True
        )
        build_table = ft.Column()
        weapon_table = ft.Column()
        unplayed_table = ft.Column()

        def load_stats(_=None):
            """조회 버튼 — 빌드 승률·목표무기·미플레이 캐릭터 통계 UI 갱신."""
            # VIEW 2개 + LEFT JOIN 미플레이 캐릭터
            pid = int(player_filter.value) if player_filter.value else None
            win_df = self.ctx.stats_service.get_build_win_rates(pid)
            weapon_df = self.ctx.stats_service.get_target_weapon_win_rates()
            unplayed_df = self.ctx.stats_service.get_unplayed_players()

            if not win_df.empty:
                win_df = win_df.copy()
                win_df["win_rate_pct"] = win_df["win_rate_pct"].fillna(0)

            build_table.controls.clear()
            build_table.controls.append(ft.Text("빌드별 승률", size=16))
            if win_df.empty:
                build_table.controls.append(ft.Text("데이터 없음"))
            else:
                for _, row in win_df.iterrows():
                    rate = row["win_rate_pct"]
                    rate_text = f"{rate}%" if pd.notna(rate) else "0%"
                    build_table.controls.append(
                        ft.Text(
                            f"{row['player_name']} | {row['build_name']} | "
                            f"총 {int(row['total_runs'])}판 | 승 {int(row['wins'])} | {rate_text}"
                        )
                    )

            weapon_table.controls.clear()
            weapon_table.controls.append(ft.Text("목표 무기 획득별 승률", size=16))
            if weapon_df.empty:
                weapon_table.controls.append(ft.Text("데이터 없음"))
            else:
                for _, row in weapon_df.iterrows():
                    status = weapon_status_label(str(row["weapon_status"]))
                    rate = row["win_rate_pct"]
                    rate_text = f"{rate}%" if pd.notna(rate) else "0%"
                    weapon_table.controls.append(
                        ft.Text(
                            f"{row['build_name']} | {status} | "
                            f"총 {int(row['total_runs'])}판 | 승 {int(row['wins'])} | {rate_text}"
                        )
                    )

            unplayed_table.controls.clear()
            unplayed_table.controls.append(ft.Text("미플레이 캐릭터", size=16))
            if unplayed_df.empty:
                unplayed_table.controls.append(ft.Text("없음"))
            else:
                for _, row in unplayed_df.iterrows():
                    unplayed_table.controls.append(
                        ft.Text(str(row["player_name"]))
                    )
            self.page.update()

        load_stats()
        self._set_content(
            [
                ft.Text("통계", size=20),
                player_filter,
                ft.ElevatedButton("조회", on_click=load_stats),
                build_table,
                ft.Divider(),
                weapon_table,
                ft.Divider(),
                unplayed_table,
            ]
        )
