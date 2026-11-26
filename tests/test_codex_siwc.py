"""Synthetic SIWC browser, account, catalog and Windows crypto acceptance."""

import json
import os
from pathlib import Path
import socket
import subprocess
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from threading import Event, get_ident
from time import monotonic, sleep, time
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx
import pytest

from core.llm import siwc as siwc_module
from core.llm.siwc import CredentialStore, DISCOVERY, ISSUER, PLAN, RESOURCE, SCOPES, TOKEN, SignInError, SignInWithChatGPT
from core.llm._codex_frames import Notice, ProtocolError
from core.llm.codex_agent import WorkspaceGrant
from gui.pyxcybsim_workbench.services.codex_siwc import SiwcFixtureWorkspace, model_choices
from gui.pyxcybsim_workbench.widgets.assistant_workspace_agent import WorkspaceAgentBinding, _Worker

pytestmark = [pytest.mark.sandbox, pytest.mark.skipif(os.name != "nt", reason="Windows DPAPI and CNG")]

_SIGN = """
$ErrorActionPreference='Stop'
$claims = [Console]::In.ReadToEnd()
function base64url($bytes) {
    [Convert]::ToBase64String($bytes).TrimEnd('=').Replace('+','-').Replace('/','_')
}
$rsa = [Security.Cryptography.RSA]::Create()
try {
    $rsa.KeySize = 2048
    $header = '{"alg":"RS256","kid":"fixture","typ":"JWT"}'
    $content = (base64url ([Text.Encoding]::UTF8.GetBytes($header))) + '.' +
               (base64url ([Text.Encoding]::UTF8.GetBytes($claims)))
    $signature = $rsa.SignData([Text.Encoding]::ASCII.GetBytes($content),
        [Security.Cryptography.HashAlgorithmName]::SHA256, [Security.Cryptography.RSASignaturePadding]::Pkcs1)
    $pub = $rsa.ExportParameters($false)
    @{token=$content+'.'+(base64url $signature); key=@{
        kty='RSA';kid='fixture';alg='RS256';use='sig';n=(base64url $pub.Modulus);e=(base64url $pub.Exponent)
    }} | ConvertTo-Json -Compress -Depth 3
} finally { $rsa.Dispose() }
"""


def _id_token(claims):
    from base64 import b64encode

    cmd = b64encode(_SIGN.encode("utf-16-le")).decode("ascii")
    run = subprocess.run(["pwsh", "-NoProfile", "-NonInteractive", "-EncodedCommand", cmd],
                         input=json.dumps(claims), text=True, capture_output=True, timeout=15)
    assert run.returncode == 0, run.stderr
    dto = json.loads(run.stdout)
    return dto["token"], dto["key"]


class Provider:
    clock = 1_800_000_000.0
    scopes = SCOPES
    client = "oaiapp_fixture"
    nonce = None
    alter = None
    token = None
    refreshes = 0
    revocation_status = 200
    models = ("gpt-6.2-sol", "fixture-second-model")

    def prepare(self, browser):
        self.nonce = parse_qs(urlsplit(browser.url).query)["nonce"][0]

    def __call__(self, request):
        url = str(request.url)
        data = {k: v[0] for k, v in parse_qs(request.content.decode("ascii")).items()}
        if url == DISCOVERY:
            return httpx.Response(200, json={"issuer": ISSUER, "jwks_uri": f"{ISSUER}/keys",
                                             "revocation_endpoint": f"{ISSUER}/revoke"})
        if url == f"{ISSUER}/keys":
            return httpx.Response(200, json={"keys": [self.key]})
        if url == TOKEN:
            assert data["client_id"] == self.client and data["resource"] == RESOURCE
            if data["grant_type"] == "authorization_code":
                assert len(data["code_verifier"]) >= 43 and data["code"] == "synthetic-code"
                claims = {"sub": "synthetic-subject", "email": "synthetic@example.invalid",
                          "iss": ISSUER, "aud": self.client, "nonce": self.nonce, "exp": int(self.clock + 3600)}
                if self.alter and self.alter[0] != "signature":
                    claims[self.alter[0]] = self.alter[1]
                self.token, self.key = _id_token(claims)
                if self.alter and self.alter[0] == "signature":
                    head, body, signature = self.token.split(".")
                    signature = ("B" if signature.startswith("A") else "A") + signature[1:]
                    self.token = ".".join((head, body, signature))
                return httpx.Response(200, json={"access_token": "fixture-access-a", "refresh_token": "fixture-refresh-a",
                    "id_token": self.token, "scope": self.scopes, "expires_in": 3600, "token_type": "Bearer"})
            assert data["grant_type"] == "refresh_token" and data["refresh_token"] == "fixture-refresh-a"
            self.refreshes += 1
            return httpx.Response(200, json={"access_token": "fixture-access-b", "refresh_token": "fixture-refresh-b",
                                             "expires_in": 3600, "token_type": "Bearer"})
        if url == f"{RESOURCE}/models":
            assert request.headers["authorization"] in ("Bearer fixture-access-a", "Bearer fixture-access-b")
            return httpx.Response(200, json={"models": [
                *({"slug": model, "display_name": model, "visibility": "list"} for model in self.models),
                {"slug": "hidden", "display_name": "Hidden", "visibility": "hidden"},
            ]})
        if url == f"{ISSUER}/revoke":
            assert data["token"] in ("fixture-refresh-a", "fixture-refresh-b")
            return httpx.Response(self.revocation_status)
        raise AssertionError("unexpected fixture endpoint")


