// 반창고 모음

(() => {
    const backBtn = document.getElementById('backBtn');

    // ------------------------------------------------------------------
    // 뒤로가기
    // ------------------------------------------------------------------
    backBtn.addEventListener('click', () => {
        history.back();
    });

    // ------------------------------------------------------------------
    // 별 아이콘: 클릭 시 아이콘만 채워짐/비워짐으로 전환 (저장 동작 없음)
    // ------------------------------------------------------------------
    document.querySelectorAll('.band-star').forEach((btn) => {
        btn.addEventListener('click', () => {
            const icon = btn.querySelector('.band-star-icon');
            const isOn = btn.getAttribute('aria-pressed') === 'true';

            btn.setAttribute('aria-pressed', String(!isOn));
            icon.src = isOn ? icon.dataset.outlineSrc : icon.dataset.fillSrc;
        });
    });
})();