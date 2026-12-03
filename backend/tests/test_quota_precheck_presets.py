"""``_preset_billing_probe`` must find the catalog through the single loader.

It used to import ``backend.presets.load_provider_presets`` (never defined), swallow the
ImportError, and read a path built by hand, so a catalog located by ``find_provider_presets_path``
(``AUTOCLIP_PROVIDER_PRESETS`` / packaged resource) was ignored.
"""
import json

import pytest

from backend.core import provider_presets, quota_precheck

pytestmark = pytest.mark.stdlib_only


def _catalog(tmp_path, providers):
    path = tmp_path / "provider_presets.json"
    path.write_text(json.dumps({"providers": providers}), encoding="utf-8")
    return path


def test_probe_is_read_from_the_catalog_the_loader_locates(monkeypatch, tmp_path):
    path = _catalog(tmp_path, {"acme": {"billing_probe": "new_api"}, "plain": {}})
    monkeypatch.setattr(provider_presets, "find_provider_presets_path", lambda start=None: path)

    assert quota_precheck._preset_billing_probe("acme") == "new_api"
    assert quota_precheck._preset_billing_probe("plain") is None
    assert quota_precheck._preset_billing_probe("unknown") is None


def test_probe_ignores_non_string_values(monkeypatch, tmp_path):
    path = _catalog(tmp_path, {"odd": {"billing_probe": 7}, "empty": {"billing_probe": ""}})
    monkeypatch.setattr(provider_presets, "find_provider_presets_path", lambda start=None: path)

    assert quota_precheck._preset_billing_probe("odd") is None
    assert quota_precheck._preset_billing_probe("empty") is None


def test_missing_provider_or_catalog_fails_open(monkeypatch, tmp_path):
    def missing(start=None):
        raise FileNotFoundError("provider_presets.json not found")

    monkeypatch.setattr(provider_presets, "find_provider_presets_path", missing)

    assert quota_precheck._preset_billing_probe(None) is None
    assert quota_precheck._preset_billing_probe("api88") is None


def test_packaged_catalog_still_declares_the_new_api_providers():
    # Guards the real JSON the probe depends on, not only the loader plumbing.
    assert quota_precheck._preset_billing_probe("api88") == "new_api"
    assert quota_precheck._preset_billing_probe("infistar") == "new_api"
