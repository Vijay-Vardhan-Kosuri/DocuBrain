"""Centralized DRF exception handling for consistent API error responses."""
import logging

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


class ServiceUnavailableError(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "The requested service is temporarily unavailable."
    default_code = "service_unavailable"


class AIProviderNotConfiguredError(APIException):
    status_code = status.HTTP_424_FAILED_DEPENDENCY
    default_detail = "AI provider credentials are not configured."
    default_code = "ai_provider_not_configured"


def custom_exception_handler(exc, context):
    """Normalize error payloads across all API endpoints."""
    if isinstance(exc, DjangoValidationError):
        detail = exc.message_dict if hasattr(exc, "message_dict") else exc.messages
        return Response(
            {"error": {"code": "validation_error", "message": "Validation failed", "details": detail}},
            status=status.HTTP_400_BAD_REQUEST,
        )

    response = exception_handler(exc, context)
    if response is None:
        logger.exception("Unhandled API exception: %s", exc)
        return Response(
            {"error": {"code": "internal_error", "message": "An unexpected internal error occurred."}},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    code = getattr(exc, "default_code", "api_error")
    if isinstance(response.data, dict) and "detail" in response.data:
        message = str(response.data["detail"])
        details = {k: v for k, v in response.data.items() if k != "detail"}
    else:
        message = "Request could not be processed."
        details = response.data

    response.data = {
        "error": {
            "code": str(code),
            "message": message,
            "details": details,
        }
    }
    return response
