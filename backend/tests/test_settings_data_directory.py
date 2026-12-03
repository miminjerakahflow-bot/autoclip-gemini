"""``/settings/paths/data-directory``: one working POST, one working GET.

The router used to register two ``POST`` handlers for this path. The first (a stale copy that
imported ``set_data_dir`` / ``get_data_dir_info`` from ``desktop_config``, which never defined them)
won, so every call answered 500 and the working handler below it was unreachable; the ``GET`` had
the same broken import. The handlers are called directly, like the other settings tests.
"""
import asyncio

import pytest

from backend.core.desktop_config import DesktopPaths

PATH_SUFFIX = "/paths/data-directory"


@pytest.fixture
def api(monkeypatch, tmp_path):
    for name in ("AUTOCLIP_DESKTOP_MODE", "AUTOCLIP_MODE", "TAURI_PLATFORM"):
        monkeypatch.delenv(name, raising=False)
    # set_data_dir() writes AUTOCLIP_DATA_DIR into os.environ; setenv first so monkeypatch restores it.
    monkeypatch.setenv("AUTOCLIP_DATA_DIR", str(tmp_path / "old"))

    from backend.api.v1 import settings as settings_api

    old = tmp_path / "old"
    old.mkdir()
    config = settings_api.get_desktop_config()
    monkeypatch.setattr(config, "paths", DesktopPaths(
        data_dir=old, cache_dir=old / "cache", temp_dir=old / "temp",
        database_url=f"sqlite:///{old / 'autoclip.db'}",
    ))
    return settings_api, tmp_path


def test_each_method_is_registered_once(api):
    settings_api, _ = api
    methods = sorted(
        method
        for route in settings_api.router.routes
        if getattr(route, "path", "").endswith(PATH_SUFFIX)
        for method in route.methods
    )
    assert methods == ["GET", "POST"]


def test_get_reports_the_current_directories_without_desktop_mode(api):
    settings_api, tmp_path = api

    info = asyncio.run(settings_api.get_data_directory_info())

    assert info["data_directory"] == str(tmp_path / "old")
    assert info["cache_directory"] == str(tmp_path / "old" / "cache")
    assert info["temp_directory"] == str(tmp_path / "old" / "temp")
    assert info["database_url"] == f"sqlite:///{tmp_path / 'old' / 'autoclip.db'}"
    assert info["is_desktop_mode"] is False


def test_post_migrates_and_get_reflects_the_new_directory(api):
    settings_api, tmp_path = api
    (tmp_path / "old" / "autoclip.db").write_text("db", encoding="utf-8")
    new = tmp_path / "new"

    result = asyncio.run(settings_api.update_data_directory(
        settings_api.UpdateDataDirRequest(new_data_directory=str(new), migrate=True)))

    assert "error" not in result, result
    assert result["paths"]["data_directory"] == str(new.resolve())
    assert (new / "autoclip.db").read_text(encoding="utf-8") == "db"
    assert asyncio.run(settings_api.get_data_directory_info())["data_directory"] == str(new.resolve())


def test_migrating_into_a_folder_inside_the_old_directory_does_not_nest_it(api):
    settings_api, tmp_path = api
    old = tmp_path / "old"
    (old / "autoclip.db").write_text("db", encoding="utf-8")
    (old / "sub").mkdir()
    (old / "sub" / "a.txt").write_text("a", encoding="utf-8")

    for relative in ("moved", "sub/deeper"):
        new = old / relative
        result = asyncio.run(settings_api.update_data_directory(
            settings_api.UpdateDataDirRequest(new_data_directory=str(new), migrate=True)))

        assert "error" not in result, result
        assert (new / "autoclip.db").exists()
        assert (new / "sub" / "a.txt").read_text(encoding="utf-8") == "a"
        assert not (new / new.name).exists(), "the target folder was copied into itself"
        # next iteration starts again from the original directory
        settings_api.get_desktop_config().paths = DesktopPaths(
            data_dir=old, cache_dir=old / "cache", temp_dir=old / "temp",
            database_url=f"sqlite:///{old / 'autoclip.db'}")
