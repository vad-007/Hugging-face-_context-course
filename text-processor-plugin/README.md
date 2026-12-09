# Text Processor Plugin

Plugin examples for text-analysis workflows built from the Unit 2 server and the Unit 3 skills.

## Skills

- **Analyze Text** — Word counts, sentence stats, vocabulary diversity
- **Extract Keywords** — Find the most frequent meaningful terms
- **Check Reading Level** — Flesch-Kincaid grade level estimation

## Cline

This plugin uses Cline's workspace skill layout:

```text
text-processor-plugin/
├── .cline/
│   └── skills/
│       ├── analyze-text/
│       │   └── SKILL.md
│       ├── extract-keywords/
│       │   └── SKILL.md
│       └── check-reading-level/
│           └── SKILL.md
└── README.md
```

Open the `text-processor-plugin` folder as the VS Code workspace or place its
`.cline/skills` directory under the workspace you use with Cline. Cline discovers
these skills automatically. MCP server tools must be configured separately in
Cline's MCP Servers panel.

## Claude Code and Codex

The manifest-first versions bundle:
- skills in `skills/`
- plugin metadata in `.claude-plugin/plugin.json` or `.codex-plugin/plugin.json`
- optional MCP config in `.mcp.json`

## OpenCode

The OpenCode version is a local or npm-loaded JS/TS plugin module under `.opencode/plugins/` or the `plugin` array in `opencode.json`.

## Related MCP Server

If you also connect the `text-processor` MCP server, it provides:
- `analyze_text` — Compute text statistics
- `extract_keywords` — Extract frequent terms
- `check_reading_level` — Estimate reading difficulty
- `reverse_text` — Reverse a string

## Setup

The plugin can use your local server or the deployed Spaces version:

**Cline:** Open Cline's MCP Servers panel and add `text-processor` manually.
Use a local STDIO server or a remote Streamable HTTP URL.

**Local STDIO example:**

```json
{
  "mcpServers": {
    "text-processor": {
      "command": "python",
      "args": ["../text-processor-mcp/server.py"],
      "disabled": false,
      "autoApprove": []
    }
  }
}
```

**Remote Streamable HTTP example:**

```json
{
  "mcpServers": {
    "text-processor": {
      "type": "streamableHttp",
      "url": "https://YOUR-USERNAME-text-processor-mcp.hf.space/gradio_api/mcp/",
      "disabled": false,
      "autoApprove": []
    }
  }
}