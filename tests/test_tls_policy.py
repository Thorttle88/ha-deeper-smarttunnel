"""TLS parsing/categories and DNS behavior; only synthetic certificate pins."""

import ssl
from unittest.mock import MagicMock, patch

import aiohttp
import pytest
from test_network import record

from custom_components.deeper_smarttunnel.api import AtomOSClient
from custom_components.deeper_smarttunnel.errors import (
    CertificateVerificationError,
    DnsAddressChanged,
    DnsError,
    InvalidCertificateFingerprint,
    InvalidTlsSettings,
    TlsError,
    UnsafeDnsAddress,
)
from custom_components.deeper_smarttunnel.network import DeviceResolver, validate_url
from custom_components.deeper_smarttunnel.tls import (
    TlsSettings,
    classify_tls_error,
    normalize_certificate_fingerprint,
)

SYNTHETIC_PIN = "ab" * 32


@pytest.mark.parametrize(
    "value",
    [
        SYNTHETIC_PIN,
        SYNTHETIC_PIN.upper(),
        ":".join(["AB"] * 32),
        " ".join(["ab"] * 32),
        "-".join(["ab"] * 32),
        "\n" + SYNTHETIC_PIN + "\n",
    ],
)
def test_certificate_pin_normalization(value):
    assert normalize_certificate_fingerprint(value) == SYNTHETIC_PIN
    parameter = TlsSettings.for_url(
        "https://device.local", "fingerprint", value
    ).connector_ssl()
    assert isinstance(parameter, aiohttp.Fingerprint)
    assert parameter.fingerprint == bytes.fromhex(SYNTHETIC_PIN)


@pytest.mark.parametrize(
    "value",
    [
        None,
        b"ab" * 32,
        "",
        "ab" * 16,
        "ab" * 20,
        "ab" * 31,
        "ab" * 33,
        "gg" * 32,
        "0x" + SYNTHETIC_PIN,
        "ＡＢ" * 32,
        " " * 1000,
        "abc!" + SYNTHETIC_PIN,
    ],
)
def test_certificate_pin_invalid(value):
    with pytest.raises(InvalidCertificateFingerprint):
        normalize_certificate_fingerprint(value)


@pytest.mark.parametrize(
    "url,mode,pin",
    [
        ("https://device.local", "unknown", None),
        ("https://device.local", {}, None),
        ("http://device.local", "fingerprint", SYNTHETIC_PIN),
        ("http://device.local", "insecure", None),
        ("http://device.local", "strict", SYNTHETIC_PIN),
        ("https://device.local", "strict", SYNTHETIC_PIN),
        ("https://device.local", "insecure", SYNTHETIC_PIN),
    ],
)
def test_contradictory_tls_settings_rejected(url, mode, pin):
    with pytest.raises(InvalidTlsSettings):
        TlsSettings.for_url(url, mode, pin)


def test_old_config_tls_defaults_and_generic_verification_error():
    assert TlsSettings.for_url("https://device.local").connector_ssl() is True
    assert TlsSettings.for_url("http://device.local").connector_ssl() is True
    assert isinstance(
        classify_tls_error(ssl.SSLError("synthetic sensitive text")), TlsError
    )
    reason = ssl.SSLCertVerificationError("synthetic sensitive text")
    assert isinstance(classify_tls_error(reason), CertificateVerificationError)
    assert "synthetic sensitive" not in str(classify_tls_error(reason))


@pytest.mark.parametrize(
    "url",
    [
        "https://other.deeper.network",
        "https://x.local.deeper.network",
        "https://local.deeper.network.evil.example",
        "https://local-deeper.network",
        "https://deeper.network",
        "https://www.deeper.network",
        "https://local.deeper.network@evil.example",
    ],
)
def test_only_exact_atomos_hostname(url):
    with pytest.raises(ValueError):
        validate_url(url)


def test_atomos_hostname_case_normalization_preserves_name():
    assert (
        validate_url("HTTPS://LOCAL.DEEPER.NETWORK/") == "https://local.deeper.network"
    )


async def test_dns_short_ttl_same_answer_and_cross_device_isolation():
    one, two = DeviceResolver(), DeviceResolver()
    try:
        with patch.object(
            one._resolver,
            "resolve",
            side_effect=[
                [record("34.34.34.34")],
                [record("34.34.34.34")],
                [record("11.22.33.44")],
            ],
        ):
            await one.resolve("local.deeper.network", 443)
            await one.resolve("local.deeper.network", 443)
            with pytest.raises(DnsAddressChanged):
                await one.resolve("local.deeper.network", 443)
        with patch.object(
            two._resolver, "resolve", return_value=[record("11.22.33.44")]
        ):
            assert (await two.resolve("local.deeper.network", 443))[0][
                "host"
            ] == "11.22.33.44"
    finally:
        await one.close()
        await two.close()


@pytest.mark.parametrize(
    "addresses", [["8.8.8.8"], ["34.34.34.34", "8.8.8.8"], ["127.0.0.1"]]
)
async def test_atomos_hostname_dns_still_filtered(addresses):
    resolver = DeviceResolver()
    try:
        with patch.object(
            resolver._resolver, "resolve", return_value=[record(a) for a in addresses]
        ):
            with pytest.raises(UnsafeDnsAddress):
                await resolver.resolve("local.deeper.network", 443)
    finally:
        await resolver.close()


async def test_dns_failure_has_safe_category_and_never_uses_proxy():
    client = AtomOSClient(
        "https://local.deeper.network", "synthetic-user", "synthetic-secret"
    )
    try:
        with patch.object(
            client.session,
            "request",
            side_effect=aiohttp.ClientConnectorDNSError(
                MagicMock(), OSError("synthetic private address")
            ),
        ):
            with pytest.raises(DnsError) as err:
                await client.login()
            assert "synthetic private" not in str(err.value)
        assert client.session.trust_env is False
    finally:
        await client.close()
