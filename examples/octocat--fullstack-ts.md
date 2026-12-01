# Roadslug gap report: octocat vs Full-stack TypeScript Engineer

- GitHub user: [octocat](https://github.com/octocat)
- Role profile: `roles/fullstack-ts.yml`
- Source: recorded GitHub API fixtures (tests/fixtures/github/octocat)
- Generated: 2026-12-01T00:00:00+00:00
- Repositories analysed: 6 (skipped: 2)

## Coverage

**16.7%** of the role overall, **7.1%** of required skills.

Formula: coverage = 100 * sum(weight * credit) / sum(weight), over every requirement; credit is has = 1.0, inferred = 0.5, missing = 0.0. required coverage uses the same formula over required items only.

- Overall: `100 * (3*0 + 3*0 + 2*0 + 3*0 + 2*0 + 1*1 + 2*0 + 2*0 + 1*1 + 1*1 + 1*0 + 1*0 + 1*0 + 1*1) / 24 = 100 * 4 / 24 = 16.7`
- Required only: `100 * (3*0 + 3*0 + 2*0 + 3*0 + 2*0 + 1*1) / 14 = 100 * 1 / 14 = 7.1`

| Requirement | Tier | Weight | Status | Evidence links |
|---|---|---|---|---|
| TypeScript | required | 3 | Missing | 0 |
| A frontend framework (React, Next.js, Vue or Svelte) | required | 3 | Missing | 0 |
| A Node.js server framework (Express, NestJS or Next.js) | required | 2 | Missing | 0 |
| Automated tests | required | 3 | Missing | 0 |
| Continuous integration | required | 2 | Missing | 0 |
| Documentation | required | 1 | Has | 4 |
| End-to-end tests | nice-to-have | 2 | Missing | 0 |
| SQL databases | nice-to-have | 2 | Missing | 0 |
| HTML | nice-to-have | 1 | Has | 2 |
| CSS | nice-to-have | 1 | Has | 2 |
| Linting and formatting | nice-to-have | 1 | Missing | 0 |
| Containers (Docker) | nice-to-have | 1 | Missing | 0 |
| GraphQL | nice-to-have | 1 | Missing | 0 |
| Open-source licensing | nice-to-have | 1 | Has | 1 |

## Has, with evidence (4)

### Documentation (required, weight 1)

- [README of 780 bytes](https://github.com/octocat/Spoon-Knife/blob/d0dd1f61b33d64e29d8bc1372a94ef6a2fee76a9/README.md) in `Spoon-Knife`
- [README of 306 bytes](https://github.com/octocat/git-consortium/blob/b33a9c7c02ad93f621fa38f0e9fc9e867e12fa0e/README.md) in `git-consortium` - *inferred: README exists but is under 500 bytes*
- [README of 56 bytes](https://github.com/octocat/hello-worId/blob/7e068727fdb347b685b658d2981f8c85f7bf0585/README.md) in `hello-worId` - *inferred: README exists but is under 500 bytes*
- [README of 13 bytes](https://github.com/octocat/Hello-World/blob/7fd1a60b01f91b314f59955a4e4d4e80d8edf11d/README) in `Hello-World` - *inferred: README exists but is under 500 bytes*

### HTML (nice-to-have, weight 1)

- [1 HTML file: index.html](https://github.com/octocat/octocat.github.io/blob/3a9796cf19902af0f7e677391b340f1ae4128433/index.html) in `octocat.github.io`
- [1 HTML file: index.html](https://github.com/octocat/Spoon-Knife/blob/d0dd1f61b33d64e29d8bc1372a94ef6a2fee76a9/index.html) in `Spoon-Knife`

### CSS (nice-to-have, weight 1)

- [3 CSS files: stylesheets/github-light.css (+2 more)](https://github.com/octocat/octocat.github.io/blob/3a9796cf19902af0f7e677391b340f1ae4128433/stylesheets/github-light.css) in `octocat.github.io`
- [1 CSS file: styles.css](https://github.com/octocat/Spoon-Knife/blob/d0dd1f61b33d64e29d8bc1372a94ef6a2fee76a9/styles.css) in `Spoon-Knife`

### Open-source licensing (nice-to-have, weight 1)

- [license file: LICENSE](https://github.com/octocat/git-consortium/blob/b33a9c7c02ad93f621fa38f0e9fc9e867e12fa0e/LICENSE) in `git-consortium`

## Inferred (0)

Inferred skills have a pointer, but the pointer alone does not prove the skill. They earn half credit until a build-to-proof project turns them into direct evidence.

None.

## Missing (10)

- **TypeScript** (required, weight 3): no public evidence found.
- **A frontend framework (React, Next.js, Vue or Svelte)** (required, weight 3): no public evidence found.
- **A Node.js server framework (Express, NestJS or Next.js)** (required, weight 2): no public evidence found.
- **Automated tests** (required, weight 3): no public evidence found.
- **Continuous integration** (required, weight 2): no public evidence found.
- **End-to-end tests** (nice-to-have, weight 2): no public evidence found.
- **SQL databases** (nice-to-have, weight 2): no public evidence found.
- **Linting and formatting** (nice-to-have, weight 1): no public evidence found.
- **Containers (Docker)** (nice-to-have, weight 1): no public evidence found.
- **GraphQL** (nice-to-have, weight 1): no public evidence found.

## Build-to-proof projects

Each gap gets 3-5 small projects. Finishing one should leave evidence that Roadslug detects on the next run (see *Proof*).

### A frontend framework (React, Next.js, Vue or Svelte) (missing, required, weight 3)

1. **React dashboard** - Build a small dashboard in React over a public API.

   Acceptance criteria:

   - [ ] React declared in package.json; at least 4 components.
   - [ ] Loading, empty and error states for every data view.
   - [ ] Component tests with vitest + Testing Library.
   - [ ] Deployed to a public URL linked from the README.

   Proof: React declared in package.json, plus test files.

2. **Next.js form-heavy app** - Build a multi-step form app in Next.js with client-side validation.

   Acceptance criteria:

   - [ ] Validation messages are accessible (aria-describedby, focus management).
   - [ ] State survives a page reload.
   - [ ] Tests with vitest + Playwright cover the happy path and two invalid inputs.

   Proof: Next.js declared in package.json, plus test files.

3. **Vue component library** - Build 5 reusable Vue components with a visual catalogue (Storybook or similar).

   Acceptance criteria:

   - [ ] Each component has documented props and keyboard support.
   - [ ] Tests with vitest + Vue Test Utils for each component.
   - [ ] The catalogue is deployed and linked from the README.

   Proof: Vue declared in package.json, plus test files.

4. **Svelte dashboard** - Build a small dashboard in Svelte over a public API.

   Acceptance criteria:

   - [ ] Svelte declared in package.json; at least 4 components.
   - [ ] Loading, empty and error states for every data view.
   - [ ] Component tests with vitest + Testing Library.
   - [ ] Deployed to a public URL linked from the README.

   Proof: Svelte declared in package.json, plus test files.

5. **React form-heavy app** - Build a multi-step form app in React with client-side validation.

   Acceptance criteria:

   - [ ] Validation messages are accessible (aria-describedby, focus management).
   - [ ] State survives a page reload.
   - [ ] Tests with vitest + Testing Library cover the happy path and two invalid inputs.

   Proof: React declared in package.json, plus test files.

### Automated tests (missing, required, weight 3)

1. **Test-first kata library** - Pick a small pure-logic problem (roman numerals, a URL slugifier, an INI parser) and build it test-first.

   Acceptance criteria:

   - [ ] At least 15 unit tests, written before the code they cover (visible in commit order).
   - [ ] Tests cover at least two edge cases and one error path each.
   - [ ] One command runs the suite locally, documented in the README.
   - [ ] Line coverage of 90% or more, reported by the test runner.

   Proof: test files (for example `tests/test_*.py` or `*.test.ts`) in the repo tree.

2. **Characterisation tests for an old script** - Take a script you wrote earlier without tests and pin its current behaviour before refactoring it.

   Acceptance criteria:

   - [ ] Golden-file or snapshot tests capture current output for at least 5 real inputs.
   - [ ] One refactor commit lands with all tests still green.
   - [ ] A bug found while writing tests gets its own failing test first, then the fix.

   Proof: test files plus a refactor commit that touches no test expectations.

3. **Property-based tests for a data structure** - Implement a small data structure (LRU cache, interval set, ring buffer) and test it with a property-based testing library.

   Acceptance criteria:

   - [ ] At least 3 properties (for example "size never exceeds capacity").
   - [ ] Example-based tests for at least 3 edge cases.
   - [ ] The README explains each property in one sentence.

   Proof: test files that use a property-testing library (Hypothesis, fast-check, proptest).

### TypeScript (missing, required, weight 3)

1. **Strict TypeScript utility package** - Publish a small utility package written in strict TypeScript.

   Acceptance criteria:

   - [ ] `tsconfig.json` with `strict: true` and no `any` in public types.
   - [ ] Tests with vitest at 90%+ coverage.
   - [ ] Builds ESM output with type declarations; published to npm or GitHub Packages.

   Proof: `.ts` files plus `tsconfig.json`.

2. **JS-to-TS migration** - Migrate one of your JavaScript projects to TypeScript, file by file.

   Acceptance criteria:

   - [ ] All source files converted; `allowJs` removed at the end.
   - [ ] Each commit converts one module and keeps the build green.
   - [ ] At least one bug found by the compiler, described in the PR.

   Proof: `.ts` files plus `tsconfig.json`.

3. **Type-safe CLI** - Build a Node CLI in TypeScript with validated input and typed config.

   Acceptance criteria:

   - [ ] Arguments parsed and validated (zod or similar) into typed objects.
   - [ ] Unit tests for parsing, including invalid input.
   - [ ] Installable with `npx` from the repo.

   Proof: `.ts` files plus `tsconfig.json`.

### A Node.js server framework (Express, NestJS or Next.js) (missing, required, weight 2)

1. **Express CRUD service** - Build a small TypeScript service with Express (for example a bookmarks or notes API).

   Acceptance criteria:

   - [ ] Express declared in the manifest; at least 5 endpoints.
   - [ ] Input validation with clear 4xx errors.
   - [ ] Integration tests with vitest + supertest.
   - [ ] Runs locally with one command, documented in the README.

   Proof: Express declared in the project manifest, plus test files.

2. **NestJS service with persistence** - Extend a NestJS service with a real database and migrations.

   Acceptance criteria:

   - [ ] Data stored in PostgreSQL or SQLite, with migrations committed.
   - [ ] Tests run against a throwaway database.
   - [ ] Health endpoint reports database connectivity.

   Proof: NestJS declared in the manifest, plus migration files.

3. **Next.js component library** - Build 5 reusable Next.js components with a visual catalogue (Storybook or similar).

   Acceptance criteria:

   - [ ] Each component has documented props and keyboard support.
   - [ ] Tests with vitest + Playwright for each component.
   - [ ] The catalogue is deployed and linked from the README.

   Proof: Next.js declared in package.json, plus test files.

4. **NestJS CRUD service** - Build a small TypeScript service with NestJS (for example a bookmarks or notes API).

   Acceptance criteria:

   - [ ] NestJS declared in the manifest; at least 5 endpoints.
   - [ ] Input validation with clear 4xx errors.
   - [ ] Integration tests with jest.
   - [ ] Runs locally with one command, documented in the README.

   Proof: NestJS declared in the project manifest, plus test files.

5. **Next.js dashboard** - Build a small dashboard in Next.js over a public API.

   Acceptance criteria:

   - [ ] Next.js declared in package.json; at least 4 components.
   - [ ] Loading, empty and error states for every data view.
   - [ ] Component tests with vitest + Playwright.
   - [ ] Deployed to a public URL linked from the README.

   Proof: Next.js declared in package.json, plus test files.

### Continuous integration (missing, required, weight 2)

1. **CI for an existing repo** - Add a GitHub Actions workflow to one of your repos that has none.

   Acceptance criteria:

   - [ ] Workflow runs lint and tests on push and on pull_request.
   - [ ] Dependencies are cached; a warm run takes under 2 minutes.
   - [ ] A status badge in the README links to the workflow.
   - [ ] A PR that breaks a test shows a red check (link it in the README).

   Proof: `.github/workflows/*.yml` in the repo.

2. **Matrix build** - Make a small library run its tests on 2 language versions and 2 operating systems.

   Acceptance criteria:

   - [ ] A matrix strategy with at least 4 combinations, all green.
   - [ ] fail-fast turned off, so every cell reports.
   - [ ] Concurrency set to cancel superseded runs on the same branch.

   Proof: a workflow file with a `strategy.matrix` block.

3. **Release workflow** - Publish a versioned artifact (a package, a container image or a GitHub Release) from a tag.

   Acceptance criteria:

   - [ ] Pushing a `v*` tag builds and publishes without manual steps.
   - [ ] The release notes are generated from commits or PR titles.
   - [ ] Secrets are referenced from repository secrets, never committed.

   Proof: a workflow file triggered on tags, plus at least one published release.

### End-to-end tests (missing, nice-to-have, weight 2)

1. **Playwright suite for a to-do app** - Build a tiny to-do web app and cover the main user journeys end to end.

   Acceptance criteria:

   - [ ] Playwright (or Cypress) config committed; at least 5 end-to-end specs.
   - [ ] Specs cover create, complete, delete, filter, and a reload that keeps state.
   - [ ] Runs headless in CI and uploads a trace or video on failure.

   Proof: `playwright.config.ts` (or `cypress.config.ts`) and a CI workflow that runs it.

2. **Smoke tests against a public demo site** - Write end-to-end checks for a public demo site you do not own (for example a practice e-commerce site).

   Acceptance criteria:

   - [ ] At least 4 journeys, using role- or label-based selectors only.
   - [ ] A page-object or fixture layer, so selectors live in one place.
   - [ ] A scheduled CI run once a day, with results visible in the Actions tab.

   Proof: end-to-end runner config plus a scheduled workflow file.

3. **Visual regression check** - Add screenshot comparison to a small static site.

   Acceptance criteria:

   - [ ] Baseline screenshots committed for 3 pages at 2 viewport sizes.
   - [ ] An intentional CSS change makes the check fail, shown in a closed PR.
   - [ ] The README documents how to update baselines.

   Proof: end-to-end runner config and baseline image files.

### SQL databases (missing, nice-to-have, weight 2)

1. **Schema with migrations** - Design a relational schema for a small domain (library loans, expense sharing) with versioned migrations.

   Acceptance criteria:

   - [ ] At least 4 tables with foreign keys and one many-to-many relation.
   - [ ] Migrations committed and applied from scratch in CI against a real database container.
   - [ ] At least one index justified by a query plan pasted in the README.

   Proof: `migrations/` or `*.sql` files in the repo.

2. **Reporting queries** - Write analytical SQL (window functions, CTEs) over a public dataset.

   Acceptance criteria:

   - [ ] At least 5 queries in `.sql` files, each answering a stated question.
   - [ ] Expected results checked by tests against a seeded database.
   - [ ] The README explains one query plan and one optimisation.

   Proof: `*.sql` files.

3. **Transactions and concurrency** - Build a tiny money-transfer service and prove it stays correct under concurrent requests.

   Acceptance criteria:

   - [ ] Transfers run in transactions with an explicit isolation level.
   - [ ] A concurrency test fires 100 parallel transfers and checks the totals.
   - [ ] A migration adds a CHECK constraint that blocks negative balances.

   Proof: migration files plus test files.

### Containers (Docker) (missing, nice-to-have, weight 1)

1. **Containerise a service** - Add a production-grade Dockerfile to one of your services.

   Acceptance criteria:

   - [ ] Multi-stage build; the final image runs as a non-root user.
   - [ ] Final image under 200 MB, size recorded in the README.
   - [ ] A HEALTHCHECK or a documented health endpoint.
   - [ ] CI builds the image on every PR.

   Proof: a `Dockerfile` in the repo.

2. **Local stack with Compose** - Run an app plus its database and cache locally with one command.

   Acceptance criteria:

   - [ ] `compose.yaml` with app, database and one more service.
   - [ ] Data persists across restarts through named volumes.
   - [ ] `docker compose up` from a clean clone works by following the README.

   Proof: `compose.yaml` or `docker-compose.yml`.

3. **Image published from CI** - Build and push a container image to GitHub Container Registry from Actions.

   Acceptance criteria:

   - [ ] Images tagged with the commit SHA and the semver tag.
   - [ ] The image is scanned for vulnerabilities in CI.
   - [ ] The README shows the `docker run` command for the published image.

   Proof: a `Dockerfile` plus a workflow that pushes the image.

### GraphQL (missing, nice-to-have, weight 1)

1. **GraphQL API over an existing dataset** - Expose a public dataset through a GraphQL schema.

   Acceptance criteria:

   - [ ] A schema file with at least 4 types and one connection-style paginated field.
   - [ ] A DataLoader (or equivalent) prevents N+1 queries, shown by a test.
   - [ ] Query depth or complexity limits.

   Proof: `*.graphql` schema files or a GraphQL server dependency.

2. **Typed GraphQL client** - Generate typed client code from a schema and use it in a small UI or CLI.

   Acceptance criteria:

   - [ ] Operations in `.graphql` files; types generated in CI.
   - [ ] CI fails when an operation no longer matches the schema.
   - [ ] Two queries and one mutation.

   Proof: `*.graphql` operation files.

3. **GraphQL subscriptions** - Add a real-time subscription to a GraphQL API.

   Acceptance criteria:

   - [ ] One subscription field served over WebSocket.
   - [ ] An integration test that receives at least 2 events.
   - [ ] Auth checked on connection init.

   Proof: GraphQL schema files with a Subscription type.

### Linting and formatting (missing, nice-to-have, weight 1)

1. **Lint and format gate** - Add a linter and formatter to a project and enforce them in CI.

   Acceptance criteria:

   - [ ] Linter config committed (ruff, eslint, golangci-lint, clippy).
   - [ ] Formatter check runs in CI and fails on unformatted code.
   - [ ] Pre-commit hook config so it also runs locally.

   Proof: linter configuration (for example `ruff.toml`, `[tool.ruff]`, `eslint.config.js`).

2. **Custom lint rule** - Write one custom lint rule that encodes a convention from your own codebase.

   Acceptance criteria:

   - [ ] The rule has tests with at least 3 passing and 3 failing samples.
   - [ ] It runs as part of the normal lint command.
   - [ ] The README explains the convention and why it matters.

   Proof: linter configuration that loads the custom rule.

3. **Warnings to zero** - Take a repo with lint warnings and bring it to zero, one rule family per commit.

   Acceptance criteria:

   - [ ] The starting warning count is recorded in the first PR description.
   - [ ] Each commit fixes one rule family, with no behaviour changes.
   - [ ] CI fails on any new warning.

   Proof: linter configuration plus a CI step running it.

## Repositories

| Repository | Commit analysed | Notes |
|---|---|---|
| [boysenberry-repo-1](https://github.com/octocat/boysenberry-repo-1) | - | skipped: fork (forked code is not the user's own work; use --include-forks) |
| [git-consortium](https://github.com/octocat/git-consortium) | [`b33a9c7`](https://github.com/octocat/git-consortium/tree/b33a9c7c02ad93f621fa38f0e9fc9e867e12fa0e) |  |
| [hello-worId](https://github.com/octocat/hello-worId) | [`7e06872`](https://github.com/octocat/hello-worId/tree/7e068727fdb347b685b658d2981f8c85f7bf0585) |  |
| [Hello-World](https://github.com/octocat/Hello-World) | [`7fd1a60`](https://github.com/octocat/Hello-World/tree/7fd1a60b01f91b314f59955a4e4d4e80d8edf11d) |  |
| [linguist](https://github.com/octocat/linguist) | - | skipped: fork (forked code is not the user's own work; use --include-forks) |
| [octocat.github.io](https://github.com/octocat/octocat.github.io) | [`3a9796c`](https://github.com/octocat/octocat.github.io/tree/3a9796cf19902af0f7e677391b340f1ae4128433) |  |
| [Spoon-Knife](https://github.com/octocat/Spoon-Knife) | [`d0dd1f6`](https://github.com/octocat/Spoon-Knife/tree/d0dd1f61b33d64e29d8bc1372a94ef6a2fee76a9) |  |
| [test-repo1](https://github.com/octocat/test-repo1) | [`5752374`](https://github.com/octocat/test-repo1/tree/57523742631876181d95bc268e09fb3fd1a4d85e) |  |

## Limitations

- Only public repositories owned by the user are read; private work, forks (by default), and contributions to other people's repos are not counted.
- Detection is static: files, manifests and workflows are matched by name and content; code is not executed and code quality is not judged.
- A missing skill means no public evidence was found, not that the person lacks the skill.
- Evidence links are permalinks to the commit that was analysed.