def callback(browser, *, client="oaiapp_fixture", error=None):
    state = parse_qs(urlsplit(browser.url).query)["state"][0]
    fields = {"state": state, "error": error} if error else {
        "state": state, "code": "synthetic-code", "client_id": client}
    return browser.callback + "?" + urlencode(fields)


def sign_in(auth, provider, *, port=1455):
    browser = auth.begin(port)
    provider.prepare(browser)
    return auth.finish(callback(browser))


def test_loopback_reserves_exact_callback_and_closes_on_timeout(siwc):
    auth, store, provider = siwc
    with httpx.Client(trust_env=False, timeout=5) as browser_client, ThreadPoolExecutor() as worker:
        with auth.loopback(timeout=10) as (browser, receive):
            provider.prepare(browser)
            with socket.socket() as competing:
                competing.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                with pytest.raises(OSError):
                    competing.bind(("127.0.0.1", urlsplit(browser.callback).port))
            received = worker.submit(receive)
            rejected = browser_client.get(callback(browser), headers={"Host": "fixture.invalid"})
            assert rejected.status_code == 400
            assert browser_client.get(callback(browser).replace("/auth/", "//auth/")).status_code == 400
            assert browser_client.get(browser.callback + "?state=wrong&code=invalid").status_code == 400
            assert store.accounts() == ()
            result = browser_client.get(callback(browser))
            assert result.status_code == 200 and result.headers["Cache-Control"] == "no-store"
            assert "synthetic-code" not in result.text
            assert received.result(timeout=6) == store.accounts()[0]
        with pytest.raises(httpx.ConnectError):
            browser_client.get(callback(browser))
        with auth.loopback(timeout=0.1) as (_, receive):
            with pytest.raises(SignInError, match="expired_siwc_attempt"):
                receive()


@pytest.mark.parametrize("finish_reason", ["cancelled", "expired"])
def test_background_sign_in_discards_late_mock_exchange(siwc, monkeypatch, finish_reason):
    _, store, provider = siwc
    owner = get_ident()
    exchange_waiting = Event()
    release_exchange = Event()
    calls = []
    now = monotonic()
    monkeypatch.setattr(siwc_module, "monotonic", lambda: now)

    def exchange(request):
        assert get_ident() != owner
        calls.append(str(request.url))
        response = provider(request)
        if str(request.url) == TOKEN:
            exchange_waiting.set()
            assert release_exchange.wait(10)
        return response

    auth = SignInWithChatGPT(store, transport=httpx.MockTransport(exchange), clock=lambda: provider.clock)
    try:
        with httpx.Client(trust_env=False, timeout=5) as browser_client, ThreadPoolExecutor() as worker:
            attempt = auth.start_fixture_sign_in(timeout=30)
            browser = attempt.authorization.result(timeout=5)
            provider.prepare(browser)
            assert browser_client.get(callback(browser)).status_code == 200
            try:
                assert exchange_waiting.wait(8)
                with pytest.raises(httpx.ConnectError):
                    browser_client.get(callback(browser))
                if finish_reason == "cancelled":
                    # Cancellation must return before the mock reply is released.
                    worker.submit(attempt.cancel).result(timeout=1)
                else:
                    now += 31
                assert not attempt.completed.done()
            finally:
                release_exchange.set()
            with pytest.raises(SignInError, match=f"{finish_reason}_siwc_attempt"):
                attempt.completed.result(timeout=5)
            assert calls == [TOKEN]
            assert store.accounts() == ()

            retry = auth.start_fixture_sign_in(timeout=30)
            browser = retry.authorization.result(timeout=5)
            attempt.cancel()
            provider.prepare(browser)
            assert browser_client.get(callback(browser)).status_code == 200
            account = retry.completed.result(timeout=8)
            assert account.plan_enabled and store.accounts() == (account,)
    finally:
        auth.close()


@pytest.fixture
def siwc(tmp_path):
    yield from _account_fixture(CredentialStore(tmp_path / "siwc.sqlite"))


@pytest.fixture
def session_siwc():
    yield from _account_fixture(CredentialStore())


def _account_fixture(store):
    provider = Provider()
    auth = SignInWithChatGPT(store, transport=httpx.MockTransport(provider), clock=lambda: provider.clock)
    try:
        yield auth, store, provider
    finally:
        auth.close()
        store.close()


