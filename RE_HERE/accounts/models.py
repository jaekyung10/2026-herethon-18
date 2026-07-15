from django.db import models
from django.contrib.auth.models import User
from routines.models import MIND_TYPE_CHOICES



class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    phone_number = models.CharField(max_length=11, unique=True, null=True,blank=True,)

    question1 = models.PositiveSmallIntegerField(null=True, blank=True)
    question2 = models.PositiveSmallIntegerField(null=True, blank=True)
    question3 = models.PositiveSmallIntegerField(null=True, blank=True)

    is_onboarding_completed = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    mind_type = models.CharField(
        max_length=10,
        choices=MIND_TYPE_CHOICES,
        blank=True,
        default="",
        verbose_name="마음 유형",
    )
