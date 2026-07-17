from datetime import datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from counseling.models import (
    Counselor,
    CounselorCategory,
    CounselingReservation,
)


SEED_MARKER = "[DEMO_COUNSELING]"
DEMO_USER_COUNT = 100


CATEGORY_DATA = [
    {
        "name": "트라우마 회복",
        "description": (
            "사고, 상실, 폭력 피해 등으로 인한 "
            "심리적 충격과 회복을 지원합니다."
        ),
        "order": 1,
        "specialty": "트라우마와 상실 경험 회복",
        "names": [
            "김해윤",
            "박서연",
            "이가은",
            "정유진",
            "최수아",
            "한지민",
            "오세은",
            "윤다혜",
        ],
        "affiliations": [
            "온마음 트라우마상담센터",
            "마음이음 심리상담센터",
            "서울 회복지원센터",
            "다시봄 심리상담연구소",
        ],
        "qualifications": (
            "상담심리사 1급\n"
            "트라우마 상담 전문가 과정 수료\n"
            "청소년상담사 2급"
        ),
    },
    {
        "name": "불안·우울",
        "description": (
            "불안, 우울, 무기력과 스트레스 등 "
            "정서적 어려움에 대한 상담을 지원합니다."
        ),
        "order": 2,
        "specialty": "불안과 우울, 정서 조절",
        "names": [
            "강민서",
            "김도연",
            "박지우",
            "서하린",
            "송예린",
            "임수진",
            "조은별",
            "홍서윤",
        ],
        "affiliations": [
            "마음숲 심리상담센터",
            "현서울 정신건강상담소",
            "숨 심리상담연구소",
            "봄날 마음회복센터",
        ],
        "qualifications": (
            "상담심리사 1급\n"
            "임상심리전문가\n"
            "인지행동치료 전문가 과정 수료"
        ),
    },
    {
        "name": "대인관계",
        "description": (
            "가족, 친구, 연인, 직장 등 관계에서 발생하는 "
            "갈등과 소통 문제를 지원합니다."
        ),
        "order": 3,
        "specialty": "대인관계와 의사소통",
        "names": [
            "고은채",
            "김나현",
            "문소희",
            "배유나",
            "신채원",
            "이서진",
            "장하은",
            "전지아",
        ],
        "affiliations": [
            "사이 심리상담센터",
            "다온 관계상담연구소",
            "마음채움 가족상담센터",
            "우리사이 심리상담소",
        ],
        "qualifications": (
            "상담심리사 1급\n"
            "가족상담전문가 1급\n"
            "부부·가족상담 전문가 과정 수료"
        ),
    },
    {
        "name": "법률·지원기관",
        "description": (
            "법률 정보와 지역 복지·지원기관 연계가 필요한 "
            "사용자에게 상담을 제공합니다."
        ),
        "order": 4,
        "specialty": "법률·복지 지원기관 연계",
        "names": [
            "권지현",
            "김현아",
            "남유리",
            "박혜원",
            "양지수",
            "오민정",
            "유하늘",
            "최다인",
        ],
        "affiliations": [
            "서울 통합지원센터",
            "지역사회 복지연계센터",
            "마음안심 피해지원센터",
            "여성·가족 통합지원기관",
        ],
        "qualifications": (
            "사회복지사 1급\n"
            "상담심리사 2급\n"
            "위기지원 및 사례관리 전문가 과정 수료"
        ),
    },
]


REGIONS = [
    "서울 성북구",
    "서울 마포구",
    "서울 서대문구",
    "서울 강남구",
    "경기 성남시",
    "서울 송파구",
    "서울 영등포구",
    "서울 종로구",
]


def get_field_names(model):
    return {
        field.name
        for field in model._meta.get_fields()
    }


def valid_defaults(model, values):
    """
    실제 모델에 존재하는 필드만 defaults에 포함합니다.
    """

    field_names = get_field_names(model)

    return {
        key: value
        for key, value in values.items()
        if key in field_names
    }


