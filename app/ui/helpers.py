"""Flet 공통 위젯 — DataFrame 표·드롭다운·유물 슬롯 폼."""
import flet as ft
import pandas as pd

from app.config import ROOT_DIR
from app.seed.players_data import STORY_MARKER

MAX_SLOT_STATS = 3  # 유물 1칸당 선택 가능한 스탯(버프 또는 디버프) 최대 개수


def back_button(on_click) -> ft.ElevatedButton:
    """하위 화면에서 목록으로 돌아가는 버튼."""
    return ft.ElevatedButton("뒤로", on_click=on_click)


def show_message(page: ft.Page, text: str) -> None:
    """하단 SnackBar — 저장·오류 알림."""
    page.snack_bar = ft.SnackBar(ft.Text(text))
    page.snack_bar.open = True
    page.update()


def dataframe_to_list(df: pd.DataFrame, columns: list[str] | None = None) -> ft.ListView:
    """pandas DataFrame → Flet ListView (통계·목록용)."""
    cols = columns or list(df.columns)
    items: list[ft.Control] = []
    if df.empty:
        items.append(ft.Text("표시할 데이터가 없습니다."))
    else:
        header = ft.Row(
            [ft.Text(c, weight=ft.FontWeight.BOLD, width=120) for c in cols],
            scroll=ft.ScrollMode.AUTO,
        )
        items.append(header)
        items.append(ft.Divider())
        for _, row in df.iterrows():
            items.append(
                ft.Row(
                    [ft.Text(str(row[c]), width=120) for c in cols],
                    scroll=ft.ScrollMode.AUTO,
                )
            )
    return ft.ListView(controls=items, expand=True, spacing=4)


# DataFrame 2열 → Flet Dropdown (key=value_col, text=label_col)
def dropdown_from_df(
    df: pd.DataFrame,
    value_col: str,
    label_col: str,
    label: str,
    on_change=None,
    allow_empty: bool = False,
) -> ft.Dropdown:
    """DataFrame 두 열을 Flet Dropdown 옵션(key·text)으로 변환한다."""
    options = []
    if allow_empty:
        options.append(ft.dropdown.Option(key="", text="선택 안함"))
    for _, row in df.iterrows():
        options.append(
            ft.dropdown.Option(key=str(row[value_col]), text=str(row[label_col]))
        )
    return ft.Dropdown(label=label, options=options, on_select=on_change)


def result_label(value: str) -> str:
    """play_log.result DB값 → 한글."""
    mapping = {"WIN": "승리", "LOSE": "패배", "QUIT": "중도종료"}
    return mapping.get(value, value)


def weapon_status_label(value: str) -> str:
    """v_target_weapon_win_rate.weapon_status → 한글."""
    mapping = {
        "목표무기_획득": "목표무기 획득",
        "목표무기_미획득": "목표무기 미획득",
        "목표무기_미설정": "목표무기 미설정",
    }
    return mapping.get(value, value)


def split_player_description(text: str) -> tuple[str, str]:
    """description 내 STORY_MARKER 기준 본문/스토리 분리."""
    if STORY_MARKER in text:
        body, story = text.split(STORY_MARKER, 1)
        return body.strip(), story.strip()
    return (text or "").strip(), ""


def entity_image(image_path: str | None, size: int = 100) -> ft.Control:
    """assets 경로 이미지 — 없으면 빈 Container."""
    if not image_path or (isinstance(image_path, float) and pd.isna(image_path)):
        return ft.Container(width=size, height=size)
    src = ROOT_DIR / str(image_path)
    if not src.is_file():
        return ft.Container(width=size, height=size)
    return ft.Image(
        src=str(src),
        width=size,
        height=size,
        fit=ft.BoxFit.COVER,
        border_radius=8,
    )


def player_detail_controls(info: dict) -> list[ft.Control]:
    """3.1.1 상세 패널 — 이미지·스킬·스토리."""
    body, story = split_player_description(info.get("description") or "")
    skills = (info.get("skill_summary") or "").strip()
    controls: list[ft.Control] = [
        ft.Text(
            f"캐릭터: {info['player_name']}",
            size=18,
            weight=ft.FontWeight.BOLD,
        ),
    ]
    img = entity_image(info.get("image_path"), 140)
    if isinstance(img, ft.Image):
        controls.append(img)
    if body:
        controls.append(ft.Text(body))
    controls.append(ft.Divider())
    if skills:
        controls.append(ft.Text(skills, selectable=True))
    if story:
        controls.append(ft.Divider())
        controls.append(ft.Text(story))
    return controls


