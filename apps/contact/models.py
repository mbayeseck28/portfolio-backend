from django.db import models


class ContactMessage(models.Model):
    """Message du formulaire de contact — jamais lisible publiquement."""

    name = models.CharField(max_length=120)
    email = models.EmailField()
    subject = models.CharField(max_length=200, blank=True)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    read = models.BooleanField(default=False, db_index=True)
    notification_sent_at = models.DateTimeField(
        null=True, blank=True, db_index=True, editable=False
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} <{self.email}> — {self.subject or 'sans objet'}"
