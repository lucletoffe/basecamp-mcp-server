#!/bin/bash
# Refresh Basecamp OAuth token
# Run via cron: 0 9 * * 0 ~/Projects/basecamp-mcp-server/scripts/refresh-token.sh

set -e

cd ~/Projects/basecamp-mcp-server
source .env

TOKEN_FILE="oauth_tokens.json"
REFRESH_TOKEN=$(jq -r '.basecamp.refreshToken' "$TOKEN_FILE")

if [ -z "$REFRESH_TOKEN" ] || [ "$REFRESH_TOKEN" = "null" ]; then
  echo "❌ No refresh token found"
  exit 1
fi

# Request new access token
RESPONSE=$(curl -s -X POST "https://launchpad.37signals.com/authorization/token" \
  -H "Content-Type: application/json" \
  -d "{\"type\":\"refresh\",\"refresh_token\":\"$REFRESH_TOKEN\",\"client_id\":\"$BASECAMP_CLIENT_ID\",\"client_secret\":\"$BASECAMP_CLIENT_SECRET\",\"redirect_uri\":\"$BASECAMP_REDIRECT_URI\"}")

NEW_TOKEN=$(echo "$RESPONSE" | jq -r '.access_token')
EXPIRES_IN=$(echo "$RESPONSE" | jq -r '.expires_in')

if [ -z "$NEW_TOKEN" ] || [ "$NEW_TOKEN" = "null" ]; then
  echo "❌ Failed to refresh token: $RESPONSE"
  exit 1
fi

# Update token file
EXPIRES_AT=$(date -d "+${EXPIRES_IN} seconds" -Iseconds)
UPDATED_AT=$(date -Iseconds)

jq --arg token "$NEW_TOKEN" --arg expires "$EXPIRES_AT" --arg updated "$UPDATED_AT" \
  '.basecamp.accessToken = $token | .basecamp.expiresAt = $expires | .basecamp.updatedAt = $updated' \
  "$TOKEN_FILE" > "${TOKEN_FILE}.tmp" && mv "${TOKEN_FILE}.tmp" "$TOKEN_FILE"

echo "✅ Token refreshed. Expires: $EXPIRES_AT"
