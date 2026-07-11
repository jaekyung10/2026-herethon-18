from django.contrib import admin
from .models import ReActActivity, ReActApplication, ReActFavorite


@admin.register(ReActActivity)
class ReActActivityAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "category",
        "recruit_start_date",
        "recruit_end_date",
        "activity_start_date",
        "activity_end_date",
        "capacity",
        "is_active",
    )
    list_filter = ("category", "is_active")
    search_fields = ("title", "content")
    ordering = ("activity_start_date",)


@admin.register(ReActApplication)
class ReActApplicationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "activity",
        "preferred_date",
        "name",
        "phone",
        "status",
        "created_at",
    )
    list_filter = ("status", "preferred_date")
    search_fields = ("name", "phone", "activity__title")
    ordering = ("-created_at",)

@admin.register(ReActFavorite)
class ReActFavoriteAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "activity",
        "created_at",
    )

    list_filter = (
        "created_at",
    )

    search_fields = (
        "user__username",
        "activity__title",
    )