def test_signed_account_rotation_catalog_and_revocation(siwc):
    auth, store, provider = siwc
    account = sign_in(auth, provider)
    assert account.plan_enabled and store.accounts() == (account,)
    assert [slug for slug, _ in auth.models(account.registration)] == list(provider.models)
    assert b"fixture-access-a" not in store.path.read_bytes()
    assert "fixture-access" not in repr(auth.lease(account.registration))
    host = store.host_id()
    returning = auth.begin(5455, account.registration)
    request = parse_qs(urlsplit(returning.url).query)
    assert request["client_id"] == [account.client_id] and request["ext_agent_host_id"] == [host]
    assert request["id_token_hint"] == [provider.token]
    assert provider.token not in repr(returning)
    auth.cancel()
    provider.clock += 3550
    from concurrent.futures import ThreadPoolExecutor

    other = SignInWithChatGPT(CredentialStore(store.path), transport=httpx.MockTransport(provider),
                             clock=lambda: provider.clock)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            calls = [pool.submit(client.lease, account.registration) for client in (auth, other)]
            assert [call.result().access for call in calls] == ["fixture-access-b"] * 2
    finally:
        other.close()
    assert provider.refreshes == 1
    assert auth.sign_out(account.registration)
    assert not store.account(account.registration).plan_enabled
    with pytest.raises(SignInError, match="sign_in_required"):
        auth.lease(account.registration)


def test_denied_plan_and_unconfirmed_revocation(siwc):
    auth, store, provider = siwc
    provider.scopes = SCOPES.removesuffix(f" {PLAN}")
    account = sign_in(auth, provider)
    assert not account.plan_enabled
    with pytest.raises(SignInError, match="plan_not_enabled"):
        auth.models(account.registration)
    provider.revocation_status = 503
    assert not auth.sign_out(account.registration)
    assert store.account(account.registration).client_id == account.client_id
    with pytest.raises(SignInError, match="sign_in_required"):
        auth.lease(account.registration)


def test_callback_is_exact_single_use_and_cancellable(siwc):
    auth, _, provider = siwc
    browser = auth.begin(1455)
    provider.prepare(browser)
    with pytest.raises(SignInError, match="login_in_progress"):
        auth.begin(1455)
    for value in (callback(browser).replace("127.0.0.1", "localhost"), "\t" + callback(browser),
                  callback(browser) + "&state=wrong", browser.callback + "?code=x&state=wrong"):
        with pytest.raises(SignInError, match="invalid_siwc_callback"):
            auth.finish(value)
    with pytest.raises(SignInError, match="consent_declined"):
        auth.finish(callback(browser, error="access_denied"))
    with pytest.raises(SignInError, match="expired"):
        auth.finish(callback(browser))
    browser = auth.begin(1455)
    auth.cancel()
    with pytest.raises(SignInError, match="expired"):
        auth.finish(callback(browser))


@pytest.mark.parametrize("alter", [
    ("aud", "oaiapp_wrong"), ("nonce", "other-nonce"), ("iss", "https://invalid.example"),
    ("exp", 1), ("signature", None),
])
def test_bad_id_token_never_activates_account(siwc, alter):
    auth, store, provider = siwc
    provider.alter = alter
    with pytest.raises(SignInError, match="claims|signature"):
        sign_in(auth, provider)
    assert store.accounts() == ()


def test_live_transport_is_closed(tmp_path):
    store = CredentialStore(Path(tmp_path) / "untouched.sqlite")
    with pytest.raises(SignInError, match="real_transport_disabled"):
        SignInWithChatGPT(store).begin(1455)
    transport = httpx.HTTPTransport()
    try:
        with pytest.raises(SignInError, match="real_transport_disabled"):
            SignInWithChatGPT(store, transport=transport)
    finally:
        transport.close()
    assert not store.path.exists()


