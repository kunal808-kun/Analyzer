
from django.db import models


class AnalysisHistory(models.Model):

    STATUS_CHOICES = [
        ("Completed", "Completed"),
        ("Issues Found", "Issues Found"),
        ("Syntax Error", "Syntax Error"),
    ]

    language = models.CharField(max_length=50)
    source_code = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Completed"
    )
    total_issues = models.IntegerField(default=0)
    high_count = models.IntegerField(default=0)
    medium_count = models.IntegerField(default=0)
    low_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.language} Analysis - {self.created_at}"