def boss_list_view(df: pd.DataFrame) -> ft.ListView:
    """3.1.2 보스 카드 목록 — 약점·메모."""
    items: list[ft.Control] = []
    if df.empty:
        items.append(ft.Text("등록된 보스가 없습니다."))
    else:
        for _, row in df.iterrows():
            weakness = row.get("weakness_hint") or "-"
            notes = row.get("notes") or ""
            note_text = ft.Text(f"메모: {notes}") if notes else ft.Container()
            items.append(
                ft.Container(
                    content=ft.Row(
                        [
                            entity_image(row.get("image_path"), 88),
                            ft.Column(
                                [
                                    ft.Text(
                                        str(row["name"]),
                                        size=15,
                                        weight=ft.FontWeight.BOLD,
                                    ),
                                    ft.Text(f"약점: {weakness}"),
                                    note_text,
                                ],
                                spacing=4,
                                expand=True,
                            ),
                        ],
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    ),
                    padding=12,
                    margin=ft.Margin(bottom=10),
                    border=ft.Border.all(1, ft.Colors.OUTLINE),
                    border_radius=8,
                )
            )
    return ft.ListView(controls=items, expand=True, spacing=0)


def _stat_label(row: pd.Series) -> str:
    """체크박스 라벨 — effect_name + detail 요약."""
    name = str(row["effect_name"])
    detail = str(row.get("detail") or "").strip()
    if detail and detail not in name:
        short = detail if len(detail) <= 28 else detail[:28] + "..."
        return f"{name} ({short})"
    return name


class RelicStatCheckboxPanel:
    """유물·무기 스탯 다중 선택(슬롯당 최대 MAX_SLOT_STATS개)."""

    def __init__(
        self,
        stats_df: pd.DataFrame,
        max_select: int,
        on_limit=None,
        fixed_stat_kind: str | None = None,
        panel_width: int = 340,
    ):
        """relic_stat DataFrame으로 체크박스 패널 UI를 만든다."""
        self.max_select = max_select
        self.on_limit = on_limit
        self.fixed_stat_kind = fixed_stat_kind
        self.checks: dict[int, ft.Checkbox] = {}
        self._rows: list[tuple[str, str, str, ft.Container]] = []
        inner = ft.Column(spacing=2, scroll=ft.ScrollMode.AUTO)
        if stats_df.empty:
            inner.controls.append(ft.Text("등록된 스탯이 없습니다."))
        else:
            for _, row in stats_df.iterrows():
                sid = int(row["stat_id"])
                label = _stat_label(row)
                kind = str(row.get("stat_kind") or "")
                category = str(row.get("category") or "")
                cb = ft.Checkbox(label=label, value=False, data=sid)
                cb.on_change = self._make_handler(cb)
                self.checks[sid] = cb
                wrapper = ft.Container(content=cb)
                self._rows.append((label.lower(), kind, category, wrapper))
                inner.controls.append(wrapper)
        self.list_view = ft.Container(
            content=inner,
            width=panel_width,
            height=180,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=6,
            padding=6,
        )

    def _make_handler(self, checkbox: ft.Checkbox):
        """선택 개수가 max_select 초과 시 체크를 해제하는 핸들러."""
        def handler(_):
            if checkbox.value and len(self.selected_ids()) > self.max_select:
                checkbox.value = False
                if self.on_limit:
                    self.on_limit(self.max_select)
        return handler

    def apply_filter(
        self,
        query: str,
        stat_kind: str | None = None,
        category: str | None = None,
    ) -> None:
        """검색어·stat_kind·category로 체크박스 표시/숨김."""
        q = query.strip().lower()
        kind_filter = self.fixed_stat_kind or stat_kind
        for label, kind, cat, wrapper in self._rows:
            visible = True
            if q and q not in label:
                visible = False
            if kind_filter and kind != kind_filter:
                visible = False
            if category and cat != category:
                visible = False
            wrapper.visible = visible

    def selected_ids(self) -> list[int]:
        """현재 체크된 stat_id 리스트를 반환한다."""
        return [sid for sid, cb in self.checks.items() if cb.value]

    def set_selected_ids(self, stat_ids: list[int]) -> None:
        """전달된 stat_id만 체크 상태로 설정한다."""
        id_set = set(stat_ids)
        for sid, cb in self.checks.items():
            cb.value = sid in id_set

    def clear_selection(self) -> None:
        """모든 체크박스 선택을 해제한다."""
        for cb in self.checks.values():
            cb.value = False


