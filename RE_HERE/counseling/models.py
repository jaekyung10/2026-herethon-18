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
        verbose_name="상담 분야",
    )

    name = models.CharField(
        max_length=30,
        verbose_name="이름",
    )

    profile_image = models.ImageField(
        upload_to="counseling/counselors/",
        blank=True,
        null=True,
        verbose_name="프로필 이미지",
    )

    region = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="지역",
        help_text="예: 서울 마포구, 경기 성남시",
    )

    offline_location = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="오프라인 상담 장소",
        help_text="오프라인 상담을 진행하는 장소",
    )

    counseling_mode = models.CharField(
        max_length=20,
        choices=CounselingMode.choices,
        default=CounselingMode.BOTH,
        verbose_name="상담 방식",
    )

    short_intro = models.CharField(
        max_length=100,
        verbose_name="한 줄 소개",
        help_text="상담사 목록 및 상세 화면 상단에 보일 짧은 소개",
    )

    # 새로 추가
    affiliation = models.CharField(
        max_length=100,
        blank=True,
        default="",
        verbose_name="소속",
        help_text="예: 현 서울 마음회복상담센터 소속",
    )

    career = models.TextField(
        blank=True,
        verbose_name="경력",
        help_text="상담사의 주요 경력을 입력해주세요.",
    )

    # 새로 추가
    qualifications = models.TextField(
        blank=True,
        default="",
        verbose_name="자격",
        help_text="보유 학력 및 자격을 한 줄씩 입력해주세요.",
    )

    introduction = models.TextField(
        blank=True,
        verbose_name="상담사 소개",
        help_text="상담사 상세 페이지에 보일 소개",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="활성화 여부",
        help_text="체크를 해제하면 사용자 화면에서 숨겨집니다.",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="등록 일시",
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="수정 일시",
    )

    class Meta:
        ordering = ["name", "id"]
        verbose_name = "상담사"
        verbose_name_plural = "상담사"

    def __str__(self):
        return self.name
    

# 상담사 신고 기능    
class CounselorReport(models.Model):
    """
    일반 사용자가 상담사 프로필을 신고한 기록.

    신고 접수 시 상담사를 바로 비공개 처리하지 않고,
    관리자 확인 후 Counselor.is_active를 변경한다.
    """

    class ReportReason(models.TextChoices):
        INCORRECT_INFO = (
            "incorrect_info",
            "프로필 정보가 사실과 달라요",
        )
        INAPPROPRIATE_CONTENT = (
            "inappropriate_content",
            "부적절한 내용이 포함되어 있어요",
        )
        UNTRUSTWORTHY = (
            "untrustworthy",
            "신뢰하기 어려운 상담사예요",
        )
        OTHER = (
            "other",
            "기타",
        )

    class ReportStatus(models.TextChoices):
        PENDING = "pending", "처리 대기"
        RESOLVED = "resolved", "조치 완료"
        DISMISSED = "dismissed", "신고 반려"

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="submitted_counselor_reports",
        verbose_name="신고자",
    )

    counselor = models.ForeignKey(
        Counselor,
        on_delete=models.PROTECT,
        related_name="reports",
        verbose_name="신고 대상 상담사",
    )

    reason = models.CharField(
        max_length=30,
        choices=ReportReason.choices,
        verbose_name="신고 사유",
    )

    detail = models.TextField(
        blank=True,
        max_length=1000,
        verbose_name="상세 신고 내용",
    )

    status = models.CharField(
        max_length=20,
        choices=ReportStatus.choices,
        default=ReportStatus.PENDING,
        verbose_name="처리 상태",
    )

    # 아래 필드들은 이후 관리자 대시보드에서 사용
    admin_note = models.TextField(
        blank=True,
        verbose_name="관리자 처리 메모",
    )

    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="processed_counselor_reports",
        verbose_name="처리 관리자",
    )

    processed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="처리 일시",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="신고 접수 일시",
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="수정 일시",
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "상담사 신고"
        verbose_name_plural = "상담사 신고"

        constraints = [
            # 같은 사용자가 같은 상담사에 대해
            # 처리 대기 신고를 여러 개 만들지 못하게 함
            models.UniqueConstraint(
                fields=["reporter", "counselor"],
                condition=Q(status="pending"),
                name="unique_pending_report_per_user_counselor",
            ),
        ]

        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["counselor", "status"]),
        ]

    def __str__(self):
        return (
            f"{self.counselor.name} 상담사 신고 "
            f"- {self.get_status_display()}"
        )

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