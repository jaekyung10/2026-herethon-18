from datetime import time, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Routine, RoutineRecord
from .services import (
    get_day_completion_status,
    get_routines_for_date,
)


class RoutineHistoryTests(TestCase):
    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            username="routine_test_user",
            password="test-password-1234",
        )

        self.today = timezone.localdate()
        self.yesterday = self.today - timedelta(days=1)

        self.routine = Routine.objects.create(
            user=self.user,
            title="테스트 산책",
            start_time=time(9, 0),
        )

        # auto_now_add 필드를 테스트를 위해 이틀 전으로 변경
        Routine.objects.filter(
            id=self.routine.id,
        ).update(
            created_at=timezone.now() - timedelta(days=2),
        )

        self.routine.refresh_from_db()

        self.record = RoutineRecord.objects.create(
            routine=self.routine,
            date=self.yesterday,
            is_completed=True,
            completed_at=timezone.now(),
        )

        self.client.force_login(self.user)

    def test_active_routine_is_included_for_today(self):
        """
        종료되지 않은 루틴은 오늘 적용 대상에 포함된다.
        """

        exists = get_routines_for_date(
            self.user,
            self.today,
        ).filter(
            id=self.routine.id,
        ).exists()

        self.assertTrue(exists)

    def test_ended_routine_is_excluded_from_ended_on(self):
        """
        ended_on 날짜부터 루틴 적용 대상에서 제외된다.
        """

        self.routine.is_active = False
        self.routine.ended_on = self.today
        self.routine.save(
            update_fields=[
                "is_active",
                "ended_on",
            ]
        )

        today_exists = get_routines_for_date(
            self.user,
            self.today,
        ).filter(
            id=self.routine.id,
        ).exists()

        yesterday_exists = get_routines_for_date(
            self.user,
            self.yesterday,
        ).filter(
            id=self.routine.id,
        ).exists()

        self.assertFalse(today_exists)
        self.assertTrue(yesterday_exists)

    def test_delete_view_uses_soft_delete(self):
        """
        삭제 요청 시 Routine을 실제 삭제하지 않고
        비활성화하며 종료일을 오늘로 저장한다.
        """

        response = self.client.post(
            reverse(
                "routines:routine_delete",
                args=[self.routine.id],
            )
        )

        self.assertEqual(response.status_code, 302)

        # 실제 Routine 객체가 삭제되지 않았는지 확인
        self.assertTrue(
            Routine.objects.filter(
                id=self.routine.id,
            ).exists()
        )

        self.routine.refresh_from_db()

        self.assertFalse(self.routine.is_active)
        self.assertEqual(
            self.routine.ended_on,
            self.today,
        )

    def test_soft_delete_preserves_routine_record(self):
        """
        루틴을 삭제해도 기존 RoutineRecord는 유지된다.
        """

        self.client.post(
            reverse(
                "routines:routine_delete",
                args=[self.routine.id],
            )
        )

        self.assertTrue(
            RoutineRecord.objects.filter(
                id=self.record.id,
            ).exists()
        )

    def test_deleted_routine_is_not_shown_today(self):
        """
        오늘 종료한 루틴은 오늘 루틴 페이지에서 제외된다.
        """

        self.client.post(
            reverse(
                "routines:routine_delete",
                args=[self.routine.id],
            )
        )

        response = self.client.get(
            reverse("routines:routine_today")
        )

        self.assertEqual(response.status_code, 200)

        todo_routines = response.context[
            "todo_routines"
        ]
        completed_routines = response.context[
            "completed_routines"
        ]

        displayed_ids = {
            item["routine"].id
            for item in (
                list(todo_routines)
                + list(completed_routines)
            )
        }

        self.assertNotIn(
            self.routine.id,
            displayed_ids,
        )

    def test_past_completion_status_is_preserved(self):
        """
        루틴 종료 후에도 종료일 이전의 완료 상태는 유지된다.
        """

        self.routine.is_active = False
        self.routine.ended_on = self.today
        self.routine.save(
            update_fields=[
                "is_active",
                "ended_on",
            ]
        )

        result = get_day_completion_status(
            self.user,
            self.yesterday,
        )

        self.assertEqual(
            result["total_count"],
            1,
        )
        self.assertEqual(
            result["completed_count"],
            1,
        )
        self.assertTrue(
            result["is_completed"]
        )