class WeaponPicker:
    """빌드 등록 시 목표 무기 검색·종류 필터."""

    def __init__(self, weapons_df: pd.DataFrame, page: ft.Page):
        """무기 DataFrame으로 종류·검색·드롭다운 UI를 구성한다."""
        self.page = page
        self._all = weapons_df

        groups = sorted(
            {
                str(g).strip()
                for g in weapons_df.get("description", pd.Series(dtype=str)).dropna()
                if str(g).strip()
            }
        )
        group_opts = [ft.dropdown.Option(key="", text="전체 종류")]
        for group in groups:
            group_opts.append(ft.dropdown.Option(key=group, text=group))

        self.group_dd = ft.Dropdown(
            label="무기 종류",
            width=140,
            value="",
            options=group_opts,
        )
        self.search = ft.TextField(label="무기 검색", width=200)
        self.dropdown = ft.Dropdown(label="목표 무기", width=300, options=[])
        self.group_dd.on_select = self._refresh_options
        self.search.on_change = self._refresh_options
        self._refresh_options(None, update_page=False)

    def _refresh_options(self, _, update_page: bool = True) -> None:
        """종류·검색어 필터에 맞는 무기 Dropdown 옵션을 갱신한다."""
        q = (self.search.value or "").strip().lower()
        group = (self.group_dd.value or "").strip()
        opts = [ft.dropdown.Option(key="", text="선택 안함")]
        for _, row in self._all.iterrows():
            name = str(row["name"])
            weapon_group = str(row.get("description") or "").strip()
            if group and weapon_group != group:
                continue
            if q and q not in name.lower():
                continue
            opts.append(ft.dropdown.Option(key=name, text=name))
        self.dropdown.options = opts
        if self.dropdown.value and self.dropdown.value not in {o.key for o in opts}:
            self.dropdown.value = ""
        if update_page:
            self.page.update()

    def selected_name(self) -> str:
        """선택된 목표 무기 이름 문자열을 반환한다."""
        return (self.dropdown.value or "").strip()

    def set_weapon_name(self, name: str | None) -> None:
        """무기 이름으로 종류·드롭다운 값을 설정한다."""
        if name:
            match = self._all[self._all["name"] == name]
            if not match.empty:
                group = str(match.iloc[0].get("description") or "").strip()
                if group:
                    self.group_dd.value = group
        self.dropdown.value = name or ""
        self._refresh_options(None)

    @property
    def controls(self) -> ft.Row:
        """무기 선택 Row 위젯(종류·검색·드롭다운)을 반환한다."""
        return ft.Row(
            [self.group_dd, self.search, self.dropdown],
            wrap=True,
            spacing=8,
        )