def get_choice_value(
    model,
    field_name,
    preferred_values=(),
    exact_labels=(),
    contains_all=(),
):
    """
    choices 필드의 실제 DB 저장값을 찾아 반환합니다.
    """

    field = model._meta.get_field(field_name)
    choices = list(field.flatchoices)

    for preferred_value in preferred_values:
        for value, label in choices:
            if str(value) == preferred_value:
                return value

    for exact_label in exact_labels:
        for value, label in choices:
            if str(label).strip() == exact_label:
                return value

    if contains_all:
        for value, label in choices:
            label_text = str(label)

            if all(
                keyword in label_text
                for keyword in contains_all
            ):
                return value

    if choices:
        return choices[0][0]

    raise CommandError(
        f"{model.__name__}.{field_name}의 "
        "선택 값을 찾지 못했습니다."
    )


def make_aware_datetime(target_date, hour):
    naive_datetime = datetime.combine(
        target_date,
        time(hour, 0),
    )

    return timezone.make_aware(
        naive_datetime,
        timezone.get_current_timezone(),
    )


def make_past_slots(min_days_back, max_days_back):
    """
    과거 평일 09시~17시 상담 슬롯을 만듭니다.
    """

    today = timezone.localdate()
    slots = []

    for days_back in range(
        min_days_back,
        max_days_back + 1,
    ):
        target_date = today - timedelta(
            days=days_back,
        )

        # 토요일, 일요일 제외
        if target_date.weekday() >= 5:
            continue

        for hour in range(9, 18):
            slots.append(
                make_aware_datetime(
                    target_date,
                    hour,
                )
            )

    return slots


def make_future_slots(max_days_ahead=30):
    """
    미래 평일 09시~17시 상담 슬롯을 만듭니다.
    """

    today = timezone.localdate()
    slots = []

    for days_ahead in range(
        1,
        max_days_ahead + 1,
    ):
        target_date = today + timedelta(
            days=days_ahead,
        )

        if target_date.weekday() >= 5:
            continue

        for hour in range(9, 18):
            slots.append(
                make_aware_datetime(
                    target_date,
                    hour,
                )
            )

    return slots


def take_available_slots(
    candidates,
    start_index,
    count,
    counselor_id,
    occupied_slots,
):
    """
    기존 예약 시간과 겹치지 않는 슬롯을 반환합니다.
    """

    selected = []

    if not candidates:
        raise CommandError(
            "사용할 수 있는 상담 시간이 없습니다."
        )

    for offset in range(len(candidates)):
        slot = candidates[
            (start_index + offset) % len(candidates)
        ]

        slot_key = (
            counselor_id,
            slot,
        )

        if slot_key in occupied_slots:
            continue

        selected.append(slot)
        occupied_slots.add(slot_key)

        if len(selected) == count:
            return selected

    raise CommandError(
        f"상담사 ID {counselor_id}의 "
        f"예약 슬롯 {count}개를 확보하지 못했습니다."
    )


