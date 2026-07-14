// Profile-1 / Profile-2 / Profile-3: 상태 설정 질문 1~3
// 트리거: 최초 회원가입 이후 첫 로그인 시 -> 질문1 답변 시 -> 질문2 답변 시 -> 질문3 답변 시
// 처리로직: 4가지 선택지 띄우기 -> 선택지 선택 시 -> DB저장 후 다음 질문 띄우기 (마지막 질문 후 추천 루틴 결과 화면으로 진입)
// 예외처리: 선택지를 눌러야만 다음으로 넘어가는 버튼형 (선택 자체가 곧 다음 단계로의 트리거)

(() => {
    const questions = [
        {
            id: 'energy',
            title: 'Q1. "오늘, 마음을 움직여볼 수 있는\n에너지는 어느 정도인가요?"',
            options: [
                { text: '침대 밖으로 나가기 조차 버거워요', desc: '무기력·방전' },
                { text: '집 안에서 사소하게 움직일 힘은 있어요', desc: '집안 활동 가능' },
                { text: '가볍게 집 근처나 바깥바람을 쐬고 싶어요', desc: '외출 가능' },
                { text: '땀을 흘리거나 무언가에 온전히 몰두하고 싶어요', desc: '활동적' },
            ],
        },
        {
            id: 'comfort_zone',
            title: 'Q2. "요즘 나의 일상 중 가장 따뜻하게\n보듬어주고 싶은 곳은 어디인가요?"',
            options: [
                { text: '헝클어진 신체 리듬', desc: '잠, 식사, 씻기 등 무너진 생활 패턴' },
                { text: '쉴 새 없이 복잡한 생각', desc: '불안, 꼬리를 무는 잡생각, 감정 기복' },
                { text: '꽁꽁 닫힌 방 안의 공기\n', desc: '무기력함에서 벗어나 환기가 필요한 상태' },
                { text: '세상이나 타인과의 연결\n', desc: '혼자라는 고립감에서 벗어나 연대하고 싶은 마음' },
            ],
        },
        {
            id: 'comfort_sense',
            title: 'Q3. "나에게 가장 포근한 위로를 주는\n감각은 무엇인가요?"',
            options: [
                { text: '조용히 사색하는 시간', desc: '일기 쓰기, 명상, 독서 등 내면 채우기' },
                { text: '손으로 사부작거리는 몰입\n', desc: '청소, 요리, 반려식물 돌보기 등 무언가 정돈하기' },
                { text: '몸을 움직이는 건강한 자극\n', desc: '가벼운 산책, 스트레칭, 샤워 등 몸 깨우기' },
                { text: '따뜻한 시선과 온기 나누기\n', desc: '식물/동물 교감, 소소한 연대, 누군가에게 작은 친절 베풀기' },
            ],
        },
    ];

    const container = document.getElementById('questionContainer');
    const completeOverlay = document.getElementById('completeOverlay');
    const answers = {};
    let currentIndex = 0;

    // TODO(backend): Django API 연동 지점 - POST /api/onboarding/answer
    async function saveAnswer(questionId, optionIndex) {
        return { success: true };
    }

    // TODO(backend): Django API 연동 지점 - POST /api/onboarding/complete -> 추천 루틴 생성
    async function completeOnboarding() {
        return { success: true };
    }

    function renderQuestion(index) {
        const question = questions[index];

        const optionsHtml = question.options
            .map((opt, i) => {
                const text = formatMultiline(opt.text);
                const descHtml = opt.desc
                    ? ` <span class="desc">(${formatMultiline(opt.desc)})</span>`
                    : '';
                return `
                <button type="button" class="option-button" data-option-index="${i}">
                    ${text}${descHtml}
                </button>`;
            })
            .join('');

        // 질문 컨테이너 통째로 교체
        container.innerHTML = `
            <p class="question-title">${formatMultiline(question.title)}</p>
            <div class="option-list">${optionsHtml}</div>
        `;

        container.querySelectorAll('.option-button').forEach((btn) => {
            btn.addEventListener('click', () => handleSelect(question, Number(btn.dataset.optionIndex)));
        });
    }

    function escapeHtml(str) {
        const div = document.createElement('div');
        div.textContent = str;
        return div.innerHTML;
    }

    // 텍스트를 이스케이프한 뒤, 데이터에 넣어둔 '\n'을 실제 줄바꿈(<br>)으로 변환
    function formatMultiline(str) {
        return escapeHtml(str).replace(/\n/g, '<br>');
    }

    async function handleSelect(question, optionIndex) {
        answers[question.id] = optionIndex;
        await saveAnswer(question.id, optionIndex);

        if (currentIndex < questions.length - 1) {
            currentIndex += 1;
            renderQuestion(currentIndex);
        } else {
            await finishOnboarding();
        }
    }

    async function finishOnboarding() {
        await completeOnboarding();
        // 온보딩(=회원가입) 완료 안내 -> 잠시 노출 후 접속(entry) 화면으로 이동
        // 이후 사용자가 접속 화면에서 로그인하면 login.js가 온보딩-6(로그인 완료) 노출 후 home.html로 이동시킴
        completeOverlay.classList.remove('hidden');
        setTimeout(() => {
            location.href = '../index.html';
        }, 1400);
    }

    renderQuestion(currentIndex);
})();