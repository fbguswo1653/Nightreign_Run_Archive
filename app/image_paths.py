"""캐릭터·보스 이미지 파일 경로 해석 및 DB 동기화."""

from pathlib import Path

from app.config import ROOT_DIR

IMG_ROOT = ROOT_DIR / "img"


def _to_rel(path: Path) -> str:
    return str(path.relative_to(ROOT_DIR)).replace("\\", "/")


def resolve_player_image(player_name: str) -> str | None:
    for stem in (player_name, player_name.replace(" ", "")):
        path = IMG_ROOT / "player" / f"{stem}.webp"
        if path.is_file():
            return _to_rel(path)
    return None


def resolve_boss_image(boss_name: str) -> str | None:
    short = boss_name.split("(")[0].strip()
    for stem in (boss_name, short):
        path = IMG_ROOT / "boss" / f"{stem}.webp"
        if path.is_file():
            return _to_rel(path)
    return None


def sync_image_paths(conn) -> None:
    for player_id, name in conn.execute("SELECT player_id, name FROM player").fetchall():
        rel = resolve_player_image(name)
        conn.execute(
            "UPDATE player SET image_path = ? WHERE player_id = ?",
            [rel, player_id],
        )
    for boss_id, name in conn.execute("SELECT boss_id, name FROM boss").fetchall():
        rel = resolve_boss_image(name)
        conn.execute(
            "UPDATE boss SET image_path = ? WHERE boss_id = ?",
            [rel, boss_id],
        )
