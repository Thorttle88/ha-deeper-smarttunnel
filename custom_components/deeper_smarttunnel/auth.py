"""AtomOS login wire contract; no key discovery or plaintext fallback.

Protocol corroboration: eneasz/ha-deeper-connect (MIT, copyright 2026 eneasz),
whose license is retained in THIRD_PARTY_NOTICES.md. This implementation keeps
validation, offloading and transport independent of that project's client.
"""

import base64

from cryptography.exceptions import UnsupportedAlgorithm
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from .errors import (
    AuthenticationError,
    LoginResponseError,
    RsaEncryptionError,
    RsaKeyError,
)

# Public (not secret) AtomOS UI key from auth.BlFP3fCu.js, provided and tested by
# the owner. Future key sources must be explicit/verified, never auto-discovered.
ATOMOS_PUBLIC_KEY_PEM = b"""-----BEGIN PUBLIC KEY-----
MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAxZ9YwQ1CVM4zNHVNPxoD
Sz6uFGEcyHUOFkoA2hnijjJccCNRGnYlQmnCmaKPtCPiJ26ibXcL9BpfputJpE7Q
cJcJx8CN0Pr/MceYQraFS3UG+zNdI6tGzLDGrBoB+5WFSbK6aOdHFJfcoBfdULHb
g2eGp2IJwSPal3lFNwE/oTL3K1z7EiwbDq0LrY7FcwMGmG3EFaGtMxRy/cq3r0xR
M1V7WIu1I6gw463luLs6NFCdrY/fiXoSrXRf6sOTZClXeRhKjA6c0wLIxizgw6ll
4EeffYVBQSKlEjJJR2y7cxxbp1XkC19evxe0DYbnsemogDcSkmDCj75hsgwuzoTM
FwIDAQAB
-----END PUBLIC KEY-----
"""
MAX_PASSWORD_BYTES = 214  # RSA-2048 OAEP: 256 - 2*SHA1.digest_size - 2


def encrypt_password(password: str, public_key_pem: bytes | None = None) -> str:
    """Encrypt UTF-8 bytes with RSA-2048 OAEP(SHA-1, MGF1 SHA-1, label=None).

    Call off the HA event loop. The optional key is an explicit trusted source
    boundary for future compatibility/testing, not a discovery mechanism.
    """
    try:
        key = serialization.load_pem_public_key(
            ATOMOS_PUBLIC_KEY_PEM if public_key_pem is None else public_key_pem
        )
        if not isinstance(key, rsa.RSAPublicKey) or key.key_size != 2048:
            raise RsaKeyError()
    except (ValueError, TypeError, UnsupportedAlgorithm):
        raise RsaKeyError() from None
    try:
        if not isinstance(password, str):
            raise RsaEncryptionError()
        encoded = password.encode("utf-8")
        if not 1 <= len(encoded) <= MAX_PASSWORD_BYTES:
            raise RsaEncryptionError()
        ciphertext = key.encrypt(
            encoded,
            padding.OAEP(
                mgf=padding.MGF1(hashes.SHA1()),
                algorithm=hashes.SHA1(),
                label=None,
            ),
        )
        return base64.b64encode(ciphertext).decode("ascii")
    except (ValueError, TypeError, UnicodeError, UnsupportedAlgorithm):
        raise RsaEncryptionError() from None


def validate_login_result(data):
    """Only the confirmed login success boolean; never relax protected schemas."""
    if not isinstance(data, dict) or type(data.get("success")) is not bool:
        raise LoginResponseError()
    if data["success"] is False or any(
        data.get(k) not in (None, False, "", [], {}) for k in ("error", "errors")
    ):
        raise AuthenticationError()
