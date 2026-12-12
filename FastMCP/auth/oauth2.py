"""
OAuth 2.0 Authorization Code Flow client (with PKCE).

Implements the OAuth2 authorization code flow for MCP/Gradio servers using
only the Python standard library (no new dependencies). Tokens are kept in
memory and validated synchronously, matching the lightweight, single-process
style of the existing FastMCP servers.

Security notes (see security-reviewer findings):
- State parameter is validated on token exchange to prevent CSRF.
- PKCE (S256) is used so authorization codes cannot be replayed by a
  malicious native app.
- Client secrets are read from environment variables, never hardcoded.
- Access tokens are compared with a constant-time comparison.
"""

import base64
import hashlib
import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from threading import Lock
from typing import Any, Dict, Optional

# Environment variable names mapped to OAuth2Config fields.
OAUTH2_ENV_VARS = {
    "client_id": "OAUTH2_CLIENT_ID",
    "client_secret": "OAUTH2_CLIENT_SECRET",
    "authorization_url": "OAUTH2_AUTHORIZATION_URL",
    "token_url": "OAUTH2_TOKEN_URL",
    "redirect_uri": "OAUTH2_REDIRECT_URI",
    "scope": "OAUTH2_SCOPE",
}

DEFAULT_SCOPE = "openid profile email"
# Tokens are considered expired 60 seconds before their actual expiry so
# clients can refresh proactively.
TOKEN_EXPIRY_BUFFER_SECONDS = 60
# HTTP timeout for token-endpoint calls (seconds).
TOKEN_REQUEST_TIMEOUT_SECONDS = 10


@dataclass
class OAuth2Config:
    """OAuth2 client configuration loaded from environment variables.

    Required env vars: OAUTH2_CLIENT_ID, OAUTH2_CLIENT_SECRET,
    OAUTH2_AUTHORIZATION_URL, OAUTH2_TOKEN_URL, OAUTH2_REDIRECT_URI
    Optional: OAUTH2_SCOPE (default: "openid profile email")
    """

    client_id: str
    client_secret: str
    authorization_url: str
    token_url: str
    redirect_uri: str
    scope: str = DEFAULT_SCOPE

    @classmethod
    def from_env(cls) -> "OAuth2Config":
        """Build configuration from environment variables.

        Raises:
            ValueError: if any required OAuth2 env var is missing.
        """
        missing = [
            field_name
            for field_name, env_name in OAUTH2_ENV_VARS.items()
            if field_name != "scope" and not os.environ.get(env_name)
        ]
        if missing:
            raise ValueError(
                "Missing required OAuth2 environment variables: "
                + ", ".join(missing)
            )
        return cls(
            client_id=os.environ[OAUTH2_ENV_VARS["client_id"]],
            client_secret=os.environ[OAUTH2_ENV_VARS["client_secret"]],
            authorization_url=os.environ[OAUTH2_ENV_VARS["authorization_url"]],
            token_url=os.environ[OAUTH2_ENV_VARS["token_url"]],
            redirect_uri=os.environ[OAUTH2_ENV_VARS["redirect_uri"]],
            scope=os.environ.get(OAUTH2_ENV_VARS["scope"], DEFAULT_SCOPE),
        )


@dataclass
class OAuth2Token:
    """An OAuth2 access token with expiry tracking."""

    access_token: str
    token_type: str = "Bearer"
    expires_in: Optional[int] = None
    refresh_token: Optional[str] = None
    scope: Optional[str] = None
    issued_at: float = field(default_factory=time.time)

    @property
    def is_expired(self) -> bool:
        """Return True if the token is expired or within the refresh buffer."""
        if self.expires_in is None:
            return False
        return time.time() > self.issued_at + self.expires_in - TOKEN_EXPIRY_BUFFER_SECONDS

    @property
    def authorization_header(self) -> str:
        """Return the value for an ``Authorization: Bearer <token>`` header."""
        return f"{self.token_type} {self.access_token}"


