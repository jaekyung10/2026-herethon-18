// 일주일 종료 안내: 오버레이를 클릭하거나 1.8초가 지나면 자동으로
// 상자 포장 화면(weekly_box_loading)으로 이동한다. (기존 emotion.js renderWeekIntro 동일)
(() => {
    const overlay = document.getElementById('weekOverlay');
    const confirmBtn = document.getElementById('confirmBtn');
    if (!overlay || !confirmBtn) return;

    const nextUrl = confirmBtn.getAttribute('href');
    let navigated = false;

    function goNext() {
        if (navigated) return;
        navigated = true;
        window.location.href = nextUrl;
    }

    overlay.addEventListener('click', goNext);
    setTimeout(goNext, 1800);
})();
