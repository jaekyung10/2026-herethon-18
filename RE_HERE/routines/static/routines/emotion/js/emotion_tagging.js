// 감정 태깅-2: 감정 동그라미 선택
// 예외처리(기능명세서): 감정을 고르지 않으면 완료 버튼 비활성화(최소 1개)
(() => {
    const form = document.getElementById('emotionForm');
    if (!form) return; // 게이트(잠금) 화면에서는 폼이 없음

    const checkboxes = form.querySelectorAll('.dot-ring__input');
    const completeBtn = document.getElementById('completeBtn');
    const backBtn = document.getElementById('backBtn');
    const loadingStep = document.getElementById('loadingStep');

    // 기존 emotion.js matchBandage()의 '반창고 제조중...' 연출 딜레이(1.4초)와 동일
    const LOADING_DELAY_MS = 1400;

    function syncState() {
        let checkedCount = 0;

        checkboxes.forEach((checkbox) => {
            const label = checkbox.closest('.dot-ring__item');
            if (checkbox.checked) {
                checkedCount += 1;
                label.classList.add('is-selected');
            } else {
                label.classList.remove('is-selected');
            }
        });

        completeBtn.disabled = checkedCount < 1;
    }

    checkboxes.forEach((checkbox) => {
        checkbox.addEventListener('change', syncState);
    });

    // 완료 제출 시: 실제 서버 제출 전, 잠깐 '반창고 제조중...' 화면을 보여준 뒤 진짜로 제출한다.
    // (서버는 POST를 받는 즉시 결과로 리다이렉트하므로, 로딩 연출은 순수 프론트 전용)
    form.addEventListener('submit', (event) => {
        if (form.dataset.readyToSubmit === 'true') return; // 연출이 끝난 뒤의 실제 제출은 그대로 통과

        event.preventDefault();
        if (backBtn) backBtn.classList.add('hidden');
        loadingStep.classList.remove('hidden');

        setTimeout(() => {
            form.dataset.readyToSubmit = 'true';
            form.submit();
        }, LOADING_DELAY_MS);
    });

    syncState();
})();