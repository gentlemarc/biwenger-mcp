import base64
import stat
import sys
from datetime import datetime, timezone

import pytest

from biwenger_mcp.auth import AuthenticationSession, LeagueChoice
from biwenger_mcp.errors import BiwengerError
from biwenger_mcp.remote.cli import main
from biwenger_mcp.remote.login import run_login, token_expiry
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
