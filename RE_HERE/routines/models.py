from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


MIND_TYPE_CHOICES = [
    ("green", "초록빛"),
    ("sky", "하늘빛"),
    ("wind", "바람빛"),
    ("sun", "햇살빛"),
]


class RoutineTemplate(models.Model):
    """
    마음 유형(mind_type)별 기본(고정) 루틴.
    온보딩 완료 시 유저의 mind_type에 맞는 템플릿을 그대로 복사해서
    Routine을 만들어준다. admin에서 자유롭게 추가/수정 가능.
    """
    mind_type = models.CharField(
        max_length=10,
        choices=MIND_TYPE_CHOICES,
        verbose_name="마음 유형",
    )
    title = models.CharField(
        max_length=100,
        verbose_name="루틴명",
    )
    start_time = models.TimeField(
        verbose_name="시작 시간",
    )
    end_time = models.TimeField(
        null=True,
        blank=True,
        verbose_name="종료 시간",
    )

    order = models.PositiveIntegerField(
        default=0,
        verbose_name="정렬 순서",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="사용 여부",
    )


    class Meta:
        ordering = ["mind_type", "order"]

    def __str__(self):
        return f"[{self.get_mind_type_display()}] {self.title}"


class Routine(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="routines",
    )
    title = models.CharField(
        max_length=100,
        verbose_name="루틴명",
    )
    start_time = models.TimeField(
        verbose_name="시작 시간",
    )
    end_time = models.TimeField(
        null=True,
        blank=True,
        verbose_name="종료 시간",
    )

    order = models.PositiveIntegerField(
        default=0,
        verbose_name="정렬 순서",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="사용 여부",
    )

    # 이 날짜부터 루틴 적용에서 제외
    ended_on = models.DateField(
        null=True,
        blank=True,
        verbose_name="루틴 종료일",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        auto_now=True,
    )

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

class Emotion(models.Model):
    name = models.CharField(
        max_length=30,
        verbose_name="감정 이름",
    )
    code = models.SlugField(
        max_length=30,
        unique=True,
        verbose_name="감정 코드",
    )
    color = models.CharField(
        max_length=20,
        default="#D9D9D9",
        verbose_name="색상",
    )

    color_name = models.CharField(
        max_length=20,
        blank=True,
        default="",
        verbose_name="색상 이름",
    )

    order = models.PositiveIntegerField(
        default=0,
        verbose_name="정렬 순서",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="사용 여부",
    )

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.name


class Bandage(models.Model):
    name = models.CharField(
        max_length=100,
        verbose_name="반창고 이름",
    )
    description = models.TextField(
        verbose_name="반창고 설명",
    )
    combination_key = models.CharField(
        max_length=255,
        unique=True,
        verbose_name="감정 조합 키",
    )

    image = models.ImageField(
        upload_to="bandages/",
        null=True,
        blank=True,
        verbose_name="반창고 이미지",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="사용 여부",
    )

    is_weekly_special = models.BooleanField(
    default=False,
    verbose_name="주간 특별 반창고 여부",
    )
    weekly_trigger_emotion = models.ForeignKey(
        Emotion,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="weekly_special_bandages",
        verbose_name="트리거 감정 (이 감정이 이번 주 1위면 이 반창고로 대체)",
    )
    def __str__(self):
        return self.name


class EmotionTag(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="emotion_tags",
    )
    date = models.DateField()

    emotions = models.ManyToManyField(
        Emotion,
        related_name="emotion_tags",
    )

    bandage = models.ForeignKey(
        Bandage,
        on_delete=models.PROTECT,
        related_name="emotion_tags",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "date"],
                name="unique_emotion_tag_per_user_date",
            )
        ]

    def __str__(self):
        return f"{self.user.username} - {self.date}"
    
# Box 모델은 아직 만들지 않음 (색상 로직 미정)
# 대신 WeeklyBox만 만들어서 "이번 주 상자를 이미 열었는지" 기록만 남긴다.

class WeeklyBox(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="weekly_boxes",
    )
    week_start = models.DateField(verbose_name="주 시작일(월요일)")

    color_code = models.CharField(
        max_length=20,
        blank=True,
        default="",
        verbose_name="상자 색 (hex 코드)",
    )
    
    color_name = models.CharField(
        max_length=30,
        blank=True,
        default="",
        verbose_name="상자 색 이름",
    )


    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "week_start"],
                name="unique_weekly_box_per_user_week",
            )
        ]

    def __str__(self):
        return f"{self.user.username} - {self.week_start}"