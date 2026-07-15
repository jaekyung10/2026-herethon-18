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
    }

    function closeModal(modalEl) {
        modalEl.classList.add('hidden');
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
    // TODO(backend): accounts.views에 탈퇴 처리 뷰 + urls.py에 accounts:withdraw 추가되면
    // 이 confirm 버튼을 폼 submit(POST)으로 교체해주세요.
    // ------------------------------------------------------------------
    withdrawBtn.addEventListener('click', () => openModal(withdrawModal));
    withdrawCloseBtn.addEventListener('click', () => closeModal(withdrawModal));

    withdrawConfirmBtn.addEventListener('click', () => {
        closeModal(withdrawModal);
        showToast('회원 탈퇴 기능은 아직 준비 중이에요.');
    });

    // ------------------------------------------------------------------
    // 서비스 의견 남기기 모달
    // TODO(backend): accounts.views에 피드백 저장 뷰 + urls.py에 accounts:feedback 추가되면
    // 이 submit 버튼을 폼 submit(POST)으로 교체해주세요.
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
    // 뒤로가기
    // ------------------------------------------------------------------
    backBtn.addEventListener('click', () => {
        history.back();
    });
})();