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
