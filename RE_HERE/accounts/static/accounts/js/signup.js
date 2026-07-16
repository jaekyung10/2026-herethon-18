// sign-1: 회원가입

(() => {
    const form = document.getElementById('signupForm');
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

    nameInput.addEventListener('input', () => {
        nameInput.classList.remove('is-error');
        updateSubmitState();
    });

    phoneInput.addEventListener('input', () => {
        isPhoneVerified = false;
        phoneInput.classList.remove('is-error');
        setPhoneHelper('* 전화번호 중복 여부를 확인해주세요.');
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

    duplicateCheckBtn.disabled = true;

    try {
        const response = await fetch(
            `/check-phone/?phone_number=${encodeURIComponent(phone)}`
        );
        const data = await response.json();

        if (!response.ok) {
            phoneInput.classList.add('is-error');
            setPhoneHelper(data.error || '전화번호를 확인해주세요.', 'error');
            isPhoneVerified = false;
        } else if (data.is_duplicate) {
            phoneInput.classList.add('is-error');
            setPhoneHelper('이미 가입된 전화번호입니다.', 'error');
            isPhoneVerified = false;
        } else {
            phoneInput.classList.remove('is-error');
            isPhoneVerified = true;
            setPhoneHelper('등록 가능한 번호입니다.', 'success');
        }
    } catch (err) {
        showToast('중복 확인 중 오류가 발생했어요. 다시 시도해주세요.');
        isPhoneVerified = false;
    } finally {
        duplicateCheckBtn.disabled = false;
        updateSubmitState();
    }
});

    form.addEventListener('submit', (e) => {
        const name = nameInput.value.trim();
        const phone = phoneInput.value.trim();
        const password = passwordInput.value.trim();

        if (!name || !phone || !password) {
            e.preventDefault();
            if (!name) nameInput.classList.add('is-error');
            if (!phone) phoneInput.classList.add('is-error');
            if (!password) passwordInput.classList.add('is-error');
            showToast('입력칸을 모두 채워주세요.');
            return;
        }
        if (!isPhoneVerified) {
            e.preventDefault();
            showToast('전화번호 중복 확인을 먼저 진행해주세요.');
            return;
        }
        // 통과하면 실제로 서버에 제출됨 (novalidate라 브라우저 기본 검증은 건너뜀)
    });

    // 서버에서 폼 검증 실패로 다시 렌더링된 경우(예: 실제로는 중복이었던 경우) 안내
    const usernameError = document.body.dataset.usernameError;
    const phoneError = document.body.dataset.phoneError;
    const nonFieldError = document.body.dataset.nonfieldError;

    if (usernameError) {
        showToast(usernameError, 3200);
        nameInput.classList.add('is-error');
    } else if (phoneError) {
        showToast(phoneError, 3200);
        setPhoneHelper(phoneError, 'error');
        phoneInput.classList.add('is-error');
    } else if (nonFieldError) {
        showToast(nonFieldError, 3200);
    }

    updateSubmitState();
})();