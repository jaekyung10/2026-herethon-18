// sign-1: 회원가입
// 트리거: 회원가입 버튼(완료) 클릭 시
// 처리로직: 정보 입력 -> (형식) 중복확인 -> 완료 클릭 시 서버로 실제 제출
//           -> 서버(SignUpForm)가 아이디/전화번호 중복을 최종 검증 -> 문제 있으면 이 페이지가
//              에러 메시지와 함께 다시 렌더링되고, 문제 없으면 onboarding1로 이동합니다.
// 주의: 아직 실시간 중복확인 API(POST /check-phone)가 없어서, 중복확인 버튼은 "형식"만 확인합니다.
//       실제 중복 여부는 완료 버튼을 눌러 서버에 제출했을 때 최종적으로 판정됩니다.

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

    duplicateCheckBtn.addEventListener('click', () => {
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
        isPhoneVerified = true;
        setPhoneHelper('등록 가능한 번호입니다.', 'success');
        updateSubmitState();
    });

    passwordInput.addEventListener('input', () => {
        passwordInput.classList.remove('is-error');
        updateSubmitState();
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
    const serverError = document.body.dataset.error;
    if (serverError) {
        showToast(serverError, 3200);
        setPhoneHelper(serverError, 'error');
        phoneInput.classList.add('is-error');
    }

    updateSubmitState();
})();