"""Client-side self-test for the OAuth2 module (no real OAuth server needed)."""

import os
import sys

# Set required OAuth2 env vars so the test is self-contained.
os.environ.setdefault("OAUTH2_CLIENT_ID", "test_client")
os.environ.setdefault("OAUTH2_CLIENT_SECRET", "test_secret")
os.environ.setdefault(
    "OAUTH2_AUTHORIZATION_URL", "https://example.com/authorize"
)
os.environ.setdefault("OAUTH2_TOKEN_URL", "https://example.com/token")
os.environ.setdefault(
    "OAUTH2_REDIRECT_URI", "https://example.com/callback"
)

sys.path.insert(0, ".")

from auth.oauth2 import (
    OAuth2Config,
    OAuth2Client,
    OAuth2Token,
    load_config_from_env,
)
from auth.gradio_adapter import (
    make_gradio_auth_callback,
    make_bearer_auth_callback,
    require_auth,
)

# 1. Config from env
cfg = load_config_from_env()
assert cfg.client_id == "test_client"
assert cfg.scope == "openid profile email"
print("1. load_config_from_env: OK")

# 2. Missing env var -> ValueError
os.environ.pop("OAUTH2_CLIENT_ID")
try:
    OAuth2Config.from_env()
    print("2. FAIL: no ValueError raised")
    sys.exit(1)
except ValueError as e:
    assert "OAUTH2_CLIENT_ID" in str(e)
    print("2. missing env var raises ValueError: OK")
os.environ["OAUTH2_CLIENT_ID"] = "test_client"

# 3. Authorization URL contains PKCE + state
client = OAuth2Client(OAuth2Config.from_env())
url = client.get_authorization_url(state="mystate")
assert "https://example.com/authorize?" in url
assert "client_id=test_client" in url
assert "code_challenge_method=S256" in url
assert "response_type=code" in url
assert "state=mystate" in url
assert "code_challenge=" in url
print("3. get_authorization_url: OK")

# 4. CSRF: exchange with unknown state -> ValueError
try:
    client.exchange_code_for_token("somecode", "unknown_state")
    print("4. FAIL: no ValueError for bad state")
    sys.exit(1)
except ValueError as e:
    assert "CSRF" in str(e)
    print("4. CSRF protection (bad state): OK")

# 5. validate_token unknown -> False
assert client.validate_token("nope") is False
assert client.get_token("nope") is None
print("5. validate_token unknown: OK")

# 6. Gradio auth callback
cb = make_gradio_auth_callback(client)
assert cb("invalid_token", "pw") is False
print("6. Gradio auth callback rejects invalid token: OK")

# 7. Bearer auth callback
bearer = make_bearer_auth_callback(client)
assert bearer(None) is False
assert bearer("Basic xyz") is False
assert bearer("Bearer invalid_token") is False
print("7. Bearer auth callback: OK")

# 8. require_auth decorator
protected = require_auth(client)


@protected
def my_tool(token):
    return "secret"


try:
    my_tool("bad_token")
    print("8. FAIL: no PermissionError")
    sys.exit(1)
except PermissionError:
    print("8. require_auth raises PermissionError: OK")

# 9. OAuth2Token.expiry buffer
tok = OAuth2Token(access_token="t", expires_in=120, issued_at=0)
assert tok.is_expired is False  # 0 + 120 - 60 = 60 > now? no, now is large -> expired
# issued_at in the past with short expiry => expired
assert OAuth2Token(access_token="t", expires_in=60, issued_at=0).is_expired is True
print("9. OAuth2Token expiry buffer: OK")

print("\nAll OAuth2 self-tests passed.")
