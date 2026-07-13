from django.contrib import admin

from .models import (
    CounselorCategory,
    Counselor,
    CounselingReservation,
    CounselorFavorite,
)


@admin.register(CounselorCategory)
class CounselorCategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "order", "is_active")
    list_editable = ("order", "is_active")
    search_fields = ("name",)


@admin.register(Counselor)
class CounselorAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "category",
        "region",
        "counseling_mode",
        "is_active",
        "created_at",
    )
    list_filter = ("category", "counseling_mode", "is_active")
    search_fields = ("name", "region", "short_intro")
    list_editable = ("is_active",)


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
