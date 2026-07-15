// sign-2: 로그인
// 실제 인증 로직은 accounts/views.py의 login_view + LoginForm에서 서버 사이드로 처리합니다.
// 이 파일은 입력 중 에러 표시를 지워주는 UX 보조 역할만 합니다.

(() => {
    const phoneInput = document.getElementById('phoneInput');
    const passwordInput = document.getElementById('passwordInput');
    const loginHelper = document.getElementById('loginHelper');

    phoneInput.addEventListener('input', () => {
        phoneInput.classList.remove('is-error');
    });

    passwordInput.addEventListener('input', () => {
        passwordInput.classList.remove('is-error');
        if (loginHelper) {
            loginHelper.classList.add('hidden');
        }
    });
})();