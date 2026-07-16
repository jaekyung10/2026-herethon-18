// 마이페이지

(() => {
    const settingsBtn = document.getElementById('settingsBtn');
    const settingsPopover = document.getElementById('settingsPopover');
    const editProfileBtn = document.getElementById('editProfileBtn');

    const withdrawBtn = document.getElementById('withdrawBtn');
    const withdrawModal = document.getElementById('withdrawModal');
    const withdrawCloseBtn = document.getElementById('withdrawCloseBtn');
    const withdrawConfirmBtn = document.getElementById('withdrawConfirmBtn');

    const feedbackBtn = document.getElementById('feedbackBtn');
    const feedbackModal = document.getElementById('feedbackModal');
    const feedbackTextarea = document.getElementById('feedbackTextarea');
    const feedbackCancelBtn = document.getElementById('feedbackCancelBtn');
    const feedbackSubmitBtn = document.getElementById('feedbackSubmitBtn');

    const wishActivityCard = document.getElementById('wishActivityCard');
    const wishCounselorCard = document.getElementById('wishCounselorCard');
    const favoritesModal = document.getElementById('favoritesModal');
    const favoritesModalBody = document.getElementById('favoritesModalBody');

    const backBtn = document.getElementById('backBtn');
    const toast = document.getElementById('toast');
    let toastTimer = null;

    function showToast(message, duration = 2200) {
        toast.textContent = message;
        toast.classList.add('is-visible');
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => toast.classList.remove('is-visible'), duration);
    }

    function closeAllPopovers() {
        settingsPopover.classList.add('hidden');
    }

    function openModal(modalEl) {
        modalEl.classList.remove('hidden');
        document.body.style.overflow = 'hidden';
    }

    function closeModal(modalEl) {
        modalEl.classList.add('hidden');
        document.body.style.overflow = '';
    }

    // ------------------------------------------------------------------
    // 설정(⚙) 팝오버
    // ------------------------------------------------------------------
    settingsBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        const willOpen = settingsPopover.classList.contains('hidden');
        closeAllPopovers();
        if (willOpen) settingsPopover.classList.remove('hidden');
    });

    document.addEventListener('click', closeAllPopovers);

    document.getElementById('avatarBtn').addEventListener('click', () => {
        showToast('프로필 사진 변경 기능은 준비 중이에요.');
    });

    editProfileBtn.addEventListener('click', () => {
        closeAllPopovers();
        showToast('프로필 수정 기능은 준비 중이에요.');
    });

    // ------------------------------------------------------------------
    // FAQ 아코디언
    // ------------------------------------------------------------------
    document.querySelectorAll('.faq-toggle').forEach((btn) => {
        btn.addEventListener('click', () => {
            const key = btn.dataset.faq;
            const answer = document.getElementById(`faq-${key}`);
            const isOpen = !answer.classList.contains('hidden');
            answer.classList.toggle('hidden');
            btn.setAttribute('aria-expanded', String(!isOpen));
        });
    });

    // ------------------------------------------------------------------
    // 탈퇴하기 모달
    // ------------------------------------------------------------------
    withdrawBtn.addEventListener('click', () => openModal(withdrawModal));
    withdrawCloseBtn.addEventListener('click', () => closeModal(withdrawModal));

    withdrawConfirmBtn.addEventListener('click', () => {
        closeModal(withdrawModal);
        showToast('회원 탈퇴 기능은 아직 준비 중이에요.');
    });

    // ------------------------------------------------------------------
    // 서비스 의견 남기기 모달
    // ------------------------------------------------------------------
    feedbackBtn.addEventListener('click', () => {
        feedbackTextarea.value = '';
        openModal(feedbackModal);
    });

    feedbackCancelBtn.addEventListener('click', () => closeModal(feedbackModal));

    feedbackSubmitBtn.addEventListener('click', () => {
        const content = feedbackTextarea.value.trim();
        if (!content) {
            showToast('의견을 입력해주세요.');
            return;
        }
        closeModal(feedbackModal);
        showToast('의견 저장 기능은 아직 준비 중이에요.');
    });

    // ------------------------------------------------------------------
    // 마이페이지-1: 찜한 활동 / 찜한 상담사 -> 모달로 열기
    // ------------------------------------------------------------------
    async function openFavoritesModal(url) {
        favoritesModalBody.innerHTML = '';
        openModal(favoritesModal);

        try {
            const res = await fetch(url, {
                headers: { 'X-Requested-With': 'XMLHttpRequest' },
            });

            if (!res.ok) throw new Error('요청 실패');

            const html = await res.text();
            const doc = new DOMParser().parseFromString(html, 'text/html');
            const modalCard = doc.querySelector('.fav-modal-card');

            if (!modalCard) throw new Error('fav-modal-card 없음');

            favoritesModalBody.innerHTML = modalCard.innerHTML;
        } catch (err) {
            closeModal(favoritesModal);
            showToast('목록을 불러오지 못했어요. 잠시 후 다시 시도해주세요.');
        }
    }

    wishActivityCard.addEventListener('click', (e) => {
        e.preventDefault();
        openFavoritesModal(wishActivityCard.href);
    });

    wishCounselorCard.addEventListener('click', (e) => {
        e.preventDefault();
        openFavoritesModal(wishCounselorCard.href);
    });

    // favoritesModalBody 안에서 fetch로 가져온 콘텐츠의 닫기 버튼(.fav-modal-close-btn)을 클릭하면
    // 원래는 accounts:mypage로 페이지 이동하는 링크지만, 모달 안에서는 페이지 이동 대신 모달만 닫음
    favoritesModalBody.addEventListener('click', (e) => {
        const closeBtn = e.target.closest('.fav-modal-close-btn');
        if (closeBtn) {
            e.preventDefault();
            closeModal(favoritesModal);
        }
    });

    // ------------------------------------------------------------------
    // 뒤로가기
    // ------------------------------------------------------------------
    backBtn.addEventListener('click', () => {
        history.back();
    });
})();