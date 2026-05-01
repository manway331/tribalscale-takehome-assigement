$ErrorActionPreference = "Stop"

docker compose build
docker compose up -d api
docker compose run --rm deepeval python -m tests.deepeval.run
docker compose run --rm --no-deps e2e python -m tests.e2e.run
