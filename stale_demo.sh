#!/usr/bin/env bash
# Usage: ./stale_demo.sh <username> <password> <recipe id>
# Run against a SCRATCH copy of the database (the PATCH changes data), with the
# dev server running on port 5001.
if [ "$#" -ne 3 ]; then
  echo "usage: $0 <username> <password> <recipe id>" >&2
  exit 1
fi
B=localhost:5001
USER_NAME=$1
PASSWORD=$2
ID=$3

LOGIN=$(curl -s -X POST "$B/login" -H "Content-Type: application/json" \
  -d "{\"username\":\"$USER_NAME\",\"password\":\"$PASSWORD\"}")
TOKEN=$(printf '%s' "$LOGIN" | python3 -c "import sys,json; print(json.load(sys.stdin).get('token',''))")
if [ -z "$TOKEN" ]; then
  echo "login failed: $LOGIN" >&2
  exit 1
fi

echo "1) anonymous list (warms the cache):"
curl -s "$B/recipes" | python3 -m json.tool | grep '"title"'

echo
echo "2) PATCH is_public=false on recipe $ID:"
curl -s -X PATCH "$B/recipes/$ID" -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"is_public": false}'

echo
echo "3) anonymous list again (stale if the title is still here):"
curl -s "$B/recipes" | python3 -m json.tool | grep '"title"'

echo
echo "4) anonymous detail (fresh, uncached):"
curl -s -i "$B/recipes/$ID" | sed -n '1p;$p'