def test_installed_oauth_entrypoint_and_fixed_transport(tmp_path, monkeypatch):
    """Drive the live client's exact HTTP interface with synthetic TLS connections."""
    import ssl
    from contextlib import closing
    from http.client import HTTPConnection
    from io import BytesIO
    from time import time

    provider = Provider()
    provider.clock = time()
    requests = []
    discovery = {"issuer": ISSUER, "authorization_endpoint": siwc_module.AUTHORIZE, "token_endpoint": TOKEN,
                 "revocation_endpoint": siwc_module.REVOKE, "jwks_uri": siwc_module.JWKS,
                 "id_token_signing_alg_values_supported": ["RS256"]}
    revoke_statuses = [503, 200]

    class HTTPS:
        def __init__(self, host, *, timeout, context):
            assert context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED and timeout > 0
            assert context.keylog_filename is None
            self.host = host

        def request(self, method, path, *, body, headers):
            url = f"https://{self.host}{path}"
            requests.append((method, url))
            self.status = 200
            if url == DISCOVERY:
                self.data = json.dumps(discovery).encode()
            elif url == siwc_module.JWKS:
                self.data = json.dumps({"keys": [getattr(provider, "key", {"kty": "RSA", "kid": "preflight"})]}).encode()
            elif url == siwc_module.REVOKE:
                assert parse_qs(body.decode())["token"] == ["fixture-refresh-b"]
                self.status = revoke_statuses.pop(0)
                self.data = b""
            else:
                reply = provider(httpx.Request(method, url, content=body, headers=headers))
                self.data, self.status = reply.content, reply.status_code

        def getresponse(self):
            stream = BytesIO(self.data)
            stream.status = self.status
            return stream

        def close(self):
            pass

    key_log = tmp_path / "should-not-record-session-keys"
    monkeypatch.setenv("SSLKEYLOGFILE", str(key_log))
    monkeypatch.setenv("HTTPS_PROXY", "http://invalid.invalid")
    monkeypatch.setattr(siwc_module, "HTTPSConnection", HTTPS)
    with closing(CredentialStore.for_workbench(tmp_path / "public")) as store:
        with closing(SignInWithChatGPT.for_installed_pilot(store)) as auth:
            with pytest.raises(SignInError, match="reserved_browser_callback_required"):
                auth.begin(1455)
            with pytest.raises(SignInError, match="fixture_transport_required"):
                auth.start_fixture_sign_in()
            assert not requests
            pending = auth.start_browser_sign_in()
            browser = pending.authorization.result(timeout=5)
            assert browser.url.startswith(siwc_module.AUTHORIZE + "?")
            assert requests == [("GET", DISCOVERY), ("GET", siwc_module.JWKS)]
            provider.prepare(browser)
            target = urlsplit(callback(browser))
            with closing(HTTPConnection(target.hostname, target.port, timeout=3)) as client:
                client.request("GET", f"{target.path}?{target.query}")
                with client.getresponse() as response:
                    assert response.status == 200
            account = pending.completed.result(timeout=8)
            assert account.plan_enabled and [slug for slug, _ in auth.models(account.registration)] == list(provider.models)
            auth.clock = lambda: provider.clock + 3550
            assert auth.lease(account.registration).access == "fixture-access-b"
            assert auth.sign_out(account.registration) and not revoke_statuses
            assert requests.count(("POST", TOKEN)) == 2
            assert requests.count(("POST", siwc_module.REVOKE)) == 2
    assert not key_log.exists()


def test_installed_transport_denies_redirection_and_unapproved_destinations(tmp_path, monkeypatch):
    from contextlib import closing
    from io import BytesIO

    targets = []

    class Redirect:
        def __init__(self, host, **_):
            targets.append(host)

        def request(self, *_args, **_kwargs):
            pass

        def getresponse(self):
            response = BytesIO(b"")
            response.status = 307
            return response

        def close(self):
            pass

    monkeypatch.setattr(siwc_module, "HTTPSConnection", Redirect)
    with closing(CredentialStore(tmp_path / "legacy.sqlite")) as legacy:
        with pytest.raises(SignInError, match="requires_workbench_store"):
            SignInWithChatGPT.for_installed_pilot(legacy)
    with closing(CredentialStore.for_workbench(tmp_path / "public")) as store:
        with closing(SignInWithChatGPT.for_installed_pilot(store)) as auth:
            for target in ("http://auth.openai.com/api/accounts/oauth/token", TOKEN + "?redirect=test",
                           "https://example.invalid/token", f"{RESOURCE}/responses"):
                with pytest.raises(SignInError, match="endpoint_not_allowed"):
                    auth._request("POST", target)
            attempt = auth.start_browser_sign_in()
            with pytest.raises(SignInError, match="redirect_refused"):
                attempt.authorization.result(timeout=3)
            with pytest.raises(SignInError, match="redirect_refused"):
                attempt.completed.result(timeout=3)
    assert targets == ["auth.openai.com"]


@pytest.mark.parametrize("revoke_ok", [True, False])
def test_cancelled_installed_exchange_retires_only_the_new_grant(tmp_path, monkeypatch, revoke_ok):
    from contextlib import closing

    exchange_started, release = Event(), Event()
    revoked = []

    def official(method, url, *, data=None):
        assert method == "POST"
        if url == TOKEN:
            exchange_started.set()
            assert release.wait(6)
            return b'{"refresh_token":"fixture-new-grant"}'
        assert url == siwc_module.REVOKE
        assert data == {"client_id": "oaiapp_fixture", "token": "fixture-new-grant", "token_type_hint": "refresh_token"}
        revoked.append(True)
        if not revoke_ok:
            raise SignInError("siwc_exchange_unavailable")
        return b""

    with closing(CredentialStore.for_workbench(tmp_path)) as store, closing(
            SignInWithChatGPT.for_installed_pilot(store)) as auth:
        monkeypatch.setattr(auth, "_pilot_request", official)
        monkeypatch.setattr(auth, "verify_installed_endpoints", lambda: None)
        pending = auth.start_browser_sign_in()
        browser = pending.authorization.result(timeout=4)
        try:
            with httpx.Client(trust_env=False) as client:
                assert client.get(callback(browser)).status_code == 200
            assert exchange_started.wait(3)
            pending.cancel()
        finally:
            release.set()
        with pytest.raises(SignInError, match="cancelled_siwc_attempt" if revoke_ok else "revocation_unconfirmed"):
            pending.completed.result(timeout=4)
        assert revoked == [True] and store.accounts() == ()


