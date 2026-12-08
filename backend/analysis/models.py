from django.db import models


class AnalysisRun(models.Model):
    github_username = models.CharField(max_length=39)
    role_description = models.TextField()
    result = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.github_username} — {self.created_at:%Y-%m-%d}"
