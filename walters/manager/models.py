from django.db import models


class AnalyticsSnapshot(models.Model):
    period = models.CharField(max_length=20)
    payload = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Analytics snapshot ({self.period}) #{self.id}"
