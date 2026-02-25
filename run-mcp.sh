#!/bin/bash
cd /home/ll/Projects/basecamp-mcp-server
exec node dist/bin/basecamp-mcp.js "$@"
