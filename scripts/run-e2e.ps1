$ErrorActionPreference = "Stop"

docker compose run --rm e2e python -m tests.e2e.run
