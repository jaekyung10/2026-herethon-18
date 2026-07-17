from django.contrib import admin
from .models import (RoutineRecord, Routine, Emotion, Bandage, EmotionTag, WeeklyBox, RoutineTemplate)


class RoutineRecordInline(admin.TabularInline):
    """루틴 상세 페이지에서 최근 기록을 함께 확인하기 위한 인라인"""
    model = RoutineRecord
    extra = 0
    fields = ("date", "is_completed", "completed_at")
    readonly_fields = ("completed_at",)
    ordering = ("-date",)


@admin.register(Routine)
class RoutineAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "title",
        "start_time",
        "order",
        "is_active",
        "ended_on",
        "end_time",
        "created_at", 
    )
    list_filter = (
        "is_active",
        "start_time",
    )
    search_fields = (
        "title",
        "user__username",
    )
    list_select_related = ("user",)
    list_editable = (
        "order",
        "is_active",
    )
    ordering = ("user", "start_time")
    inlines = [RoutineRecordInline] 

@admin.register(RoutineRecord)
class RoutineRecordAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "routine",
        "get_user",
        "date",
        "is_completed",
        "completed_at",
    )
    list_filter = (
        "is_completed",
        "date",
    )
    search_fields = (
        "routine__title",
        "routine__user__username",
    )
    list_select_related = ("routine", "routine__user")
    ordering = ("-date",)
    date_hierarchy = "date"
 
    @admin.display(description="사용자")
    def get_user(self, obj):
        return obj.routine.user
 
 
@admin.register(Emotion)
class EmotionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "code",
        "color",
        "order",
        "is_active",
    )
    list_filter = ("is_active",)
    search_fields = (
        "name",
        "code",
    )
    list_editable = (
        "order",
        "is_active",
    )
    ordering = ("order", "id")


@admin.register(Bandage)
class BandageAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "combination_key",
        "has_image",
        "is_active",
    )
    list_filter = ("is_active",)
    search_fields = (
        "name",
        "combination_key",
    )
    ordering = ("name",)

    @admin.display(
        boolean=True,
        description="이미지 등록 여부",
    )
    def has_image(self, obj):
        return bool(obj.image)
 
 
@admin.register(EmotionTag)
class EmotionTagAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "date",
        "bandage",
        "created_at",
    )
    list_filter = (
        "date",
        "bandage",
    )
    search_fields = (
        "user__username",
        "bandage__name",
    )
    list_select_related = ("user", "bandage")
    filter_horizontal = ("emotions",)
    ordering = ("-date",)
    date_hierarchy = "date"


@admin.register(WeeklyBox)
class WeeklyBoxAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "week_start",
        "color_code",
        "created_at",
    )
    list_filter = (
        "week_start",
    )
    search_fields = (
        "user__username",
    )
    list_select_related = ("user",)
    ordering = ("-week_start",)

@admin.register(RoutineTemplate)
class RoutineTemplateAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "mind_type",
        "title",
        "start_time",
        "order",
        "is_active",
    )
    list_filter = (
        "mind_type",
        "is_active",
    )
    search_fields = (
        "title",
    )
    list_editable = (
        "order",
        "is_active",
    )
    ordering = ("mind_type", "order")


