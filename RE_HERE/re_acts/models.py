# react/models.py

from django.conf import settings
from django.db import models
from django.utils import timezone


class ReActActivity(models.Model):
    class Category(models.TextChoices):
        ENVIRONMENT = "environment", "환경과 산책"
        EMPATHY = "empathy", "공간과 예술"
        NEIGHBOR = "neighbor", "이웃과 온기"
        ANIMAL = "animal", "동물과 교감"

    title = models.CharField(max_length=100)
    category = models.CharField(
        max_length=30,
        choices=Category.choices,
    )

    image = models.ImageField(
        upload_to="react/activities/",
        blank=True,
        null=True,
    )

    recruit_start_date = models.DateField()
    recruit_end_date = models.DateField()

    activity_start_date = models.DateField()
    activity_end_date = models.DateField()

    capacity = models.PositiveIntegerField()

    content = models.TextField()

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["activity_start_date", "recruit_end_date"]

    def __str__(self):
        return self.title

    @property
    def applicant_count(self):
        return self.applications.filter(status=ReActApplication.Status.APPLIED).count()

    @property
    def remaining_count(self):
        return self.capacity - self.applicant_count

    @property
    def is_recruiting(self):
        today = timezone.now().date()
        return (
            self.is_active
            and self.recruit_start_date <= today <= self.recruit_end_date
            and self.remaining_count > 0
        )

class ReActApplication(models.Model):
    class Status(models.TextChoices):
        APPLIED = "applied", "신청 완료"
        APPROVED = "approved", "활동 승인"
        COMPLETED = "completed", "활동 완료"
        CANCELED = "canceled", "신청 취소"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="react_applications",
    )

    activity = models.ForeignKey(
        ReActActivity,
        on_delete=models.CASCADE,
        related_name="applications",
    )

    preferred_date = models.DateField()

    name = models.CharField(max_length=30)
    phone = models.CharField(max_length=20)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.APPLIED,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "activity"],
                name="unique_react_application_per_user_activity",
            )
        ]

    def __str__(self):
        return f"{self.user} - {self.activity.title}"
    
class ReActFavorite(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favorite_react_activities",
    )

    activity = models.ForeignKey(
        ReActActivity,
        on_delete=models.CASCADE,
        related_name="favorites",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["user", "activity"],
                name="unique_react_favorite_per_user_activity",
            )
        ]

        verbose_name = "연대활동 찜"
        verbose_name_plural = "연대활동 찜"

    def __str__(self):
        return f"{self.user} - {self.activity.title}"