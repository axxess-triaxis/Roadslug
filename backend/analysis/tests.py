import base64
import json
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse

from roadslug.settings import postgres_database_config
from .services import assess_role, fetch_public_profile


class DatabaseConfigurationTests(TestCase):
    def test_postgres_ssl_options_are_passed_to_psycopg(self):
        config = postgres_database_config(
            "postgresql://roadslug:password@db.example/app"
            "?sslmode=verify-full&sslrootcert=%2Frun%2Fsecrets%2Fca.pem"
        )

        self.assertEqual(
            config["OPTIONS"],
            {
                "sslmode": "verify-full",
                "sslrootcert": "/run/secrets/ca.pem",
            },
        )

    def test_rejects_ambiguous_or_unknown_ssl_options(self):
        with self.assertRaisesMessage(ValueError, "must be specified once"):
            postgres_database_config(
                "postgresql://db.example/app?sslmode=verify-full&sslmode=disable"
            )
        with self.assertRaisesMessage(ValueError, "Unsupported PostgreSQL SSL option"):
            postgres_database_config("postgresql://db.example/app?sslverify=true")

    def test_android_emulator_is_allowed_by_default(self):
        from django.conf import settings

        self.assertIn("10.0.2.2", settings.ALLOWED_HOSTS)


class AnalyzeEndpointTests(TestCase):
    def test_rejects_bad_json_and_invalid_fields_without_github_request(self):
        with patch("analysis.views.fetch_public_profile") as fetch:
            response = self.client.post(
                reverse("analyze"), data="{", content_type="application/json"
            )
            self.assertEqual(response.status_code, 400)
            response = self.client.post(
                reverse("analyze"),
                data=json.dumps(
                    {"github_username": "not a username", "role_description": "x" * 40}
                ),
                content_type="application/json",
            )
            self.assertEqual(response.status_code, 400)
            fetch.assert_not_called()

    def test_rejects_oversized_request_body(self):
        response = self.client.post(
            reverse("analyze"),
            data=" " * 16_385,
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 413)

    @patch("analysis.views.fetch_public_profile")
    def test_persists_result_and_returns_analysis_id(self, fetch):
        fetch.return_value = {
            "login": "octocat",
            "profile_url": "https://github.com/octocat",
            "public_repos": 1,
            "repositories": [
                {
                    "name": "sample",
                    "description": "A Django REST API",
                    "topics": [],
                    "language": "Python",
                    "url": "https://github.com/octocat/sample",
                    "readme": "",
                }
            ],
        }
        response = self.client.post(
            reverse("analyze"),
            data=json.dumps(
                {
                    "github_username": "octocat",
                    "role_description": (
                        "Seeking a Django developer to build and test a REST API "
                        "backed by PostgreSQL."
                    ),
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertGreater(body["analysis_id"], 0)
        self.assertEqual(body["role_skills_assessed"], 3)
        django = next(item for item in body["assessments"] if item["skill"] == "Django")
        self.assertEqual(django["status"], "evidence_found")
        self.assertEqual(django["confidence"], "low")

    @patch("analysis.views.fetch_public_profile")
    def test_github_not_found_is_returned_as_not_found(self, fetch):
        from .services import GitHubLookupError

        fetch.side_effect = GitHubLookupError("GitHub profile or repository was not found.", 404)
        response = self.client.post(
            reverse("analyze"),
            data=json.dumps(
                {"github_username": "octocat", "role_description": "x" * 30}
            ),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)


class AssessmentTests(TestCase):
    @patch("analysis.services._get_json")
    def test_profile_fetch_ignores_forks_and_archives(self, get_json):
        repository = {
            "name": "sample",
            "description": "A Python sample",
            "topics": ["python"],
            "language": "Python",
            "url": "https://api.github.com/repos/dev/sample",
            "html_url": "https://github.com/dev/sample",
            "fork": False,
            "archived": False,
        }
        get_json.side_effect = [
            [
                repository,
                {**repository, "name": "fork", "fork": True},
                {**repository, "name": "archive", "archived": True},
            ],
            {
                "login": "dev",
                "html_url": "https://github.com/dev",
                "public_repos": 3,
            },
            {
                "encoding": "base64",
                "content": base64.b64encode(b"Python example").decode(),
            },
        ]

        profile = fetch_public_profile("dev")

        self.assertEqual(len(profile["repositories"]), 1)
        self.assertEqual(profile["repositories"][0]["readme"], "Python example")
        self.assertEqual(get_json.call_count, 3)

    def test_language_metadata_is_not_used_as_evidence(self):
        profile = {
            "login": "dev",
            "profile_url": "https://github.com/dev",
            "public_repos": 1,
            "repositories": [
                {
                    "name": "sample",
                    "description": "A small project",
                    "topics": [],
                    "language": "Django",
                    "url": "https://github.com/dev/sample",
                    "readme": "",
                }
            ],
        }
        result = assess_role(profile, "We need an experienced Django developer for our team.")
        self.assertEqual(result["assessments"][0]["status"], "no_public_evidence")
        self.assertEqual(result["profile"]["languages_seen"], ["Django"])

    def test_plural_rest_api_role_requirement_is_assessed(self):
        profile = {
            "login": "dev",
            "profile_url": "https://github.com/dev",
            "public_repos": 0,
            "repositories": [],
        }

        result = assess_role(profile, "Seeking a developer to build REST APIs.")

        self.assertEqual(result["role_skills_assessed"], 1)
        self.assertEqual(result["assessments"][0]["skill"], "REST APIs")

    def test_challenge_catalog_includes_native_and_general_tracks(self):
        response = self.client.get(reverse("challenges"))
        self.assertEqual(response.status_code, 200)
        skills = {item["skill"] for item in response.json()["challenges"]}
        self.assertGreaterEqual(len(skills), 20)
        self.assertTrue({"Kotlin", "Swift", "Flutter", "Django"} <= skills)
