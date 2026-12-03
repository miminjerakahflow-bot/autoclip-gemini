"""``backend/init_db.py``: importable, and its sample data matches the current models.

The script used ``from ..core.database import ...`` (a relative import that climbs above the
``backend`` package, so importing it always raised ImportError) and built ``Clip(content=...)`` /
``Collection(title=...)`` / a clip without the NOT NULL ``duration``: columns and fields the models
no longer have.
"""
import importlib

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker


def _session_factory(tmp_path):
    import backend.models  # noqa: F401  register every table
    from backend.models.base import Base

    engine = create_engine(f"sqlite:///{tmp_path / 'seed.db'}")
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)


def _count(session_factory, model):
    with session_factory() as db:
        return db.execute(select(func.count()).select_from(model)).scalar_one()


def test_module_imports():
    assert importlib.import_module("backend.init_db").main


def test_seed_data_matches_the_models_and_is_written_once(tmp_path):
    from backend import init_db
    from backend.models import Clip, Collection, Project, Task

    factory = _session_factory(tmp_path)

    assert init_db.create_initial_data(factory) is True
    for model in (Project, Task, Clip, Collection):
        assert _count(factory, model) == 1, model.__name__
    with factory() as db:
        clip = db.execute(select(Clip)).scalar_one()
        assert clip.duration == clip.end_time - clip.start_time

    # a database that already has projects is left alone
    assert init_db.create_initial_data(factory) is False
    assert _count(factory, Project) == 1


def test_a_failing_seed_leaves_no_partial_data(tmp_path):
    from backend import init_db
    from backend.models import Project

    factory = _session_factory(tmp_path)

    def failing_commit_session():
        db = factory()

        def boom():
            raise RuntimeError("boom")

        db.commit = boom
        return db

    try:
        init_db.create_initial_data(failing_commit_session)
    except RuntimeError:
        pass
    else:
        raise AssertionError("the seed error must propagate")

    assert _count(factory, Project) == 0