def test_returning_callback_does_not_resurrect_logged_out_registration(siwc):
    auth, store, provider = siwc
    account = sign_in(auth, provider)
    browser = auth.begin(1455, account.registration)
    provider.prepare(browser)
    other = SignInWithChatGPT(store, transport=httpx.MockTransport(provider))
    try:
        assert other.sign_out(account.registration)
        with pytest.raises(SignInError, match="registration_changed"):
            auth.finish(callback(browser))
    finally:
        other.close()
    with pytest.raises(SignInError, match="sign_in_required"):
        auth.lease(account.registration)


def test_workbench_reauthorizes_the_selected_verified_registration(tmp_path, monkeypatch):
    provider = Provider()
    provider.clock = time()
    revoked = []

    def official(_auth, method, url, *, data=None, headers=None):
        if url == DISCOVERY:
            return json.dumps({"issuer": ISSUER, "authorization_endpoint": siwc_module.AUTHORIZE,
                               "token_endpoint": TOKEN, "revocation_endpoint": siwc_module.REVOKE,
                               "jwks_uri": siwc_module.JWKS, "id_token_signing_alg_values_supported": ["RS256"]}).encode()
        if url == siwc_module.JWKS:
            return json.dumps({"keys": [getattr(provider, "key", {"kty": "RSA", "kid": "preflight"})]}).encode()
        if url == siwc_module.REVOKE:
            revoked.append(data["client_id"])
            return b""
        assert url == TOKEN
        return provider(httpx.Request(method, url, data=data, headers=headers)).content

    monkeypatch.setattr(SignInWithChatGPT, "_pilot_request", official)

    def login(auth, saved=None):
        pending = auth.start_browser_sign_in(saved)
        browser = pending.authorization.result(timeout=5)
        provider.prepare(browser)
        request = parse_qs(urlsplit(browser.url).query)
        assert request["ext_agent_host_id"] == [auth.store.host_id()]
        assert "id_token_hint" not in request
        if saved is None:
            assert request["client_id"] == ["dynamic_agent_client"]
            assert request["agent_name_hint"] == [siwc_module.APP_NAME]
            target = callback(browser, client=provider.client)
        else:
            assert request["client_id"] == [saved.client_id]
            assert "agent_name_hint" not in request
            target = browser.callback + "?" + urlencode({"state": request["state"][0], "code": "synthetic-code"})
        with httpx.Client(trust_env=False, timeout=4) as browser_client:
            assert browser_client.get(target).status_code == 200
        return pending.completed.result(timeout=8)

    with closing(CredentialStore.for_workbench(tmp_path)) as store, closing(
            SignInWithChatGPT.for_installed_pilot(store)) as auth:
        host = store.host_id()
        assert store.saved_registration() is None
        first = login(auth)
        assert first.plan_enabled
        store.remember_registration(first, expected=None)
        original = store.saved_registration()
        assert original.client_id == first.client_id
        assert auth.sign_out(first.registration)
        with pytest.raises(SignInError, match="registration_not_verified"):
            store.remember_registration(first, expected=original)

    with closing(CredentialStore.for_workbench(tmp_path)) as store, closing(
            SignInWithChatGPT.for_installed_pilot(store)) as auth:
        assert store.host_id() == host and store.saved_registration() == original
        assert store.accounts() == ()
        provider.alter = ("sub", "different-signed-subject")
        with pytest.raises(SignInError, match="identity_changed"):
            login(auth, original)
        assert store.accounts() == () and store.saved_registration() == original
        provider.alter = None
        provider.scopes = "openid profile email offline_access"
        denied = login(auth, original)
        assert not denied.plan_enabled
        with pytest.raises(SignInError, match="registration_not_verified"):
            store.remember_registration(denied, expected=original)
        assert auth.sign_out(denied.registration) and store.saved_registration() == original

    with closing(CredentialStore.for_workbench(tmp_path)) as store, closing(
            SignInWithChatGPT.for_installed_pilot(store)) as auth:
        provider.scopes = SCOPES
        returning = login(auth, original)
        assert returning.registration == first.registration
        store.remember_registration(returning, expected=original)
        assert auth.sign_out(returning.registration)
        provider.client = "oaiapp_fixture_alternate"
        switched = login(auth)
        assert switched.subject == returning.subject and switched.registration != returning.registration
        store.remember_registration(switched, expected=original)
        with pytest.raises(SignInError, match="registration_changed"):
            store.remember_registration(switched, expected=original)
        assert store.saved_registration().client_id == switched.client_id
        assert auth.sign_out(switched.registration)
    assert revoked == ["oaiapp_fixture"] * 4 + ["oaiapp_fixture_alternate"]
    persisted = (tmp_path / "siwc-host-id.sqlite").read_bytes()
    assert all(value not in persisted for value in (b"synthetic-subject", b"fixture-access-a", b"fixture-refresh-a",
                                                     b"synthetic@example.invalid", b"oaiapp_fixture"))


