"""Bounded provider failure metadata and same-request retry policy.

Never inspect exception strings: SDK messages may contain credentials or prompts.
Gateway fallback between approved nodes is separate from retrying the whole task.
"""
import httpx

TRANSIENT_KINDS = frozenset({'network', 'tls', 'timeout', 'rate_limit', 'provider_5xx'})
FAILURE_KINDS = TRANSIENT_KINDS | frozenset({
    'quota', 'invalid_credential', 'configuration', 'content_safety',
    'context_overflow', 'parameter', 'cancelled', 'quality', 'not_found', 'unknown',
})


class GatewayModelFailure(RuntimeError):
    def __init__(self, kind, retryable, partial=False):
        self.kind = kind if isinstance(kind, str) and kind in FAILURE_KINDS else 'unknown'
        self.retryable = retryable is True and self.kind in TRANSIENT_KINDS
        suffix = ' after partial output' if partial is True else ''
        super().__init__(f'LLM Gateway {self.kind}{suffix}')


def model_failure_details(exc):
    status = getattr(exc, 'status_code', None)
    response = getattr(exc, 'response', None)
    if type(status) is not int and response is not None:
        status = getattr(response, 'status_code', None)
    status = status if type(status) is int and 100 <= status <= 599 else None
    if isinstance(exc, GatewayModelFailure):
        return dict(upstream_status=status, error_kind=exc.kind, retryable=exc.retryable)
    if isinstance(exc, httpx.HTTPStatusError):
        try:
            detail = response.json().get('detail', {}) if len(response.content) <= 65536 else {}
            if isinstance(detail, dict) and detail.get('code') == 'provider_failure':
                failure = GatewayModelFailure(detail.get('kind'), detail.get('retryable'))
                return dict(upstream_status=status, error_kind=failure.kind, retryable=failure.retryable)
        except (ValueError, AttributeError, httpx.ResponseNotRead):
            pass
    kind = {
        400: 'parameter', 401: 'invalid_credential', 403: 'invalid_credential',
        404: 'not_found', 408: 'timeout', 413: 'context_overflow',
        422: 'parameter', 429: 'rate_limit',
    }.get(status, 'unknown')
    if status is not None:
        if status >= 500:
            kind = 'provider_5xx'
        # Repeating a rejected request cannot repair credentials, a model name,
        # endpoint or payload. Preserve retries for transient 408/429 and 5xx.
        retryable = status in {408, 429} or status >= 500
    elif isinstance(exc, (TimeoutError, httpx.TimeoutException)):
        kind, retryable = 'timeout', True
    elif isinstance(exc, httpx.TransportError):
        kind, retryable = 'network', True
    else:
        # Preserve the existing bounded retry behavior for unclassified SDK errors.
        retryable = True
    return dict(upstream_status=status, error_kind=kind, retryable=retryable)
