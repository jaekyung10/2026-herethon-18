from collections import defaultdict
from datetime import datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import (
    BaseCommand,
    CommandError,
)
from django.db import transaction
from django.utils import timezone

from routines.models import (
    Routine,
    RoutineRecord,
)


# ==================================================
# 관리자 통계 시연 데이터 설정
# ==================================================

DEMO_USERNAME_PREFIX = "admin_demo_user_"
DEMO_ROUTINE_PREFIX = "[관리자통계시연]"

# 전체 활성 일반 사용자
TARGET_TOTAL_USER_COUNT = 2857

# 최근 4개 달력 주의 활동 사용자
WEEKLY_ACTIVE_COUNTS = {
    -3: 1490,
    -2: 1620,
    -1: 2100,
    0: 2480,
}

# 최근 4개 달력 주의 3일 이상 참여 사용자
WEEKLY_CONSISTENT_COUNTS = {
    -3: 490,
    -2: 687,
    -1: 1270,
    0: 2123,
}

# 지난 기간 활동자 2,100명 중
# 최근 기간에 3일 이상 참여한 사용자
TARGET_RETAINED_USER_COUNT = 1575


class Command(BaseCommand):
    """
    관리자 대시보드 사용자 활동 통계 시연 데이터를 생성한다.

    실행:
        python manage.py seed_admin_demo --reset

    생성 목표:
        - 전체 활성 일반 사용자 2,857명
        - 최근 7일 활동 사용자 2,480명
        - 최근 7일 3일 이상 참여 2,123명
        - 평균 활동 일수 3.9일
        - 주간 꾸준한 참여 유지율 75%
    """

    help = "관리자 대시보드 사용자 활동 통계 시연 데이터를 생성합니다."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help=(
                "기존 관리자 통계 시연 데이터만 삭제한 뒤 "
                "다시 생성합니다."
            ),
        )

    # ==================================================
    # 명령어 실행
    # ==================================================

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        today = timezone.localdate()

        # 현재 주에 최대 5일의 활동 기록을 만들기 위해
        # 금요일 이후에 실행해야 한다.
        if today.weekday() < 4:
            raise CommandError(
                (
                    "현재 시연 데이터는 금요일 이후에 실행해야 "
                    "정확한 결과를 만들 수 있습니다.\n"
                    f"현재 기준일: {today}\n"
                    "금요일, 토요일 또는 일요일에 실행해 주세요."
                )
            )

        if options["reset"]:
            self._delete_existing_demo_data(
                User=User,
            )
        else:
            self._check_existing_demo_data(
                User=User,
            )

        # ----------------------------------------------
        # 기존 활성 일반 사용자 조회
        # ----------------------------------------------

        existing_users = list(
            User.objects
            .filter(
                is_staff=False,
                is_active=True,
            )
            .exclude(
                username__startswith=(
                    DEMO_USERNAME_PREFIX
                ),
            )
            .order_by("id")
        )

        existing_user_count = len(
            existing_users
        )

        if (
            existing_user_count
            > TARGET_TOTAL_USER_COUNT
        ):
            raise CommandError(
                (
                    "현재 DB의 활성 일반 사용자 수가 "
                    "목표 사용자 수보다 많습니다.\n"
                    f"현재 사용자: {existing_user_count}명\n"
                    f"목표 사용자: "
                    f"{TARGET_TOTAL_USER_COUNT}명"
                )
            )

        demo_user_count = (
            TARGET_TOTAL_USER_COUNT
            - existing_user_count
        )

        self.stdout.write("")
        self.stdout.write(
            "[관리자 통계 시연 데이터 생성 준비]"
        )

        self.stdout.write(
            (
                "- 기존 활성 일반 사용자: "
                f"{existing_user_count}명"
            )
        )

        self.stdout.write(
            (
                "- 새로 생성할 시연 사용자: "
                f"{demo_user_count}명"
            )
        )

        self.stdout.write(
            (
                "- 생성 후 전체 활성 일반 사용자: "
                f"{TARGET_TOTAL_USER_COUNT}명"
            )
        )

        # ----------------------------------------------
        # 1. 시연 사용자 생성
        # ----------------------------------------------

        demo_users = self._create_demo_users(
            User=User,
            demo_user_count=demo_user_count,
        )

        # 기존 사용자를 앞쪽에 배치한다.
        #
        # 기존 사용자가 이미 루틴 또는 감정 기록을
        # 가지고 있어도 목표 활동 사용자 집합 안에
        # 포함되도록 하여 통계 오차를 줄인다.
        all_users = (
            existing_users
            + demo_users
        )

        if (
            len(all_users)
            != TARGET_TOTAL_USER_COUNT
        ):
            raise CommandError(
                (
                    "전체 사용자 수가 목표값과 다릅니다.\n"
                    f"예상: "
                    f"{TARGET_TOTAL_USER_COUNT}명\n"
                    f"실제: {len(all_users)}명"
                )
            )

        # ----------------------------------------------
        # 2. 시연용 루틴 생성
        # ----------------------------------------------

        routines = self._create_demo_routines(
            users=all_users,
        )

        # ----------------------------------------------
        # 3. 최근 4주 활동 기록 생성
        # ----------------------------------------------

        routine_record_count = (
            self._create_activity_records(
                users=all_users,
                routines=routines,
                today=today,
            )
        )

        # ----------------------------------------------
        # 4. 생성 결과 검증
        # ----------------------------------------------

        self._print_result(
            users=all_users,
            routines=routines,
            today=today,
            routine_record_count=(
                routine_record_count
            ),
        )

    # ==================================================
    # 기존 시연 데이터 확인 및 삭제
    # ==================================================

    def _check_existing_demo_data(
        self,
        User,
    ):
        """
        --reset 없이 중복 실행하는 것을 방지한다.
        """
        demo_user_exists = (
            User.objects
            .filter(
                username__startswith=(
                    DEMO_USERNAME_PREFIX
                ),
            )
            .exists()
        )

        demo_routine_exists = (
            Routine.objects
            .filter(
                title__startswith=(
                    DEMO_ROUTINE_PREFIX
                ),
            )
            .exists()
        )

        if (
            demo_user_exists
            or demo_routine_exists
        ):
            raise CommandError(
                (
                    "기존 관리자 통계 시연 데이터가 있습니다.\n"
                    "아래 명령어로 기존 데이터를 삭제하고 "
                    "다시 생성해 주세요.\n\n"
                    "python manage.py "
                    "seed_admin_demo --reset"
                )
            )

    def _delete_existing_demo_data(
        self,
        User,
    ):
        """
        이전 실행에서 생성한 시연용 루틴과
        시연 사용자만 삭제한다.

        일반 사용자와 관리자 계정은 삭제하지 않는다.
        """
        demo_routines = (
            Routine.objects
            .filter(
                title__startswith=(
                    DEMO_ROUTINE_PREFIX
                ),
            )
        )

        demo_routine_count = (
            demo_routines.count()
        )

        deleted_routine_objects, _ = (
            demo_routines.delete()
        )

        demo_users = (
            User.objects
            .filter(
                username__startswith=(
                    DEMO_USERNAME_PREFIX
                ),
            )
        )

        demo_user_count = (
            demo_users.count()
        )

        deleted_user_objects, _ = (
            demo_users.delete()
        )

        self.stdout.write(
            self.style.WARNING(
                (
                    "기존 시연 데이터 삭제 완료\n"
                    f"- 시연 루틴: "
                    f"{demo_routine_count}개\n"
                    f"- 루틴 관련 삭제 객체: "
                    f"{deleted_routine_objects}개\n"
                    f"- 시연 사용자: "
                    f"{demo_user_count}명\n"
                    f"- 사용자 관련 삭제 객체: "
                    f"{deleted_user_objects}개"
                )
            )
        )

    # ==================================================
    # 시연 사용자 생성
    # ==================================================

    def _create_demo_users(
        self,
        User,
        demo_user_count,
    ):
        """
        전체 활성 일반 사용자 수가 2,857명이 되도록
        부족한 수만큼 시연 사용자를 생성한다.
        """
        if demo_user_count == 0:
            return []

        self.stdout.write("")
        self.stdout.write(
            (
                f"시연 사용자 "
                f"{demo_user_count}명을 생성합니다."
            )
        )

        user_objects = []

        for user_number in range(
            1,
            demo_user_count + 1,
        ):
            user = User(
                username=(
                    f"{DEMO_USERNAME_PREFIX}"
                    f"{user_number:04d}"
                ),
                first_name=(
                    f"시연 사용자 "
                    f"{user_number:04d}"
                ),
                email=(
                    f"admin-demo-"
                    f"{user_number:04d}"
                    "@example.com"
                ),
                is_active=True,
                is_staff=False,
                is_superuser=False,
            )

            # 통계용 계정이므로 로그인하지 못하도록 설정
            user.set_unusable_password()

            user_objects.append(
                user
            )

        User.objects.bulk_create(
            user_objects,
            batch_size=500,
        )

        demo_users = list(
            User.objects
            .filter(
                username__startswith=(
                    DEMO_USERNAME_PREFIX
                ),
                is_staff=False,
                is_active=True,
            )
            .order_by("username")
        )

        if (
            len(demo_users)
            != demo_user_count
        ):
            raise CommandError(
                (
                    "시연 사용자 생성 수가 예상과 다릅니다.\n"
                    f"예상: {demo_user_count}명\n"
                    f"실제: {len(demo_users)}명"
                )
            )

        return demo_users

    # ==================================================
    # 시연용 루틴 생성
    # ==================================================

    def _create_demo_routines(
        self,
        users,
    ):
        """
        통계 대상 사용자마다 시연용 루틴 하나를 생성한다.
        """
        self.stdout.write(
            (
                f"전체 사용자 {len(users)}명의 "
                "시연용 루틴을 생성합니다."
            )
        )

        routine_titles = [
            "아침에 물 한 잔 마시기",
            "10분 동안 천천히 산책하기",
            "창문을 열고 숨 고르기",
            "오늘의 감정 돌아보기",
            "따뜻한 식사 챙겨 먹기",
            "잠들기 전 스트레칭하기",
            "오늘 잘한 일 한 가지 적기",
            "햇빛을 보며 잠시 쉬기",
        ]

        routine_objects = []

        for index, user in enumerate(
            users
        ):
            routine_objects.append(
                Routine(
                    user=user,
                    title=(
                        f"{DEMO_ROUTINE_PREFIX} "
                        f"{routine_titles[
                            index % len(routine_titles)
                        ]}"
                    ),
                    start_time=time(
                        hour=8 + index % 8,
                        minute=0,
                    ),
                    order=0,
                    is_active=True,
                    ended_on=None,
                )
            )

        Routine.objects.bulk_create(
            routine_objects,
            batch_size=500,
        )

        created_routines = list(
            Routine.objects
            .filter(
                title__startswith=(
                    DEMO_ROUTINE_PREFIX
                ),
            )
            .order_by(
                "user_id",
                "id",
            )
        )

        routines = {}

        for routine in created_routines:
            if (
                routine.user_id
                not in routines
            ):
                routines[
                    routine.user_id
                ] = routine

        if len(routines) != len(users):
            raise CommandError(
                (
                    "일부 사용자의 시연용 루틴을 "
                    "찾지 못했습니다.\n"
                    f"사용자 수: {len(users)}명\n"
                    f"루틴 사용자 수: "
                    f"{len(routines)}명"
                )
            )

        return routines

    # ==================================================
    # 최근 4주 활동 기록 생성
    # ==================================================

    def _create_activity_records(
        self,
        users,
        routines,
        today,
    ):
        """
        목표 통계가 나오도록 RoutineRecord를 생성한다.

        최근 4주 활동 사용자:
            1,490 → 1,620 → 2,100 → 2,480명

        최근 4주 3일 이상 참여 사용자:
            490 → 687 → 1,270 → 2,123명

        최근 7일 활동일 분포:
            1일: 150명
            2일: 207명
            3일: 500명
            4일: 500명
            5일: 1,123명

        평균 활동 일수:
            약 3.9일

        주간 꾸준한 참여 유지율:
            1,575 / 2,100 = 75%
        """
        self.stdout.write(
            "최근 4주 루틴 완료 기록을 생성합니다."
        )

        users_by_number = {
            user_number: user
            for user_number, user
            in enumerate(
                users,
                start=1,
            )
        }

        current_week_start = (
            today
            - timedelta(
                days=today.weekday(),
            )
        )

        record_objects = []

        # ----------------------------------------------
        # 3주 전, 2주 전, 지난주 활동
        # ----------------------------------------------

        past_week_specs = {
            -3: {
                "active_count": 1490,
                "consistent_count": 490,
            },
            -2: {
                "active_count": 1620,
                "consistent_count": 687,
            },
            -1: {
                "active_count": 2100,
                "consistent_count": 1270,
            },
        }

        for (
            week_offset,
            spec,
        ) in past_week_specs.items():
            week_start = (
                current_week_start
                + timedelta(
                    weeks=week_offset,
                )
            )

            for user_number in range(
                1,
                spec["active_count"] + 1,
            ):
                user = users_by_number[
                    user_number
                ]

                routine = routines[
                    user.id
                ]

                if (
                    user_number
                    <= spec["consistent_count"]
                ):
                    # 월요일, 수요일, 금요일
                    activity_dates = [
                        week_start,
                        (
                            week_start
                            + timedelta(days=2)
                        ),
                        (
                            week_start
                            + timedelta(days=4)
                        ),
                    ]
                else:
                    # 활동 사용자에는 포함되지만
                    # 3일 이상 참여에는 포함되지 않는다.
                    activity_dates = [
                        week_start,
                    ]

                for activity_date in (
                    activity_dates
                ):
                    record_objects.append(
                        self._build_routine_record(
                            routine=routine,
                            activity_date=(
                                activity_date
                            ),
                        )
                    )

        # ----------------------------------------------
        # 최근 7일 활동 사용자 구성
        # ----------------------------------------------
        #
        # 지난 기간 활동 사용자:
        #     1번~2,100번
        #
        # 최근 기간에도 활동하는 기존 사용자:
        #     1번~1,932번
        #
        # 최근 기간 신규 또는 재참여 사용자:
        #     2,101번~2,648번
        #
        # 최근 활동 사용자:
        #     1,932 + 548 = 2,480명
        #
        # 이전 기간 활동자 중 최근 3일 이상 참여:
        #     1번~1,575번
        #
        # 유지율:
        #     1,575 / 2,100 = 75%
        #
        # 최근 신규 3일 이상 참여:
        #     2,101번~2,648번 = 548명
        #
        # 최근 3일 이상 참여:
        #     1,575 + 548 = 2,123명

        current_consistent_user_numbers = (
            list(
                range(1, 1576)
            )
            + list(
                range(2101, 2649)
            )
        )

        current_nonconsistent_user_numbers = list(
            range(1576, 1933)
        )

        current_active_user_numbers = (
            current_consistent_user_numbers
            + current_nonconsistent_user_numbers
        )

        if (
            len(current_active_user_numbers)
            != WEEKLY_ACTIVE_COUNTS[0]
        ):
            raise CommandError(
                (
                    "최근 활동 사용자 수 설정이 잘못되었습니다.\n"
                    f"예상: {WEEKLY_ACTIVE_COUNTS[0]}명\n"
                    f"실제: "
                    f"{len(current_active_user_numbers)}명"
                )
            )

        if (
            len(current_consistent_user_numbers)
            != WEEKLY_CONSISTENT_COUNTS[0]
        ):
            raise CommandError(
                (
                    "최근 3일 이상 참여 사용자 수 설정이 "
                    "잘못되었습니다.\n"
                    f"예상: "
                    f"{WEEKLY_CONSISTENT_COUNTS[0]}명\n"
                    f"실제: "
                    f"{len(current_consistent_user_numbers)}명"
                )
            )

        # ----------------------------------------------
        # 최근 7일 활동 일수 분포
        # ----------------------------------------------
        #
        # 꾸준한 참여 사용자 2,123명
        # 5일 참여 1,123명
        # 4일 참여 500명
        # 3일 참여 500명
        #
        # 일반 참여 사용자 357명
        # 2일 참여 207명
        # 1일 참여 150명

        consistent_day_counts = (
            [5] * 1123
            + [4] * 500
            + [3] * 500
        )

        nonconsistent_day_counts = (
            [2] * 207
            + [1] * 150
        )

        recent_day_count_by_user = {}

        for (
            user_number,
            day_count,
        ) in zip(
            current_consistent_user_numbers,
            consistent_day_counts,
        ):
            recent_day_count_by_user[
                user_number
            ] = day_count

        for (
            user_number,
            day_count,
        ) in zip(
            current_nonconsistent_user_numbers,
            nonconsistent_day_counts,
        ):
            recent_day_count_by_user[
                user_number
            ] = day_count

        if (
            len(recent_day_count_by_user)
            != WEEKLY_ACTIVE_COUNTS[0]
        ):
            raise CommandError(
                (
                    "최근 활동일 분포 설정이 잘못되었습니다.\n"
                    f"예상 사용자: "
                    f"{WEEKLY_ACTIVE_COUNTS[0]}명\n"
                    f"실제 사용자: "
                    f"{len(recent_day_count_by_user)}명"
                )
            )

        # 월요일부터 금요일까지의 날짜
        current_week_dates = [
            (
                current_week_start
                + timedelta(days=day_index)
            )
            for day_index in range(5)
        ]

        for user_number in (
            current_active_user_numbers
        ):
            user = users_by_number[
                user_number
            ]

            routine = routines[
                user.id
            ]

            requested_day_count = (
                recent_day_count_by_user[
                    user_number
                ]
            )

            activity_dates = (
                current_week_dates[
                    :requested_day_count
                ]
            )

            for activity_date in (
                activity_dates
            ):
                record_objects.append(
                    self._build_routine_record(
                        routine=routine,
                        activity_date=(
                            activity_date
                        ),
                    )
                )

        RoutineRecord.objects.bulk_create(
            record_objects,
            batch_size=1000,
        )

        return len(record_objects)

    def _build_routine_record(
        self,
        routine,
        activity_date,
    ):
        """
        특정 날짜에 완료된 루틴 기록 객체를 만든다.
        """
        completed_at = (
            timezone.make_aware(
                datetime.combine(
                    activity_date,
                    time(
                        hour=20,
                        minute=0,
                    ),
                ),
                timezone.get_current_timezone(),
            )
        )

        return RoutineRecord(
            routine=routine,
            date=activity_date,
            is_completed=True,
            completed_at=completed_at,
        )

    # ==================================================
    # 생성 결과 검증
    # ==================================================

    def _print_result(
        self,
        users,
        routines,
        today,
        routine_record_count,
    ):
        """
        이번 명령어가 만든 시연용 루틴만 대상으로
        통계를 다시 계산하여 출력한다.
        """
        routine_ids = [
            routine.id
            for routine
            in routines.values()
        ]

        recent_start = (
            today - timedelta(days=6)
        )

        previous_end = (
            recent_start
            - timedelta(days=1)
        )

        previous_start = (
            previous_end
            - timedelta(days=6)
        )

        recent_activity = (
            self._get_activity_by_user(
                routine_ids=routine_ids,
                start_date=recent_start,
                end_date=today,
            )
        )

        previous_activity = (
            self._get_activity_by_user(
                routine_ids=routine_ids,
                start_date=previous_start,
                end_date=previous_end,
            )
        )

        recent_user_ids = set(
            recent_activity.keys()
        )

        previous_user_ids = set(
            previous_activity.keys()
        )

        recent_active_count = len(
            recent_user_ids
        )

        consistent_count = sum(
            1
            for activity_dates
            in recent_activity.values()
            if len(activity_dates) >= 3
        )

        total_activity_days = sum(
            len(activity_dates)
            for activity_dates
            in recent_activity.values()
        )

        if recent_active_count:
            average_activity_days = round(
                total_activity_days
                / recent_active_count,
                1,
            )
        else:
            average_activity_days = 0

        # 이전 기간에 활동했던 사용자 중
        # 최근 기간에도 3일 이상 활동한 사용자
        retained_user_ids = {
            user_id
            for user_id
            in previous_user_ids
            if len(
                recent_activity.get(
                    user_id,
                    set(),
                )
            ) >= 3
        }

        retained_user_count = len(
            retained_user_ids
        )

        if previous_user_ids:
            retention_rate = round(
                retained_user_count
                / len(previous_user_ids)
                * 100,
                1,
            )
        else:
            retention_rate = 0

        one_day_user_count = sum(
            1
            for dates
            in recent_activity.values()
            if len(dates) == 1
        )

        two_three_day_user_count = sum(
            1
            for dates
            in recent_activity.values()
            if 2 <= len(dates) <= 3
        )

        four_plus_day_user_count = sum(
            1
            for dates
            in recent_activity.values()
            if len(dates) >= 4
        )

        (
            weekly_active_counts,
            weekly_consistent_counts,
        ) = self._get_weekly_counts(
            routine_ids=routine_ids,
            today=today,
        )

        expected_active_counts = [
            1490,
            1620,
            2100,
            2480,
        ]

        expected_consistent_counts = [
            490,
            687,
            1270,
            2123,
        ]

        if (
            weekly_active_counts
            != expected_active_counts
        ):
            raise CommandError(
                (
                    "최근 4주 활동 사용자 수가 "
                    "목표값과 다릅니다.\n"
                    f"예상: {expected_active_counts}\n"
                    f"실제: {weekly_active_counts}"
                )
            )

        if (
            weekly_consistent_counts
            != expected_consistent_counts
        ):
            raise CommandError(
                (
                    "최근 4주 꾸준한 참여 사용자 수가 "
                    "목표값과 다릅니다.\n"
                    f"예상: "
                    f"{expected_consistent_counts}\n"
                    f"실제: "
                    f"{weekly_consistent_counts}"
                )
            )

        if (
            retained_user_count
            != TARGET_RETAINED_USER_COUNT
        ):
            raise CommandError(
                (
                    "유지 사용자 수가 목표값과 다릅니다.\n"
                    f"예상: "
                    f"{TARGET_RETAINED_USER_COUNT}명\n"
                    f"실제: "
                    f"{retained_user_count}명"
                )
            )

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                "관리자 대시보드 시연 데이터 생성 완료"
            )
        )

        self.stdout.write("")
        self.stdout.write("[생성 데이터]")

        self.stdout.write(
            (
                "- 전체 활성 일반 사용자: "
                f"{len(users)}명"
            )
        )

        self.stdout.write(
            (
                "- 생성한 루틴 완료 기록: "
                f"{routine_record_count}건"
            )
        )

        self.stdout.write("")
        self.stdout.write("[최근 7일 통계]")

        self.stdout.write(
            (
                "- 활동 사용자: "
                f"{recent_active_count}명"
            )
        )

        self.stdout.write(
            (
                "- 3일 이상 참여 사용자: "
                f"{consistent_count}명"
            )
        )

        self.stdout.write(
            (
                "- 평균 활동 일수: "
                f"{average_activity_days}일"
            )
        )

        self.stdout.write(
            (
                "- 이전 기간 활동자 중 "
                "최근 3일 이상 참여: "
                f"{retained_user_count}명 / "
                f"{len(previous_user_ids)}명"
            )
        )

        self.stdout.write(
            (
                "- 주간 꾸준한 참여 유지율: "
                f"{retention_rate}%"
            )
        )

        self.stdout.write(
            (
                "- 활동일 분포: "
                f"1일 {one_day_user_count}명 / "
                f"2~3일 {two_three_day_user_count}명 / "
                f"4일 이상 {four_plus_day_user_count}명"
            )
        )

        self.stdout.write("")
        self.stdout.write("[최근 4주 통계]")

        self.stdout.write(
            (
                "- 전체 활동 사용자: "
                + " → ".join(
                    str(count)
                    for count
                    in weekly_active_counts
                )
            )
        )

        self.stdout.write(
            (
                "- 3일 이상 참여 사용자: "
                + " → ".join(
                    str(count)
                    for count
                    in weekly_consistent_counts
                )
            )
        )

        self.stdout.write("")
        self.stdout.write(
            (
                "통계 확인 주소: "
                "http://127.0.0.1:8000/"
                "manager/statistics/"
            )
        )

    def _get_activity_by_user(
        self,
        routine_ids,
        start_date,
        end_date,
    ):
        """
        지정 기간의 완료된 루틴 날짜를
        사용자별로 반환한다.
        """
        activity = defaultdict(set)

        rows = (
            RoutineRecord.objects
            .filter(
                routine_id__in=routine_ids,
                is_completed=True,
                date__range=(
                    start_date,
                    end_date,
                ),
            )
            .values_list(
                "routine__user_id",
                "date",
            )
        )

        for (
            user_id,
            activity_date,
        ) in rows:
            activity[
                user_id
            ].add(activity_date)

        return activity

    def _get_weekly_counts(
        self,
        routine_ids,
        today,
    ):
        """
        최근 4개 달력 주의 활동 사용자 수와
        3일 이상 참여 사용자 수를 계산한다.
        """
        current_week_start = (
            today
            - timedelta(
                days=today.weekday(),
            )
        )

        first_week_start = (
            current_week_start
            - timedelta(weeks=3)
        )

        active_counts = []
        consistent_counts = []

        for week_index in range(4):
            week_start = (
                first_week_start
                + timedelta(
                    weeks=week_index,
                )
            )

            week_end = min(
                (
                    week_start
                    + timedelta(days=6)
                ),
                today,
            )

            activity = (
                self._get_activity_by_user(
                    routine_ids=routine_ids,
                    start_date=week_start,
                    end_date=week_end,
                )
            )

            active_counts.append(
                len(activity)
            )

            consistent_counts.append(
                sum(
                    1
                    for dates
                    in activity.values()
                    if len(dates) >= 3
                )
            )

        return (
            active_counts,
            consistent_counts,
        )