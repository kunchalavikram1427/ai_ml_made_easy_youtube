#!/bin/sh
# ci/eval.sh: start the lab, index the runbooks and run the eval gate.
# The CI workflow runs exactly this script, so you can run the same job on your laptop.
set -eu
[ -f .env ] || printf 'POSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 12)" > .env
docker volume create "${OLLAMA_MODELS_VOLUME:-dme-ai-ollama-models}" > /dev/null
docker compose up -d --build --wait
docker compose exec -T ollama ollama pull qwen2.5:1.5b > /dev/null
docker compose exec -T ollama ollama pull nomic-embed-text > /dev/null
docker compose exec -T app python ingest.py --titles
docker compose exec -T app python eval_gate.py
