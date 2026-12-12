import gradio as gr
import json
import os

# OAuth2 authentication (new)
from auth.oauth2 import OAuth2Client, OAuth2Config, load_config_from_env
from auth.gradio_adapter import make_gradio_auth_callback, make_bearer_auth_callback

# Attempt to load OAuth2 config from environment. If the required
# OAUTH2_* variables are not set, oauth_client stays None and the server
# falls back to the legacy hardcoded check below (backward compatible).
oauth_client = None
try:
    _config = load_config_from_env()
    oauth_client = OAuth2Client(_config)
except ValueError:
    # OAuth2 not configured; falls back to legacy auth below.
    oauth_client = None


def analyze_text(text: str) -> str:
    """Analyze text and compute statistics.
    
    Args:
        text: The input text to analyze
    
    Returns:
        JSON with analysis results
    """
    words = text.split()
    chars = len(text)
    
    return json.dumps({
        "words": len(words),
        "characters": chars,
        "average_word_length": round(chars / len(words), 2) if words else 0
    })

def reverse_text(text: str) -> str:
    """Reverse a string.
    
    Args:
        text: Input text
    
    Returns:
        The reversed text
    """
    return text[::-1]

def count_vowels(text: str) -> int:
    """Count vowels in text.
    
    Args:
        text: Input text
    
    Returns:
        Number of vowels
    """
    vowels = "aeiouAEIOU"
    return sum(1 for char in text if char in vowels)

@gr.mcp.resource("config://api")
def api_documentation() -> str:
    """API documentation and endpoints."""
    return """# API Documentation
    
## Endpoints
- GET /users - List all users
- POST /users - Create user
- GET /users/{id} - Get specific user

## Authentication
- OAuth2: use ``Authorization: Bearer <access_token>`` after completing the
  authorization code flow (see ``get_oauth2_authorization_url``).
- Legacy: username ``admin`` / password ``secret`` when OAuth2 is not configured.
"""

def authenticate(username: str, password: str) -> bool:
    """Authenticate a user for Gradio's built-in auth.

    If OAuth2 is configured (OAUTH2_* environment variables set), ``username``
    is treated as a bearer token and validated against the OAuth2 token store.
    Otherwise falls back to the legacy hardcoded admin/secret check.

    Args:
        username: Bearer token (OAuth2 mode) or username (legacy mode).
        password: Ignored in OAuth2 mode; password in legacy mode.

    Returns:
        True if authentication succeeds, False otherwise.
    """
    # password is unused in OAuth2 mode; it exists to match Gradio's
    # auth(username, password) callback signature.
    _ = password
    if oauth_client is not None:
        return oauth_client.validate_token(username)
    return username == "admin" and password == "secret"


def get_oauth2_authorization_url(state: str | None = None) -> str:
    """Return the OAuth2 authorization URL to initiate the login flow.

    Requires OAuth2 to be configured via OAUTH2_* environment variables.
    Redirect the end-user's browser to this URL; after they authorize, the
    authorization server redirects back to OAUTH2_REDIRECT_URI with a code
    and state, which can be exchanged via OAuth2Client.exchange_code_for_token.

    Raises:
        RuntimeError: if OAuth2 is not configured.
    """
    if oauth_client is None:
        raise RuntimeError(
            "OAuth2 is not configured. Set OAUTH2_CLIENT_ID, "
            "OAUTH2_CLIENT_SECRET, OAUTH2_AUTHORIZATION_URL, "
            "OAUTH2_TOKEN_URL and OAUTH2_REDIRECT_URI environment variables."
        )
    return oauth_client.get_authorization_url(state=state)


# Create interface
with gr.Blocks(title="Text Tools") as demo:
    gr.Markdown("# Text Processing Tools")

    @gr.api()
    def query_database(sql: str) -> str:
        """Execute a database query (MCP only).

        Args:
            sql: SQL query string

        Returns:
            Query results
        """
        # Only accessible via MCP, not web UI
        return "Query results..."

    @gr.api()
    def send_email(to: str, subject: str, body: str) -> str:
        """Send an email (MCP only).

        Args:
            to: Recipient email

        Returns:
            Confirmation message
        """
        # Only accessible via MCP
        return f"Email sent to {to}"

    with gr.Tab("Analyze Text"):
        text_input1 = gr.Textbox(label="Enter text", lines=5)
        analysis_output = gr.Textbox(label="Analysis", lines=5)
        gr.Button("Analyze").click(analyze_text, text_input1, analysis_output)

    with gr.Tab("Reverse Text"):
        text_input2 = gr.Textbox(label="Enter text", lines=5)
        reverse_output = gr.Textbox(label="Reversed", lines=5)
        gr.Button("Reverse").click(reverse_text, text_input2, reverse_output)

    with gr.Tab("Count Vowels"):
        text_input3 = gr.Textbox(label="Enter text")
        vowel_output = gr.Number(label="Vowel Count")
        gr.Button("Count").click(count_vowels, text_input3, vowel_output)

if __name__ == "__main__":
    demo.launch(mcp_server=True, auth=authenticate)