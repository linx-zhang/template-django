from rest_framework.views import exception_handler

STATUS_CODES = {
    400: "bad_request",
    401: "unauthenticated",
    403: "forbidden",
    404: "not_found",
    409: "conflict",
    422: "validation_error",
    503: "unavailable",
}


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None
    request = context["request"]
    detail = response.data
    errors = None
    if isinstance(detail, dict) and "detail" not in detail:
        errors = {
            key: value if isinstance(value, list) else [str(value)] for key, value in detail.items()
        }
        message = next(iter(errors.values()))[0]
    elif isinstance(detail, dict):
        message = str(detail.get("detail"))
    else:
        message = str(detail)
    body = {
        "code": STATUS_CODES.get(
            response.status_code,
            "internal_error" if response.status_code >= 500 else "request_error",
        ),
        "message": message,
        "request_id": getattr(request, "request_id", None),
    }
    if errors:
        body["errors"] = errors
    response.data = body
    return response
