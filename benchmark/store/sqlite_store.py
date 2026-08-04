"""SQLite 持久化 — 评测结果存储

表结构：
  benchmark_runs         — 每次评测的元信息
  benchmark_scores       — 每个模型每个维度的汇总评分
  benchmark_case_results — 每道题的详细结果（V2 新增）
"""

from __future__ import annotations

import json
import logging
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path

logger = logging.getLogger("benchmark.store")

# 模块级状态：数据库路径和建表标记
_DB_PATH: Path | None = None
_tables_created = False


def _get_db_path() -> Path:
    """获取数据库路径，默认为项目根目录下 data/benchmark.db"""
    global _DB_PATH
    if _DB_PATH is None:
        # benchmark/store/sqlite_store.py → 上两级到 benchmark/ → 再上一级到项目根
        _DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "benchmark.db"
    return _DB_PATH


def set_db_path(path: str | Path) -> None:
    """设置自定义数据库路径（主要用于测试）

    Args:
        path: 自定义数据库文件路径
    """
    global _DB_PATH, _tables_created
    _DB_PATH = Path(path)
    _tables_created = False


def _get_conn() -> sqlite3.Connection:
    """获取数据库连接，自动建表"""
    db_path = _get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    _ensure_tables(conn)
    return conn


def _ensure_tables(conn: sqlite3.Connection) -> None:
    """首次调用时建表（幂等操作）"""
    global _tables_created
    if _tables_created:
        return

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS benchmark_runs (
            run_id          TEXT PRIMARY KEY,
            benchmark_version TEXT NOT NULL DEFAULT '2.0',
            models          TEXT NOT NULL,
            dimensions      TEXT NOT NULL,
            test_hash       TEXT NOT NULL DEFAULT '',
            runs_per_test   INTEGER NOT NULL DEFAULT 3,
            status          TEXT NOT NULL DEFAULT 'running',
            created_at      TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS benchmark_scores (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id      TEXT NOT NULL REFERENCES benchmark_runs(run_id),
            model_id    TEXT NOT NULL,
            dimension   TEXT NOT NULL,
            raw_score   REAL NOT NULL,
            grade       INTEGER NOT NULL,
            latency_ms  INTEGER NOT NULL DEFAULT 0,
            created_at   TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS benchmark_case_results (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id          TEXT NOT NULL REFERENCES benchmark_runs(run_id),
            model_id        TEXT NOT NULL,
            test_id         TEXT NOT NULL,
            dimension       TEXT NOT NULL,
            scores          TEXT NOT NULL DEFAULT '[]',
            median_score    INTEGER NOT NULL DEFAULT 0,
            latency_ms      INTEGER NOT NULL DEFAULT 0,
            input_tokens    INTEGER NOT NULL DEFAULT 0,
            output_tokens   INTEGER NOT NULL DEFAULT 0,
            response        TEXT NOT NULL DEFAULT '',
            error           TEXT,
            created_at      TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_scores_model
            ON benchmark_scores(model_id, dimension);
        CREATE INDEX IF NOT EXISTS idx_scores_run
            ON benchmark_scores(run_id);
        CREATE INDEX IF NOT EXISTS idx_case_results_run
            ON benchmark_case_results(run_id, model_id);
    """)
    _tables_created = True


def create_run(
    model_ids: list[str],
    dimensions: list[str],
    test_hash: str = "",
    runs_per_test: int = 3,
) -> str:
    """创建一次评测记录，返回 run_id

    Args:
        model_ids: 参与评测的模型 ID 列表
        dimensions: 评测的维度列表
        test_hash: 题目内容 SHA256 哈希（可复现性校验）
        runs_per_test: 每题运行次数

    Returns:
        12 位十六进制 run_id
    """
    run_id = uuid.uuid4().hex[:12]
    now = datetime.now().isoformat()
    conn = _get_conn()
    conn.execute(
        "INSERT INTO benchmark_runs "
        "(run_id, models, dimensions, test_hash, runs_per_test, status, created_at) "
        "VALUES (?, ?, ?, ?, ?, 'running', ?)",
        (run_id, json.dumps(model_ids), json.dumps(dimensions), test_hash, runs_per_test, now),
    )
    conn.commit()
    conn.close()
    logger.info("[Store] 创建评测记录: %s", run_id)
    return run_id


def finish_run(run_id: str, reports: list) -> int:
    """保存维度汇总评分并将 run 状态标记为 completed

    Args:
        run_id: 评测记录 ID
        reports: ModelReport 列表（来自 runner.run_benchmark() 的返回值）

    Returns:
        写入的评分记录数
    """
    conn = _get_conn()
    now = datetime.now().isoformat()
    count = 0

    for report in reports:
        # report.dimension_scores: dict[str, float]
        # report.dimension_grades: dict[str, int]
        # report.avg_latency_ms: int
        for dim, raw_score in report.dimension_scores.items():
            grade = report.dimension_grades.get(dim, 3)
            conn.execute(
                "INSERT INTO benchmark_scores "
                "(run_id, model_id, dimension, raw_score, grade, latency_ms, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (run_id, report.model_id, dim, raw_score, grade, report.avg_latency_ms, now),
            )
            count += 1

    conn.execute(
        "UPDATE benchmark_runs SET status = 'completed' WHERE run_id = ?",
        (run_id,),
    )
    conn.commit()
    conn.close()
    logger.info("[Store] 评测完成: %s, 写入 %d 条评分", run_id, count)
    return count


def save_per_case_results(run_id: str, reports: list) -> int:
    """保存每道题的详细结果（V2 新增功能）

    Args:
        run_id: 评测记录 ID
        reports: ModelReport 列表

    Returns:
        写入的记录数
    """
    conn = _get_conn()
    now = datetime.now().isoformat()
    count = 0

    for report in reports:
        # report.test_results: list[TestResult]
        for tr in report.test_results:
            conn.execute(
                "INSERT INTO benchmark_case_results "
                "(run_id, model_id, test_id, dimension, scores, median_score, "
                "latency_ms, input_tokens, output_tokens, response, error, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    run_id, report.model_id, tr.test_id, tr.dimension,
                    json.dumps(tr.run_scores if tr.run_scores else [tr.score]),
                    tr.score, tr.latency_ms,
                    tr.input_tokens, tr.output_tokens,
                    tr.response, tr.error, now,
                ),
            )
            count += 1

    conn.commit()
    conn.close()
    logger.info("[Store] 保存 %d 条题目详细结果", count)
    return count


def get_latest_scores() -> dict[str, dict[str, int]]:
    """获取每个模型最近一次评测的各维度等级

    Returns:
        嵌套字典 {model_id: {dimension: grade}}，如：
        {"deepseek/deepseek-chat": {"coding": 5, "math_reasoning": 4, ...}}
    """
    conn = _get_conn()
    row = conn.execute(
        "SELECT run_id FROM benchmark_runs WHERE status = 'completed' "
        "ORDER BY created_at DESC LIMIT 1"
    ).fetchone()

    if not row:
        conn.close()
        return {}

    run_id = row["run_id"]
    rows = conn.execute(
        "SELECT model_id, dimension, grade FROM benchmark_scores WHERE run_id = ?",
        (run_id,),
    ).fetchall()
    conn.close()

    result: dict[str, dict[str, int]] = {}
    for r in rows:
        model_id = r["model_id"]
        if model_id not in result:
            result[model_id] = {}
        result[model_id][r["dimension"]] = r["grade"]

    return result


def get_run_history(limit: int = 10) -> list[dict]:
    """获取最近的评测运行历史

    Args:
        limit: 返回的最大记录数，默认 10

    Returns:
        字典列表，每个字典包含 run_id, models, dimensions, status, created_at
    """
    conn = _get_conn()
    rows = conn.execute(
        "SELECT run_id, models, dimensions, status, created_at "
        "FROM benchmark_runs ORDER BY created_at DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()

    return [
        {
            "run_id": row["run_id"],
            "models": json.loads(row["models"]),
            "dimensions": json.loads(row["dimensions"]),
            "status": row["status"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]
