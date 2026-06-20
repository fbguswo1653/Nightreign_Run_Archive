"""Nightreign Run Archive — Flet 앱 진입점 (Use Case 3.1.1~3.1.8).

실행: python -m app.main
계층: main → NightreignApp(UI) → Service → Repository → DuckDB
"""
import flet as ft
from app.context import AppContext
from app.ui.app import NightreignApp


def main(page: ft.Page) -> None:
    """Flet 앱 진입 — Page 설정 후 NightreignApp을 생성·실행한다."""
    # Flet 페이지 기본 설정
    page.theme_mode = ft.ThemeMode.DARK
    page.window.width = 1150
    page.window.height = 780
    page.padding = 16
    # Repository·Service 조립 후 UI 시작 (기본 화면: 캐릭터)
    ctx = AppContext()
    app = NightreignApp(page, ctx)
    app._navigate("players", app.show_players)


# python -m app.main 또는 flet run
if __name__ == "__main__":
    ft.run(main)
