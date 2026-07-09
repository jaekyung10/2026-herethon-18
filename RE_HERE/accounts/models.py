from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile"
    )

    status_answer_1 = models.CharField(max_length=50, blank=True)
    status_answer_2 = models.CharField(max_length=50, blank=True)
    status_answer_3 = models.CharField(max_length=50, blank=True)

    is_onboarding_completed = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)