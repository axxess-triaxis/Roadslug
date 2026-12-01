"""The skill catalog: every skill id Roadslug can detect, and how.

Role profiles may only reference ids defined here, so a typo in a role file
fails loudly instead of silently reporting a gap.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Category = Literal["language", "backend-framework", "frontend-framework", "practice", "platform"]


@dataclass(frozen=True)
class Skill:
    id: str
    name: str
    category: Category
    # Language skills: file extensions and GitHub linguist names.
    extensions: tuple[str, ...] = ()
    linguist: tuple[str, ...] = ()
    # Dependency names that show this skill directly (any ecosystem).
    packages: tuple[str, ...] = ()
    # Dependency names from which this skill is only *inferred*.
    inferred_from_packages: tuple[str, ...] = ()
    # Ecosystem hint used to fill project templates.
    ecosystem: dict[str, str] = field(default_factory=dict)


def _lang(id: str, name: str, ext: tuple[str, ...], linguist: tuple[str, ...], **eco: str) -> Skill:
    return Skill(id, name, "language", extensions=ext, linguist=linguist, ecosystem=eco)


SKILLS: dict[str, Skill] = {
    s.id: s
    for s in [
        # --- languages -------------------------------------------------------------
        _lang("python", "Python", (".py",), ("Python",), manifest="pyproject.toml", test="pytest"),
        _lang(
            "typescript",
            "TypeScript",
            (".ts", ".tsx"),
            ("TypeScript",),
            manifest="package.json + tsconfig.json",
            test="vitest",
        ),
        _lang(
            "javascript",
            "JavaScript",
            (".js", ".jsx", ".mjs", ".cjs"),
            ("JavaScript",),
            manifest="package.json",
            test="vitest or jest",
        ),
        _lang("go", "Go", (".go",), ("Go",), manifest="go.mod", test="go test"),
        _lang("rust", "Rust", (".rs",), ("Rust",), manifest="Cargo.toml", test="cargo test"),
        _lang("csharp", "C#", (".cs",), ("C#",), manifest="*.csproj", test="xunit"),
        _lang(
            "java", "Java", (".java",), ("Java",), manifest="pom.xml or build.gradle", test="JUnit"
        ),
        _lang("ruby", "Ruby", (".rb",), ("Ruby",), manifest="Gemfile", test="rspec"),
        _lang("html", "HTML", (".html", ".htm"), ("HTML",)),
        _lang("css", "CSS", (".css", ".scss", ".sass"), ("CSS", "SCSS", "Sass")),
        _lang("shell", "Shell scripting", (".sh", ".bash"), ("Shell",)),
        # --- backend frameworks ----------------------------------------------------
        Skill(
            "fastapi",
            "FastAPI",
            "backend-framework",
            packages=("fastapi",),
            ecosystem={"lang": "Python", "test": "pytest + httpx TestClient"},
        ),
        Skill(
            "django",
            "Django",
            "backend-framework",
            packages=("django",),
            ecosystem={"lang": "Python", "test": "pytest-django"},
        ),
        Skill(
            "flask",
            "Flask",
            "backend-framework",
            packages=("flask",),
            ecosystem={"lang": "Python", "test": "pytest"},
        ),
        Skill(
            "express",
            "Express",
            "backend-framework",
            packages=("express",),
            ecosystem={"lang": "TypeScript", "test": "vitest + supertest"},
        ),
        Skill(
            "nestjs",
            "NestJS",
            "backend-framework",
            packages=("@nestjs/core",),
            ecosystem={"lang": "TypeScript", "test": "jest"},
        ),
        Skill(
            "gin",
            "Gin",
            "backend-framework",
            packages=("github.com/gin-gonic/gin",),
            ecosystem={"lang": "Go", "test": "go test + httptest"},
        ),
        Skill(
            "aspnet-core",
            "ASP.NET Core",
            "backend-framework",
            packages=("Microsoft.NET.Sdk.Web", "Microsoft.AspNetCore.App"),
            ecosystem={"lang": "C#", "test": "xunit + WebApplicationFactory"},
        ),
        Skill(
            "axum",
            "Axum",
            "backend-framework",
            packages=("axum",),
            ecosystem={"lang": "Rust", "test": "cargo test + tower::ServiceExt"},
        ),
        # --- frontend frameworks ---------------------------------------------------
        Skill(
            "react",
            "React",
            "frontend-framework",
            packages=("react",),
            ecosystem={"test": "vitest + Testing Library"},
        ),
        Skill(
            "nextjs",
            "Next.js",
            "frontend-framework",
            packages=("next",),
            ecosystem={"test": "vitest + Playwright"},
        ),
        Skill(
            "vue",
            "Vue",
            "frontend-framework",
            packages=("vue",),
            ecosystem={"test": "vitest + Vue Test Utils"},
        ),
        Skill(
            "svelte",
            "Svelte",
            "frontend-framework",
            packages=("svelte",),
            ecosystem={"test": "vitest + Testing Library"},
        ),
        # --- platform / data -------------------------------------------------------
        Skill(
            "rest-api",
            "REST API design",
            "platform",
            inferred_from_packages=(
                "fastapi",
                "django",
                "djangorestframework",
                "flask",
                "express",
                "@nestjs/core",
                "github.com/gin-gonic/gin",
                "github.com/labstack/echo/v4",
                "Microsoft.NET.Sdk.Web",
                "axum",
                "actix-web",
                "fastify",
                "hono",
            ),
        ),
        Skill(
            "sql-databases",
            "SQL databases",
            "platform",
            inferred_from_packages=(
                "sqlalchemy",
                "psycopg",
                "psycopg2",
                "psycopg2-binary",
                "asyncpg",
                "alembic",
                "pg",
                "mysql2",
                "prisma",
                "@prisma/client",
                "drizzle-orm",
                "knex",
                "typeorm",
                "gorm.io/gorm",
                "github.com/jackc/pgx/v5",
                "sqlx",
                "diesel",
                "Microsoft.EntityFrameworkCore",
                "Dapper",
            ),
        ),
        Skill(
            "graphql",
            "GraphQL",
            "platform",
            packages=(
                "graphql",
                "@apollo/server",
                "strawberry-graphql",
                "graphene",
                "github.com/99designs/gqlgen",
                "async-graphql",
            ),
        ),
        Skill("containers", "Containers (Docker)", "platform"),
        Skill("terraform", "Infrastructure as code (Terraform)", "platform"),
        # --- practices -------------------------------------------------------------
        Skill(
            "testing",
            "Automated tests",
            "practice",
            inferred_from_packages=(
                "pytest",
                "jest",
                "vitest",
                "mocha",
                "xunit",
                "nunit",
                "MSTest.TestFramework",
                "rspec",
            ),
        ),
        Skill(
            "e2e-testing",
            "End-to-end tests",
            "practice",
            packages=("@playwright/test", "playwright", "cypress", "pytest-playwright"),
        ),
        Skill("ci", "Continuous integration", "practice"),
        Skill("documentation", "Documentation", "practice"),
        Skill("license", "Open-source licensing", "practice"),
        Skill(
            "static-typing",
            "Static type checking",
            "practice",
            packages=("mypy", "pyright", "typescript"),
        ),
        Skill(
            "linting",
            "Linting and formatting",
            "practice",
            packages=("ruff", "flake8", "pylint", "black", "eslint", "@biomejs/biome", "prettier"),
        ),
        Skill("dependency-automation", "Dependency update automation", "practice"),
    ]
}


def get(skill_id: str) -> Skill:
    try:
        return SKILLS[skill_id]
    except KeyError:
        known = ", ".join(sorted(SKILLS))
        raise KeyError(f"unknown skill id {skill_id!r}; known: {known}") from None
