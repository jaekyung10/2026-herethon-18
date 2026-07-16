(() => {
    const bandageEl = document.getElementById('bandageEl');
    if (!bandageEl) return;

    // 실제 이미지가 있으면(bandage.image) 그대로 두고, 없을 때만 색상 그라디언트 적용
    if (bandageEl.querySelector('.bandage__img')) return;

    const colors = (bandageEl.dataset.emotionColors || '')
        .trim()
        .split(/\s+/)
        .filter(Boolean);

    if (colors.length === 0) return;

    bandageEl.style.background = colors.length > 1
        ? `linear-gradient(135deg, ${colors.join(', ')})`
        : colors[0];
})();