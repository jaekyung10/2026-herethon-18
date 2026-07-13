from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    phone_number = models.CharField(max_length=11, unique=True, null=True,blank=True,)

    question1 = models.PositiveSmallIntegerField(null=True, blank=True)
    question2 = models.PositiveSmallIntegerField(null=True, blank=True)
    question3 = models.PositiveSmallIntegerField(null=True, blank=True)

    is_onboarding_completed = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)