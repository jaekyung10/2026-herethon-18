from django.urls import path

from . import views


app_name = "routines"

urlpatterns = [
    # 오늘 루틴
    path(
        "",
        views.routine_today,
        name="routine_today",
    ),

    # 루틴 관리 목록
    path(
        "list/",
        views.routine_list,
        name="routine_list",
    ),

    # 루틴 생성
    path(
        "create/",
        views.routine_create,
        name="routine_create",
    ),

    # 루틴 수정
    path(
        "<int:routine_id>/update/",
        views.routine_update,
        name="routine_update",
    ),

    # 루틴 삭제
    path(
        "<int:routine_id>/delete/",
        views.routine_delete,
        name="routine_delete",
    ),

    # 감정 태깅
    path(
        "emotion/",
        views.emotion_tagging,
        name="emotion_tagging",
    ),

    # 감정 태깅 결과
    path("emotion/result/<int:emotion_tag_id>/",views.emotion_result,name="emotion_result",),
    path("<int:routine_id>/toggle/", views.routine_toggle, name="routine_toggle",),
    path("emotion/weekly/", views.weekly_bandage_collection, name="weekly_bandage_collection",),
    
    path("weekly-box/intro/", views.weekly_box_intro, name="weekly_box_intro"),
    path("weekly-box/loading/", views.weekly_box_loading, name="weekly_box_loading"),
    path("weekly-box/result/", views.weekly_box_result, name="weekly_box_result"),
]
