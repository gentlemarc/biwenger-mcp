"""Compatibilidad con Windows, simulada cambiando la plataforma detectada."""

import json
import types

import pytest
from pydantic import SecretStr

from biwenger_mcp import config
from biwenger_mcp.config import (
    KeyringBackend,
    SecureSettingsStore,
    Settings,
    default_config_path,
    load_settings,
    save_settings,
)
from biwenger_mcp.errors import BiwengerError


class FakeKeyringError(Exception):
    pass


class FakeDeleteError(FakeKeyringError):
    pass


def fake_keyring(*, get=None, delete=None):
    module = types.SimpleNamespace(
        get_password=get or (lambda service, account: None),
        set_password=lambda service, account, value: None,
        delete_password=delete or (lambda service, account: None),
        errors=types.SimpleNamespace(PasswordDeleteError=FakeDeleteError),
    )
    return staticmethod(lambda: (module, FakeKeyringError))


def raising(error):
    def call(*args):
        raise error

    return call


@pytest.fixture
def windows(monkeypatch):
    monkeypatch.setattr(config.sys, "platform", "win32")
    monkeypatch.delenv("BIWENGER_CONFIG", raising=False)

    def no_security_binary(*args, **kwargs):
        raise AssertionError("En Windows no debe invocarse /usr/bin/security")

    monkeypatch.setattr(config.subprocess, "run", no_security_binary)


def test_default_path_uses_appdata_on_windows(windows, monkeypatch, tmp_path):
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    assert default_config_path() == tmp_path / "Roaming" / "Biwenger MCP" / "settings.json"


def test_default_path_without_appdata_falls_back_to_profile(windows, monkeypatch, tmp_path):
    monkeypatch.delenv("APPDATA", raising=False)
    monkeypatch.setattr(config.Path, "home", classmethod(lambda cls: tmp_path))
    expected = tmp_path / "AppData" / "Roaming" / "Biwenger MCP" / "settings.json"
    assert default_config_path() == expected


def test_default_path_is_unchanged_on_macos(monkeypatch, tmp_path):
    monkeypatch.setattr(config.sys, "platform", "darwin")
    monkeypatch.delenv("BIWENGER_CONFIG", raising=False)
    monkeypatch.setattr(config.Path, "home", classmethod(lambda cls: tmp_path))
    expected = tmp_path / "Library" / "Application Support" / "Biwenger MCP" / "settings.json"
    assert default_config_path() == expected


def test_windows_ignores_posix_permission_bits(windows, tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"league_id": 7, "user_id": 9}), encoding="utf-8")
    path.chmod(0o666)
    assert load_settings(path).league_id == 7


def test_posix_still_rejects_open_permissions(monkeypatch, tmp_path):
    monkeypatch.setattr(config.sys, "platform", "darwin")
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"league_id": 7, "user_id": 9}), encoding="utf-8")
    path.chmod(0o644)
    with pytest.raises(BiwengerError) as error:
        load_settings(path)
    assert error.value.code == "unsafe_config"


def test_windows_write_does_not_need_fchmod(windows, monkeypatch, tmp_path):
    monkeypatch.delattr(config.os, "fchmod", raising=False)
    path = tmp_path / "Biwenger MCP" / "settings.json"
    settings = Settings(token=SecretStr("token"), league_id=1, user_id=2, client_version="añó")
    save_settings(settings, path)
    assert load_settings(path).client_version == "añó"
    assert json.loads(path.read_bytes().decode("utf-8"))["client_version"] == "añó"


def test_windows_store_round_trip_keeps_token_out_of_file(windows, monkeypatch, tmp_path):
    monkeypatch.delattr(config.os, "fchmod", raising=False)
    saved = {}

    class Backend:
        def get(self, service, account):
            return saved.get("token")

        def set(self, service, account, value):
            saved["token"] = value

        def delete(self, service, account):
            saved.pop("token", None)

    store = SecureSettingsStore(tmp_path / "settings.json", Backend())
    store.save(Settings(token=SecretStr("secret-token"), league_id=1, user_id=2))
    assert "secret-token" not in (tmp_path / "settings.json").read_text(encoding="utf-8")
    assert store.load().authenticated
    store.disconnect()
    assert not (tmp_path / "settings.json").exists() and not saved


def test_windows_keyring_failure_is_a_clean_error(windows, monkeypatch):
    monkeypatch.setattr(
        KeyringBackend, "_keyring", fake_keyring(get=raising(FakeKeyringError()))
    )
    with pytest.raises(BiwengerError) as error:
        KeyringBackend().get("service", "account")
    assert error.value.code == "secure_storage_unavailable"
    assert "macOS" not in error.value.message


def test_windows_delete_without_saved_session_is_a_no_op(windows, monkeypatch):
    monkeypatch.setattr(
        KeyringBackend, "_keyring", fake_keyring(delete=raising(FakeDeleteError()))
    )
    KeyringBackend().delete("service", "account")
