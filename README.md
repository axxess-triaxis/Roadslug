# Roadslug

Evidence-first skills gap analysis and build-to-proof projects for developers.

Roadslug compares public signals from a developer's GitHub profile with a role description the user provides. It shows where the supplied text explicitly supports a role skill and where it does not. A missing signal means **“no public evidence found,” not “the person lacks this skill.”** It then offers a small, curated challenge catalog to help create stronger proof of work.

This is an early MVP, not a validated hiring product or a claim that its skill catalog represents the whole job market. It does not scrape job boards, rank candidates, estimate employability, or infer expertise from commit counts, lines of code, repository count, or language statistics. Technology usage surveys describe developer usage and preference; they are not hiring-demand datasets. Users supply their own role description.

## What works in this MVP

- Django JSON API that fetches public GitHub repositories and README files using GitHub's unauthenticated REST API.
- Role-specific skill assessment using explicit, reviewable text matches in repository descriptions, topics, and READMEs.
- Per-skill evidence excerpts, a bounded confidence label, and clear analysis limitations.
- A curated catalog of 20+ technology and practice skills, with suggested proof-of-work challenges.
- Flutter client for entering a GitHub username and role description and reviewing results.
- Optional PostgreSQL persistence for analysis records; SQLite is the zero-setup local default.

The analyzer inspects up to eight recently updated public repositories and their READMEs. It does not inspect source code, private repositories, or activity outside that sample. README and metadata text are weak signals, not proof that a person performed the work. “High” confidence is intentionally not used. GitHub rate limits and public profile visibility apply.

Each successful request stores the submitted role description and its result in the configured database. The sample API has no user accounts or self-service deletion endpoint; deployment operators must set an appropriate retention policy and secure the database. Do not submit confidential role descriptions.

This repository is a local MVP, not a production-ready public service. A public deployment still needs request throttling, abuse monitoring, and a user data lifecycle before accepting arbitrary traffic or sensitive inputs.

## Run locally

### API

Requires Python 3.12+.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

The API is at `http://127.0.0.1:8000`; `GET /api/health/` checks readiness. `POST /api/analyze/` accepts:

```json
{
  "github_username": "octocat",
  "role_description": "Looking for a Python and Django developer who can build tested REST APIs with PostgreSQL."
}
```

Configuration is through environment variables: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, and `DATABASE_URL` (PostgreSQL URL; SQLite is used when unset). In production, set a private secret, disable debug, and set allowed hosts. The development CORS allowlist is limited to local Flutter origins.

### Flutter

Requires Flutter 3.50+.

```powershell
cd client
flutter create --platforms=android,ios,web,windows,macos,linux .
flutter pub get
flutter run
```

The default API URL is `http://127.0.0.1:8000`. For Android emulator, set `--dart-define=ROADSLUG_API_URL=http://10.0.2.2:8000`; for a physical device, use the development machine's LAN address. The Flutter client remains available alongside the new Kotlin Multiplatform app.

### Kotlin Multiplatform

The Kotlin Toolchain CLI scaffold in `kmp-client/` provides Android, iOS, desktop (JVM), and web (Kotlin/Wasm) targets with shared Compose UI. The toolchain is currently alpha. Install it from [kotlin-toolchain.org](https://kotlin-toolchain.org/latest/), or use the generated wrapper:

```powershell
cd kmp-client
.\kotlin.bat show modules
.\kotlin.bat run -m desktopApp
.\kotlin.bat run -m webApp
```

Start the Django API before submitting an analysis. The app uses `http://10.0.2.2:8000` for Android emulators and `http://localhost:8000` for iOS Simulator; desktop and web use `http://127.0.0.1:8000`. Web development requires the web app origin to be included in `CORS_ALLOWED_ORIGINS`. The Android network security exception only allows cleartext requests to the emulator's host bridge; use HTTPS for deployed services. Android builds require the Android SDK and accepted Android SDK licenses. Building/running iOS requires macOS and Xcode; it cannot be produced on this Windows host.

The prior `client/` Flutter implementation remains available; the KMP app is the new shared native/web client.

### Tests

```powershell
cd backend
python manage.py test
```

## Build a document knowledge graph with Perseus

The optional graph-building command uses the official [Perseus Python client](https://docs.perseus.lettria.net/docs/getting-started/installation). Create a Lettria Perseus API key from its [console](https://app.perseus.lettria.net/app/api-keys), then set `PERSEUS_API_KEY` in your environment. Do not commit the key or put it in chat.

The command uploads the selected document(s) to Lettria Perseus for processing. Run it only with documents you are permitted to share with that service. It prints the number of graphs returned; it does not persist graph contents:

```powershell
cd backend
$env:PERSEUS_API_KEY = "<your-key>"
python manage.py build_graph assets/pizza.txt
```

Provide one or more local text paths relative to the repository root, or absolute paths. The included `assets/pizza.txt` is a small example. Installing `backend/requirements.txt` installs the pinned Perseus SDK; no graph database extra is required for this command.

Kotlin Toolchain tests can be run with `.\kotlin.bat test` from `kmp-client`.

## Research and product rationale

The product hypothesis is that developers need a transparent way to connect a target role to public proof of work, rather than another technology list or opaque profile score. It is a hypothesis to test with users, not a market-size finding.

These sources help frame the catalog, but should not be read as proof of employer demand. The links are offered as research starting points, not as evidence that the catalog is market-validated:

- [Stack Overflow Developer Survey — technology section](https://survey.stackoverflow.co/2025/technology/): self-reported technology use and preference by respondents; useful for ecosystem context, not a representative census of vacancies.
- [GitHub Octoverse 2024](https://github.blog/news-insights/octoverse/octoverse-2024/): GitHub activity and ecosystem trends; repository activity does not establish a hiring requirement or an individual's skill.
- [U.S. Bureau of Labor Statistics — Software Developers](https://www.bls.gov/ooh/computer-and-information-technology/software-developers.htm): occupational outlook context for the United States, not a technology-by-technology demand ranking.

The MVP therefore avoids hard-coded “most in-demand” claims. Its first demand input is the actual user-provided role description; future versions should measure skill frequency across a documented, consented, time-bounded vacancy dataset before publishing market-demand rankings.

## Project shape

- `backend/`: Django API, evidence-matching service, history model, and tests.
- `client/`: Flutter client.
- `kmp-client/`: Kotlin Multiplatform Compose client for Android, iOS, desktop, and web.
- `docs/`: product hypothesis, evidence model, and challenge pack design.

Challenge entries are data, not runtime integrations. Python, Django, TypeScript, React, Flutter, Swift, Kotlin, PostgreSQL, Redis, Celery, Docker, GitHub Actions, Playwright, AWS, Kubernetes, OpenTelemetry, SQL, REST APIs, CI/CD, Git, and testing are starter catalog items—not claims that Roadslug executes or validates all of those tools. Challenges can later gain isolated, reproducible validation runners. Do not execute user-submitted repositories in the API process.

## License

MIT. See [LICENSE](LICENSE).
