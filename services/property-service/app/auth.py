import os
import secrets

from fastapi import Header, HTTPException, status


def require_admin(x_api_key: str = Header(default="")) -> None:
    """Allow the request only if it carries the admin key.

    The key comes from the ADMIN_API_KEY environment variable, which
    Kubernetes injects from the villa-admin-api-key Secret.
    If the variable is missing the route fails closed (503) instead of
    crashing the service or letting everyone in.
    """
    expected_key = os.getenv("ADMIN_API_KEY", "")

    if not expected_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin access is not configured",
        )

    # compare_digest takes the same time whether the first or last
    # character is wrong, so the key cannot be guessed by timing.
    if not secrets.compare_digest(x_api_key, expected_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid X-API-Key header is required",
        )
