from django.contrib import admin

from .models import (
    CounselorCategory,
    Counselor,
    CounselingReservation,
    CounselorFavorite,
)


@admin.register(CounselorCategory)
class CounselorCategoryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "order",
        "is_active",
    )

    list_editable = (
        "order",
        "is_active",
    )

    search_fields = (
        "name",
    )


@admin.register(Counselor)
class CounselorAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "category",
        "affiliation",
        "region",
        "counseling_mode",
        "is_active",
        "created_at",
    )

    list_filter = (
        "category",
        "counseling_mode",
        "is_active",
    )

    search_fields = (
        "name",
        "affiliation",
        "region",
        "short_intro",
        "career",
        "qualifications",
    )

    list_editable = (
        "is_active",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "기본 정보",
            {
                "fields": (
                    "category",
                    "name",
                    "profile_image",
                    "region",
                    "offline_location",
                    "counseling_mode",
                ),
            },
        ),
        (
            "상세 프로필",
            {
                "fields": (
                    "short_intro",
                    "affiliation",
                    "career",
                    "qualifications",
                    "introduction",
                ),
            },
        ),
        (
            "운영 설정",
            {
                "fields": (
                    "is_active",
                    "created_at",
                    "updated_at",
                ),
            },
        ),
    )


@admin.register(CounselingReservation)
class CounselingReservationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "applicant_name",
        "applicant_phone",
        "counselor",
        "reservation_mode",
        "start_at",
        "end_at",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
        "reservation_mode",
        "counselor",
        "created_at",
    )

    search_fields = (
        "applicant_name",
        "applicant_phone",
        "counselor__name",
    )


@admin.register(CounselorFavorite)
class CounselorFavoriteAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "counselor",
        "created_at",
    )

    list_filter = (
        "counselor",
        "created_at",
    )

    search_fields = (
        "user__username",
        "counselor__name",
    )

    ordering = (
        "-created_at",
    )