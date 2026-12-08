"""Real loopback HTTPS with synthetic PKI; production DNS/URL policy unchanged."""

import asyncio
import base64
import hashlib
import json
import ssl
import threading
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import aiohttp
import pytest
from aiohttp.abc import AbstractResolver
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import NameOID

from custom_components.deeper_smarttunnel.api import (
    LOGIN,
    TUNNELS,
    WHITELIST,
    AtomOSClient,
)
from custom_components.deeper_smarttunnel.backup import BackupManager
from custom_components.deeper_smarttunnel.errors import (
    CertificateExpired,
    CertificateFingerprintMismatch,
    CertificateNameMismatch,
    SessionExpired,
    UntrustedCertificate,
)
from custom_components.deeper_smarttunnel.planning import parse_csv, plan


@pytest.fixture(scope="session")
def synthetic_pki(tmp_path_factory):
    root = tmp_path_factory.mktemp("synthetic-pki")
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Synthetic test CA")])
    ca = (
        x509.CertificateBuilder()
        .subject_name(ca_name)
        .issuer_name(ca_name)
        .public_key(ca_key.public_key())
        .serial_number(1)
        .not_valid_before(datetime(2019, 1, 1, tzinfo=UTC))
        .not_valid_after(datetime(2099, 1, 1, tzinfo=UTC))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .add_extension(
            x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()),
            critical=False,
        )
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=True,
                crl_sign=True,
                encipher_only=None,
                decipher_only=None,
            ),
            critical=True,
        )
        .sign(ca_key, hashes.SHA256())
    )
    ca_path = root / "ca.pem"
    ca_path.write_bytes(ca.public_bytes(serialization.Encoding.PEM))
    result = {"ca": str(ca_path)}
    for number, kind in enumerate(("valid", "wrong_name", "expired"), 2):
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        names = (
            ["other.example"]
            if kind == "wrong_name"
            else ["device.local", "local.deeper.network"]
        )
        leaf = (
            x509.CertificateBuilder()
            .subject_name(
                x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, names[0])])
            )
            .issuer_name(ca_name)
            .public_key(key.public_key())
            .serial_number(number)
            .not_valid_before(datetime(2020, 1, 1, tzinfo=UTC))
            .not_valid_after(
                datetime(2021 if kind == "expired" else 2090, 1, 1, tzinfo=UTC)
            )
            .add_extension(
                x509.SubjectAlternativeName([x509.DNSName(n) for n in names]),
                critical=False,
            )
            .add_extension(
                x509.BasicConstraints(ca=False, path_length=None), critical=True
            )
            .add_extension(
                x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()),
                critical=False,
            )
            .add_extension(
                x509.KeyUsage(
                    digital_signature=True,
                    content_commitment=False,
                    key_encipherment=True,
                    data_encipherment=False,
                    key_agreement=False,
                    key_cert_sign=False,
                    crl_sign=False,
                    encipher_only=None,
                    decipher_only=None,
                ),
                critical=True,
            )
            .sign(ca_key, hashes.SHA256())
        )
        cert_path, key_path = root / f"{kind}.pem", root / f"{kind}.key"
        cert_path.write_bytes(leaf.public_bytes(serialization.Encoding.PEM))
        key_path.write_bytes(
            key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        )
        result[kind] = {
            "cert": str(cert_path),
            "key": str(key_path),
            "fingerprint": hashlib.sha256(
                leaf.public_bytes(serialization.Encoding.DER)
            ).hexdigest(),
        }
    return result


class LoopbackTestTransportResolver(AbstractResolver):
    """Only injected in tests. No production loopback exception or bypass flag."""

    async def resolve(self, host, port=0, family=0):
        return [
            {
                "hostname": host,
                "host": "127.0.0.1",
                "port": port,
                "family": 2,
                "proto": 0,
                "flags": 0,
            }
        ]

    async def close(self):
        pass


