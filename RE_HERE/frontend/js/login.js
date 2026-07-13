// sign-2: 로그인
// 트리거: 로그인 버튼(완료) 클릭 시
// 처리로직: 앱 접속 -> 전화번호/비밀번호 입력 -> 사용자 정보 확인 -> 로그인 인증
//           -> 온보딩-6(로그인 완료 안내) 노출 -> home.html(메인 화면) 진입
// 예외처리: 전화번호/비밀번호 불일치 시 오류 메시지 출력,
//           로그인 정보가 없을 시 안내 메시지와 함께 회원가입 화면 이동 안내 팝업 메시지 출력

(() => {
    const phoneInput = document.getElementById('phoneInput');
    const passwordInput = document.getElementById('passwordInput');
    const submitBtn = document.getElementById('submitBtn');
    const loginHelper = document.getElementById('loginHelper');
    const toast = document.getElementById('toast');
    const noAccountModal = document.getElementById('noAccountModal');
    const noAccountCancelBtn = document.getElementById('noAccountCancelBtn');
    const noAccountConfirmBtn = document.getElementById('noAccountConfirmBtn');
    const loginCompleteOverlay = document.getElementById('loginCompleteOverlay');

    let toastTimer = null;

    const isValidPhoneFormat = (value) => /^01[016789]\d{7,8}$/.test(value.replace(/-/g, ''));

    function showToast(message, duration = 2200) {
        toast.textContent = message;
        toast.classList.add('is-visible');
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => toast.classList.remove('is-visible'), duration);
    }

    function setLoginHelper(message) {
        if (!message) {
            loginHelper.textContent = '';
            loginHelper.classList.add('hidden');
            return;
        }
        loginHelper.textContent = message;
        loginHelper.classList.remove('hidden');
        loginHelper.classList.add('is-error');
    }

    function updateSubmitState() {
        const phoneFilled = phoneInput.value.trim().length > 0;
        const passwordFilled = passwordInput.value.trim().length > 0;
        submitBtn.disabled = !(phoneFilled && passwordFilled);
    }

    // TODO(backend): Django API 연동 지점 - POST /api/users/login
    async function loginUser(phone, password) {
        // 서버 응답 형태 예상: { exists: boolean, success: boolean }
        // exists=false  -> 가입되지 않은 전화번호
        // success=false -> 가입은 되어있으나 비밀번호 불일치
        return { exists: true, success: true };
    }

    noAccountCancelBtn.addEventListener('click', () => {
        noAccountModal.classList.add('hidden');
    });

    noAccountConfirmBtn.addEventListener('click', () => {
        location.href = './signup.html';
    });

    phoneInput.addEventListener('input', () => {
        phoneInput.classList.remove('is-error');
        setLoginHelper('');
        noAccountModal.classList.add('hidden');
        updateSubmitState();
    });

    passwordInput.addEventListener('input', () => {
        passwordInput.classList.remove('is-error');
        setLoginHelper('');
        updateSubmitState();
    });

    submitBtn.addEventListener('click', async () => {
        const phone = phoneInput.value.trim();
        const password = passwordInput.value.trim();

        if (!phone || !password) {
            showToast('전화번호와 비밀번호를 모두 입력해주세요.');
            return;
        }
        if (!isValidPhoneFormat(phone)) {
            phoneInput.classList.add('is-error');
            setLoginHelper('올바른 전화번호 형식이 아니에요.');
            return;
        }

        submitBtn.disabled = true;
        submitBtn.textContent = '확인 중...';

        try {
            const { exists, success } = await loginUser(phone, password);

            if (!exists) {
                // 가입 정보 없음 -> 안내 메시지 + 회원가입 화면 이동 안내 "팝업" 노출
                phoneInput.classList.add('is-error');
                setLoginHelper('가입된 전화번호가 없어요.');
                noAccountModal.classList.remove('hidden');
                return;
            }

            if (!success) {
                // 전화번호/비밀번호 불일치
                passwordInput.classList.add('is-error');
                setLoginHelper('전화번호 또는 비밀번호가 일치하지 않아요.');
                showToast('전화번호 또는 비밀번호를 다시 확인해주세요.');
                return;
            }

            // 로그인 성공 -> 온보딩-6(로그인 완료 안내) 노출 후 홈 화면으로 이동
            loginCompleteOverlay.classList.remove('hidden');
            setTimeout(() => {
                location.href = './home.html';
            }, 1400);
            return;
        } catch (err) {
            showToast('로그인 중 오류가 발생했어요. 다시 시도해주세요.');
        } finally {
            submitBtn.disabled = false;
            submitBtn.textContent = '완료';
            updateSubmitState();
        }
    });
})();