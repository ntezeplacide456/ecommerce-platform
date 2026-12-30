# from rest_framework.views import exception_handler


# def safe_exception_handler(exc, context):
#     response = exception_handler(exc, context)
#     if response is None:
#         return None
#     detail = response.data.get("detail") if isinstance(response.data, dict) else None
#     response.data = {"detail": str(detail)} if detail else {"detail": "request failed"}
#     return response
import logging

from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def safe_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is None:
        logger.exception("Unhandled exception in %s", context.get("view"))
        return Response(
            {"detail": "internal server error"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    # Preserve validation/client error details so 400s show exact field errors.
    if 400 <= response.status_code < 500:
        if settings.DEBUG or isinstance(response.data, (dict, list)):
            return response
        return Response({"detail": "request failed"}, status=response.status_code)

    logger.error("API error %s: %s", response.status_code, response.data)
    return Response({"detail": "request failed"}, status=response.status_code)