// sign-2: 로그인
// 실제 인증은 accounts/views.py의 login_view + LoginForm에서 서버 사이드로 그대로 처리합니다.
// views.py / urls.py / 템플릿 추가 없이, 폼 제출만 fetch로 가로채서
// - 서버가 리다이렉트(성공, 대시보드로 이동)를 반환하면 -> 완료 오버레이를 잠깐 보여준 뒤 실제 이동
// - 서버가 로그인 페이지를 에러와 함께 다시 렌더링(실패)하면 -> 오버레이 없이 기존 에러 노출 로직 그대로 사용

(() => {
    const form = document.getElementById('loginForm');
    const submitBtn = document.getElementById('submitBtn');
    const phoneInput = document.getElementById('phoneInput');
    const passwordInput = document.getElementById('passwordInput');
    const loginHelper = document.getElementById('loginHelper');
    const loginOverlay = document.getElementById('loginOverlay');
    const toast = document.getElementById('toast');
    let toastTimer = null;

    function showToast(message, duration = 2200) {
        if (!toast) return;
        toast.textContent = message;
        toast.classList.add('is-visible');
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => toast.classList.remove('is-visible'), duration);
    }

    function showError(message) {
        phoneInput.classList.add('is-error');
        passwordInput.classList.add('is-error');
        loginHelper.textContent = message;
        loginHelper.classList.remove('hidden');
        showToast(message, 3200);
    }

    phoneInput.addEventListener('input', () => {
        phoneInput.classList.remove('is-error');
        loginHelper.classList.add('hidden');
    });

    passwordInput.addEventListener('input', () => {
        passwordInput.classList.remove('is-error');
        loginHelper.classList.add('hidden');
    });

    // 서버에서 최초 렌더링 시점에 에러가 내려온 경우(구버전 폴백: JS 비활성 등)
    const serverError = document.body.dataset.error;
    if (serverError) {
        showError(serverError);
    }

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        submitBtn.disabled = true;

        try {
            const response = await fetch(form.action || window.location.href, {
                method: 'POST',
                body: new FormData(form),
                credentials: 'same-origin',
            });

            if (response.redirected) {
                // 로그인 성공: 서버가 대시보드로 redirect한 경우에만 완료 오버레이 노출
                loginOverlay.classList.remove('hidden');
                setTimeout(() => {
                    window.location.href = response.url;
                }, 1400);
                return;
            }

            // 로그인 실패: 서버가 로그인 페이지를 에러와 함께 다시 렌더링한 응답
            const html = await response.text();
            const parsed = new DOMParser().parseFromString(html, 'text/html');
            const message =
                parsed.body?.dataset.error ||
                parsed.getElementById('loginHelper')?.textContent ||
                '전화번호 또는 비밀번호가 올바르지 않습니다.';

            showError(message);
        } catch (err) {
            showError('네트워크 오류가 발생했습니다. 다시 시도해 주세요.');
        } finally {
            submitBtn.disabled = false;
        }
    });
})();