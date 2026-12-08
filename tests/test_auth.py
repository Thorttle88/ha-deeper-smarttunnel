"""Synthetic RSA keys and strict login response regressions; no device access."""

import asyncio
import base64
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa

from custom_components.deeper_smarttunnel.api import (
    LOGIN,
    TUNNELS,
    WHITELIST,
    AtomOSClient,
)
from custom_components.deeper_smarttunnel.auth import (
    ATOMOS_PUBLIC_KEY_PEM,
    MAX_PASSWORD_BYTES,
    encrypt_password,
    validate_login_result,
)
from custom_components.deeper_smarttunnel.diagnostics import sanitize_diagnostics
from custom_components.deeper_smarttunnel.errors import (
    AtomosDecryptionError,
    AuthenticationError,
    DeviceUnavailable,
    LoginRequestError,
    LoginResponseError,
    RsaEncryptionError,
    RsaKeyError,
    SessionExpired,
    UnknownResponse,
)


@pytest.fixture(scope="session")
def login_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def public_pem(key):
    return key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )


def oaep(algorithm=None, mgf=None, label=None):
    return padding.OAEP(
        mgf=padding.MGF1(mgf or hashes.SHA1()),
        algorithm=algorithm or hashes.SHA1(),
        label=label,
    )


@pytest.mark.parametrize(
    "password", ["synthetic password", "пароль 🌐", "a" * 214, "я" * 107]
)
def test_rsa_oaep_utf8_base64_and_randomness(login_key, password):
    a = encrypt_password(password, public_pem(login_key))
    b = encrypt_password(password, public_pem(login_key))
    assert a != b
    ciphertext = base64.b64decode(a, validate=True)
    assert len(ciphertext) == 256
    assert login_key.decrypt(ciphertext, oaep()).decode("utf-8") == password
    with pytest.raises(ValueError):
        login_key.decrypt(ciphertext, oaep(algorithm=hashes.SHA256()))
    with pytest.raises(ValueError):
        login_key.decrypt(ciphertext, oaep(mgf=hashes.SHA256()))
    with pytest.raises(ValueError):
        login_key.decrypt(ciphertext, oaep(label=b"different"))


@pytest.mark.parametrize(
    "password", ["a" * 215, "я" * 108, "", None, b"bytes", "\ud800"]
)
def test_rsa_input_bound_never_leaks_input(login_key, password):
    with pytest.raises(RsaEncryptionError):
        encrypt_password(password, public_pem(login_key))
    assert MAX_PASSWORD_BYTES == 214


@pytest.mark.parametrize("kind", ["malformed", "rsa1024", "ec"])
def test_incompatible_public_key_has_separate_error(kind):
    key = (
        b"not a public key"
        if kind == "malformed"
        else public_pem(
            rsa.generate_private_key(public_exponent=65537, key_size=1024)
            if kind == "rsa1024"
            else ec.generate_private_key(ec.SECP256R1())
        )
    )
    with pytest.raises(RsaKeyError):
        encrypt_password("synthetic", key)


def test_builtin_key_is_rsa2048_and_crypto_failure_safe():
    assert serialization.load_pem_public_key(ATOMOS_PUBLIC_KEY_PEM).key_size == 2048
    fake = MagicMock(spec=rsa.RSAPublicKey)
    fake.key_size = 2048
    fake.encrypt.side_effect = ValueError("private error text")
    with patch(
        "custom_components.deeper_smarttunnel.auth.serialization.load_pem_public_key",
        return_value=fake,
    ):
        with pytest.raises(RsaEncryptionError) as err:
            encrypt_password("private-password")
    assert "private" not in str(err.value)


@pytest.mark.parametrize(
    "data,error",
    [
        ({"success": False}, AuthenticationError),
        ({}, LoginResponseError),
        ({"success": 1}, LoginResponseError),
        ({"success": "true"}, LoginResponseError),
        ([], LoginResponseError),
        ({"success": True, "error": "rejected"}, AuthenticationError),
    ],
)
def test_login_success_requires_exact_boolean(data, error):
    with pytest.raises(error):
        validate_login_result(data)
    validate_login_result({"success": True})


def response(status, data):
    reply = AsyncMock()
    reply.status = status
    raw = json.dumps(data).encode()
    reply.content_length = len(raw)

    async def chunks():
        yield raw

    reply.content.iter_chunked = MagicMock(return_value=chunks())
    context = AsyncMock()
    context.__aenter__.return_value = reply
    return context


