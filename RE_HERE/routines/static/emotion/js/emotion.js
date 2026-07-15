// 감정 태깅 - 2 ~ 5
// 흐름: (게이트 확인) -> 감정 동그라미 선택 -> 반창고 제조중(로딩) -> 반창고/명/설명 결과
//
// 명세서 매핑
//  - 감정 태깅-2 (감정 동그라미):
//      감정 탭 이동 시 작동 / 고르지 않으면 완료 버튼 비활성화(최소 1개)
//  - 감정 태깅-3 (반창고):
//      선택 후 완료 클릭 -> [감정 색상 조합 매칭 테이블] 조회 -> 반창고 ID/명칭/설명 호출 -> 렌더링
//  - 감정 태깅-4 (반창고 명) / 감정 태깅-5 (반창고 설명):
//      매칭된 반창고에 연결된 명/설명을 함께 표기
//
// ※ 게이트(잠금) 화면은 명세서 표에는 없지만 시안(감정탭.png) 기준으로 구현

(() => {
    const GATE_THRESHOLD = 80;

    // 주간 상자 만들기(감정탭 5-6-7) 진입 트리거 판별에 사용하는 localStorage 키.
    // 값 = 사용자가 마지막으로 감정 탭에 진입했을 당시의 "주 시작일(월요일)" 키.
    const WEEK_VISIT_STORAGE_KEY = 'emotionTab.lastVisitedWeekStart';

    const EMOTIONS = [
        { id: 'yellow', color: 'var(--emo-yellow)', label: '설렘' },
        { id: 'sky',    color: 'var(--emo-sky)',    label: '평온' },
        { id: 'red',    color: 'var(--emo-red)',    label: '화남' },
        { id: 'indigo', color: 'var(--emo-indigo)', label: '슬픔' },
        { id: 'purple', color: 'var(--emo-purple)', label: '불안' },
        { id: 'green',  color: 'var(--emo-green)',  label: '희망' },
        { id: 'gray',   color: 'var(--emo-gray)',   label: '무기력' },
        { id: 'pink',   color: 'var(--emo-pink)',   label: '고마움' },
        { id: 'orange', color: 'var(--emo-orange)', label: '놀람' },
        { id: 'brown',  color: 'var(--emo-brown)',  label: '지루함' },
    ];

    // TODO(backend): 실제 [감정 색상 조합 매칭 테이블] 데이터로 교체.
    // key = 선택한 emotion id들을 정렬 후 '+'로 join
    const BANDAGE_TABLE = {
        'pink+yellow': {
            id: 'star-glitter',
            gradient: ['var(--emo-yellow)', 'var(--emo-pink)'], // image 로드 실패 시 대비용 폴백
            image: '../assets/img/bandage-star.png',
            name: '반짝반짝 작은 별창고',
            description: '오늘 하루,\n나만의 속도로 루틴을 마친 당신에게\n반짝반짝 빛나는 작은 별 반창고를 붙여드릴게요.\n오늘도 무사히 마음을 지켜내어 고마워요.',
        },
    };

    function fallbackBandage(selectedIds) {
        // [버그 수정] selectedIds는 Set인데 Array 전용 메서드인 .includes()를 호출하고 있어서
        // "TypeError: selectedIds.includes is not a function"이 던져지고 있었음.
        // 이 에러가 matchBandage()의 await 체인 안에서 처리되지 않은 채로 reject 되면서
        // handleSelectComplete()의 goToStep('result')가 끝내 실행되지 않아
        // "반창고 만드는 중..." 로딩 화면에서 멈춰버리는 문제로 이어졌음(테이블에 없는 조합을 고를 때마다 재현).
        // Set은 .has()로 확인해야 하므로 이를 사용하도록 수정.
        const selected = EMOTIONS.filter((e) => selectedIds.has(e.id));
        const gradient = selected.map((e) => e.color);
        const labelText = selected.map((e) => e.label).join(' · ');
        return {
            id: 'mix-' + [...selectedIds].sort().join('-'),
            gradient: gradient.length ? gradient : ['var(--emo-gray)'],
            name: `${selected[0]?.label ?? '오늘'}의 반창고`,
            description: `오늘은 ${labelText} 감정을 느낀 하루였네요. 어떤 감정이든 다 소중해요. 이 반창고가 오늘 하루를 잘 마무리하는 데 작은 위로가 되길 바라요.`,
        };
    }

    // TODO(backend): 실제 [주간 반창고 상자] 데이터로 교체.
    // 상자에 아무 반창고도 없으면 color를 null로 두면 "빈 상자" 예외처리가 렌더링됨.
    // [기존 고정 배열 대신] 현재 날짜를 기준으로 이번 달의 주차들을 동적으로 계산하는 함수
    // 현재 날짜 기반으로 [이전 2주, 이번 주, 다음 2주] 총 5개 주차 데이터를 동적 계산하는 함수
    function generateRelativeWeeks() {
        const weeks = [];
        
        // 기준점: 이전 2주(-2), 이전 1주(-1), 이번 주(0), 다음 1주(+1), 다음 2주(+2)
        for (let offset = -2; offset <= 2; offset++) {
            const targetDate = new Date();
            // 1주일(7일) 단위로 날짜를 더하거나 빼서 대상 주간 도출
            targetDate.setDate(targetDate.getDate() + (offset * 7));
            
            const year = targetDate.getFullYear();
            const month = targetDate.getMonth() + 1; // 1월 = 1
            
            // 해당 날짜가 그 달의 몇 번째 주차인지 계산하는 계산식
            const firstDayOfMonth = new Date(year, targetDate.getMonth(), 1);
            const dateNum = targetDate.getDate();
            const startWeekDay = firstDayOfMonth.getDay(); // 1일의 요일 (0:일, 1:월...)
            const weekIndex = Math.ceil((dateNum + startWeekDay) / 7);

            weeks.push({
                month: month,              // 활성화되었을 때 노출할 달 데이터 (ex: 7)
                weekNumLabel: `${weekIndex}주차`, // 비활성화 상태일 때의 라벨 (ex: "4주차")
                isCurrentWeek: offset === 0, // 이번 주 여부 플래그
                // 테스트용 샘플 색상: 이번 주(offset 0)에만 색 그라디언트를 입히고 나머지는 빈 상자로 세팅
                color: offset === 0 ? 'linear-gradient(135deg, var(--emo-yellow), var(--emo-pink))' : null
            });
        }
        return weeks;
    }

    // 동적 생성 배열 실행
    const WEEK_TABS = generateRelativeWeeks();

    // 앱의 상태 관리 객체
    const state = {
        step: 'gate',
        selected: new Set(),
        achievementRate: 56,
        activeWeekIndex: 2 // [이전2주, 이전1주, 이번주, 다음1주, 다음2주] 배열에서 인덱스 2가 '이번 주'입니다.
    };

    // TODO(backend): Django API 연동 지점 - GET /api/routines/today-rate
    async function fetchTodayAchievementRate() {
        return 56; // 목업값 (시안 기준)
    }

    // TODO(backend): Django API 연동 지점 - POST /api/emotions/match
    // body: { emotionIds: string[] } -> [감정 색상 조합 매칭 테이블] 조회
    async function matchBandage(selectedIds) {
        const key = [...selectedIds].sort().join('+');
        await wait(1400); // '반창고 제조중...' 연출용 딜레이
        return BANDAGE_TABLE[key] ?? fallbackBandage(selectedIds);
    }

    function wait(ms) {
        return new Promise((resolve) => setTimeout(resolve, ms));
    }

    // ---------- 주 변경 판별 유틸 ----------
    // 기준 날짜가 속한 주의 "월요일" 날짜를 YYYY-MM-DD 키로 반환.
    // 이 키가 이전에 저장된 키와 다르면 "주가 바뀌었다"고 판단한다.
    function getWeekStartKey(date) {
        const d = new Date(date);
        const day = d.getDay(); // 0(일) ~ 6(토)
        const diffToMonday = day === 0 ? -6 : 1 - day;
        d.setDate(d.getDate() + diffToMonday);
        d.setHours(0, 0, 0, 0);
        return d.toISOString().slice(0, 10);
    }

    function readLastVisitedWeekKey() {
        try {
            return localStorage.getItem(WEEK_VISIT_STORAGE_KEY);
        } catch (e) {
            return null;
        }
    }

    function writeLastVisitedWeekKey(key) {
        try {
            localStorage.setItem(WEEK_VISIT_STORAGE_KEY, key);
        } catch (e) {
            /* localStorage 접근 불가 환경(사파리 프라이빗 모드 등) - 트리거는 세션 내에서만 동작 */
        }
    }

    function setDotRingVars(el, count, index) {
        el.style.setProperty('--count', count);
        el.style.setProperty('--i', index);
    }

    // ---------- 1) 게이트(잠금) 화면 ----------
    function renderGate() {
        stepContainer.classList.remove('is-top-aligned');
        backBtn.classList.remove('hidden');
        backBtn.onclick = () => {
            location.href = 'home.html'; // 홈 화면
        };

        const isUnlocked = state.achievementRate >= GATE_THRESHOLD;

        const ring = document.createElement('div');
        ring.className = 'dot-ring dot-ring--glow';
        for (let i = 0; i < 10; i += 1) {
            const dot = document.createElement('div');
            dot.className = 'dot-ring__item';
            setDotRingVars(dot, 10, i);
            ring.appendChild(dot);
        }

        const center = document.createElement('div');
        center.className = 'dot-ring__center';
        center.innerHTML = `현재 달성률<strong>${state.achievementRate}%</strong>`;
        ring.appendChild(center);

        const message = isUnlocked
            ? el('p', 'gate-message is-unlocked', '오늘의 루틴을 80% 이상 달성했어요!<br>오늘의 반창고를 만들어볼까요?', true)
            : el('p', 'gate-message', `루틴의 ${GATE_THRESHOLD}% 이상을<br>달성하면 작성할 수 있어요.`, true);

        const stage = el('div', 'ring-stage');
        stage.appendChild(message);
        stage.appendChild(ring);
        stepContainer.replaceChildren(stage);

        // 감정 태깅-2 진입 전 단계: 달성률 충족 시에만 노출되는 CTA
        if (isUnlocked) {
            const makeBtn = document.createElement('button');
            makeBtn.type = 'button';
            makeBtn.className = 'btn btn-primary';
            makeBtn.textContent = '반창고 만들기';
            makeBtn.addEventListener('click', () => goToStep('select'));

            const bar = el('div', 'bottom-action-bar');
            bar.appendChild(makeBtn);
            stepContainer.appendChild(bar);
        }
    }

    // ---------- 2) 감정 동그라미 선택 화면 ----------
    function renderSelect() {
        stepContainer.classList.remove('is-top-aligned');
        backBtn.classList.remove('hidden');
        backBtn.onclick = () => goToStep('gate'); // '홈으로 돌아가기'/주간 탭을 제외한 모든 이동은 게이트로

        const ring = document.createElement('div');
        ring.className = 'dot-ring dot-ring--selectable';

        EMOTIONS.forEach((emotion, i) => {
            const dot = document.createElement('button');
            dot.type = 'button';
            dot.className = 'dot-ring__item';
            dot.style.setProperty('--dot-color', emotion.color);
            dot.setAttribute('aria-label', emotion.label);
            dot.setAttribute('aria-pressed', state.selected.has(emotion.id) ? 'true' : 'false');
            if (state.selected.has(emotion.id)) dot.classList.add('is-selected');
            setDotRingVars(dot, EMOTIONS.length, i);

            dot.addEventListener('click', () => {
                if (state.selected.has(emotion.id)) {
                    state.selected.delete(emotion.id);
                } else {
                    state.selected.add(emotion.id);
                }
                renderSelect();
            });

            ring.appendChild(dot);
        });

        const completeBtn = document.createElement('button');
        completeBtn.type = 'button';
        completeBtn.className = 'btn btn-primary';
        completeBtn.textContent = '완료';
        completeBtn.disabled = state.selected.size < 1; // 감정 태깅-2 예외처리: 최소 1개
        completeBtn.addEventListener('click', handleSelectComplete);

        const actions = el('div', 'bottom-action-bar');
        actions.appendChild(completeBtn);

        const stage = el('div', 'ring-stage');
        stage.appendChild(el('p', 'select-message', '오늘 하루도 루틴을 수행하시느라<br>수고하셨습니다', true));
        stage.appendChild(ring);
        stage.appendChild(el('p', 'select-footer-message', '오늘 하루의 기분을 나타내는 색을<br>골라 담아주세요!', true));

        stepContainer.replaceChildren(stage);
        stepContainer.appendChild(actions);
    }

    async function handleSelectComplete() {
        goToStep('loading');

        state.bandage = await matchBandage(state.selected);

        goToStep('result');
    }

    // ---------- 3) 반창고 제조중 ----------
    function renderLoading() {
        stepContainer.classList.remove('is-top-aligned');
        backBtn.classList.add('hidden');

        const dots = document.createElement('div');
        dots.className = 'loading-dots';
        for (let i = 0; i < 3; i += 1) dots.appendChild(document.createElement('span'));

        const wrapper = el('div', 'loading-step');
        wrapper.appendChild(dots);
        wrapper.appendChild(el('p', 'loading-label', '반창고 제조중...'));

        stepContainer.replaceChildren(wrapper);
    }

    // ---------- 4) 반창고 결과 (감정 태깅-3/4/5) ----------
    function renderResult() {
        stepContainer.classList.remove('is-top-aligned');
        backBtn.classList.remove('hidden');
        backBtn.onclick = () => goToStep('gate'); // '홈으로 돌아가기'/주간 탭을 제외한 모든 이동은 게이트로

        const { gradient, name, description, image } = state.bandage;

        let bandageEl;
        if (image) {
            // 실제 반창고 사진(예: 별무늬 반창고)이 지정된 경우 이미지를 그대로 사용
            bandageEl = document.createElement('img');
            bandageEl.className = 'bandage bandage--photo';
            bandageEl.src = image;
            bandageEl.alt = name;
            // 이미지 로드 실패 시 기존 그라디언트 박스로 자동 대체
            bandageEl.onerror = () => {
                const fallbackEl = document.createElement('div');
                fallbackEl.className = 'bandage';
                fallbackEl.style.background = gradient.length > 1
                    ? `linear-gradient(135deg, ${gradient.join(', ')})`
                    : gradient[0];
                bandageEl.replaceWith(fallbackEl);
            };
        } else {
            bandageEl = document.createElement('div');
            bandageEl.className = 'bandage';
            bandageEl.style.background = gradient.length > 1
                ? `linear-gradient(135deg, ${gradient.join(', ')})`
                : gradient[0];
        }

        const wrapper = el('div', 'result-step');
        wrapper.appendChild(bandageEl);
        wrapper.appendChild(el('p', 'result-label', '오늘의 반창고 :'));
        wrapper.appendChild(el('p', 'result-title', name));
        wrapper.appendChild(el('div', 'result-card', description));

        // 온보딩(.overlay)/게이트(.gate-overlay)와 동일한 방식으로 화면(390px 프레임) 정중앙에
        // 원형 그라디언트를 까는 하늘색 배경 오버레이
        const overlay = el('div', 'result-overlay');
        overlay.appendChild(wrapper);

        stepContainer.replaceChildren(overlay);
    }

    // =====================================================
    // 5) 일주일 종료 안내
    // =====================================================
    function renderWeekIntro() {
        stepContainer.classList.remove('is-top-aligned');
        backBtn.classList.add('hidden');

        // TODO(backend): 실제 로그인 유저 이름으로 교체
        const userName = 'OO';

        const overlay = el('div', 'week-overlay');
        const text = el(
            'p',
            'week-overlay__text',
            `<strong>${userName}님</strong>오늘부로 일주일이 종료되었어요!<br>이번 주, 한 주의 반창고를 담아드릴게요!`,
            true
        );
        overlay.appendChild(text);
        overlay.addEventListener('click', () => goToStep('week-pack'));

        stepContainer.replaceChildren(overlay);

        setTimeout(() => {
            if (state.step === 'week-intro') goToStep('week-pack');
        }, 1800);
    }

    // =====================================================
    // 6) 상자에 담는 중 (연출용 트랜지션)
    // 한 주간 모은 감정 동그라미들이 상자로 모이는 짧은 연출.
    // =====================================================
    function renderWeekPack() {
        stepContainer.classList.remove('is-top-aligned');
        backBtn.classList.add('hidden');

        const overlay = el('div', 'week-overlay');
        overlay.innerHTML = `
            <div class="pack-shape pack-shape--circle-lg"></div>
            <div class="pack-shape pack-shape--circle-sm"></div>
            <div class="pack-shape pack-shape--pill-a"></div>
            <div class="pack-shape pack-shape--pill-b"></div>
            <div class="pack-box"></div>
        `;

        stepContainer.replaceChildren(overlay);

        setTimeout(() => {
            if (state.step === 'week-pack') goToStep('week-result');
        }, 1900);
    }

    // ---------- 7) 주간 상자 결과 함수 내부 수정 ----------
    function renderWeekResult() {
        stepContainer.classList.add('is-top-aligned');
        backBtn.classList.remove('hidden');
        backBtn.onclick = () => goToStep('gate');

        const today = new Date();
        const dayName = today.toLocaleDateString('en-US', { weekday: 'long' }).toUpperCase();
        const dateLabel = today
            .toLocaleDateString('en-US', { day: '2-digit', month: 'short', year: 'numeric' })
            .replace(',', ' .');

        const header = el('div', 'week-header');
        header.appendChild(el('p', 'week-header__day', dayName));
        header.appendChild(el('p', 'week-header__date', dateLabel));

        const tabs = document.createElement('div');
        tabs.className = 'week-tabs';
        const tabLabels = document.createElement('div');
        tabLabels.className = 'week-tabs__labels';

        WEEK_TABS.forEach((week, i) => {
            const tabBtn = document.createElement('button');
            tabBtn.type = 'button';
            if (i === state.activeWeekIndex) tabBtn.classList.add('is-active');

            // 외부 카드 컨테이너 (.tab-card)
            const cardEl = el('div', 'tab-card');
            // 내부 핵심 상자 컨테이너 (.tab-card__inner)
            const innerBoxEl = el('div', 'tab-card__inner');

            // 획득한 상자 색상이 매핑되어 있다면 해당 미니 박스에 배경색 입히기
            if (week.color) {
                innerBoxEl.style.background = week.color;
            } else {
                // 상자가 비어있다면 연한 회색 레이아웃 유지 기본 세팅
                innerBoxEl.style.backgroundColor = '#FFFFFF';
            }

            cardEl.appendChild(innerBoxEl);
            tabBtn.appendChild(cardEl);

            tabBtn.addEventListener('click', () => {
                state.activeWeekIndex = i;
                renderWeekResult();
            });
            tabs.appendChild(tabBtn);

            // 하단 텍스트 라벨 분리 배치
            // 활성 탭은 시안처럼 "N월 M주차", 나머지는 "M주차"만 표기.
            const isActiveTab = i === state.activeWeekIndex;
            const displayLabel = isActiveTab
                ? `${week.month}월 ${week.weekNumLabel}`
                : week.weekNumLabel;
            const labelSpan = el('span', isActiveTab ? 'is-active' : '', displayLabel);
            tabLabels.appendChild(labelSpan);
        });

        const activeWeek = WEEK_TABS[state.activeWeekIndex];
        const box = el('div', 'week-box' + (activeWeek.color ? '' : ' is-empty'));
        if (activeWeek.color) box.style.background = activeWeek.color;

        const message = activeWeek.color
            ? el('p', 'week-message', '이번 주는 <strong>OO색</strong> 상자에 담아드렸어요.<br>다음 한 주도 잘 부탁드려요!', true)
            : el('p', 'week-message', '이번 주는 담긴 반창고가 없어요.<br>다음 주는 조금 더 마음을 들여다봐요.', true);

        const homeBtn = document.createElement('button');
        homeBtn.type = 'button';
        homeBtn.className = 'btn btn-primary';
        homeBtn.textContent = '홈으로 돌아가기';
        homeBtn.addEventListener('click', () => {
            location.href = 'home.html';
        });
        const actions = el('div', 'bottom-action-bar');
        actions.appendChild(homeBtn);

        const wrapper = el('div', 'week-result-step');
        wrapper.appendChild(header);
        wrapper.appendChild(tabs);
        wrapper.appendChild(tabLabels);
        wrapper.appendChild(box);
        wrapper.appendChild(message);

        stepContainer.replaceChildren(wrapper);
        stepContainer.appendChild(actions);
    }

    // ---------- utils ----------
    function el(tag, className, html, isHTML) {
        const node = document.createElement(tag);
        if (className) node.className = className;
        if (html != null) {
            if (isHTML) node.innerHTML = html;
            else node.textContent = html;
        }
        return node;
    }

    // ---------- step router ----------
    const STEP_RENDERERS = {
        gate: renderGate,
        select: renderSelect,
        loading: renderLoading,
        result: renderResult,
        'week-intro': renderWeekIntro,
        'week-pack': renderWeekPack,
        'week-result': renderWeekResult,
    };

    function goToStep(step) {
        // 결과/로딩 화면으로 QA 패널에서 바로 점프하는 경우를 대비해
        // 감정이 하나도 선택되지 않았다면 데모용 기본값을 채워준다.
        if ((step === 'loading' || step === 'result') && state.selected.size === 0) {
            state.selected = new Set(['yellow', 'pink']);
        }
        if (step === 'result' && !state.bandage) {
            const key = [...state.selected].sort().join('+');
            state.bandage = BANDAGE_TABLE[key] ?? fallbackBandage(state.selected);
        }

        state.step = step;
        const render = STEP_RENDERERS[step];
        if (render) render();
    }

    async function init() {
        state.achievementRate = await fetchTodayAchievementRate();
        setupTestPanel();
        enterEmotionTab();
    }

    // =====================================================
    // 감정 탭 진입 트리거
    // 조건: "주가 바뀐 이후 첫 감정 탭 진입"일 때만
    //       주간 상자 만들기 플로우(감정탭 5-6-7: week-intro -> week-pack -> week-result)로 진입.
    //       그 외(같은 주 재방문 / 최초 방문)에는 평소처럼 게이트 화면으로 진입.
    // =====================================================
    function enterEmotionTab() {
        const currentWeekKey = getWeekStartKey(new Date());
        const lastVisitedWeekKey = readLastVisitedWeekKey();

        const isWeekChanged = lastVisitedWeekKey !== null && lastVisitedWeekKey !== currentWeekKey;

        // 이번 진입을 "현재 주 방문"으로 기록 -> 같은 주 안에서는 다시 트리거되지 않음
        writeLastVisitedWeekKey(currentWeekKey);

        if (isWeekChanged) {
            goToStep('week-intro');
        } else {
            goToStep('gate');
        }
    }

    // =====================================================
    // 테스트용 트리거 패널 (dev-only)
    // =====================================================
    function setupTestPanel() {
        const toggle = document.getElementById('testToggle');
        const panel = document.getElementById('testPanel');
        const closeBtn = document.getElementById('testPanelClose');
        const rateInput = document.getElementById('testRate');
        const rateValue = document.getElementById('testRateValue');

        toggle.addEventListener('click', () => panel.classList.toggle('hidden'));
        closeBtn.addEventListener('click', () => panel.classList.add('hidden'));

        rateInput.addEventListener('input', () => {
            state.achievementRate = Number(rateInput.value);
            rateValue.textContent = `${state.achievementRate}%`;
            if (state.step === 'gate') renderGate();
        });

        panel.querySelectorAll('[data-goto]').forEach((btn) => {
            btn.addEventListener('click', () => goToStep(btn.dataset.goto));
        });

        panel.querySelectorAll('[data-week-preview]').forEach((btn) => {
            btn.addEventListener('click', () => {
                const mode = btn.dataset.weekPreview;
                WEEK_TABS[state.activeWeekIndex].color = mode === 'filled'
                    ? 'linear-gradient(135deg, var(--emo-yellow), var(--emo-pink))'
                    : null;
                goToStep('week-result');
            });
        });

        // "다음 감정 탭 진입을 '주 바뀐 후 첫 진입'으로 만들기"
        // -> 저장된 마지막 방문 주(week key)를 지난주로 되돌려서,
        //    다음 진입(새로고침) 시 주간 상자 만들기 플로우가 트리거되도록 함.
        const simulateBtn = document.getElementById('testSimulateWeekChange');
        if (simulateBtn) {
            simulateBtn.addEventListener('click', () => {
                const oneWeekAgo = new Date(Date.now() - 7 * 24 * 60 * 60 * 1000);
                writeLastVisitedWeekKey(getWeekStartKey(oneWeekAgo));
                alert('설정 완료! 페이지를 새로고침하면 "주 바뀐 후 첫 진입" 플로우(일주일 종료 안내 -> 상자 담기 -> 주간 결과)가 실행됩니다.');
            });
        }

        // "방문 기록 초기화(항상 게이트로)"
        // -> 저장된 방문 기록을 지워서, 다음 진입이 항상 "최초 방문"으로 처리되어
        //    게이트 화면으로만 진입하도록 함(주간 트리거 발동 안 함).
        const resetBtn = document.getElementById('testResetWeekVisit');
        if (resetBtn) {
            resetBtn.addEventListener('click', () => {
                try {
                    localStorage.removeItem(WEEK_VISIT_STORAGE_KEY);
                } catch (e) {
                    /* noop */
                }
                alert('방문 기록을 초기화했습니다. 다음 진입은 항상 게이트 화면으로 이동합니다.');
            });
        }
    }

    init();
})();