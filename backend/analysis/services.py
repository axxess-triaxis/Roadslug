import base64
import json
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .catalog import CHALLENGES, SKILLS


class GitHubLookupError(Exception):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


def _get_json(url):
    request = Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "Roadslug-MVP",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        with urlopen(request, timeout=8) as response:
            if response.status != 200:
                raise GitHubLookupError("GitHub returned an unexpected response.", response.status)
            return json.loads(response.read(2_000_001))
    except HTTPError as error:
        if error.code == 404:
            raise GitHubLookupError("GitHub profile or repository was not found.", 404) from error
        if error.code == 403 and error.headers.get("X-RateLimit-Remaining") == "0":
            raise GitHubLookupError("GitHub's public API rate limit has been reached.", 429) from error
        raise GitHubLookupError(f"GitHub API request failed with status {error.code}.", error.code) from error
    except (URLError, TimeoutError, json.JSONDecodeError) as error:
        raise GitHubLookupError("Could not retrieve public GitHub data. Please try again.") from error


def _readme_text(repo):
    try:
        data = _get_json(repo["url"] + "/readme")
    except GitHubLookupError as error:
        if error.status == 404:
            return ""
        raise
    if data.get("encoding") != "base64" or not data.get("content"):
        return ""
    try:
        raw = base64.b64decode(data["content"], validate=False)
        return raw[:100_000].decode("utf-8", errors="replace")
    except (ValueError, KeyError):
        return ""


def fetch_public_profile(username):
    repos = _get_json(
        f"https://api.github.com/users/{username}/repos?sort=updated&per_page=8&type=public"
    )
    if not isinstance(repos, list):
        raise GitHubLookupError("GitHub returned an unexpected repository list.")
    profile = _get_json(f"https://api.github.com/users/{username}")
    selected = []
    for repo in repos[:8]:
        if repo.get("fork") or repo.get("archived"):
            continue
        selected.append(
            {
                "name": repo.get("name", ""),
                "description": repo.get("description") or "",
                "topics": repo.get("topics") or [],
                "language": repo.get("language"),
                "url": repo.get("html_url", ""),
                "readme": _readme_text(repo),
            }
        )
    return {
        "login": profile.get("login", username),
        "profile_url": profile.get("html_url", f"https://github.com/{username}"),
        "public_repos": profile.get("public_repos", 0),
        "repositories": selected,
    }


def _find_excerpt(text, terms):
    for term in sorted(terms, key=len, reverse=True):
        match = re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text, re.IGNORECASE)
        if match:
            start = max(0, match.start() - 65)
            end = min(len(text), match.end() + 85)
            return " ".join(text[start:end].split())
    return None


def assess_role(profile, role_description):
    role_text = role_description.casefold()
    assessments = []
    for skill in SKILLS:
        if not any(_find_excerpt(role_text, [term]) for term in skill["terms"]):
            continue
        evidence = []
        for repo in profile["repositories"]:
            sources = [
                ("description", repo["description"]),
                ("topics", " ".join(repo["topics"])),
                ("README", repo["readme"]),
            ]
            for source, text in sources:
                excerpt = _find_excerpt(text, skill["terms"])
                if excerpt:
                    evidence.append(
                        {
                            "repository": repo["name"],
                            "url": repo["url"],
                            "source": source,
                            "excerpt": excerpt,
                        }
                    )
                    break
        challenge = CHALLENGES.get(skill["name"])
        assessments.append(
            {
                "skill": skill["name"],
                "status": "evidence_found" if evidence else "no_public_evidence",
                "confidence": "low" if evidence else "very_low",
                "evidence": evidence[:3],
                "challenge": challenge,
            }
        )

    return {
        "profile": {
            "username": profile["login"],
            "url": profile["profile_url"],
            "public_repos": profile["public_repos"],
            "repositories_reviewed": len(profile["repositories"]),
            "languages_seen": sorted(
                {
                    repo["language"]
                    for repo in profile["repositories"]
                    if repo["language"]
                }
            ),
        },
        "role_skills_assessed": len(assessments),
        "evidence_found": sum(item["status"] == "evidence_found" for item in assessments),
        "assessments": assessments,
        "limitations": [
            "Only the eight most recently updated, non-fork, non-archived public repositories and their README/description/topic text were checked.",
            "Text matches are weak signals, not proof of authorship, proficiency, or current ability.",
            "No public text match means no evidence was found in this sample; it does not mean the developer lacks the skill.",
            "Language metadata is shown as context only and is never treated as skill evidence.",
            "Role skills are derived only from the role description you supplied; no job sites are scraped.",
        ],
    }
