// entry: 최초 페이지(index.html)
// 트리거: '회원가입' 버튼 클릭 시 / '로그인' 버튼 클릭 시
// 처리로직: 회원가입 버튼 클릭 -> signup.html 이동
//         로그인 버튼 클릭 -> login.html 이동

(() => {
    const signupBtn = document.querySelector('.signup-button');
    const loginBtn = document.querySelector('.login-button');

    signupBtn.addEventListener('click', () => {
        location.href = 'pages/signup.html';
    });

    loginBtn.addEventListener('click', () => {
        location.href = 'pages/login.html';
    });
})();