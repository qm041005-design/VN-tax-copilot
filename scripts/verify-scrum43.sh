#!/usr/bin/env bash
# Git Bash on Windows or Linux. Run at the repository root.
set -euo pipefail
export MSYS_NO_PATHCONV=1
sha=$(git rev-parse --verify HEAD)
run=$(mktemp -d)
src="$run/source"
out="$run/evidence"
mkdir -p "$src" "$out"
printf 'Evidence: %s\n' "$out"
if [[ -n ${GITHUB_OUTPUT:-} ]]; then printf 'evidence=%s\n' "$out" >> "$GITHUB_OUTPUT"; fi
printf '%s\n' "$sha" > "$out/commit.txt"
git archive "$sha" | tar -x -C "$src"
cd "$src"
# Unique project, credentials for disposable local demo only.
project="scrum43-$(date +%s)-$$"
export DB_PORT=${SCRUM43_DB_PORT:-15443} BACKEND_PORT=${SCRUM43_API_PORT:-18043} FRONTEND_PORT=${SCRUM43_WEB_PORT:-13043}
export POSTGRES_USER=scrum43 POSTGRES_PASSWORD=scrum43_demo POSTGRES_DB=vntax_demo43
export NEXT_PUBLIC_API_BASE_URL="http://localhost:$BACKEND_PORT/api/v1"
export CORS_ORIGINS="http://localhost:$FRONTEND_PORT,http://127.0.0.1:$FRONTEND_PORT"
export NEXT_PUBLIC_DEV_API_TOKEN=scrum43-local-demo-token AUTH_TOKENS=scrum43-local-demo-token:demo:thtax APP_ENV=dev
# Make this reproducible even if the calling shell has a live provider configured.
export RESEARCH_ASSESSOR= RESEARCH_COMPLETION= RESEARCH_AI_ENABLED=false
export RESEARCH_AI_URL= RESEARCH_AI_MODEL= RESEARCH_AI_API_KEY=
export RESEARCH_AI_TIMEOUT=30 RESEARCH_AI_MAX_TOKENS=4096
dc=(docker compose -p "$project" --env-file .env.example -f docker-compose.yml)
finish() {
  result=$?
  trap - EXIT
  "${dc[@]}" ps -a > "$out/final-status.txt" || true
  "${dc[@]}" logs --no-color > "$out/services.log" 2>&1 || true
  "${dc[@]}" down -v || { [[ $result != 0 ]] || result=1; }
  printf '%s\n' "$result" > "$out/exit-code.txt"
  exit "$result"
}
trap finish EXIT
exec > >(tee "$out/verification.log") 2>&1
"${dc[@]}" config --quiet
"${dc[@]}" up -d --build --wait --wait-timeout 240
"${dc[@]}" ps
curl -fsS "http://127.0.0.1:$FRONTEND_PORT/" -o /dev/null
curl -fsS "http://127.0.0.1:$BACKEND_PORT/health" > "$out/health.json"
"${dc[@]}" exec -T -e SMOKE_API_TOKEN="$NEXT_PUBLIC_DEV_API_TOKEN" backend python scripts/smoke_public_source.py --confirm-test-database "$POSTGRES_DB"
# Probe Compose forwarding in an ephemeral backend with dummy values and no provider request.
(
  export RESEARCH_ASSESSOR=ai_engine.guardrails.llm_assessor:assess
  export RESEARCH_COMPLETION=ai_engine.providers.chat_json:complete
  export RESEARCH_AI_ENABLED=true RESEARCH_AI_URL=https://provider.invalid/chat/completions
  export RESEARCH_AI_MODEL=ci-model RESEARCH_AI_API_KEY=ci-placeholder
  export RESEARCH_AI_TIMEOUT=17 RESEARCH_AI_MAX_TOKENS=777
  "${dc[@]}" run --rm -T --no-deps backend python - <<'PYCONFIG'
from ai_engine.providers.chat_json import ChatConfig
from app.api.v1.research import research_callbacks

assess, generate = research_callbacks()
assert callable(assess) and callable(generate), "Missing research callbacks"
cfg = ChatConfig.from_env()
assert cfg.url == "https://provider.invalid/chat/completions"
assert cfg.model == "ci-model" and cfg.api_key == "ci-placeholder"
assert cfg.timeout == 17 and cfg.max_tokens == 777
print("PASS backend provider configuration (offline)")
PYCONFIG
)
"${dc[@]}" stop frontend backend
db=("${dc[@]}" exec -T db)
# Compare the content and IDs of seeded application rows in a fixed order.
snapshot() {
  local database=$1
  for table in legal_documents legal_chunks matters research_history; do
    "${db[@]}" psql -XAt -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$database" -c "SELECT row_to_json(t) FROM $table AS t ORDER BY id"
  done
}
snapshot "$POSTGRES_DB" > "$out/before.jsonl"
"${db[@]}" pg_dump -U "$POSTGRES_USER" -Fc -f /tmp/demo.dump "$POSTGRES_DB"
"${db[@]}" createdb -U "$POSTGRES_USER" vntax_restore43
"${db[@]}" pg_restore -U "$POSTGRES_USER" -d vntax_restore43 --single-transaction --exit-on-error /tmp/demo.dump
for pass in 1 2; do
  for sql in backend/migrations/*.sql; do
    "${db[@]}" psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d vntax_restore43 < "$sql"
  done
done
snapshot vntax_restore43 > "$out/after.jsonl"
diff -u "$out/before.jsonl" "$out/after.jsonl"
printf 'PASS %s: demo healthy, HTTP smoke passed, restored rows matched after two migrations.\n' "$sha"
