"""프로젝트 경로·DuckDB 파일 위치.

모듈 상수:
  ROOT_DIR   — 프로젝트 루트 (schema/, data/, app/ 의 기준)
  SCHEMA_DIR — DDL·시드 SQL 디렉터리
  DB_PATH    — DuckDB 파일 경로 (data/nightreign.duckdb)
"""
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent  # 프로젝트 루트
SCHEMA_DIR = ROOT_DIR / "schema"  # DDL·시드 SQL
DB_PATH = ROOT_DIR / "data" / "nightreign.duckdb"  # 로컬 DuckDB 파일