class Command(BaseCommand):
    help = (
        "카테고리별 상담사와 "
        "관리자 통계용 상담 기록을 생성합니다."
    )

    @transaction.atomic
    def handle(self, *args, **options):
        now = timezone.now()

        self.stdout.write(
            "상담 시연 데이터를 생성합니다."
        )

        counseling_mode = get_choice_value(
            Counselor,
            "counseling_mode",
            preferred_values=(
                "both",
                "online_offline",
                "all",
            ),
            exact_labels=(
                "온라인/오프라인",
                "온/오프라인",
            ),
            contains_all=(
                "온라인",
                "오프라인",
            ),
        )

        online_mode = get_choice_value(
            CounselingReservation,
            "reservation_mode",
            preferred_values=("online",),
            exact_labels=("온라인",),
        )

        offline_mode = get_choice_value(
            CounselingReservation,
            "reservation_mode",
            preferred_values=("offline",),
            exact_labels=("오프라인",),
        )

        categories = self.create_categories()

        counselors = self.create_counselors(
            categories=categories,
            counseling_mode=counseling_mode,
        )

        users = self.create_demo_users(
            count=DEMO_USER_COUNT,
        )

        # 이전에 이 명령어로 만든 상담 기록만 삭제합니다.
        deleted_count, _ = (
            CounselingReservation.objects.filter(
                message__startswith=SEED_MARKER,
            ).delete()
        )

        self.stdout.write(
            self.style.WARNING(
                f"기존 시연 상담 기록 "
                f"{deleted_count}건 삭제"
            )
        )

        # 실제 사용자가 생성한 예약과 시간 충돌 방지
        occupied_slots = set(
            CounselingReservation.objects.values_list(
                "counselor_id",
                "start_at",
            )
        )

        created_count = self.create_reservations(
            counselors=counselors,
            users=users,
            online_mode=online_mode,
            offline_mode=offline_mode,
            occupied_slots=occupied_slots,
            now=now,
        )

        self.print_result(
            created_count=created_count,
            now=now,
        )

    def create_categories(self):
        categories = {}

        for category_data in CATEGORY_DATA:
            defaults = valid_defaults(
                CounselorCategory,
                {
                    "description": (
                        category_data["description"]
                    ),
                    "order": category_data["order"],
                    "is_active": True,
                },
            )

            category, created = (
                CounselorCategory.objects.update_or_create(
                    name=category_data["name"],
                    defaults=defaults,
                )
            )

            categories[
                category_data["name"]
            ] = category

            status = "생성" if created else "수정"

            self.stdout.write(
                self.style.SUCCESS(
                    f"[{status}] 상담 분야: "
                    f"{category.name}"
                )
            )

        return categories

    def create_counselors(
        self,
        categories,
        counseling_mode,
    ):
        counselors = []
        global_index = 0

        for category_data in CATEGORY_DATA:
            category = categories[
                category_data["name"]
            ]

            for category_index, name in enumerate(
                category_data["names"]
            ):
                region = REGIONS[
                    global_index % len(REGIONS)
                ]

                affiliation = (
                    category_data["affiliations"][
                        category_index
                        % len(
                            category_data[
                                "affiliations"
                            ]
                        )
                    ]
                )

                career_years = (
                    7 + global_index % 9
                )

                defaults = valid_defaults(
                    Counselor,
                    {
                        "category": category,
                        "region": region,
                        "offline_location": (
                            f"{region} 마음회복상담실"
                        ),
                        "counseling_mode": (
                            counseling_mode
                        ),
                        "short_intro": (
                            f"{category_data['specialty']}을 "
                            "중심으로 따뜻하고 안정적인 "
                            "상담을 진행합니다."
                        ),
                        "affiliation": affiliation,
                        "career": (
                            f"{affiliation} 상담 및 사례관리 "
                            f"{career_years}년\n"
                            "성인 개인상담 및 위기개입 진행\n"
                            "지역사회 심리지원 프로그램 참여"
                        ),
                        "qualifications": (
                            category_data[
                                "qualifications"
                            ]
                        ),
                        "introduction": (
                            f"안녕하세요. 마음의 짐을 "
                            f"덜어드리는 {name} 상담사입니다.\n\n"
                            f"{category_data['specialty']}을 "
                            "중심으로 상담하고 있습니다. "
                            "현재의 어려움을 안전하게 이야기하고 "
                            "일상에서 실천할 수 있는 회복 방법을 "
                            "함께 찾아가겠습니다.\n\n"
                            "서두르지 않고 내담자의 속도에 맞추어 "
                            "따뜻하고 안정적인 상담을 진행하겠습니다."
                        ),
                        "is_active": True,
                    },
                )

                # profile_image는 defaults에 넣지 않으므로
                # Admin에서 등록한 이미지는 유지됩니다.
                counselor, created = (
                    Counselor.objects.update_or_create(
                        name=name,
                        defaults=defaults,
                    )
                )

                counselors.append(counselor)

                status = (
                    "생성"
                    if created
                    else "수정"
                )

                self.stdout.write(
                    self.style.SUCCESS(
                        f"[{status}] 상담사: "
                        f"{name} / {category.name}"
                    )
                )

                global_index += 1

        return counselors

    def create_demo_users(self, count):
        User = get_user_model()
        users = []

        field_names = get_field_names(User)
        username_field = User.USERNAME_FIELD

        for index in range(1, count + 1):
            username = (
                f"counsel_demo_{index:03d}"
            )

            email = (
                f"counsel_demo_{index:03d}"
                "@example.com"
            )

            if username_field == "email":
                lookup = {
                    username_field: email,
                }
            else:
                lookup = {
                    username_field: username,
                }

            defaults = {}

            if (
                "email" in field_names
                and username_field != "email"
            ):
                defaults["email"] = email

            if "is_active" in field_names:
                defaults["is_active"] = True

            if "first_name" in field_names:
                defaults["first_name"] = (
                    f"시연{index:03d}"
                )

            if "last_name" in field_names:
                defaults["last_name"] = "사용자"

            for required_field in getattr(
                User,
                "REQUIRED_FIELDS",
                [],
            ):
                if required_field in lookup:
                    continue

                if required_field in defaults:
                    continue

                if required_field == "email":
                    defaults[required_field] = email
                else:
                    defaults[required_field] = (
                        f"시연사용자{index:03d}"
                    )

            user, created = User.objects.get_or_create(
                **lookup,
                defaults=defaults,
            )

            if created:
                user.set_unusable_password()
                user.save(
                    update_fields=["password"],
                )

            users.append(user)

        self.stdout.write(
            self.style.SUCCESS(
                f"시연용 일반 사용자 "
                f"{len(users)}명 준비"
            )
        )

        return users

    def create_reservations(
        self,
        counselors,
        users,
        online_mode,
        offline_mode,
        occupied_slots,
        now,
    ):
        # 최근 30일 통계용 완료·취소 슬롯
        recent_past_slots = make_past_slots(
            min_days_back=1,
            max_days_back=24,
        )

        # 상담사별 최근 3개월 완료 건수용
        older_past_slots = make_past_slots(
            min_days_back=25,
            max_days_back=89,
        )

        # 신청 완료·상담 확정은 현실적으로 미래 일정
        future_slots = make_future_slots(
            max_days_ahead=30,
        )

        pending_status = (
            CounselingReservation
            .ReservationStatus
            .PENDING
        )

        confirmed_status = (
            CounselingReservation
            .ReservationStatus
            .CONFIRMED
        )

        completed_status = (
            CounselingReservation
            .ReservationStatus
            .COMPLETED
        )

        canceled_status = (
            CounselingReservation
            .ReservationStatus
            .CANCELED
        )

        reservations = []
        desired_created_times = []

        reservation_index = 0

        def append_reservation(
            counselor,
            start_at,
            status,
            reservation_mode,
            label,
            desired_created_at,
        ):
            nonlocal reservation_index

            user = users[
                reservation_index % len(users)
            ]

            display_name = (
                user.get_full_name()
                or getattr(user, "name", "")
                or getattr(user, "username", "")
                or f"시연 사용자 {reservation_index + 1}"
            )

            phone_middle = (
                1000 + reservation_index % 9000
            )

            phone_last = (
                reservation_index % 10000
            )

            reservations.append(
                CounselingReservation(
                    user=user,
                    counselor=counselor,
                    applicant_name=display_name,
                    applicant_phone=(
                        f"010-{phone_middle:04d}-"
                        f"{phone_last:04d}"
                    ),
                    reservation_mode=reservation_mode,
                    start_at=start_at,
                    end_at=(
                        start_at
                        + timedelta(hours=1)
                    ),
                    message=(
                        f"{SEED_MARKER} "
                        f"{label} 시연 데이터"
                    ),
                    status=status,
                )
            )

            desired_created_times.append(
                desired_created_at
            )

            reservation_index += 1

        for counselor_index, counselor in enumerate(
            counselors
        ):
            # 상담사 상세 페이지용:
            # 상담사마다 최근 3개월 완료 상담 118~145건
            completed_target = (
                118
                + (
                    counselor_index * 7
                ) % 28
            )

            # 전체 32명 기준 최근 30일 완료 총 274건
            if counselor_index < 18:
                recent_completed_count = 9
            else:
                recent_completed_count = 8

            older_completed_count = (
                completed_target
                - recent_completed_count
            )

            older_slots = take_available_slots(
                candidates=older_past_slots,
                start_index=(
                    counselor_index * 13
                ),
                count=older_completed_count,
                counselor_id=counselor.id,
                occupied_slots=occupied_slots,
            )

            recent_slot_count = (
                recent_completed_count
                + (
                    1
                    if counselor_index < 15
                    else 0
                )
            )

            recent_slots = take_available_slots(
                candidates=recent_past_slots,
                start_index=(
                    counselor_index * 11
                ),
                count=recent_slot_count,
                counselor_id=counselor.id,
                occupied_slots=occupied_slots,
            )

            # 25~89일 전 완료 상담
            for slot_index, start_at in enumerate(
                older_slots
            ):
                reservation_mode = (
                    online_mode
                    if slot_index % 2 == 0
                    else offline_mode
                )

                append_reservation(
                    counselor=counselor,
                    start_at=start_at,
                    status=completed_status,
                    reservation_mode=reservation_mode,
                    label="과거 상담 완료",
                    desired_created_at=(
                        start_at
                        - timedelta(
                            days=2 + slot_index % 4
                        )
                    ),
                )

            # 최근 30일 완료 상담
            for slot_index, start_at in enumerate(
                recent_slots[
                    :recent_completed_count
                ]
            ):
                reservation_mode = (
                    online_mode
                    if slot_index % 2 == 0
                    else offline_mode
                )

                append_reservation(
                    counselor=counselor,
                    start_at=start_at,
                    status=completed_status,
                    reservation_mode=reservation_mode,
                    label="최근 상담 완료",
                    desired_created_at=(
                        start_at
                        - timedelta(days=1)
                    ),
                )

            # 최근 30일 취소 총 15건
            if counselor_index < 15:
                canceled_start_at = recent_slots[
                    recent_completed_count
                ]

                append_reservation(
                    counselor=counselor,
                    start_at=canceled_start_at,
                    status=canceled_status,
                    reservation_mode=online_mode,
                    label="상담 취소",
                    desired_created_at=(
                        canceled_start_at
                        - timedelta(days=2)
                    ),
                )

            # 신청 완료:
            # 앞 11명은 2건, 나머지는 1건
            # 총 43건
            pending_count = (
                2
                if counselor_index < 11
                else 1
            )

            # 상담 확정:
            # 앞 3명은 3건, 나머지는 2건
            # 총 67건
            confirmed_count = (
                3
                if counselor_index < 3
                else 2
            )

            future_count = (
                pending_count
                + confirmed_count
            )

            counselor_future_slots = (
                take_available_slots(
                    candidates=future_slots,
                    start_index=(
                        counselor_index * 7
                    ),
                    count=future_count,
                    counselor_id=counselor.id,
                    occupied_slots=occupied_slots,
                )
            )

            # 신청 완료 데이터
            for pending_index in range(
                pending_count
            ):
                start_at = counselor_future_slots[
                    pending_index
                ]

                created_days_ago = (
                    counselor_index
                    + pending_index * 3
                ) % 21

                append_reservation(
                    counselor=counselor,
                    start_at=start_at,
                    status=pending_status,
                    reservation_mode=(
                        online_mode
                        if pending_index % 2 == 0
                        else offline_mode
                    ),
                    label="신청 완료",
                    desired_created_at=(
                        now
                        - timedelta(
                            days=created_days_ago,
                            hours=pending_index + 1,
                        )
                    ),
                )

            # 상담 확정 데이터
            for confirmed_index in range(
                confirmed_count
            ):
                start_at = counselor_future_slots[
                    pending_count
                    + confirmed_index
                ]

                created_days_ago = (
                    counselor_index * 2
                    + confirmed_index * 3
                ) % 24

                append_reservation(
                    counselor=counselor,
                    start_at=start_at,
                    status=confirmed_status,
                    reservation_mode=(
                        offline_mode
                        if confirmed_index % 2 == 0
                        else online_mode
                    ),
                    label="상담 확정",
                    desired_created_at=(
                        now
                        - timedelta(
                            days=created_days_ago,
                            hours=confirmed_index + 2,
                        )
                    ),
                )

        created_objects = (
            CounselingReservation.objects.bulk_create(
                reservations,
                batch_size=500,
            )
        )

        self.update_created_times(
            created_objects=created_objects,
            desired_created_times=(
                desired_created_times
            ),
        )

        return len(created_objects)

    def update_created_times(
        self,
        created_objects,
        desired_created_times,
    ):
        """
        최근 30일 통계가 created_at을 기준으로
        계산되더라도 자연스럽게 보이도록 생성 시점을 조절합니다.
        """

        reservation_fields = get_field_names(
            CounselingReservation
        )

        update_fields = []

        if "created_at" in reservation_fields:
            update_fields.append("created_at")

        if "updated_at" in reservation_fields:
            update_fields.append("updated_at")

        if not update_fields:
            return

        if not all(
            reservation.pk is not None
            for reservation in created_objects
        ):
            self.stdout.write(
                self.style.WARNING(
                    "생성된 예약의 PK를 확인할 수 없어 "
                    "created_at 조정은 생략했습니다."
                )
            )
            return

        for reservation, created_at in zip(
            created_objects,
            desired_created_times,
        ):
            if "created_at" in update_fields:
                reservation.created_at = created_at

            if "updated_at" in update_fields:
                reservation.updated_at = created_at

        CounselingReservation.objects.bulk_update(
            created_objects,
            fields=update_fields,
            batch_size=500,
        )

    def print_result(
        self,
        created_count,
        now,
    ):
        recent_start = (
            now - timedelta(days=30)
        )

        demo_reservations = (
            CounselingReservation.objects.filter(
                message__startswith=SEED_MARKER,
            )
        )

        field_names = get_field_names(
            CounselingReservation
        )

        if "created_at" in field_names:
            recent_reservations = (
                demo_reservations.filter(
                    created_at__gte=recent_start,
                )
            )
        else:
            recent_reservations = (
                demo_reservations.filter(
                    start_at__gte=recent_start,
                )
            )

        pending_count = recent_reservations.filter(
            status=(
                CounselingReservation
                .ReservationStatus
                .PENDING
            )
        ).count()

        confirmed_count = (
            recent_reservations.filter(
                status=(
                    CounselingReservation
                    .ReservationStatus
                    .CONFIRMED
                )
            ).count()
        )

        completed_count = (
            recent_reservations.filter(
                status=(
                    CounselingReservation
                    .ReservationStatus
                    .COMPLETED
                )
            ).count()
        )

        canceled_count = (
            recent_reservations.filter(
                status=(
                    CounselingReservation
                    .ReservationStatus
                    .CANCELED
                )
            ).count()
        )

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                "상담 시연 데이터 생성 완료"
            )
        )
        self.stdout.write(
            "- 상담 분야: 4개"
        )
        self.stdout.write(
            "- 상담사: 32명"
        )
        self.stdout.write(
            f"- 상담 기록 전체: {created_count}건"
        )
        self.stdout.write(
            "- 상담사별 최근 3개월 완료 상담: "
            "118~145건"
        )
        self.stdout.write("")
        self.stdout.write(
            "최근 30일 시연 상담 통계"
        )
        self.stdout.write(
            f"- 신청 완료: {pending_count}건"
        )
        self.stdout.write(
            f"- 상담 확정: {confirmed_count}건"
        )
        self.stdout.write(
            f"- 상담 완료: {completed_count}건"
        )
        self.stdout.write(
            f"- 취소: {canceled_count}건"
        )
        self.stdout.write("")
        self.stdout.write(
            "- 상담사 프로필 이미지는 "
            "Admin에서 직접 등록"
        )