// sign-1: 회원가입
// 아이디/전화번호 중복 검사, 비밀번호 저장은 accounts/views.py의 signup + forms.SignUpForm이
// 서버 사이드에서 처리합니다(제출 시 유효성 검사 후 에러가 있으면 같은 페이지에 에러 메시지와 함께 다시 렌더링).
// 이 파일은 입력 중 에러 표시를 지워주는 UX 보조 역할만 합니다.

(() => {
    const usernameInput = document.getElementById('usernameInput');
    const phoneInput = document.getElementById('phoneInput');
    const passwordInput = document.getElementById('passwordInput');

    usernameInput.addEventListener('input', () => {
        usernameInput.classList.remove('is-error');
    });

    phoneInput.addEventListener('input', () => {
        phoneInput.classList.remove('is-error');
    });

    passwordInput.addEventListener('input', () => {
        passwordInput.classList.remove('is-error');
    });
})();