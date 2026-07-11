from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Routine(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,related_name="routines",)
    title = models.CharField(max_length=100, verbose_name="루틴명",)
    start_time = models.TimeField(verbose_name="시작 시간",)
    order = models.PositiveIntegerField(default=0, verbose_name="정렬 순서",)
    is_active = models.BooleanField(default=True,verbose_name="사용 여부",)
    created_at = models.DateTimeField(auto_now_add=True,)
    updated_at = models.DateTimeField(auto_now=True,)

    class Meta:
        ordering = ["start_time"]

    def __str__(self):
        return f"{self.user.username} - {self.title}"


class RoutineRecord(models.Model):
    routine = models.ForeignKey(
        Routine,
        on_delete=models.CASCADE,
        related_name="records",
    )
    date = models.DateField()
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["routine", "date"],
                name="unique_routine_record_per_date",
            )
        ]