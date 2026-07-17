from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from re_acts.models import ReActActivity


class Command(BaseCommand):
    help = "시연용 연대 활동 데이터를 생성합니다."

    def handle(self, *args, **options):
        today = timezone.localdate()

        activities = [
            # 환경과 산책
            # 기존에 '성북구 플로깅'이 있으므로 4개만 추가
            {
                "title": "한강 플로깅",
                "category": ReActActivity.Category.ENVIRONMENT,
                "capacity": 20,
                "content": "한강 산책로를 걸으며 주변의 쓰레기를 줍는 플로깅 활동입니다.",
            },
            {
                "title": "공원 청소",
                "category": ReActActivity.Category.ENVIRONMENT,
                "capacity": 25,
                "content": "지역 공원과 산책로의 쓰레기를 수거하고 주변을 정리합니다.",
            },
            {
                "title": "골목길 청소",
                "category": ReActActivity.Category.ENVIRONMENT,
                "capacity": 15,
                "content": "주택가 골목길을 걸으며 쓰레기를 줍고 환경을 정비합니다.",
            },
            {
                "title": "하천 정화",
                "category": ReActActivity.Category.ENVIRONMENT,
                "capacity": 20,
                "content": "지역 하천 주변의 쓰레기를 수거하고 산책로를 정리합니다.",
            },

            # 공간과 예술
            {
                "title": "벽화 그리기",
                "category": ReActActivity.Category.EMPATHY,
                "capacity": 15,
                "content": "낡은 골목 담장에 밝고 따뜻한 벽화를 그리는 활동입니다.",
            },
            {
                "title": "놀이터 색칠",
                "category": ReActActivity.Category.EMPATHY,
                "capacity": 18,
                "content": "지역 놀이터의 시설물을 깨끗하게 정비하고 새롭게 색칠합니다.",
            },
            {
                "title": "공간 꾸미기",
                "category": ReActActivity.Category.EMPATHY,
                "capacity": 12,
                "content": "지역아동센터의 독서 공간과 놀이 공간을 꾸미는 활동입니다.",
            },
            {
                "title": "벤치 페인팅",
                "category": ReActActivity.Category.EMPATHY,
                "capacity": 15,
                "content": "공원 벤치를 정비하고 새로운 색으로 칠하는 활동입니다.",
            },
            {
                "title": "골목 전시 준비",
                "category": ReActActivity.Category.EMPATHY,
                "capacity": 10,
                "content": "지역 주민들의 작품을 활용하여 작은 골목 전시를 준비합니다.",
            },

            # 이웃과 온기
            {
                "title": "연탄 나르기",
                "category": ReActActivity.Category.NEIGHBOR,
                "capacity": 30,
                "content": "난방에 어려움을 겪는 이웃의 가정에 연탄을 전달합니다.",
            },
            {
                "title": "급식 봉사",
                "category": ReActActivity.Category.NEIGHBOR,
                "capacity": 20,
                "content": "무료급식소에서 조리 보조와 배식, 식기 정리를 진행합니다.",
            },
            {
                "title": "반찬 나눔",
                "category": ReActActivity.Category.NEIGHBOR,
                "capacity": 15,
                "content": "이웃에게 전달할 반찬을 만들고 포장하는 활동입니다.",
            },
            {
                "title": "주택 청소",
                "category": ReActActivity.Category.NEIGHBOR,
                "capacity": 12,
                "content": "주거 환경 개선이 필요한 이웃의 집을 청소하고 정리합니다.",
            },
            {
                "title": "어르신 말벗",
                "category": ReActActivity.Category.NEIGHBOR,
                "capacity": 10,
                "content": "홀로 지내시는 어르신을 찾아뵙고 이야기를 나누는 활동입니다.",
            },

            # 동물과 교감
            {
                "title": "유기견 봉사",
                "category": ReActActivity.Category.ANIMAL,
                "capacity": 12,
                "content": "보호소 유기견의 돌봄과 생활 공간 정리를 돕습니다.",
            },
            {
                "title": "보호소 청소",
                "category": ReActActivity.Category.ANIMAL,
                "capacity": 15,
                "content": "동물보호소의 견사와 공용 공간을 청소하고 정리합니다.",
            },
            {
                "title": "유기견 산책",
                "category": ReActActivity.Category.ANIMAL,
                "capacity": 10,
                "content": "보호소 유기견과 함께 산책하며 정서적 안정을 돕습니다.",
            },
            {
                "title": "사료 나눔",
                "category": ReActActivity.Category.ANIMAL,
                "capacity": 15,
                "content": "보호 동물에게 전달할 사료와 생활용품을 분류하고 포장합니다.",
            },
            {
                "title": "급식소 정비",
                "category": ReActActivity.Category.ANIMAL,
                "capacity": 10,
                "content": "길고양이 급식소 주변을 청소하고 시설을 정비합니다.",
            },
        ]

        created_count = 0
        skipped_count = 0

        for index, activity in enumerate(activities):
            # 제목이 같은 데이터가 이미 있으면 건너뜀
            if ReActActivity.objects.filter(
                title=activity["title"]
            ).exists():
                skipped_count += 1

                self.stdout.write(
                    self.style.WARNING(
                        f"[건너뜀] {activity['title']} - 이미 존재함"
                    )
                )
                continue

            activity_start_date = today + timedelta(
                days=21 + index * 2
            )

            ReActActivity.objects.create(
                title=activity["title"],
                category=activity["category"],

                # 이미지는 비워두고 Admin에서 직접 등록
                recruit_start_date=today,
                recruit_end_date=activity_start_date
                - timedelta(days=7),

                activity_start_date=activity_start_date,
                activity_end_date=activity_start_date,

                capacity=activity["capacity"],
                content=activity["content"],
                is_active=True,
            )

            created_count += 1

            self.stdout.write(
                self.style.SUCCESS(
                    f"[생성] {activity['title']}"
                )
            )

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                f"완료: 신규 생성 {created_count}개, "
                f"기존 데이터 건너뜀 {skipped_count}개"
            )
        )

        self.stdout.write("")
        self.stdout.write("현재 카테고리별 활동 수")

        for category_value, category_label in (
            ReActActivity.Category.choices
        ):
            count = ReActActivity.objects.filter(
                category=category_value
            ).count()

            self.stdout.write(
                f"- {category_label}: {count}개"
            )