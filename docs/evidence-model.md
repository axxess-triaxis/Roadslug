# Product hypothesis and evidence model

## The gap Roadslug explores

Developer learning resources commonly begin with a technology list or a prescribed roadmap. Portfolio review tools can also collapse a person's work into repository, language, or activity counts. Neither directly answers the learner's practical question: “For this role I care about, what public work can I point to, what isn't visible yet, and what small project would make stronger proof?”

Roadslug tests a narrower alternative: let a developer provide a target role, inspect a bounded sample of their public GitHub project descriptions, topics, and READMEs, and connect each requested competency to a specific text excerpt or an explicit absence of one. A challenge idea then gives the learner a next step. This is a product hypothesis, not a validated market gap or hiring outcome.

The initial use case deliberately depends on a role description supplied by the user. It does not scrape job boards or claim that a general-purpose technology list predicts demand. A future demand study needs a defined geography, role family, time window, lawful/consented source dataset, deduplication rules, and a published method before it should label technologies “in demand.”

## What the MVP calls evidence

The analyzer checks exact, case-insensitive term aliases in:

1. A repository's description.
2. Its GitHub topics.
3. Up to 100 KB of its README text.

The repository is associated with a skill only when one of that skill's aliases is found in those text fields. Returned excerpts let a user inspect the match. The source order is descriptive metadata first, then topics, then README. Each matching repository contributes at most one excerpt per skill.

The endpoint assesses only skills recognized in the supplied role description. It checks at most eight recently updated repositories, excluding forks and archived repositories. It does not read code, inspect private repositories, verify authorship, infer proficiency, or understand semantic equivalents. Term matching can miss valid evidence, include irrelevant mentions, and miss negation or context. The evidence sample is intentionally small.

Language metadata is returned as context, never used to mark a skill as supported. A skill with no match is labelled “no public evidence found,” not “missing skill.” Both positive and negative outcomes are low confidence; lack of public evidence is especially inconclusive. The analyzer is not a candidate-ranking, hiring, or employability score.

## Research sources and limits

- [Stack Overflow Developer Survey 2025: technology](https://survey.stackoverflow.co/2025/technology/) reports survey respondents' technology usage and preferences. It helps orient a starter catalog, but is self-reported usage, not a representative census of job postings.
- [GitHub Octoverse 2024](https://github.blog/news-insights/octoverse/octoverse-2024/) describes GitHub ecosystem activity and trends. Activity does not prove that a technology is required by employers or that an individual has a skill.
- [U.S. Bureau of Labor Statistics: Software Developers](https://www.bls.gov/ooh/computer-and-information-technology/software-developers.htm) is broad United States occupational context, not a tool-specific or global vacancy analysis.

These sources do not establish Roadslug's product-market fit, the ranking of its catalog, or a gap in a specific labor market. Do not add numeric demand claims without collecting, dating, and citing directly relevant vacancy data.

## Challenge packs

The initial catalog includes Python, Django, TypeScript, React, Flutter, Swift, Kotlin, PostgreSQL, Redis, Celery, Docker, GitHub Actions, Playwright, AWS, Kubernetes, OpenTelemetry, SQL, REST APIs, CI/CD, Git, and testing. An entry contains a small title and an intended outcome, not a runnable integration or completed validator. Swift and Kotlin are optional native challenge tracks; neither is forced into the Django/Flutter runtime.

Future challenge execution must be isolated from the API and treat repositories as untrusted code. A useful validator should report exactly what it ran, its environment and limits, and a reproducible result. Never equate passing an automated check with broad expertise.

## Validation before stronger claims

- Interview developers across experience levels about whether role-specific evidence and a project challenge are more useful than a generic roadmap.
- Test if users can tell the difference between “no public evidence” and “does not know this skill.”
- Measure false positives and false negatives for the alias matcher against human-reviewed, public examples; expand the matcher only with documented evidence.
- Evaluate role-skill extraction against opt-in, reviewed role descriptions before presenting coverage as comprehensive.
- If adding market ranking, publish the underlying source, geography, date range, sampling method, and known selection bias.
