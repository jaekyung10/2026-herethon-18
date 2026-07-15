// sign-2: 로그인
// 실제 인증은 accounts/views.py의 login_view + LoginForm에서 서버 사이드로 처리합니다.
// 이 파일은 입력 중 에러 표시 초기화 + 서버에서 돌아온 에러 메시지 노출만 담당합니다.

(() => {
    const phoneInput = document.getElementById('phoneInput');
    const passwordInput = document.getElementById('passwordInput');
    const loginHelper = document.getElementById('loginHelper');
    const toast = document.getElementById('toast');
    let toastTimer = null;

    function showToast(message, duration = 2200) {
        toast.textContent = message;
        toast.classList.add('is-visible');
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => toast.classList.remove('is-visible'), duration);
    }

    phoneInput.addEventListener('input', () => {
        phoneInput.classList.remove('is-error');
        loginHelper.classList.add('hidden');
    });

    passwordInput.addEventListener('input', () => {
        passwordInput.classList.remove('is-error');
        loginHelper.classList.add('hidden');
    });

    const serverError = document.body.dataset.error;
    if (serverError) {
        phoneInput.classList.add('is-error');
        passwordInput.classList.add('is-error');
        loginHelper.textContent = serverError;
        loginHelper.classList.remove('hidden');
        showToast(serverError, 3200);
    }
})();