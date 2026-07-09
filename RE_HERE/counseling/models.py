from django.conf import settings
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
    상담사는 회원 계정이 아니라, 관리자가 등록하는 프로필 데이터라고 가정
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
        upload_to="counselors/",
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
        ordering = ["name", "id"]  # 기본 정렬: 이름순
        verbose_name = "상담사"
        verbose_name_plural = "상담사"

    def __str__(self):
        return self.name


class CounselingSlot(models.Model):
    """
    상담사별 상담 가능 시간
    가장 빠른 상담 가능순 정렬과 중복 예약 방지의 핵심
    """

    class SlotStatus(models.TextChoices):
        AVAILABLE = "available", "예약 가능"
        RESERVED = "reserved", "예약 완료"
        BLOCKED = "blocked", "상담 불가"

    counselor = models.ForeignKey(
        Counselor,
        on_delete=models.CASCADE,
        related_name="slots",
    )

    start_at = models.DateTimeField()
    end_at = models.DateTimeField()

    status = models.CharField(
        max_length=20,
        choices=SlotStatus.choices,
        default=SlotStatus.AVAILABLE,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["start_at"]
        verbose_name = "상담 가능 시간"
        verbose_name_plural = "상담 가능 시간"

        constraints = [
            models.UniqueConstraint(
                fields=["counselor", "start_at", "end_at"],
                name="unique_counselor_slot",
            ),
            models.CheckConstraint(
                condition=Q(end_at__gt=F("start_at")),
                name="slot_end_after_start",
            ),
        ]

        indexes = [
            models.Index(fields=["status", "start_at"]),
            models.Index(fields=["counselor", "start_at"]),
        ]

    def __str__(self):
        return f"{self.counselor.name} / {self.start_at:%Y-%m-%d %H:%M}"


class CounselingReservation(models.Model):
    """
    사용자의 상담 신청 기록
    OneToOneField를 사용해서 하나의 상담 시간에는 하나의 신청만 가능하게 함
    """

    class ReservationStatus(models.TextChoices):
        PENDING = "pending", "신청 완료"
        CONFIRMED = "confirmed", "상담 확정"
        COMPLETED = "completed", "상담 완료"
        CANCELED = "canceled", "취소"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="counseling_reservations",
    )

    slot = models.OneToOneField(
        CounselingSlot,
        on_delete=models.PROTECT,
        related_name="reservation",
    )

    applicant_name = models.CharField(max_length=30)
    applicant_phone = models.CharField(max_length=20)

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

    @property
    def counselor(self):
        return self.slot.counselor

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "상담 신청"
        verbose_name_plural = "상담 신청"

        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return f"{self.applicant_name} - {self.slot.counselor.name}"


class CounselorBookmark(models.Model):
    """
    사용자가 찜한 상담사
    마이페이지 찜 목록, 인기순 계산에 활용 가능
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="counselor_bookmarks",
    )

    counselor = models.ForeignKey(
        Counselor,
        on_delete=models.CASCADE,
        related_name="bookmarks",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "찜한 상담사"
        verbose_name_plural = "찜한 상담사"

        constraints = [
            models.UniqueConstraint(
                fields=["user", "counselor"],
                name="unique_user_counselor_bookmark",
            )
        ]

    def __str__(self):
        return f"{self.user} -> {self.counselor.name}"