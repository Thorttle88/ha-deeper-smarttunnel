"""Per-device TLS policy. No global contexts, TOFU, discovery or fallback."""

import re
import ssl
from dataclasses import dataclass

import aiohttp
from yarl import URL

from .const import TLS_FINGERPRINT, TLS_INSECURE, TLS_STRICT
from .errors import (
    CertificateExpired,
    CertificateFingerprintMismatch,
    CertificateNameMismatch,
    CertificateVerificationError,
    InvalidCertificateFingerprint,
    InvalidTlsSettings,
    TlsError,
    UntrustedCertificate,
)


def normalize_certificate_fingerprint(value: str) -> str:
    """SHA-256 of the entire leaf DER certificate, never SPKI/MD5/SHA-1."""
    if not isinstance(value, str) or len(value) > 512:
        raise InvalidCertificateFingerprint()
    normalized = re.sub(r"[:\s-]", "", value)
    if not re.fullmatch(r"[0-9a-fA-F]{64}", normalized):
        raise InvalidCertificateFingerprint()
    return normalized.lower()


@dataclass(frozen=True)
class TlsSettings:
    """Validated immutable settings bound to one client's connector."""

    mode: str = TLS_STRICT
    certificate_fingerprint: str | None = None

    @classmethod
    def for_url(cls, url, mode=TLS_STRICT, certificate_fingerprint=None):
        if not isinstance(mode, str) or mode not in {
            TLS_STRICT,
            TLS_FINGERPRINT,
            TLS_INSECURE,
        }:
            raise InvalidTlsSettings()
        if URL(url).scheme == "http" and mode != TLS_STRICT:
            raise InvalidTlsSettings()
        if mode == TLS_FINGERPRINT:
            return cls(mode, normalize_certificate_fingerprint(certificate_fingerprint))
        if certificate_fingerprint not in (None, ""):
            raise InvalidTlsSettings()
        return cls(mode)

    def connector_ssl(self):
        """aiohttp checks the certificate before sending HTTP request bytes."""
        if self.mode == TLS_FINGERPRINT:
            return aiohttp.Fingerprint(bytes.fromhex(self.certificate_fingerprint))
        return False if self.mode == TLS_INSECURE else True


def classify_tls_error(error):
    """Use library classes/verification codes, never interpolate exception text."""
    if isinstance(error, aiohttp.ServerFingerprintMismatch):
        return CertificateFingerprintMismatch()
    if isinstance(error, aiohttp.ClientConnectorCertificateError):
        reason = error.certificate_error
    else:
        reason = error
    if isinstance(reason, ssl.SSLCertVerificationError):
        # OpenSSL X509_V_ERR codes, only when Python supplies the exact code.
        code = getattr(reason, "verify_code", None)
        if code in {62, 64}:  # HOSTNAME_MISMATCH / IP_ADDRESS_MISMATCH
            return CertificateNameMismatch()
        if code == 10:  # CERT_HAS_EXPIRED, not an inferred date comparison
            return CertificateExpired()
        if code in {2, 18, 19, 20, 21, 27}:  # chain/issuer trust failures
            return UntrustedCertificate()
        return CertificateVerificationError()
    if isinstance(error, aiohttp.ClientConnectorCertificateError):
        return CertificateVerificationError()
    return TlsError()
