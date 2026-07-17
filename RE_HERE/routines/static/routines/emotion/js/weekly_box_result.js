// 7) 주간 상자 결과 - 주간 히스토리 탭
// 시안 기준: [이전 2주, 이전 1주, 이번 주, 다음 1주, 다음 2주] 총 5칸.
// 색/링크 데이터는 하드코딩하지 않고, 서버가 내려준 WeeklyBox 기록(#weekBoxData)에서
// "주 시작일(월요일)"로 매칭한다. 기록이 없는 주(미래 주 포함)는 빈 칸이고 링크도 걸지 않는다.
// (Django 템플릿에서는 날짜 연산이 불가능해서 이 부분만 JS로 계산한다)
(() => {
    const tabsEl = document.getElementById('weekTabs');
    const labelsEl = document.getElementById('weekTabLabels');
    const dataEl = document.getElementById('weekBoxData');

    if (!tabsEl || !labelsEl || !dataEl) return;

    // 배열 인덱스 2가 '이번 주'
    const WEEK_OFFSETS = [-2, -1, 0, 1, 2];

    // 'YYYY-MM-DD' -> Date
    // new Date('YYYY-MM-DD')는 UTC로 해석되어 KST에서 하루 밀릴 수 있으므로 직접 파싱한다.
    function parseDate(text) {
        if (!text) return null;

        const [year, month, day] = text.split('-').map(Number);
        if (!year || !month || !day) return null;

        return new Date(year, month - 1, day);
    }

    // Date -> 'YYYY-MM-DD' (서버가 내려준 week_start 키와 맞추기 위한 포맷)
    function toWeekKey(date) {
        const year = date.getFullYear();
        const month = String(date.getMonth() + 1).padStart(2, '0');
        const day = String(date.getDate()).padStart(2, '0');

        return `${year}-${month}-${day}`;
    }

    // 해당 날짜가 그 달의 몇 번째 주차인지 (기존 emotion.js generateRelativeWeeks 계산식과 동일)
    function getWeekIndex(date) {
        const firstDayOfMonth = new Date(date.getFullYear(), date.getMonth(), 1);

        return Math.ceil((date.getDate() + firstDayOfMonth.getDay()) / 7);
    }

    let boxes = [];

    try {
        boxes = JSON.parse(dataEl.textContent) || [];
    } catch (error) {
        boxes = []; // 데이터를 못 읽으면 전부 빈 칸으로 렌더링
    }

    // week_start(YYYY-MM-DD) -> 상자 기록
    const boxByWeekStart = new Map(
        boxes.map((box) => [box.week_start, box])
    );

    const currentWeekStart = parseDate(tabsEl.dataset.currentWeek);
    const selectedWeekKey = tabsEl.dataset.selectedWeek || '';

    if (!currentWeekStart) return;

    WEEK_OFFSETS.forEach((offset) => {
        const weekStart = new Date(currentWeekStart);
        weekStart.setDate(weekStart.getDate() + offset * 7);

        const weekKey = toWeekKey(weekStart);
        const box = boxByWeekStart.get(weekKey) || null;
        const colorCode = box && box.color_code ? box.color_code : '';
        const isActive = weekKey === selectedWeekKey;

        // ---------- 탭 카드 ----------
        const tab = document.createElement('a');

        // 상자 기록이 없는 주는 열 수 없으므로 href를 걸지 않는다 (미래 주 포함)
        if (box) {
            tab.href = `?week=${weekKey}`;
        }

        if (isActive) {
            tab.classList.add('is-active');
        }

        const card = document.createElement('div');
        card.className = 'tab-card';

        const inner = document.createElement('div');
        inner.className = 'tab-card__inner';

        if (colorCode) {
            // CSS가 var(--box-color)로 색을 읽으므로 커스텀 프로퍼티로 주입한다
            inner.style.setProperty('--box-color', colorCode);
        } else {
            inner.classList.add('is-empty');
        }

        const cardLabel = document.createElement('span');
        cardLabel.className = 'tab-card__label';
        cardLabel.textContent = 'EMOTION';

        inner.appendChild(cardLabel);
        card.appendChild(inner);
        tab.appendChild(card);
        tabsEl.appendChild(tab);

        // ---------- 하단 텍스트 라벨 ----------
        // 시안: 선택된 주만 "5월 4주차", 나머지는 "4주차"
        const weekIndex = getWeekIndex(weekStart);

        const labelEl = document.createElement('span');

        if (isActive) {
            labelEl.classList.add('is-active');
            labelEl.textContent = `${weekStart.getMonth() + 1}월 ${weekIndex}주차`;
        } else {
            labelEl.textContent = `${weekIndex}주차`;
        }

        labelsEl.appendChild(labelEl);
    });
})();
