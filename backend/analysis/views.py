import json
import re

from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from .catalog import CHALLENGES
from .models import AnalysisRun
from .services import GitHubLookupError, assess_role, fetch_public_profile


USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")


@require_GET
def health(request):
    return JsonResponse({"status": "ok"})


@require_GET
def challenges(request):
    return JsonResponse(
        {
            "challenges": [
                {"skill": skill, **challenge}
                for skill, challenge in CHALLENGES.items()
            ]
        }
    )


@require_POST
def analyze(request):
    if len(request.body) > 16_384:
        return JsonResponse({"error": "Request body must not exceed 16 KB."}, status=413)
    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Request body must be valid JSON."}, status=400)
    if not isinstance(payload, dict):
        return JsonResponse({"error": "Request body must be a JSON object."}, status=400)

    username = payload.get("github_username")
    role_description = payload.get("role_description")
    if not isinstance(username, str) or not USERNAME_PATTERN.fullmatch(username):
        return JsonResponse({"error": "Enter a valid public GitHub username."}, status=400)
    if not isinstance(role_description, str) or not 30 <= len(role_description.strip()) <= 6000:
        return JsonResponse(
            {"error": "Role description must be between 30 and 6,000 characters."},
            status=400,
        )

    try:
        profile = fetch_public_profile(username)
        result = assess_role(profile, role_description.strip())
    except GitHubLookupError as error:
        status = error.status if error.status in {404, 429} else 502
        return JsonResponse({"error": str(error)}, status=status)

    run = AnalysisRun.objects.create(
        github_username=profile["login"],
        role_description=role_description.strip(),
        result=result,
    )
    result["analysis_id"] = run.pk
    return JsonResponse(result)