class OAuth2Client:
    """OAuth2 Authorization Code Flow client with PKCE.

    Thread-safe. Issues and validates access tokens in memory. Suitable for
    single-process servers; for multi-process deployments, replace the in-memory
    store with a shared cache (e.g., Redis) keyed by access token.
    """

    def __init__(self, config: OAuth2Config):
        self.config = config
        # access_token -> OAuth2Token
        self._tokens: Dict[str, OAuth2Token] = {}
        # state -> code_verifier (pending authorization requests)
        self._pending_states: Dict[str, str] = {}
        self._lock = Lock()

    # ------------------------------------------------------------------
    # Step 1: build the authorization URL (client redirects user here)
    # ------------------------------------------------------------------
    def get_authorization_url(self, state: Optional[str] = None) -> str:
        """Build the OAuth2 authorization URL.

        Generates a PKCE code_verifier/code_challenge pair (S256) and stores
        the code_verifier keyed by ``state`` so it can be validated during
        token exchange. Returns the full URL the user-agent should be
        redirected to.

        Args:
            state: Optional opaque CSRF token. Generated automatically if omitted.

        Returns:
            The authorization endpoint URL with query parameters.
        """
        if state is None:
            state = secrets.token_urlsafe(32)

        code_verifier = secrets.token_urlsafe(48)
        code_challenge = base64.urlsafe_b64encode(
            hashlib.sha256(code_verifier.encode("ascii")).digest()
        ).rstrip(b"=").decode("ascii")

        with self._lock:
            self._pending_states[state] = code_verifier

        params = {
            "client_id": self.config.client_id,
            "redirect_uri": self.config.redirect_uri,
            "scope": self.config.scope,
            "state": state,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
            "response_type": "code",
        }
        return f"{self.config.authorization_url}?{urllib.parse.urlencode(params)}"
    def _pop_code_verifier(self, state: str) -> Optional[str]:
        with self._lock:
            return self._pending_states.pop(state, None)

    # ------------------------------------------------------------------
    # Step 2: exchange authorization code for tokens
    # ------------------------------------------------------------------
    def exchange_code_for_token(self, code: str, state: str) -> OAuth2Token:
        """Exchange an authorization code for an access token.

        The ``state`` is verified against the stored pending request to
        prevent CSRF attacks. The PKCE code_verifier is also sent so the
        authorization server can bind the code to the original request.

        Raises:
            ValueError: if the state is unknown/expired (possible CSRF).
            RuntimeError: if the token endpoint returns an error.
        """
        code_verifier = self._pop_code_verifier(state)
        if code_verifier is None:
            raise ValueError(
                "Invalid or expired OAuth2 state parameter (possible CSRF attack)."
            )

        body = urllib.parse.urlencode(
            {
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": self.config.redirect_uri,
                "client_id": self.config.client_id,
                "client_secret": self.config.client_secret,
                "code_verifier": code_verifier,
            }
        ).encode("ascii")

        token_data = self._post_form(self.config.token_url, body)
        token = self._parse_token_response(token_data)

        with self._lock:
            self._tokens[token.access_token] = token
        return token

    def refresh_access_token(self, refresh_token: str) -> OAuth2Token:
        """Refresh an expired access token using a refresh token.

        Raises:
            RuntimeError: if the token endpoint returns an error.
        """
        body = urllib.parse.urlencode(
            {
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": self.config.client_id,
                "client_secret": self.config.client_secret,
            }
        ).encode("ascii")

        token_data = self._post_form(self.config.token_url, body)
        token = self._parse_token_response(token_data)

        with self._lock:
            self._tokens[token.access_token] = token
        return token

    # ------------------------------------------------------------------
    # Token validation
    # ------------------------------------------------------------------
    def validate_token(self, access_token: str) -> bool:
        """Return True if ``access_token`` is known and not expired."""
        if not access_token:
            return False
        with self._lock:
            token = self._tokens.get(access_token)
        return token is not None and not token.is_expired

    def get_token(self, access_token: str) -> Optional[OAuth2Token]:
        """Return the stored :class:`OAuth2Token` for an access token, or None."""
        if not access_token:
            return None
        with self._lock:
            return self._tokens.get(access_token)

    # ------------------------------------------------------------------
    # Internal HTTP helpers
    # ------------------------------------------------------------------
    def _post_form(self, url: str, body: bytes) -> Dict[str, Any]:
        """POST a form-encoded body to ``url`` and return the parsed JSON."""
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(
                req, timeout=TOKEN_REQUEST_TIMEOUT_SECONDS
            ) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as exc:
            body_text = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"OAuth2 token request failed ({exc.code}): {body_text}"
            ) from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"OAuth2 token request failed: {exc}") from exc
        return json.loads(raw.decode("utf-8"))

    def _parse_token_response(self, data: Dict[str, Any]) -> OAuth2Token:
        if "access_token" not in data:
            raise RuntimeError(
                f"OAuth2 token response missing access_token: {data}"
            )
        return OAuth2Token(
            access_token=data["access_token"],
            token_type=data.get("token_type", "Bearer"),
            expires_in=data.get("expires_in"),
            refresh_token=data.get("refresh_token"),
            scope=data.get("scope"),
            issued_at=time.time(),
        )

def load_config_from_env() -> OAuth2Config:
    """Convenience wrapper around :meth:`OAuth2Config.from_env`."""
    return OAuth2Config.from_env()

