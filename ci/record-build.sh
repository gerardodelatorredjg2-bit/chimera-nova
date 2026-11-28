#!/usr/bin/env bash
set -euo pipefail

mkdir -p ci
jq -n \
  --arg run_id "$RUN_ID" \
  --arg run_number "$RUN_NUMBER" \
  --arg run_attempt "$RUN_ATTEMPT" \
  --arg run_url "$RUN_URL" \
  --arg commit "$HEAD_SHA" \
  --arg result "$BUILD_RESULT" \
  --arg workflow "$WORKFLOW_NAME" \
  --arg branch "$BRANCH_NAME" \
  --arg updated_at "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  '{run_id:$run_id,run_number:$run_number,run_attempt:$run_attempt,run_url:$run_url,commit:$commit,result:$result,workflow:$workflow,branch:$branch,updated_at:$updated_at}' \
  > ci/latest-build.json

CONTENT="$(base64 -w 0 ci/latest-build.json)"
API="https://api.github.com/repos/$GITHUB_REPOSITORY/contents/ci/latest-build.json"
SHA="$(curl -fsSL -H "Authorization: Bearer $GH_TOKEN" -H "Accept: application/vnd.github+json" "$API?ref=$BRANCH_NAME" | jq -r '.sha // empty' || true)"
jq -n --arg message "ci: record Android build $RUN_ID ($BUILD_RESULT)" \
  --arg content "$CONTENT" --arg branch "$BRANCH_NAME" --arg sha "$SHA" \
  '{message:$message,content:$content,branch:$branch} + (if $sha == "" then {} else {sha:$sha} end)' \
  > /tmp/ci-update.json
curl -fsSL -X PUT -H "Authorization: Bearer $GH_TOKEN" \
  -H "Accept: application/vnd.github+json" -H "X-GitHub-Api-Version: 2022-11-28" \
  "$API" --data-binary @/tmp/ci-update.json
