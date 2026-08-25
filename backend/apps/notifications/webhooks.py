import hashlib
import hmac
import json
import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

try:
    from celery import shared_task
except ImportError:

    def shared_task(*args, **kwargs):
        if len(args) == 1 and callable(args[0]):
            return args[0]

        def decorator(func):
            return func

        return decorator


@shared_task(bind=True, max_retries=5, default_retry_delay=10)
def deliver_webhook_event(self, webhook_url, payload, attempt_number=1, secret=None):
    """
    Deliver an outgoing webhook event with attempt tracking.

    Adds an ``X-Atelier-Delivery-Attempt`` header so receivers can identify
    retries.  On transient failures the task auto-retries, incrementing the
    attempt counter each time.

    Args:
        webhook_url: Target URL for the webhook POST.
        payload: JSON-serialisable dict to send as the request body.
        attempt_number: Current delivery attempt (1-based).
        secret: Optional HMAC secret for signing the payload.
    """
    if secret is None:
        secret = getattr(settings, "SECRET_KEY", "webhook-secret")
    secret_bytes = secret.encode("utf-8")

    json_payload = json.dumps(payload, sort_keys=True)
    signature = hmac.new(secret_bytes, json_payload.encode("utf-8"), hashlib.sha256).hexdigest()

    headers = {
        "Content-Type": "application/json",
        "X-Signature-256": f"sha256={signature}",
        "X-Atelier-Delivery-Attempt": str(attempt_number),
        "User-Agent": "OSCA-Notification-Webhook/1.0",
    }

    try:
        resp = requests.post(webhook_url, data=json_payload, headers=headers, timeout=10)
        if resp.status_code in [200, 201, 202, 204]:
            logger.info(
                "Webhook delivered to %s on attempt %s (HTTP %s)",
                webhook_url,
                attempt_number,
                resp.status_code,
            )
            return True

        logger.warning(
            "Webhook to %s failed with status %s on attempt %s: %s",
            webhook_url,
            resp.status_code,
            attempt_number,
            resp.text,
        )
        raise requests.HTTPError(response=resp)

    except requests.RequestException as exc:
        max_retries = self.max_retries
        if attempt_number < max_retries:
            logger.info(
                "Retrying webhook to %s (attempt %s -> %s)",
                webhook_url,
                attempt_number,
                attempt_number + 1,
            )
            raise self.retry(
                exc=exc,
                kwargs={
                    "webhook_url": webhook_url,
                    "payload": payload,
                    "attempt_number": attempt_number + 1,
                    "secret": secret,
                },
                countdown=10 * attempt_number,
            )
        logger.error(
            "Webhook to %s failed after %s attempts: %s",
            webhook_url,
            attempt_number,
            exc,
        )
        raise
