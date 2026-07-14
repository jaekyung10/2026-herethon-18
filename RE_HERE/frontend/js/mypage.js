// 마이페이지-1: 활동 요약 (찜한 활동/상담사)
// 마이페이지-2: 상담소/지원기관 안내 -> 실제 웹사이트로 다이렉트 연결 (href만으로 처리, 새 탭)
// 마이페이지-3: 상담 전화 바로 연결 (여성긴급전화 1366, tel: 링크)
// 마이페이지-4: 정부 안내 홈페이지 연결 (href만으로 처리, 새 탭)
// 마이페이지-5: 어플 사용일자 계산 ([현재 날짜 - 유저 가입일자 + 1] -> 'OO일째 함께하고 있어요')

(() => {
    const profileName = document.getElementById('profileName');
    const avatarImg = document.getElementById('avatarImg');
    const avatarPlaceholder = document.getElementById('avatarPlaceholder');
    const streakText = document.getElementById('streakText');

    const settingsBtn = document.getElementById('settingsBtn');
    const settingsPopover = document.getElementById('settingsPopover');
    const editProfileBtn = document.getElementById('editProfileBtn');
    const logoutBtn = document.getElementById('logoutBtn');

    const withdrawBtn = document.getElementById('withdrawBtn');
    const withdrawModal = document.getElementById('withdrawModal');
    const withdrawCancelBtn = document.getElementById('withdrawCancelBtn');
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
    // TODO(backend): Django API 연동 지점 - GET /api/users/me
    // ------------------------------------------------------------------
    async function fetchMyProfile() {
        return {
            name: '박서윤',
            profileImageUrl: null,
            joinedAt: '2026-06-19',
        };
    }

    // TODO(backend): Django API 연동 지점 - POST /api/users/feedback  body: { content: string }
    async function submitFeedback(content) {
        return { success: true };
    }

    // TODO(backend): Django API 연동 지점 - DELETE /api/users/me (탈퇴, 세션 만료 포함)
    async function withdrawUser() {
        return { success: true };
    }

    // TODO(backend): Django API 연동 지점 - POST /api/auth/logout
    async function logoutUser() {
        return { success: true };
    }

    // 마이페이지-5: [현재 날짜 - 유저 가입일자 + 1] 연산 수행 -> 'OO일째 함께하고 있어요' 문구 가공
    function calcCompanionDays(joinedAtStr) {
        const joinedAt = new Date(`${joinedAtStr}T00:00:00`);
        const today = new Date();
        today.setHours(0, 0, 0, 0);
        const diffMs = today - joinedAt;
        const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24)) + 1;
        return Math.max(diffDays, 1);
    }

    async function renderProfile() {
        try {
            const profile = await fetchMyProfile();

            profileName.textContent = profile.name || '이름 없음';

            if (profile.profileImageUrl) {
                avatarImg.src = profile.profileImageUrl;
                avatarImg.classList.remove('hidden');
                avatarPlaceholder.classList.add('hidden');
            } else {
                avatarImg.classList.add('hidden');
                avatarPlaceholder.classList.remove('hidden');
            }

            const days = calcCompanionDays(profile.joinedAt);
            streakText.textContent = `${days}일째 함께하고 있어요!`;
        } catch (err) {
            streakText.textContent = '정보를 불러오지 못했어요.';
        }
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
        // TODO(pages): 프로필 사진 변경(이미지 업로드) 연결 예정
        showToast('프로필 사진 변경 기능은 준비 중이에요.');
    });

    editProfileBtn.addEventListener('click', () => {
        closeAllPopovers();
        // TODO(pages): 프로필 수정 페이지(profile-edit.html) 연결 예정
        showToast('프로필 수정 기능은 준비 중이에요.');
    });

    logoutBtn.addEventListener('click', async () => {
        closeAllPopovers();
        await logoutUser();
        location.href = './login.html';
    });

    // ------------------------------------------------------------------
    // 마이페이지-2: 상담소/지원기관 바로가기 -> 실제 외부 웹사이트로 새 탭 이동
    // 마이페이지-3: 여성긴급전화(1366) -> href="tel:1366"
    // 마이페이지-4: 정부 안내 홈페이지 -> href="https://www.mogef.go.kr" 새 탭
    // 위 3개 항목은 모두 <a href="..." target="_blank">로 직접 연결되므로 별도 JS 불필요
    // ------------------------------------------------------------------

    // ------------------------------------------------------------------
    // 찜한 활동 / 찜한 상담사 -> 위시리스트 목록 페이지 (페이지 완성 전 임시 안내)
    // ------------------------------------------------------------------
    ['wishActivityCard', 'wishCounselorCard'].forEach((id) => {
        const card = document.getElementById(id);
        card.addEventListener('click', (e) => {
            e.preventDefault();
            showToast('찜 목록 페이지는 준비 중이에요.');
        });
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
    withdrawCancelBtn.addEventListener('click', () => closeModal(withdrawModal));

    withdrawConfirmBtn.addEventListener('click', async () => {
        withdrawConfirmBtn.disabled = true;
        withdrawConfirmBtn.textContent = '처리 중...';

        const { success } = await withdrawUser();

        if (success) {
            closeModal(withdrawModal);
            showToast('탈퇴가 완료되었어요.');
            setTimeout(() => {
                location.href = './login.html';
            }, 1200);
        } else {
            withdrawConfirmBtn.disabled = false;
            withdrawConfirmBtn.textContent = '탈퇴하기';
            showToast('탈퇴 처리에 실패했어요. 다시 시도해주세요.');
        }
    });

    // ------------------------------------------------------------------
    // 서비스 의견 남기기 모달
    // ------------------------------------------------------------------
    feedbackBtn.addEventListener('click', () => {
        feedbackTextarea.value = '';
        openModal(feedbackModal);
    });

    feedbackCancelBtn.addEventListener('click', () => closeModal(feedbackModal));

    feedbackSubmitBtn.addEventListener('click', async () => {
        const content = feedbackTextarea.value.trim();
        if (!content) {
            showToast('의견을 입력해주세요.');
            return;
        }

        feedbackSubmitBtn.disabled = true;
        feedbackSubmitBtn.textContent = '전송 중...';

        const { success } = await submitFeedback(content);

        feedbackSubmitBtn.disabled = false;
        feedbackSubmitBtn.textContent = '보내기';

        if (success) {
            closeModal(feedbackModal);
            showToast('소중한 의견 감사해요!');
        } else {
            showToast('전송에 실패했어요. 다시 시도해주세요.');
        }
    });

    // ------------------------------------------------------------------
    // 뒤로가기: 항상 home.html로 이동
    // ------------------------------------------------------------------
    backBtn.addEventListener('click', () => {
        location.href = './home.html';
    });

    renderProfile();
})();