@pytest.fixture
async def tls_device(socket_enabled, synthetic_pki, monkeypatch):
    """TLS server in an isolated thread, outside HA's event loop/SSL handlers."""
    servers = []
    # Synthetic login RSA key, separate from the TLS certificate key.
    login_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    monkeypatch.setattr(
        "custom_components.deeper_smarttunnel.auth.ATOMOS_PUBLIC_KEY_PEM",
        login_key.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        ),
    )

    async def create(kind="valid", records=0, cookie_name="session"):
        state = SimpleNamespace(
            requests=[],
            sni=[],
            expire_next=False,
            deny_login=False,
            cookie_name=cookie_name,
        )

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args):
                pass  # No credentials or response values in test server logs.

            def reply(self, body, status=200, cookie=False):
                data = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                if cookie:
                    self.send_header(
                        "Set-Cookie", f"{state.cookie_name}=synthetic-session; Path=/"
                    )
                self.end_headers()
                self.wfile.write(data)

            def do_POST(self):
                path = urlsplit(self.path).path
                state.requests.append(("POST", path, self.headers["Host"]))
                credentials = json.loads(
                    self.rfile.read(int(self.headers["Content-Length"]))
                )
                assert path == LOGIN
                assert self.headers["Content-Type"] == "application/json"
                assert credentials["username"] == "synthetic-admin"
                assert credentials["password"] != "tls-test-secret"
                decrypted = login_key.decrypt(
                    base64.b64decode(credentials["password"], validate=True),
                    padding.OAEP(
                        mgf=padding.MGF1(hashes.SHA1()),
                        algorithm=hashes.SHA1(),
                        label=None,
                    ),
                )
                assert decrypted == b"tls-test-secret"
                self.reply(
                    {"notAuthenticated": True}
                    if state.deny_login
                    else {"success": True},
                    status=401 if state.deny_login else 200,
                    cookie=not state.deny_login,
                )

            def do_GET(self):
                url = urlsplit(self.path)
                state.requests.append(("GET", url.path, self.headers["Host"]))
                if (
                    f"{state.cookie_name}=synthetic-session"
                    not in self.headers.get("Cookie", "")
                    or state.expire_next
                ):
                    state.expire_next = False
                    self.reply({"notAuthenticated": True}, status=401)
                    return
                if url.path == TUNNELS:
                    self.reply(
                        [
                            {
                                "tunnelCode": f"T{i}",
                                "regionCode": "AMN",
                                "countryCode": "US",
                                "addedByUser": True,
                                "activeNum": i,
                                "activeIp": f"192.0.2.{i + 1}",
                            }
                            for i in range(12)
                        ]
                    )
                    return
                assert url.path == WHITELIST
                page = int(parse_qs(url.query)["pageNo"][0])
                start = (page - 1) * 100
                self.reply(
                    {
                        "total": records,
                        "list": [
                            {
                                "domainName": f"domain{i}.example",
                                "regionCode": "AMN",
                                "countryCode": "US",
                                "tunnelCode": "T0",
                            }
                            for i in range(start, min(records, start + 100))
                        ],
                    }
                )

        def start():
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.load_cert_chain(
                synthetic_pki[kind]["cert"], synthetic_pki[kind]["key"]
            )
            context.set_servername_callback(
                lambda sock, name, ctx: state.sni.append(name)
            )
            server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
            server.socket = context.wrap_socket(server.socket, server_side=True)
            thread = threading.Thread(
                target=lambda: server.serve_forever(poll_interval=0.01),
                name="synthetic-tls-server",
                daemon=True,
            )
            thread.start()
            servers.append((server, thread))
            return SimpleNamespace(port=server.server_port), state

        return await asyncio.to_thread(start)

    yield create
    for server, thread in servers:
        await asyncio.to_thread(server.shutdown)
        server.server_close()
        thread.join(timeout=3)
        assert not thread.is_alive()


@pytest.fixture
def make_tls_client(synthetic_pki):
    def create(server, mode="strict", fingerprint=None, trust_test_ca=True):
        # Test-only transport substitutes DNS destination and (for strict tests)
        # trusts the ephemeral CA. Production settings, hosts and CA stores stay intact.
        original_connector = aiohttp.TCPConnector

        def connector(**kwargs):
            if kwargs["ssl"] is True and trust_test_ca:
                kwargs["ssl"] = ssl.create_default_context(cafile=synthetic_pki["ca"])
            return original_connector(**kwargs)

        with (
            patch(
                "custom_components.deeper_smarttunnel.api.DeviceResolver",
                LoopbackTestTransportResolver,
            ),
            patch(
                "custom_components.deeper_smarttunnel.api.aiohttp.TCPConnector",
                side_effect=connector,
            ),
        ):
            return AtomOSClient(
                f"https://local.deeper.network:{server.port}",
                "synthetic-admin",
                "tls-test-secret",
                tls_mode=mode,
                certificate_fingerprint=fingerprint,
            )

    return create


@pytest.mark.parametrize("mode", ["strict", "fingerprint"])
async def test_real_strict_trusted_startup_sni_host_and_observed_schema(
    tls_device, make_tls_client, synthetic_pki, mode
):
    server, state = await tls_device(records=1053)
    client = make_tls_client(
        server,
        mode,
        synthetic_pki["valid"]["fingerprint"] if mode == "fingerprint" else None,
    )
    try:
        snapshot = await client.login()
        assert len(snapshot.routes) == 1053 and len(snapshot.tunnels) == 12
        assert len(state.requests) == 14
        assert state.sni == ["local.deeper.network"]
        assert all(
            host == f"local.deeper.network:{server.port}"
            for _, _, host in state.requests
        )
        shapes = client.diagnostics()["response_shapes"]["tunnels"]["item"]["fields"]
        assert shapes["activeIp"] == {"type": "string"}
        assert shapes["addedByUser"] == {"type": "boolean"}
        assert "192.0.2." not in str(client.diagnostics())
    finally:
        await client.close()


