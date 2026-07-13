from datetime import time, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from routines.models import (
    Bandage,
    EmotionTag,
    Routine,
    RoutineRecord,
)

from .services import (
    calculate_streak_days,
    get_dashboard_context,
    get_today_routine_summary,
    get_weekly_bandages,
)


class DashboardTests(TestCase):
    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            username="dashboard_test_user",
            password="test-password-1234",
        )

        self.today = timezone.localdate()
        self.yesterday = (
            self.today - timedelta(days=1)
        )

        self.routine = Routine.objects.create(
            user=self.user,
            title="테스트 산책",
            start_time=time(9, 0),
        )

        # 어제도 적용되던 루틴으로 만들기
        Routine.objects.filter(
            id=self.routine.id,
        ).update(
            created_at=(
                timezone.now()
                - timedelta(days=2)
            )
        )

        self.routine.refresh_from_db()

        self.client.force_login(self.user)

    def test_dashboard_view_uses_expected_template(self):
        """
        로그인 사용자가 대시보드에 접근할 수 있고
        올바른 템플릿을 사용한다.
        """

        response = self.client.get(
            reverse("dashboard:dashboard")
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertTemplateUsed(
            response,
            "dashboard/dashboard.html",
        )

        self.assertIn(
            "today_summary",
            response.context,
        )

        self.assertIn(
            "monthly_calendar",
            response.context,
        )

    def test_today_summary_calculates_rate(self):
        """
        오늘 루틴 완료 개수와 달성률을 계산한다.
        """

        RoutineRecord.objects.create(
            routine=self.routine,
            date=self.today,
            is_completed=True,
            completed_at=timezone.now(),
        )

        summary = get_today_routine_summary(
            self.user,
            self.today,
        )

        self.assertEqual(
            summary["total_count"],
            1,
        )

        self.assertEqual(
            summary["completed_count"],
            1,
        )

        self.assertEqual(
            summary["remaining_count"],
            0,
        )

        self.assertEqual(
            summary["achievement_rate"],
            100,
        )

        self.assertTrue(
            summary["is_all_completed"]
        )

    def test_today_ended_routine_is_excluded(self):
        """
        오늘 종료한 루틴은 대시보드의
        오늘 루틴 계산에서 제외된다.
        """

        self.routine.is_active = False
        self.routine.ended_on = self.today

        self.routine.save(
            update_fields=[
                "is_active",
                "ended_on",
            ]
        )

        summary = get_today_routine_summary(
            self.user,
            self.today,
        )

        self.assertEqual(
            summary["total_count"],
            0,
        )

    def test_weekly_bandage_count(self):
        """
        이번 주에 생성된 EmotionTag를
        반창고 개수로 계산한다.
        """

        bandage = Bandage.objects.create(
            name="테스트 반창고",
            description="테스트 설명",
            combination_key="dashboard-test",
        )

        EmotionTag.objects.create(
            user=self.user,
            date=self.today,
            bandage=bandage,
        )

        result = get_weekly_bandages(
            self.user,
            self.today,
        )

        self.assertEqual(
            result["count"],
            1,
        )

    def test_streak_keeps_yesterday_record(self):
        """
        오늘은 아직 미완료여도
        어제까지의 연속 기록은 유지한다.
        """

        RoutineRecord.objects.create(
            routine=self.routine,
            date=self.yesterday,
            is_completed=True,
            completed_at=timezone.now(),
        )

        streak_days = calculate_streak_days(
            self.user,
            self.today,
        )

        self.assertEqual(
            streak_days,
            1,
        )

    def test_dashboard_context_contains_all_sections(self):
        """
        대시보드 컨텍스트에 필요한 주요 값이
        모두 포함되는지 확인한다.
        """

        context = get_dashboard_context(
            self.user,
        )

        expected_keys = {
            "today",
            "today_summary",
            "weekly_bandages",
            "streak_days",
            "monthly_calendar",
            "last_week_stats",
            "recommended_routine",
            "motivation_message",
        }

        self.assertTrue(
            expected_keys.issubset(
                context.keys()
            )
        )