@pytest.mark.parametrize("restart", [
    "rotation", "ambiguous", "changed-identity", "plan-lost", "disconnected", "memory-write-fails",
])
def test_workbench_recovers_only_authorized_renewable_grants(tmp_path, monkeypatch, restart):
    from gui.pyxcybsim_workbench.services.siwc_renewal_windows import renewable_store

    state = tmp_path.resolve()
    with renewable_store(state) as path, closing(CredentialStore.for_workbench(state, renewal_path=path)) as store:
        provider = Provider()
        with closing(SignInWithChatGPT(store, transport=httpx.MockTransport(provider),
                                       clock=lambda: provider.clock)) as fixture:
            account = sign_in(fixture, provider)
            store.remember_registration(account, expected=None)
            store.preserve_renewable(account.registration)
        assert all(raw not in path.read_bytes() for raw in (
            b"fixture-access-a", b"fixture-refresh-a", b"synthetic-subject", provider.token.encode("ascii"),
        ))
        host = store.host_id()

    refreshes, retired = [], []
    revocation_available = restart != "changed-identity"

    def official(_auth, method, url, *, data=None, headers=None):
        if url == DISCOVERY:
            return json.dumps({"issuer": ISSUER, "authorization_endpoint": siwc_module.AUTHORIZE,
                               "token_endpoint": TOKEN, "revocation_endpoint": siwc_module.REVOKE,
                               "jwks_uri": siwc_module.JWKS, "id_token_signing_alg_values_supported": ["RS256"]}).encode()
        if url == siwc_module.REVOKE:
            if not revocation_available:
                raise SignInError("siwc_endpoint_http_403")
            retired.append(data["token"])
            return b""
        assert url == TOKEN and method == "POST"
        assert data["client_id"] == provider.client and data["resource"] == RESOURCE
        supplied = data["refresh_token"]
        refreshes.append(supplied)
        if restart == "memory-write-fails" and supplied == "fixture-refresh-b":
            return json.dumps({"access_token": "fixture-access-c", "refresh_token": "fixture-refresh-c",
                               "expires_in": 7200, "token_type": "Bearer"}).encode()
        assert supplied == "fixture-refresh-a"
        if restart == "ambiguous":
            raise SignInError("siwc_exchange_unavailable")
        response = {"access_token": "fixture-access-b", "refresh_token": "fixture-refresh-b",
                    "expires_in": 3600, "token_type": "Bearer"}
        if restart == "changed-identity":
            response["id_token"] = "synthetic-wrong-identity"
        if restart == "plan-lost":
            response["scope"] = "openid profile email offline_access"
        return json.dumps(response).encode()

    monkeypatch.setattr(SignInWithChatGPT, "_pilot_request", official)
    monkeypatch.setattr(SignInWithChatGPT, "_claims", lambda *_: {"sub": "different-subject"})
    failures = {"ambiguous": "exchange_unavailable", "changed-identity": "abandoned_grant_revocation_unconfirmed",
                "plan-lost": "plan_not_enabled"}
    with renewable_store(state) as path, closing(CredentialStore.for_workbench(state, renewal_path=path)) as store:
        assert store.host_id() == host and store.accounts() == ()
        with closing(SignInWithChatGPT.for_installed_pilot(store)) as auth:
            if restart in failures:
                with pytest.raises(SignInError, match=failures[restart]):
                    auth.restore_renewable(keep=True)
                assert store.accounts() == ()
            elif restart == "disconnected":
                assert auth.restore_renewable(keep=False) is None
            else:
                assert auth.restore_renewable(keep=True) == account
                access = auth.lease(account.registration)
                assert access.access == "fixture-access-b"
                if restart == "memory-write-fails":
                    write = store._write

                    def rejected_memory_write(db, key, value):
                        if key == account.registration and value.get("access") == "fixture-access-c":
                            raise SignInError("siwc_store_unavailable")
                        return write(db, key, value)

                    monkeypatch.setattr(store, "_write", rejected_memory_write)
                    with pytest.raises(SignInError, match="siwc_store_unavailable"):
                        auth.lease(account.registration, minimum_lifetime=3601)
                    assert store._read_renewable()[1].refresh == "fixture-refresh-c"
                    assert not store.account(account.registration).plan_enabled
                    with pytest.raises(SignInError, match="siwc_renewal_requires_recovery"):
                        auth.lease(account.registration, minimum_lifetime=3601)
                    with pytest.raises(SignInError, match="siwc_renewal_requires_recovery"):
                        with auth.unchanged_lease(account.registration, access):
                            pytest.fail("The previous access lease must not leave Workbench")
                    with pytest.raises(SignInError, match="siwc_renewal_requires_recovery"):
                        store.discard_renewable(account.registration)
                assert auth.sign_out(account.registration)
                with pytest.raises(SignInError, match="sign_in_required"):
                    auth.lease(account.registration)

    revocation_available = True
    with renewable_store(state) as path, closing(CredentialStore.for_workbench(state, renewal_path=path)) as store:
        with closing(SignInWithChatGPT.for_installed_pilot(store)) as auth:
            assert auth.restore_renewable(keep=True) is None
            assert store.accounts() == ()
    assert refreshes == {"disconnected": [], "memory-write-fails": [
        "fixture-refresh-a", "fixture-refresh-b",
    ]}.get(restart, ["fixture-refresh-a"])
    expected = {"ambiguous": "fixture-refresh-a", "disconnected": "fixture-refresh-a",
                "memory-write-fails": "fixture-refresh-c"}.get(restart, "fixture-refresh-b")
    assert retired == [expected]


