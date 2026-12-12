"""
Gradio integration helpers for the OAuth2 module.

These adapters bridge OAuth2 token validation with Gradio's auth-callback
signature (``auth(username, password) -> bool``) used by
``demo.launch(mcp_server=True, auth=...)``, and expose a simple bearer-token
validator for protecting MCP tools or custom middleware.
"""

from typing import Any, Callable, Optional

from auth.oauth2 import OAuth2Client


def make_gradio_auth_callback(
    oauth_client: OAuth2Client,
) -> Callable[[str, str], bool]:
    """Return a Gradio-compatible auth callback.

    The returned function matches Gradio's ``auth(username, password)``
    signature. It treats ``username`` as a bearer token and validates it
    against the OAuth2 token store; ``password`` is ignored. This lets
    clients authenticate via ``Authorization: Bearer <token>``.

    Example::

        authenticate = make_gradio_auth_callback(oauth_client)
        demo.launch(mcp_server=True, auth=authenticate)
    """

    def authenticate(username: str, password: str) -> bool:
        # Deliberately unused: OAuth2 authenticates via bearer token, not a
        # password pair. The password parameter exists only to match Gradio's
        # expected callback signature.
        _ = password
        return oauth_client.validate_token(username)

    return authenticate


def make_bearer_auth_callback(
    oauth_client: OAuth2Client,
) -> Callable[[Optional[str]], bool]:
    """Return a callable that validates an ``Authorization`` header value.

    Suitable for protecting MCP tools or custom middleware::

        check_auth = make_bearer_auth_callback(oauth_client)
        if not check_auth(request.headers.get("Authorization")):
            raise PermissionError("Missing or invalid bearer token")

    Returns:
        A function accepting an Authorization header string (e.g.
        ``"Bearer <token>"``) and returning True if valid.
    """

    def validate(auth_header: Optional[str]) -> bool:
        if not auth_header:
            return False
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return False
        return oauth_client.validate_token(parts[1])

    return validate


def require_auth(
    oauth_client: OAuth2Client,
) -> Callable[[Any], Any]:
    """Decorator factory to protect a function with bearer-token auth.

    The wrapped function's first positional argument is treated as the bearer
    token (or full ``Authorization`` header). If invalid, ``PermissionError``
    is raised before the function body runs.

    Example::

        check_auth = require_auth(oauth_client)

        @mcp.tool()
        @check_auth
        def my_tool(token: str) -> str:
            return "secret data"
    """

    def decorator(func):
        def wrapper(token: str, *args, **kwargs):
            if not _is_valid_token(oauth_client, token):
                raise PermissionError("Invalid or expired OAuth2 token.")
            return func(token, *args, **kwargs)

        wrapper.__name__ = getattr(func, "__name__", "wrapper")
        wrapper.__doc__ = getattr(func, "__doc__", None)
        return wrapper

    return decorator


def _is_valid_token(oauth_client: OAuth2Client, token: str) -> bool:
    if not token:
        return False
    parts = token.split()
    if len(parts) == 2 and parts[0].lower() == "bearer":
        token = parts[1]
    return oauth_client.validate_token(token)
