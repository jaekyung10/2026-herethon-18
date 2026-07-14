// sign-1: 회원가입
// 트리거: 회원가입 버튼(완료) 클릭 시
// 처리로직: 정보 입력 및 본인인증 -> 전화번호 중복 검사 -> 중복 없을 시 사용자 DB 저장 -> 성공 팝업 -> 온보딩 화면 이동
// 예외처리: 입력칸 누락 시 경고 메시지 팝업, 중복 전화번호 존재 시 회원가입 불가 안내 + 비밀번호 찾기 안내

(() => {
    const nameInput = document.getElementById('nameInput');
    const phoneInput = document.getElementById('phoneInput');
    const passwordInput = document.getElementById('passwordInput');
    const duplicateCheckBtn = document.getElementById('duplicateCheckBtn');
    const phoneHelper = document.getElementById('phoneHelper');
    const submitBtn = document.getElementById('submitBtn');
    const toast = document.getElementById('toast');

    let isPhoneVerified = false;
    let toastTimer = null;

    const isValidPhoneFormat = (value) => /^01[016789]\d{7,8}$/.test(value.replace(/-/g, ''));

    function showToast(message, duration = 2200) {
        toast.textContent = message;
        toast.classList.add('is-visible');
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => toast.classList.remove('is-visible'), duration);
    }

    function setPhoneHelper(message, state) {
        phoneHelper.textContent = message;
        phoneHelper.classList.remove('is-error', 'is-success');
        if (state) phoneHelper.classList.add(state === 'error' ? 'is-error' : 'is-success');
    }

    function updateSubmitState() {
        const nameFilled = nameInput.value.trim().length > 0;
        const passwordFilled = passwordInput.value.trim().length > 0;
        submitBtn.disabled = !(nameFilled && isPhoneVerified && passwordFilled);
    }

    // TODO(backend): Django API 연동 지점 - POST /api/users/check-phone
    async function checkPhoneDuplicate(phone) {
        // 서버 응답 형태 예상: { isDuplicate: boolean }
        // 실제 연동 전까지는 항상 "중복 없음"으로 처리
        return { isDuplicate: false };
    }

    // TODO(backend): Django API 연동 지점 - POST /api/users/signup
    // 요청 바디 예상: { name, phone, password }
    async function createUser(name, phone, password) {
        // 서버 응답 형태 예상: { success: boolean }
        return { success: true };
    }

    nameInput.addEventListener('input', () => {
        nameInput.classList.remove('is-error');
        updateSubmitState();
    });

    phoneInput.addEventListener('input', () => {
        isPhoneVerified = false;
        phoneInput.classList.remove('is-error');
        setPhoneHelper('*전화번호 중복 여부를 확인해주세요.');
        updateSubmitState();
    });

    duplicateCheckBtn.addEventListener('click', async () => {
        const phone = phoneInput.value.trim();

        if (!phone) {
            phoneInput.classList.add('is-error');
            showToast('전화번호를 입력해주세요.');
            return;
        }
        if (!isValidPhoneFormat(phone)) {
            phoneInput.classList.add('is-error');
            setPhoneHelper('올바른 전화번호 형식이 아니에요.', 'error');
            return;
        }
        phoneInput.classList.remove('is-error');

        duplicateCheckBtn.disabled = true;
        duplicateCheckBtn.textContent = '확인 중...';

        try {
            const { isDuplicate } = await checkPhoneDuplicate(phone);

            if (isDuplicate) {
                isPhoneVerified = false;
                setPhoneHelper('이미 가입된 전화번호예요.', 'error');
                showToast('이미 가입된 전화번호예요. 비밀번호를 잊으셨다면 비밀번호 찾기를 이용해주세요.', 3200);
            } else {
                isPhoneVerified = true;
                setPhoneHelper('사용 가능한 전화번호예요.', 'success');
            }
        } catch (err) {
            setPhoneHelper('중복 확인 중 오류가 발생했어요. 다시 시도해주세요.', 'error');
        } finally {
            duplicateCheckBtn.disabled = false;
            duplicateCheckBtn.textContent = '중복확인 하기';
            updateSubmitState();
        }
    });

    passwordInput.addEventListener('input', () => {
        passwordInput.classList.remove('is-error');
        updateSubmitState();
    });

    submitBtn.addEventListener('click', async () => {
        const name = nameInput.value.trim();
        const phone = phoneInput.value.trim();
        const password = passwordInput.value.trim();

        if (!name || !phone || !password) {
            if (!name) nameInput.classList.add('is-error');
            if (!phone) phoneInput.classList.add('is-error');
            if (!password) passwordInput.classList.add('is-error');
            showToast('입력칸을 모두 채워주세요.');
            return;
        }
        if (!isPhoneVerified) {
            showToast('전화번호 중복 확인을 먼저 진행해주세요.');
            return;
        }

        submitBtn.disabled = true;
        const { success } = await createUser(name, phone, password);

        if (success) {
            setTimeout(() => {
                location.href = 'onboarding.html';
            }, 1400);
        } else {
            submitBtn.disabled = false;
            showToast('회원가입에 실패했어요. 다시 시도해주세요.');
        }
    });
})();