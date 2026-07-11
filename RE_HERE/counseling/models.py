from datetime import time

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q, F


class CounselorCategory(models.Model):
    """
    상담 전문 분야
    예: 트라우마 회복 / 불안·우울 / 대인관계 / 법률·지원기관 연계
    """

    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "상담 분야"
        verbose_name_plural = "상담 분야"

    def __str__(self):
        return self.name


class Counselor(models.Model):
    """
    상담사 프로필
    상담사는 회원 계정이 아니라 관리자가 등록하는 프로필 데이터로 관리
    """

    class CounselingMode(models.TextChoices):
        ONLINE = "online", "온라인"
        OFFLINE = "offline", "오프라인"
        BOTH = "both", "온라인/오프라인"

    category = models.ForeignKey(
        CounselorCategory,
        on_delete=models.PROTECT,
        related_name="counselors",
    )

    name = models.CharField(max_length=30)

    profile_image = models.ImageField(
        upload_to="counseling/counselors/",
        blank=True,
        null=True,
    )

    region = models.CharField(
        max_length=50,
        blank=True,
        help_text="예: 서울 마포구, 경기 성남시",
    )

    offline_location = models.CharField(
        max_length=100,
        blank=True,
        help_text="오프라인 상담 장소",
    )

    counseling_mode = models.CharField(
        max_length=20,
        choices=CounselingMode.choices,
        default=CounselingMode.BOTH,
    )

    short_intro = models.CharField(
        max_length=100,
        help_text="상담사 목록 카드에 보일 짧은 소개",
    )

    introduction = models.TextField(
        blank=True,
        help_text="상담사 상세 페이지에 보일 소개",
    )

    career = models.TextField(
        blank=True,
        help_text="경력, 자격, 전문 설명",
    )

    is_active = models.BooleanField(
        default=True,
        help_text="False면 사용자 화면에서 숨김",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "id"]
        verbose_name = "상담사"
        verbose_name_plural = "상담사"

    def __str__(self):
        return self.name

class CounselorFavorite(models.Model):
    """
    사용자의 상담사 찜 정보
    한 사용자는 같은 상담사를 한 번만 찜할 수 있음
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="counselor_favorites",
    )

    counselor = models.ForeignKey(
        Counselor,
        on_delete=models.CASCADE,
        related_name="favorites",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "상담사 찜"
        verbose_name_plural = "상담사 찜"

        constraints = [
            models.UniqueConstraint(
                fields=["user", "counselor"],
                name="unique_counselor_favorite_per_user",
            )
        ]

        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["counselor"]),
        ]

    def __str__(self):
        return f"{self.user} - {self.counselor.name}"

class CounselingReservation(models.Model):
    """
    사용자의 상담 신청 기록
    같은 상담사의 같은 시간대에는 하나의 예약만 가능
    """

    class ReservationStatus(models.TextChoices):
        PENDING = "pending", "신청 완료"
        CONFIRMED = "confirmed", "상담 확정"
        COMPLETED = "completed", "상담 완료"
        CANCELED = "canceled", "취소"

    class ReservationMode(models.TextChoices):
        ONLINE = "online", "온라인"
        OFFLINE = "offline", "오프라인"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="counseling_reservations",
    )

    counselor = models.ForeignKey(
        Counselor,
        on_delete=models.PROTECT,
        related_name="reservations",
    )

    applicant_name = models.CharField(max_length=30)
    applicant_phone = models.CharField(max_length=20)

    reservation_mode = models.CharField(
        max_length=20,
        choices=ReservationMode.choices,
        default=ReservationMode.ONLINE,
        help_text="사용자가 선택한 상담 방식",
    )

    start_at = models.DateTimeField(
        help_text="상담 시작 일시",
    )

    end_at = models.DateTimeField(
        help_text="상담 종료 일시",
    )

    message = models.TextField(
        blank=True,
        help_text="상담사에게 전달하고 싶은 말",
    )

    status = models.CharField(
        max_length=20,
        choices=ReservationStatus.choices,
        default=ReservationStatus.PENDING,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        """
        기본 상담 가능 시간 검증
        월~금 09:00~18:00 사이만 신청 가능하다고 가정
        """

        if self.start_at and self.end_at:
            if self.end_at <= self.start_at:
                raise ValidationError("상담 종료 시간은 시작 시간보다 늦어야 합니다.")

            # weekday(): 월요일=0, 일요일=6
            if self.start_at.weekday() >= 5:
                raise ValidationError("상담은 월요일부터 금요일까지만 신청할 수 있습니다.")

            if self.start_at.time() < time(9, 0) or self.end_at.time() > time(18, 0):
                raise ValidationError("상담은 09:00부터 18:00 사이에만 신청할 수 있습니다.")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "상담 신청"
        verbose_name_plural = "상담 신청"

        constraints = [
            models.UniqueConstraint(
                fields=["counselor", "start_at", "end_at"],
                condition=~Q(status="canceled"),
                name="unique_active_counseling_reservation",
            ),
            models.CheckConstraint(
                condition=Q(end_at__gt=F("start_at")),
                name="reservation_end_after_start",
            ),
        ]

        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["counselor", "start_at"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return f"{self.applicant_name} - {self.counselor.name} / {self.start_at:%Y-%m-%d %H:%M}"