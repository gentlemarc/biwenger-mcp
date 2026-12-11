import base64
import json
import stat
import sys
from datetime import datetime, timezone

import httpx
import pytest

from biwenger_mcp.auth import AuthenticationSession, LeagueChoice
from biwenger_mcp.errors import BiwengerError
from biwenger_mcp.remote.cli import main
from biwenger_mcp.remote.login import run_login, token_expiry
from biwenger_mcp.remote.probe import run_probe
from biwenger_mcp.remote.sessions import SessionRecord


def answers(*values):
    pending = iter(values)
    return lambda _prompt: next(pending)


def league(league_id=9001, name="Liga de prueba"):
    return LeagueChoice(league_id, 8001, name, "la-liga", "classic", 2, "SofaScore", "test")


class FakeAuth:
    def __init__(self, leagues=None, fail=False):
        self.leagues = (league(),) if leagues is None else tuple(leagues)
        self.fail = fail
        self.closed = False

    async def authenticate(self, email, password):
        if self.fail:
            raise BiwengerError("invalid_credentials", "Correo o contraseña de Biwenger incorrectos.")
        from pydantic import SecretStr

        return AuthenticationSession(SecretStr("synthetic-token"), self.leagues)

    async def verify(self, session, choice):
        return choice.settings(session.token)

    async def close(self):
        self.closed = True


@pytest.fixture
def fake_auth():
    return FakeAuth()


@pytest.fixture
def failing_auth():
    return FakeAuth(fail=True)


@pytest.fixture
def auth_without_leagues():
    return FakeAuth(leagues=())


def test_session_record_roundtrip(settings):
    record = SessionRecord("marc", settings, datetime(2026, 12, 11, 13, tzinfo=timezone.utc), None)
    again = SessionRecord.from_json(record.to_json())
    assert again.user == "marc"
    assert again.settings.token.get_secret_value() == settings.token.get_secret_value()
    assert again.settings.league_id == settings.league_id
    assert again.expires_at is None


@pytest.mark.parametrize("text", ["", "[]", "{}", '{"version": 2}', "no es json"])
def test_session_record_rejects_bad_documents(text):
    with pytest.raises(BiwengerError) as error:
        SessionRecord.from_json(text)
    assert error.value.code == "invalid_config"


def test_session_record_error_never_contains_token():
    text = '{"version": 1, "user": "MAL", "settings": {"token": "secreto-123"}}'
    with pytest.raises(BiwengerError) as error:
        SessionRecord.from_json(text)
    assert "secreto-123" not in str(error.value)


def test_token_expiry_reads_exp_from_jwt():
    payload = base64.urlsafe_b64encode(b'{"exp": 1800000000}').rstrip(b"=").decode()
    assert token_expiry(f"aaa.{payload}.bbb") == datetime.fromtimestamp(1800000000, timezone.utc)


@pytest.mark.parametrize("token", ["opaco", "a.b", "a.%%%.c", "a.e30.c"])
def test_token_expiry_is_none_when_unknown(token):
    assert token_expiry(token) is None


async def test_login_writes_session_with_600_and_no_password(tmp_path, fake_auth):
    output = tmp_path / "session.json"
    record = await run_login(
        "marc", output, auth=fake_auth,
        ask=answers("yo@example.com", "1"), ask_secret=lambda _: "clave-xyz",
    )
    assert stat.S_IMODE(output.stat().st_mode) == 0o600
    text = output.read_text()
    assert "clave-xyz" not in text and "yo@example.com" not in text
    assert SessionRecord.from_json(text).user == record.user == "marc"


async def test_login_prints_no_token_or_password(tmp_path, fake_auth, capsys):
    await run_login(
        "marc", tmp_path / "s.json", auth=fake_auth,
        ask=answers("yo@example.com"), ask_secret=lambda _: "clave-xyz",
    )
    out = capsys.readouterr()
    assert "synthetic-token" not in out.out + out.err
    assert "clave-xyz" not in out.out + out.err


async def test_login_asks_league_number_when_several(tmp_path):
    auth = FakeAuth(leagues=[league(1, "Una"), league(2, "Otra")])
    record = await run_login(
        "marc", tmp_path / "s.json", auth=auth,
        ask=answers("yo@example.com", "2"), ask_secret=lambda _: "x",
    )
    assert record.settings.league_id == 2


async def test_login_failure_leaves_no_file(tmp_path, failing_auth):
    output = tmp_path / "session.json"
    with pytest.raises(BiwengerError):
        await run_login(
            "marc", output, auth=failing_auth,
            ask=answers("yo@example.com"), ask_secret=lambda _: "mala",
        )
    assert not output.exists()


async def test_login_cancelled_leaves_no_file(tmp_path, fake_auth):
    def cancel(_):
        raise KeyboardInterrupt

    output = tmp_path / "session.json"
    with pytest.raises(KeyboardInterrupt):
        await run_login("marc", output, auth=fake_auth, ask=cancel, ask_secret=lambda _: "x")
    assert not output.exists()


async def test_login_with_no_compatible_league_fails_cleanly(tmp_path, auth_without_leagues):
    with pytest.raises(BiwengerError) as error:
        await run_login(
            "marc", tmp_path / "s.json", auth=auth_without_leagues,
            ask=answers("yo@example.com"), ask_secret=lambda _: "x",
        )
    assert error.value.code == "no_compatible_league"


async def test_login_refuses_existing_output(tmp_path, fake_auth):
    output = tmp_path / "session.json"
    output.write_text("x")
    with pytest.raises(BiwengerError) as error:
        await run_login("marc", output, auth=fake_auth, ask=answers(), ask_secret=lambda _: "x")
    assert error.value.code == "output_exists"
    assert output.read_text() == "x"


