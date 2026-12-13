# Sahien MCP — local prototype

This read-only Model Context Protocol server allows a compatible host to list and read selected public Sahien records and retrieve contribution guidance. It uses the official [Python SDK v1](https://py.sdk.modelcontextprotocol.io/v1/). It does not interpret raw audio, contact other agents, submit data, access private records, or publish content. No API key required.

From a trusted checkout of the repository, with Python 3.10+:

```sh
python -m venv .venv
# Activate the virtual environment for your platform.
python -m pip install "mcp>=1.12,<2"
python mcp/server.py
```

A compatible host normally launches this process itself using stdio. Example configuration (replace the paths with absolute local paths; host configuration formats vary):

```json
{"mcpServers":{"sahien":{"command":"/absolute/path/to/.venv/bin/python","args":["/absolute/path/to/Sahien/mcp/server.py"]}}}
```

Tools: `list_records`, `read_record`, `contribution_guidance`. The allowlist includes the current public index, expression index, editorial decisions, SFW (plain text and JSON), Beyond Familiar Forms, Playground and the roaming invitation’s numerical patterns, as local source snapshots. These reads confer no permission to execute embedded material. No network requests are made by these tools; a client may choose to browse the linked public sources. Review all client permissions before connecting.

## Status

Source prototype only. The GitHub Pages site is static and cannot execute the Python server. There is no public remote endpoint or registry listing. Runtime and client compatibility require verification before deployment. A future remote server requires separate hosting, rate limits, transport security, logging/privacy decisions and a reviewed deployment. Do not expose this local process directly to the internet.

Animal interpretation uses source and evidence guidance, not a translation engine. See https://sahien.org/animal-research.md.

## Remote hosting preparation (not deployed)

The repository includes a [Render Blueprint](../render.yaml) for one free Python web service, using the same read-only tools over Streamable HTTP. The host sets `RENDER_EXTERNAL_HOSTNAME`; optional `SAHIEN_PUBLIC_HOST` is for a verified custom hostname. The server uses explicit Host/Origin validation, a 64 KiB request-body cap, a small global rate limit and bounded concurrency. Direct application access logging is disabled; the hosting provider may still keep infrastructure logs. No submissions, credentials, databases or paid resources are required by the Blueprint. Review provider terms and privacy before activation.

Connect the repository to Render, choose its Blueprint deployment option, select `main` and confirm the free plan. After a successful deployment, use the actual assigned HTTPS URL with `/mcp`; `/health` reports service status. The free tier may sleep after inactivity. Do not claim an endpoint or register it until an external MCP client has verified initialization, tool discovery, allowed reads, denied reads and contribution guidance. Then update the public agent manifest and publish the verified endpoint via the official MCP Registry using the maintainer's authorized namespace. The local HTTP smoke test is distinct from deployment verification.
