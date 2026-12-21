---
title: "CI/CD and GitHub Actions"
date: 2026-11-08
tags: [concept, devops, ci-cd]
---
# CI/CD and GitHub Actions

## What it is
- **CI (continuous integration):** every push to GitHub triggers a robot that runs **linters** (style and bug-pattern checks), **type checks** and **tests**. You see ✅ or ❌ on the change.
- **CD (continuous deployment, P8):** when a change passes and is merged to `main`, the robot **deploys** it to the live site.
- **GitHub Actions:** GitHub's built-in robot (free for public repos). Steps are described in YAML files under `.github/workflows/`.

## Where it lives in the code
### No Huddle's pipeline
Built today (`.github/workflows/ci.yml`, details in [CI](../Build-Plan/CI.md)):
```
push to main / pull request
  → api:    lock check, ruff, mypy, API description check, pytest with real Postgres + Redis
  → web:    eslint, tsc, generated-client check, Vitest
  → images: both Docker images build
  → e2e:    (after api and web) Playwright against the whole stack
```
Planned for P8 (`deploy.yml`):
```
merge to main (all green)
  → push images → alembic upgrade head → deploy to the host
```

### Branches and pull requests
Work happens on a **branch**. A **pull request** (PR) proposes merging it into `main`, where CI runs and the change can be reviewed. The rule here is that `main` only takes changes with green checks. Today that is a habit, not a lock: GitHub's branch protection is not switched on (backlog P-35).

### Secrets
API keys and passwords never go in the repo. They live in GitHub Actions secrets and the host's environment settings. `.env.example` lists the names with no values.

Related: [ADR-021](../Decisions/ADR-021-GitHub-CICD.md) · [Testing Levels](Testing-Levels.md) · [Docker](Docker-and-Compose.md)