def test_login_command_refuses_non_tty(monkeypatch, capsys):
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    assert main(["login", "--user", "marc", "--output", "s.json"]) == 1
    assert "terminal_required" in capsys.readouterr().err


def test_password_is_not_an_argument_or_env():
    with pytest.raises(SystemExit):
        main(["login", "--user", "marc", "--output", "s.json", "--password", "x"])


async def test_login_refuses_missing_output_directory_before_asking(tmp_path, fake_auth):
    def never(_prompt):
        raise AssertionError("no debe pedir credenciales")

    with pytest.raises(BiwengerError) as error:
        await run_login(
            "marc", tmp_path / "no-existe" / "s.json", auth=fake_auth,
            ask=never, ask_secret=never,
        )
    assert error.value.code == "invalid_config"
    assert "carpeta" in error.value.message


def test_session_record_rejects_boolean_version(settings):
    record = SessionRecord("marc", settings, datetime(2026, 12, 11, 13, tzinfo=timezone.utc), None)
    text = record.to_json().replace('"version": 1', '"version": true')
    assert '"version": true' in text
    with pytest.raises(BiwengerError) as error:
        SessionRecord.from_json(text)
    assert error.value.code == "invalid_config"


@pytest.fixture
def session_record(settings):
    return SessionRecord("marc", settings, datetime(2026, 12, 11, 13, tzinfo=timezone.utc), None)


@pytest.fixture
def blocked_private_client(client_factory, payloads, settings):
    def handler(request):
        if request.url.path.endswith("/data"):
            return httpx.Response(200, json={"status": 200, "data": payloads["catalog"]})
        return httpx.Response(403, json={"status": 403})

    return client_factory(settings, handler=handler)[0]


@pytest.fixture
def unreachable_client(client_factory, settings):
    def handler(request):
        raise httpx.ConnectError("sin red")

    return client_factory(settings, handler=handler)[0]


async def test_probe_ok(client_factory, session_record):
    client, _, _ = client_factory(session_record.settings)
    report = await run_probe(session_record, client=client)
    assert report["public"] == "ok" and report["private"] == "ok"
    assert report["token_expires_at"] is None


async def test_probe_reports_private_block_without_leaking(blocked_private_client, session_record):
    report = await run_probe(session_record, client=blocked_private_client)
    assert report == {**report, "public": "ok", "private": "access_denied"}
    assert session_record.settings.token.get_secret_value() not in json.dumps(report)


async def test_probe_reports_public_failure(unreachable_client, session_record):
    report = await run_probe(session_record, client=unreachable_client)
    assert report["public"] == "network_error" and report["private"] == "not_checked"


async def test_probe_reports_token_expiry(client_factory, settings):
    expires = datetime(2027, 1, 1, tzinfo=timezone.utc)
    record = SessionRecord("marc", settings, datetime(2026, 12, 11, tzinfo=timezone.utc), expires)
    client, _, _ = client_factory(settings)
    report = await run_probe(record, client=client)
    assert report["token_expires_at"] == expires.isoformat()


def test_probe_command_needs_session_env(monkeypatch, capsys):
    monkeypatch.delenv("BIWENGER_SESSION_JSON", raising=False)
    assert main(["probe"]) == 1
    assert "BIWENGER_SESSION_JSON" in capsys.readouterr().err


def test_probe_command_rejects_bad_session_without_leaking(monkeypatch, capsys):
    monkeypatch.setenv("BIWENGER_SESSION_JSON", '{"version": 1, "settings": {"token": "secreto-123"}}')
    assert main(["probe"]) == 1
    out = capsys.readouterr()
    assert "secreto-123" not in out.out + out.err


def test_probe_command_prints_one_json_line(monkeypatch, capsys, session_record):
    async def fake_probe(record, *, client=None):
        return {"public": "ok", "private": "ok", "checked_at": "x", "token_expires_at": None}

    monkeypatch.setattr("biwenger_mcp.remote.cli.run_probe", fake_probe)
    monkeypatch.setenv("BIWENGER_SESSION_JSON", session_record.to_json())
    assert main(["probe"]) == 0
    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == 1 and json.loads(lines[0])["public"] == "ok"


def test_probe_command_fails_when_private_blocked(monkeypatch, capsys, session_record):
    async def fake_probe(record, *, client=None):
        return {"public": "ok", "private": "access_denied", "checked_at": "x", "token_expires_at": None}

    monkeypatch.setattr("biwenger_mcp.remote.cli.run_probe", fake_probe)
    monkeypatch.setenv("BIWENGER_SESSION_JSON", session_record.to_json())
    assert main(["probe"]) == 1
    assert "access_denied" in capsys.readouterr().out


class _FailingPrivateClient:
    def __init__(self, error):
        self.error = error
        self.calls = 0

    async def get_context(self, *, include_private=True):
        self.calls += 1
        if include_private:
            raise self.error
        return {"data": {"connection": "public_only"}}

    async def close(self):
        return None


async def test_probe_reports_biwenger_error_raised_by_private_check(session_record):
    client = _FailingPrivateClient(BiwengerError("schema_changed", "texto con secreto-123"))
    report = await run_probe(session_record, client=client)
    assert report["public"] == "ok" and report["private"] == "schema_changed"
    assert "secreto-123" not in json.dumps(report)


async def test_probe_reports_unexpected_error_raised_by_private_check(session_record):
    client = _FailingPrivateClient(RuntimeError("secreto-123"))
    report = await run_probe(session_record, client=client)
    assert report["public"] == "ok" and report["private"] == "unexpected_error"
    assert "secreto-123" not in json.dumps(report)