class RelicLoadoutForm:
    """일반: 칸당 버프 최대 3. 심도: 칸당 버프 3 + 디버프 3."""

    def __init__(
        self,
        relic_kind: str,
        stats_df: pd.DataFrame,
        page: ft.Page,
    ):
        """일반 또는 심도 유물 3칸×체크박스 폼 UI를 구성한다."""
        self.relic_kind = relic_kind
        self.page = page
        self.stats_df = stats_df
        self.slots: list[dict] = []
        self.column = ft.Column(spacing=8)

        buff_df = stats_df[stats_df["stat_kind"] == "버프"]
        debuff_df = stats_df[stats_df["stat_kind"] == "디버프"]
        categories = sorted(stats_df["category"].dropna().unique().tolist())
        cat_options = [ft.dropdown.Option(key="", text="전체 카테고리")]
        for cat in categories:
            cat_options.append(ft.dropdown.Option(key=cat, text=cat))

        self.search_field = ft.TextField(label="스탯 검색", width=200)
        self.category_dd = ft.Dropdown(
            label="카테고리",
            width=160,
            value="",
            options=cat_options,
        )

        for slot_no in (1, 2, 3):

            def make_limit_handler(max_n: int, label: str):
                def handler(_):
                    show_message(
                        self.page,
                        f"{label}은(는) {max_n}개까지만 선택할 수 있습니다.",
                    )
                return handler

            slot_entry: dict = {"slot_no": slot_no, "panels": []}

            buff_panel = RelicStatCheckboxPanel(
                buff_df,
                max_select=MAX_SLOT_STATS,
                on_limit=make_limit_handler(MAX_SLOT_STATS, "버프"),
                fixed_stat_kind="버프",
                panel_width=340 if relic_kind == "심도" else 520,
            )
            slot_entry["panels"].append(buff_panel)

            if relic_kind == "심도":
                debuff_panel = RelicStatCheckboxPanel(
                    debuff_df,
                    max_select=MAX_SLOT_STATS,
                    on_limit=make_limit_handler(MAX_SLOT_STATS, "디버프"),
                    fixed_stat_kind="디버프",
                    panel_width=340,
                )
                slot_entry["panels"].append(debuff_panel)
                self.slots.append(slot_entry)
                self.column.controls.append(
                    ft.Column(
                        [
                            ft.Text(f"{slot_no}번칸", weight=ft.FontWeight.BOLD),
                            ft.Row(
                                [
                                    ft.Column(
                                        [
                                            ft.Text(f"버프 (최대 {MAX_SLOT_STATS}개)"),
                                            buff_panel.list_view,
                                        ],
                                        spacing=4,
                                        width=360,
                                    ),
                                    ft.Column(
                                        [
                                            ft.Text(
                                                f"디버프 (최대 {MAX_SLOT_STATS}개)"
                                            ),
                                            debuff_panel.list_view,
                                        ],
                                        spacing=4,
                                        width=360,
                                    ),
                                ],
                                wrap=True,
                                spacing=12,
                            ),
                        ],
                        spacing=6,
                    )
                )
            else:
                slot_controls = [
                    ft.Text(f"{slot_no}번칸", weight=ft.FontWeight.BOLD),
                    ft.Text(f"버프 (최대 {MAX_SLOT_STATS}개)"),
                    buff_panel.list_view,
                ]
                self.slots.append(slot_entry)
                self.column.controls.append(ft.Column(slot_controls, spacing=4))

        self.column.controls.insert(
            0,
            ft.Row([self.search_field, self.category_dd], wrap=True),
        )

        self.search_field.on_change = self._apply_filters
        self.category_dd.on_select = self._apply_filters
        self._apply_filters(update_page=False)

    def _apply_filters(self, _=None, update_page: bool = True) -> None:
        """스탯 검색·카테고리 필터를 모든 칸 패널에 적용한다."""
        query = self.search_field.value or ""
        category = self.category_dd.value or None
        for slot in self.slots:
            for panel in slot["panels"]:
                panel.apply_filter(query, category=category)
        if update_page:
            self.page.update()

    def collect(self) -> list[dict]:
        """UI → Service 전달 형식 [{relic_kind, slot_no, stat_ids}]."""
        rows = []
        for slot in self.slots:
            stat_ids: list[int] = []
            for panel in slot["panels"]:
                stat_ids.extend(panel.selected_ids())
            rows.append(
                {
                    "relic_kind": self.relic_kind,
                    "slot_no": slot["slot_no"],
                    "stat_ids": stat_ids,
                }
            )
        return rows

    def load_from_slots_df(self, slots_df: pd.DataFrame) -> None:
        """빌드 유물 구성 → 체크박스 선택 상태 복원."""

        grouped: dict[int, dict[str, list[int]]] = {}
        if not slots_df.empty:
            for _, row in slots_df.iterrows():
                if str(row.get("relic_kind")) != self.relic_kind:
                    continue
                stat_id = row.get("stat_id")
                if stat_id is None or (isinstance(stat_id, float) and pd.isna(stat_id)):
                    continue
                slot_no = int(row["slot_no"])
                kind = str(row.get("stat_kind") or "버프")
                grouped.setdefault(slot_no, {"버프": [], "디버프": []})
                grouped[slot_no][kind].append(int(stat_id))

        for slot in self.slots:
            slot_data = grouped.get(slot["slot_no"], {"버프": [], "디버프": []})
            for panel in slot["panels"]:
                kind = panel.fixed_stat_kind or "버프"
                panel.set_selected_ids(slot_data.get(kind, []))

    def clear_selection(self) -> None:
        """모든 칸의 체크박스 선택을 초기화한다."""
        for slot in self.slots:
            for panel in slot["panels"]:
                panel.clear_selection()


def _format_slot_line(kind: str, slot_no: int, group) -> str:
    """유물 1칸 group DataFrame을 '버프: … | 디버프: …' 한 줄 문자열로 만든다."""
    buffs: list[str] = []
    debuffs: list[str] = []
    for _, row in group.iterrows():
        effect = row.get("effect_name")
        if not effect or str(effect).strip() in ("", "nan"):
            continue
        text = str(effect).strip()
        if str(row.get("stat_kind")) == "디버프":
            debuffs.append(text)
        else:
            buffs.append(text)
    parts: list[str] = []
    if buffs:
        parts.append("버프: " + ", ".join(buffs))
    if debuffs:
        parts.append("디버프: " + ", ".join(debuffs))
    if parts:
        stat_text = " | ".join(parts)
    elif kind == "심도":
        stat_text = "없음"
    else:
        stat_text = "스탯 없음"
    return f"{kind} {int(slot_no)}번칸: {stat_text}"


def format_relic_slot_lines(slots_df: pd.DataFrame) -> list[str]:
    """상세 화면용 — 일반/심도 3칸 텍스트 라인 생성."""
    grouped: dict[tuple[str, int], object] = {}
    if not slots_df.empty:
        for (kind, slot_no), group in slots_df.groupby(
            ["relic_kind", "slot_no"], dropna=False
        ):
            grouped[(str(kind), int(slot_no))] = group

    lines: list[str] = []
    for slot_no in (1, 2, 3):
        key = ("일반", slot_no)
        if key in grouped:
            lines.append(_format_slot_line("일반", slot_no, grouped[key]))

    for slot_no in (1, 2, 3):
        key = ("심도", slot_no)
        if key in grouped:
            lines.append(_format_slot_line("심도", slot_no, grouped[key]))
        else:
            lines.append(f"심도 {slot_no}번칸: 없음")

    return lines