def test_renewal_rejects_removable_profile_paths_and_volume_child_delete(monkeypatch):
    from gui.pyxcybsim_workbench.services import siwc_renewal_windows

    profile = Path("C:/Users/TestHost")
    private = profile / "AppData/Local/PyxCybSim/private-renewal"
    volume = Path(private.anchor)
    permissions = {volume: 0x00010006}

    @contextmanager
    def access(_process, *, token_view):
        yield "actor", None, lambda path: permissions.get(path, 0)

    monkeypatch.setattr(siwc_renewal_windows, "_effective_access", access)
    siwc_renewal_windows.require_private_ancestors(None, 0, private)
    permissions[volume] |= 0x40
    with pytest.raises(PermissionError, match="parent_replaceable"):
        siwc_renewal_windows.require_private_ancestors(None, 0, private)
    permissions[volume] = 0x00010006
    permissions[profile] = 0x00010000
    with pytest.raises(PermissionError, match="parent_replaceable"):
        siwc_renewal_windows.require_private_ancestors(None, 0, private)


def _models(provider):
    return tuple({"model": model, "defaultReasoningEffort": "medium",
                  "supportedReasoningEfforts": [{"reasoningEffort": "medium"}, {"reasoningEffort": "high"}]}
                 for model in provider.models)


class Runtime:
    def __init__(self, provider, *, silent=False):
        self.provider = provider
        self.silent = silent
        self.calls = []
        self.started, self.closed = Event(), Event()

    @contextmanager
    def open_siwc_fixture(self, grant, _approval, *, home, token, protected_state=(), departure=None):
        assert home.is_dir() and not home.is_relative_to(grant.directory())
        assert not protected_state
        self.calls.append(("open", token))
        self.closed.clear()
        try:
            yield self
        finally:
            self.closed.set()

    def model_catalog(self):
        return _models(self.provider)

    def start_thread(self, *, instructions, ephemeral, model, dispatch, on_poll):
        with dispatch():
            self.calls.append(("thread", model, ephemeral))
        on_poll()
        return "thread-fixture"

    def open_retained_thread(self, thread_id, *, instructions, dispatch, on_poll):
        with dispatch():
            self.calls.append(("resume", thread_id))
        on_poll()
        return thread_id

    def start_turn(self, text, *, model, effort, dispatch, on_poll):
        with dispatch():
            self.calls.append(("turn", text, model, effort))
            self.started.set()
        if self.silent:
            deadline = monotonic() + 5
            while monotonic() < deadline:
                on_poll()
                sleep(0.02)
            raise AssertionError("revocation did not interrupt the pending acknowledgment")
        on_poll()
        return "turn-fixture"

    def turn_events(self, *, on_poll, **_kwargs):
        on_poll()
        yield Notice("turn/completed", {"turn": {"status": "completed"}})


def test_model_intersection_and_rotation_reopens_retained_thread_without_replay(session_siwc, tmp_path):
    auth, _, provider = session_siwc
    account = sign_in(auth, provider)
    project = tmp_path / "project"
    project.mkdir()
    grant = WorkspaceGrant(project, writable=True)
    runtime = Runtime(provider)
    retained = tmp_path / "retained"
    retained.mkdir()
    controller = SiwcFixtureWorkspace(auth, account.registration, runtime, grant, retained_home=retained)
    first, second = provider.models
    options = model_choices(((first, "First"), ("not-in-codex", "Unknown")), _models(provider))
    assert tuple((item.slug, item.default) for item in options) == ((first, "medium"),)
    with pytest.raises(ProtocolError, match="requires_consent"):
        controller.instruction("conversation", "Write synthetic", first, "high")
    controller.consent("conversation", True)
    with controller.open(grant, None) as session:
        original = controller.instruction("conversation", "First turn", first, "high")
        session.prepare(original)
        session.start_thread(instructions="Synthetic", ephemeral=False)
        session.start_turn(original)
        provider.clock += 3550
        followup = controller.instruction("conversation", "Follow-up", second, None)
        session.prepare(followup)
        session.start_turn(followup)
        controller.revoke()
        with pytest.raises(ProtocolError, match="consent_expired"):
            session.start_turn(followup)
    assert runtime.calls == [
        ("open", "fixture-access-a"), ("thread", first, False), ("turn", "First turn", first, "high"),
        ("open", "fixture-access-b"), ("resume", "thread-fixture"), ("turn", "Follow-up", second, "medium"),
    ]


