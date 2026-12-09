"""Safe, stable error categories; never include response values or credentials."""


class ApiError(Exception):
    """Base API failure, retained for callers of the alpha API."""

    category = "unavailable"

    def __init__(self, message="Unsupported or incomplete inventory response"):
        super().__init__(message)


class DeviceUnavailable(ApiError):
    category = "device_unavailable"


class AuthenticationError(ApiError):
    category = "authentication_error"


class SessionExpired(AuthenticationError):
    category = "session_expired"


class UnknownResponse(ApiError):
    category = "unknown_response"


class MissingFields(ApiError):
    category = "missing_fields"


class PaginationError(ApiError):
    category = "pagination_error"


class CompletenessError(PaginationError):
    category = "completeness_unproven"


class TunnelFormatError(ApiError):
    category = "tunnel_format"


class BusinessError(ApiError):
    category = "business_error"


class UnsafeDestination(ApiError):
    category = "unsafe_destination"


class DnsError(DeviceUnavailable):
    category = "dns_error"


class UnsafeDnsAddress(UnsafeDestination):
    category = "unsafe_dns_address"


class DnsAddressChanged(UnsafeDestination):
    category = "dns_address_changed"


class TlsError(ApiError):
    category = "tls_error"


class CertificateVerificationError(TlsError):
    category = "certificate_verification_error"


class UntrustedCertificate(CertificateVerificationError):
    category = "untrusted_certificate"


class CertificateNameMismatch(CertificateVerificationError):
    category = "certificate_name_mismatch"


class CertificateExpired(CertificateVerificationError):
    category = "certificate_expired"


class CertificateFingerprintMismatch(TlsError):
    category = "certificate_fingerprint_mismatch"


class InvalidCertificateFingerprint(ApiError):
    category = "invalid_certificate_fingerprint"


class InvalidTlsSettings(ApiError):
    category = "invalid_tls_settings"


class RsaEncryptionError(ApiError):
    category = "rsa_encryption_error"


class RsaKeyError(ApiError):
    category = "rsa_key_error"


class AtomosDecryptionError(AuthenticationError):
    category = "atomos_decryption_error"


class LoginRequestError(AuthenticationError):
    category = "login_request_error"


class LoginResponseError(AuthenticationError):
    category = "login_response_error"


class CsvValidationError(ValueError):
    """Safe structured reason without the rejected record's contents."""

    def __init__(self, line, reason, *, first_line=None):
        self.line, self.reason = line, reason
        self.first_line = first_line
        super().__init__(f"CSV line {line}: {reason}")


class PreviewValidationError(ValueError):
    """Stable safe codes for pure planning failures; still a ValueError."""

    def __init__(self, category):
        self.category = category
        super().__init__(category)


class HistoryError(ValueError):
    """Actionable local-storage codes without filesystem paths or content."""

    def __init__(self, category, message=None):
        self.category = category
        super().__init__(message or category)
