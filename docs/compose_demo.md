# Run the fictional demo in containers

Use Docker with Linux containers, Docker Compose and GNU Make. Run
commands from the repository root. The initial build downloads images
and Python packages. It needs no payment archives, account credentials
or hosted AI access.

| Command | What to check |
| --- | --- |
| `make up` | All three services become healthy. Open [the dashboard](http://127.0.0.1:8000/). |
| `make smoke` | The dashboard loads, the anonymous queue request is denied, the fictional payment replay matches and the registry responds. |
| `make train` | Train two fictional versions, simulate an amount shift, restore version 1 and verify the saved result. |
| `make restart` | After training, restart all services. Check the same payment decision and both saved versions. |
| `make verify` | Check the most recent completed rehearsal again without retraining. |
| `make down` | Remove this project's containers and network. Keep its named volumes for the next start. |

On this Windows setup, use Docker Desktop and Make from Ubuntu in WSL.
For example, run the following from PowerShell. The same pattern works
for each target above.

```powershell
wsl -d Ubuntu --exec make DOCKER=docker.exe up
```

If port 8000 is occupied, set `DEMO_PORT` to an unused local port before
startup. Check `docker compose ps` for the actual binding. Run one
training job at a time. Each rehearsal retains two model versions and
their artifacts. Keep the metadata and artifact volumes together.

## What runs where

- **Payment review** serves the bundled page on the local machine. The
  service keeps SQLite cases in a dedicated volume. The restart test
  uses a separate fictional database in that volume. The full payment
  walkthrough uses temporary role keys and a disposable store.
- **Registry** runs Python 3.12 and MLflow. Its status endpoint is
  internal. Use `docker compose exec -T registry python -m scripts.compose_registry status`
  for a summary. The registry retains numeric models and verification
  summaries at fixed paths in the artifact volume. Its active alias
  affects the [rehearsal](synthetic_checks.md#rehearse-a-local-rollback)
  only. The payment service keeps its own rules.
- **PostgreSQL** stores the fictional tracking and registry records.
  It has no TCP listener. Only the database and registry containers share
  the trusted local socket. Keep other workloads off that volume.

By default the page is available and authenticated operations are locked.
For an interactive session, mount existing external role secret files
read-only at `/run/secrets/demo_r1`, `/run/secrets/demo_r2`,
`/run/secrets/demo_lead` or `/run/secrets/demo_ingress` in the API
container using a local Compose override outside the repository. Mount
only the roles needed. The files must be readable by user 10001. Keep
values distinct and out of Compose environment variables and logs.
The [payment guide](payment_review.md) explains each role.

## Recovery and checks

If startup fails, check `docker version`, `docker compose version` and
`docker compose ps --all`. Start Docker Desktop if the Linux engine is
unavailable. Check the failed service's logs locally. Preserve existing
volumes if a file or database check fails. The database initialization
script runs only on an empty PostgreSQL data volume.

The [automated workflow](../.github/workflows/fictional.yml) runs lint,
service tests and replay, and the separate training tests. Its container
job checks startup, payment review, training, restart and shutdown.
Hosted results must be verified separately from local checks.

## Local verification on 26 December 2026

Docker Desktop on Windows, Compose 5.7.1 and GNU Make in Ubuntu ran
`up`, `smoke`, `train`, `restart`, `verify` and `down`. The dashboard
returned HTTP 200 and the unauthenticated queue returned 401. The restart
check confirmed the same test decision ID and a matching replay.
PostgreSQL retained two model versions and four run records. Version 1
was active after recovery. The restored scores had zero observed
absolute error across 1,344 fictional payments. Daily rankings and 140
review selections matched. Shutdown removed the containers and network
while preserving all four volumes.

The local checks also passed scoped lint, 38 policy and service tests,
two replays and seven training, monitoring and recovery tests without
skips. Interactive sign-in with externally mounted role files was not exercised.

## Hosted verification

[GitHub Actions run 51929463003](https://github.com/batestguy/CombatFinRiskAfrica/actions/runs/51929463003)
checked revision `0067dc2` on Ubuntu. The service job passed lint,
38 tests and both replays. The training job passed seven tests without
skips. The container job built the images, started the services, checked
payment review, trained and restored fictional versions, verified the
restart and shut down the demo. This run used temporary infrastructure.
It did not deploy the service or evaluate historical models.

The [Stage 3 Copilot pilot](copilot_handoff.md) has a separate US$2
spending limit. Keep paid credentials out of this stack and GitHub
checks. The demo role files are for payment review only.
