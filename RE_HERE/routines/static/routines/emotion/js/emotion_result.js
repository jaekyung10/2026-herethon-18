// 감정 태깅-3: 반창고 결과
// Bandage 모델에 이미지 필드가 없으므로, 선택한 감정들의 실제 색상(hex)을 이어붙인
// 그라디언트를 반창고에 입힌다. (기존 emotion.js의 fallbackBandage()와 동일한 방식)
(() => {
    const bandageEl = document.getElementById('bandageEl');
    if (!bandageEl) return;

    const colors = (bandageEl.dataset.emotionColors || '')
        .trim()
        .split(/\s+/)
        .filter(Boolean);

    if (colors.length === 0) return; // 색을 찾지 못하면 CSS 기본값(회색) 유지

    bandageEl.style.background = colors.length > 1
        ? `linear-gradient(135deg, ${colors.join(', ')})`
        : colors[0];
})();