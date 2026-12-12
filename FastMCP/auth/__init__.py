"""OAuth2 authentication package for the FastMCP servers.

Exposes the OAuth2 client, configuration loader, and Gradio integration
helpers. Follows the existing codebase conventions: stdlib-only where
possible, environment-variable configuration, and Gradio-compatible auth
callbacks.

Example usage:

    from auth.oauth2 import OAuth2Client, load_config_from_env
    from auth.gradio_adapter import make_gradio_auth_callback

    config = load_config_from_env()
    oauth_client = OAuth2Client(config)
    authenticate = make_gradio_auth_callback(oauth_client)

    demo.launch(mcp_server=True, auth=authenticate)
"""

from auth.oauth2 import OAuth2Client, OAuth2Config, OAuth2Token, load_config_from_env
from auth.gradio_adapter import (
    make_gradio_auth_callback,
    make_bearer_auth_callback,
    require_auth,
)

__all__ = [
    "OAuth2Client",
    "OAuth2Config",
    "OAuth2Token",
    "load_config_from_env",
    "make_gradio_auth_callback",
    "make_bearer_auth_callback",
    "require_auth",
]
