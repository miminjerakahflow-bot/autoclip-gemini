#!/usr/bin/env python3
"""
数据库初始化脚本

    python -m backend.init_db           # 只创建表（与 init_database.py 共用同一条初始化路径）
    python -m backend.init_db --seed    # 另外插入一组示例数据（仅在库里还没有项目时）

示例数据默认不插入：该脚本可能指向用户的真实数据目录。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# 允许 ``python backend/init_db.py`` 直接运行（不依赖 cwd / 是否已 pip install）
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))


def create_initial_data(session_factory=None) -> bool:
    """创建一组示例数据。库里已有项目时什么都不做。

    返回 True 表示本次确实写入了数据。
    """
    import backend.models  # noqa: F401  注册全部表
    from backend.models.clip import Clip
    from backend.models.collection import Collection
    from backend.models.project import Project, ProjectStatus, ProjectType
    from backend.models.task import Task, TaskStatus, TaskType

    if session_factory is None:
        from backend.core.database import SessionLocal as session_factory

    db = session_factory()
    try:
        if db.query(Project).count() > 0:
            print("数据库中已有数据，跳过初始数据创建")
            return False

        project = Project(
            name="测试项目",
            description="这是一个测试项目，用于验证系统功能",
            project_type=ProjectType.KNOWLEDGE,
            status=ProjectStatus.PENDING,
            processing_config={
                "chunk_size": 5000,
                "min_score_threshold": 0.7,
                "max_clips_per_collection": 5,
            },
        )
        db.add(project)
        db.flush()  # 取得 project.id，同一个事务里写入子表

        db.add(Task(
            name="测试任务",
            description="测试处理任务",
            task_type=TaskType.VIDEO_PROCESSING,
            project_id=project.id,
            status=TaskStatus.PENDING,
            progress=0,
            current_step="等待开始",
            total_steps=6,
        ))
        db.add(Clip(
            title="测试切片",
            description="这是一个测试切片的内容",
            start_time=0,
            end_time=30,
            duration=30,  # NOT NULL：必须与 start/end 一致
            score=0.8,
            project_id=project.id,
        ))
        db.add(Collection(
            name="测试合集",
            description="这是一个测试合集",
            project_id=project.id,
        ))

        db.commit()
        print("✅ 初始测试数据创建成功")
        return True
    except Exception:
        db.rollback()  # 全有或全无，不留下半套数据
        raise
    finally:
        db.close()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="初始化 AutoClip 数据库")
    parser.add_argument("--seed", action="store_true", help="同时插入示例数据")
    args = parser.parse_args(argv)

    print("🚀 开始初始化数据库...")

    import backend.models  # noqa: F401  先注册全部表，再建表
    from backend.core.config import get_data_directory, get_database_url, init_paths
    from backend.core.database import init_database

    init_paths()
    print(f"数据库URL: {get_database_url()}")
    print(f"数据目录: {get_data_directory()}")

    if not init_database():
        print("❌ 数据库初始化失败")
        return 1
    print("✅ 数据库初始化成功")

    if args.seed:
        try:
            create_initial_data()
        except Exception as exc:  # noqa: BLE001
            print(f"❌ 创建初始数据失败: {exc}")
            return 1

    print("🎉 数据库初始化完成！")
    return 0


if __name__ == "__main__":
    sys.exit(main())