@pytest.mark.parametrize(
    "status,data,error",
    [
        (500, {"decryptionError": True}, AtomosDecryptionError),
        (500, {"different": "error"}, DeviceUnavailable),
        (400, {}, LoginRequestError),
        (200, {"success": False}, AuthenticationError),
        (200, {}, LoginResponseError),
        (200, {"success": "true"}, LoginResponseError),
    ],
)
async def test_login_http_categories_and_no_plaintext(status, data, error, caplog):
    client = AtomOSClient("https://device.local", "synthetic-user", "private-password")
    try:
        with patch.object(
            client.session, "request", return_value=response(status, data)
        ) as request:
            with pytest.raises(error):
                await client.login()
            assert request.call_count == 1
            ciphertext = request.call_args.kwargs["json"]["password"]
            assert ciphertext != "private-password"
            assert len(base64.b64decode(ciphertext, validate=True)) == 256
            assert request.call_args.kwargs["allow_redirects"] is False
        diag = sanitize_diagnostics(client.diagnostics())
        assert diag["http_status"] == status and diag["last_operation"] == "login"
        assert diag["last_error"] == error.category
        assert "private-password" not in str(diag) + caplog.text
        assert ciphertext not in str(diag) + caplog.text
        if status == 500 and "decryptionError" in data:
            assert diag["business_error_code"] == "decryptionError"
            assert diag["last_error"] != "device_unavailable"
    finally:
        await client.close()


async def test_encrypted_login_and_protected_read(login_key, monkeypatch):
    monkeypatch.setattr(
        "custom_components.deeper_smarttunnel.auth.ATOMOS_PUBLIC_KEY_PEM",
        public_pem(login_key),
    )
    client = AtomOSClient("https://device.local", "synthetic-user", "пароль")
    client._request = AsyncMock(
        side_effect=[{"success": True}, {"list": [], "total": 0}, []]
    )
    try:
        assert (await client.login()).routes == ()
        first = client._request.call_args_list[0]
        payload = first.kwargs["json"]
        assert (
            login_key.decrypt(
                base64.b64decode(payload["password"], validate=True), oaep()
            )
            == "пароль".encode()
        )
        assert [c.args[1] for c in client._request.call_args_list] == [
            LOGIN,
            WHITELIST,
            TUNNELS,
        ]
    finally:
        await client.close()


async def test_rsa_failure_stops_before_http():
    client = AtomOSClient("https://device.local", "synthetic", "a" * 215)
    client._request = AsyncMock()
    try:
        with pytest.raises(RsaEncryptionError):
            await client.login()
        client._request.assert_not_called()
        assert client.diagnostics()["last_operation"] == "login"
    finally:
        await client.close()


@pytest.mark.parametrize("rejection", [{"success": False}, {}, AtomosDecryptionError()])
async def test_failed_concurrent_reauthentication_posts_only_once(rejection):
    client = AtomOSClient("https://device.local", "synthetic", "synthetic-password")
    client._request = AsyncMock(side_effect=[SessionExpired(), rejection])
    try:
        results = await asyncio.wait_for(
            asyncio.gather(*(client.read() for _ in range(5)), return_exceptions=True),
            1,
        )
        assert all(isinstance(r, AuthenticationError) for r in results)
        assert sum(c.args[0] == "POST" for c in client._request.call_args_list) == 1
        assert client._reauth_required
        if isinstance(rejection, AtomosDecryptionError):
            assert client.last_error == "atomos_decryption_error"
    finally:
        await client.close()


async def test_login_success_does_not_weaken_whitelist_success_semantics():
    client = AtomOSClient("https://device.local", "synthetic", "synthetic-password")
    with patch.object(
        client.session,
        "request",
        return_value=response(200, {"success": True, "list": [], "total": 0}),
    ):
        try:
            with pytest.raises(UnknownResponse):
                await client.read()
        finally:
            await client.close()


async def test_decryption_failure_flow_logs_only_allowlisted_metadata(hass, caplog):
    from custom_components.deeper_smarttunnel.const import DOMAIN

    hass.config.language = "ru"
    data = {
        "url": "https://device.local",
        "username": "private-user",
        "password": "private-password",
    }
    client = AtomOSClient(data["url"], data["username"], data["password"])
    with (
        patch(
            "custom_components.deeper_smarttunnel.config_flow.AtomOSClient",
            return_value=client,
        ),
        patch.object(
            client.session,
            "request",
            return_value=response(
                500, {"decryptionError": True, "unknown-secret": "private-token"}
            ),
        ) as request,
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}, data=data
        )
        ciphertext = request.call_args.kwargs["json"]["password"]
    assert result["errors"]["base"] == "atomos_decryption_error"
    assert "Диагностика подключения" in caplog.text
    assert (
        "decryptionError" in caplog.text
        and "500" in caplog.text
        and "login" in caplog.text
    )
    for secret in (*data.values(), ciphertext, "private-token", "unknown-secret"):
        assert secret not in caplog.text
    assert client.session.closed
