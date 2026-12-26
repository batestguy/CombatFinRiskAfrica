# Phase 3, Stage 1 closeout

**26 December 2026 · The local fictional demo passes.** Historical model
promotion stays blocked. The [Stage 2 walkthrough](../docs/compose_demo.md)
records subsequent packaging work.

Section 02 of the project plan allows a reviewed feasibility assessment
and a safe demonstration when model work is blocked. This decision applies
that exception to the local software demonstration. The dated historical
evaluation in section 11 and the full acceptance checks in section 15
remain open.

## Findings in order of impact

1. **Historical validation remains blocked.** Xente lacks a fresh
   evaluation period with verified outcome times. Keep February sealed.
   SuperLender lacks adequate mature follow-up across loan terms. Keep
   credit training on hold. The [registration review](stage1_registration_review.md)
   and [monitoring assessment](monitoring_feasibility.md) describe the
   evidence required to reconsider each study.
2. **Container testing was unavailable at closeout.** Docker Compose 5.7.1
   responded, but the Docker Desktop Linux engine pipe was missing.
   Make was unavailable on the shell path. The [Makefile](../Makefile)
   provides only the credit feature target. No container definition,
   Compose configuration or GitHub Actions workflow was found. These
   were Stage 2 tasks. Docker Desktop was subsequently started and
   Make was located in Ubuntu under WSL.
3. **Source gap resolved.** The initial review of `4474b74` found that
   the current monitoring and rollback workflow was missing from Git.
   Commit `b755845` includes the tracker, handoff, registry rehearsal,
   dependency lists, tests and reproduction guide.

## Evidence checked

| Scope | Status | Observation |
| --- | --- | --- |
| Payment service and policy | Measured locally | 38 tests passed. Two fresh walkthroughs matched, including closure, unchanged retry and replay. |
| Training, monitoring and recovery | Measured locally | Seven tests passed without skips in a temporary copy of the current source using isolated Python 3.12 and cached packages. No data directory or existing database was copied. |
| Dated monitoring | Simulated | Regenerated the drift HTML. Each fictional week had 480 available and 192 pending outcomes out of 672 payments. See the [weekly report](synthetic_monitoring.md). |
| Version recovery | Simulated and verified locally | Reopened both distinct versions, checked training links, file and prediction hashes, the version 2 alert and version 1 as active. The recovery exercise matched 1,344 scores and all 140 selections. |
| Historical performance monitoring | Blocked | Both versions saw the same injected amount change. The alert cannot establish model deterioration or recovery of real detection quality. |

The checks covered 45 targeted tests across two environments. The
[reproduction guide](../docs/synthetic_checks.md) gives the commands.
The initial review used a temporary copy of working files. A subsequent
clean local clone of `b755845` passed all 45 tests, both demo replays
and drift report regeneration. Git showed no changes after the checks.
This used installed service dependencies and cached Python 3.12 packages
on Windows. Installation on a new machine and container builds remain
unverified.

## Proposed Stage 2 entry sequence

1. Start the local container engine and verify the build commands.
   Keep the service and training dependencies separate. The
   [service](../src/serving/api.py#L44-L47) currently opens a
   [SQLite store](../src/serving/review.py#L101-L128). The
   [registry](../scripts/synthetic_rollback.py#L11-L35) also uses
   SQLite and absolute local file locations. Define PostgreSQL's role
   explicitly and generate fictional artifacts inside the packaged
   environment. Do not mount the owner's private directory.
2. Verify startup, training, replay, persistence across restart, rollback
   and shutdown with fictional inputs. Run lint, tests and a basic service
   check in automation. Record local and hosted outcomes separately.