@pytest.mark.parametrize("silent", [True, False], ids=["awaiting-ack", "idle"])
def test_workspace_worker_closes_fixture_on_revoked_consent(session_siwc, tmp_path, silent):
    auth, _, provider = session_siwc
    account = sign_in(auth, provider)
    project = tmp_path / "project"
    project.mkdir()
    (project / "sample.txt").write_text("synthetic", encoding="ascii")
    grant = WorkspaceGrant(project, writable=True)
    runtime = Runtime(provider, silent=silent)
    controller = SiwcFixtureWorkspace(auth, account.registration, runtime, grant)
    binding = WorkspaceAgentBinding(grant, (Path("sample.txt"),), controller.open, siwc_fixture=controller,
                                    verify_edit_evidence=False)
    worker = _Worker(binding)
    try:
        controller.consent("conversation", True)
        request = controller.instruction("conversation", "Synthetic", provider.models[0], None)
        worker.requests.put_nowait(request)
        assert runtime.started.wait(5)
        if not silent:
            assert worker.result.get(timeout=5).status == "completed"
        controller.revoke()
        assert runtime.closed.wait(3)
        if silent:
            assert worker.result.get(timeout=5).status == "agent_failed"
    finally:
        worker.close()
        assert worker.closed.wait(5)


def test_other_instance_revokes_prepared_dispatch(session_siwc, tmp_path):
    auth, store, provider = session_siwc
    account = sign_in(auth, provider)
    project = tmp_path / "project"
    project.mkdir()
    grant = WorkspaceGrant(project, writable=True)
    runtime = Runtime(provider)
    controller = SiwcFixtureWorkspace(auth, account.registration, runtime, grant)
    controller.consent("conversation", True)
    with controller.open(grant, None) as session:
        instruction = controller.instruction("conversation", "Synthetic", provider.models[0], None)
        session.prepare(instruction)
        session.start_thread(instructions="Synthetic", ephemeral=True)
        other = SignInWithChatGPT(store, transport=httpx.MockTransport(provider))
        try:
            assert other.sign_out(account.registration)
        finally:
            other.close()
        with pytest.raises(ProtocolError, match="lease_expired_or_revoked"):
            session.start_turn(instruction)
    assert not runtime.started.is_set() and runtime.closed.is_set()


def test_consent_is_bound_to_account_and_owner(session_siwc, tmp_path):
    from dataclasses import asdict, replace

    auth, store, provider = session_siwc
    account = sign_in(auth, provider)
    grant = WorkspaceGrant(tmp_path, writable=True)
    first = SiwcFixtureWorkspace(auth, account.registration, Runtime(provider), grant)
    second = SiwcFixtureWorkspace(auth, account.registration, Runtime(provider), grant)
    for controller in (first, second):
        controller.consent("same-conversation", True)
    approval = first.instruction("same-conversation", "synthetic", provider.models[0], None).consent
    with pytest.raises(ProtocolError, match="consent_expired"):
        second.check(approval)
    with store._transaction() as db:
        current = store._credentials(db, account.registration)
        store._write(db, account.registration, asdict(replace(current, account=replace(account, subject="other-user"))))
    with pytest.raises(ProtocolError, match="consent_expired"):
        first.check(approval)
    with store._transaction() as db:
        store._write(db, account.registration, asdict(current))
    with pytest.raises(ProtocolError, match="consent_expired"):
        first.check(approval)


def test_workspace_requires_session_secrets_and_keeps_only_public_host_identity(tmp_path, siwc):
    from contextlib import closing
    import sqlite3

    auth, _, _ = siwc
    grant = WorkspaceGrant(tmp_path, writable=True)
    with pytest.raises(ProtocolError, match="session_only_store_required"):
        SiwcFixtureWorkspace(auth, "fixture", None, grant)
    metadata = tmp_path / "public"
    with closing(CredentialStore.for_workbench(metadata)) as first:
        host_id = first.host_id()
        with first._transaction() as db:
            first._write(db, "fixture", {"refresh": "fixture-session-only"})
    with pytest.raises(SignInError, match="store_closed"), first._transaction():
        pass
    with closing(CredentialStore.for_workbench(metadata)) as second:
        assert second.host_id() == host_id and not second.accounts()
    with closing(sqlite3.connect(metadata / "siwc-host-id.sqlite")) as db:
        assert db.execute("SELECT key FROM entries").fetchall() == [("host",)]


def test_provider_departure_while_ack_is_pending(session_siwc, tmp_path):
    from concurrent.futures import ThreadPoolExecutor

    auth, _, provider = session_siwc
    account = sign_in(auth, provider)
    grant = WorkspaceGrant(tmp_path, writable=True)
    runtime = Runtime(provider, silent=True)
    controller = SiwcFixtureWorkspace(auth, account.registration, runtime, grant)
    controller.consent("test", True)
    cancellation = Event()
    with controller.open(grant, None) as session, ThreadPoolExecutor(1) as pool:
        request = controller.instruction("test", "synthetic", provider.models[0], None)
        session.prepare(request, cancellation=cancellation)
        with pytest.raises(ProtocolError, match="no_active_turn"), session._provider_departure():
            pass
        session.start_thread(instructions="synthetic", ephemeral=True)
        ack = pool.submit(session.start_turn, request)
        assert runtime.started.wait(2)
        with session._provider_departure():
            pass
        cancellation.set()
        with pytest.raises(ProtocolError, match="no_active_turn"), session._provider_departure():
            pass
        controller.revoke()
        with pytest.raises(ProtocolError, match="consent_expired"):
            ack.result(timeout=3)
