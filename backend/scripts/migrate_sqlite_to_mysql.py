"""把当前 SQLite 数据库结构迁移到 MySQL。

默认源：backend/data/tide.db
默认目标：环境变量 MYSQL_DATABASE_URL（也可用 --target 传入）

用法：
    python scripts/migrate_sqlite_to_mysql.py --target "mysql+pymysql://tide:tide@127.0.0.1:3307/tide?charset=utf8mb4"

目标库已有数据时需要显式 --replace（会先删除目标库里的 Tide 表再重建）。
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import create_engine, func, inspect, select, text  # noqa: E402

import app.models  # noqa: E402,F401
from app.db.base import Base  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def default_source() -> str:
    return f"sqlite:///{(ROOT / 'data' / 'tide.db').as_posix()}"


def _count(conn, table) -> int:
    return int(conn.execute(select(func.count()).select_from(table)).scalar() or 0)


def migrate(source_url: str, target_url: str, replace: bool) -> None:
    if not target_url.startswith("mysql+pymysql://"):
        raise SystemExit("目标必须是 mysql+pymysql:// 连接串。")

    source = create_engine(source_url)
    target = create_engine(target_url)

    existing = [
        table.name
        for table in Base.metadata.sorted_tables
        if table.name in set(inspect(target).get_table_names())
    ]
    if existing:
        if not replace:
            raise SystemExit(
                "目标库已有数据表："
                + ", ".join(existing)
                + "。确认覆盖请加 --replace。"
            )
        Base.metadata.drop_all(target)

    Base.metadata.create_all(target)

    with source.connect() as src, target.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        for table in Base.metadata.sorted_tables:
            rows = [dict(row) for row in src.execute(select(table)).mappings().all()]
            if rows:
                conn.execute(table.insert(), rows)
        conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))

    with source.connect() as src, target.connect() as tgt:
        counts: list[tuple[str, int, int]] = []
        for table in Base.metadata.sorted_tables:
            counts.append((table.name, _count(src, table), _count(tgt, table)))
    source.dispose()
    target.dispose()

    for name, source_count, target_count in counts:
        print(f"{name:20s} sqlite={source_count:5d} mysql={target_count:5d}")
    mismatched = [name for name, s, t in counts if s != t]
    if mismatched:
        raise SystemExit("行数不一致：" + ", ".join(mismatched))
    print("迁移完成，所有表行数一致。")


def main() -> int:
    parser = argparse.ArgumentParser(description="SQLite → MySQL 数据迁移")
    parser.add_argument("--source", default=default_source(), help="源 SQLite URL")
    parser.add_argument(
        "--target",
        default=os.environ.get("MYSQL_DATABASE_URL", ""),
        help="目标 MySQL URL；默认读取 MYSQL_DATABASE_URL",
    )
    parser.add_argument(
        "--replace",
        action="store_true",
        help="目标库已有 Tide 表时先删除重建（危险，仅用于新库迁移）",
    )
    args = parser.parse_args()
    if not args.target:
        raise SystemExit("请用 --target 或 MYSQL_DATABASE_URL 指定 MySQL 目标连接串。")
    migrate(args.source, args.target, args.replace)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