@pytest.mark.parametrize(
    "kind,trust,error",
    [
        ("valid", False, UntrustedCertificate),
        ("wrong_name", True, CertificateNameMismatch),
        ("expired", True, CertificateExpired),
    ],
)
async def test_real_strict_rejects_bad_certificates_without_http(
    kind, trust, error, tls_device, make_tls_client
):
    server, state = await tls_device(kind)
    client = make_tls_client(server, trust_test_ca=trust)
    try:
        with pytest.raises(error):
            await client.login()
        assert state.requests == []
        assert client.tls.mode == "strict"
        assert client.url.startswith("https://")
    finally:
        await client.close()


async def test_real_fingerprint_mismatch_sends_no_password_or_http(
    tls_device, make_tls_client, synthetic_pki
):
    server, state = await tls_device()
    client = make_tls_client(
        server, "fingerprint", synthetic_pki["wrong_name"]["fingerprint"]
    )
    try:
        with pytest.raises(CertificateFingerprintMismatch) as err:
            await client.login()
        assert state.requests == []  # The actual HTTP handler never saw a POST.
        assert "tls-test-secret" not in str(err.value)
        assert synthetic_pki["valid"]["fingerprint"] not in str(err.value)
        assert client.tls.mode == "fingerprint" and client.url.startswith("https://")
        with pytest.raises(CertificateFingerprintMismatch):
            await client.login()
        assert state.requests == []  # No automatic insecure/HTTP fallback.
    finally:
        await client.close()


async def test_real_pin_covers_login_poll_recovery_preview_backup(
    hass, tls_device, make_tls_client, synthetic_pki
):
    # Wrong-name certificate succeeds only with its explicitly supplied leaf pin;
    # this demonstrates that pinning is not chain/name validation.
    server, state = await tls_device("wrong_name")
    client = make_tls_client(
        server, "fingerprint", synthetic_pki["wrong_name"]["fingerprint"]
    )
    try:
        await client.login()
        parameter = client.session.connector._ssl
        assert isinstance(parameter, aiohttp.Fingerprint)
        state.expire_next = True
        snapshot = await client.read()
        assert client.recoveries == 1
        assert client.session.connector._ssl is parameter
        preview = plan(
            snapshot.routes, parse_csv(b"example.com,AMN,US,T0"), snapshot.tunnels
        )
        assert len(preview.additions) == 1
        assert (await BackupManager(hass, "synthetic-tls").create(client))[
            "domains"
        ] == 0
        assert sum(method == "POST" for method, _, _ in state.requests) == 2
        assert set(method for method, _, _ in state.requests) == {"GET", "POST"}
        assert client.tls.mode == "fingerprint"
    finally:
        await client.close()


async def test_real_insecure_is_per_client_and_remains_https(
    tls_device, make_tls_client
):
    server, state = await tls_device("wrong_name")
    insecure = make_tls_client(server, "insecure")
    strict = make_tls_client(server)
    try:
        assert (await insecure.login()).routes == ()
        before = len(state.requests)
        with pytest.raises(CertificateNameMismatch):
            await strict.login()
        assert len(state.requests) == before
        assert insecure.session.connector._ssl is False
        assert strict.session.connector._ssl is not False
        assert insecure.url.startswith("https://")
    finally:
        await insecure.close()
        await strict.close()


async def test_real_401_not_authenticated_structure_keeps_session_semantics(
    tls_device, make_tls_client
):
    server, _ = await tls_device()
    client = make_tls_client(server)
    try:
        with pytest.raises(SessionExpired):
            await client._request(
                "GET", WHITELIST, params={"pageNo": 1, "pageSize": 100}
            )
        assert client.diagnostics()["response_shapes"]["whitelist"]["fields"][
            "notAuthenticated"
        ] == {"type": "boolean"}
    finally:
        await client.close()


async def test_rsa_login_uses_arbitrary_cookie_name_and_isolated_jar(
    tls_device, make_tls_client
):
    server, _ = await tls_device(cookie_name="synthetic-other-session")
    one, two = make_tls_client(server), make_tls_client(server)
    try:
        await one.login()
        assert len(one.session.cookie_jar) == 1
        assert len(two.session.cookie_jar) == 0
        with pytest.raises(SessionExpired):
            await two._request("GET", WHITELIST, params={"pageNo": 1, "pageSize": 100})
        assert len(two.session.cookie_jar) == 0
    finally:
        await one.close()
        await two.close()
