document.addEventListener("DOMContentLoaded", () => {
  const currentPage = window.location.pathname.split("/").pop();

  displayTodayDate();

  /* =========================
     활동 목록 페이지
  ========================= */
  if (currentPage === "react.html") {
    connectActivityHeartButtons();

    // 성북구 플로깅 카드 클릭
    const ploggingCard = document.getElementById("ploggingCard");

    if (ploggingCard) {
      ploggingCard.addEventListener("click", (event) => {
        if (event.target.closest(".activity-heart-button")) {
          return;
        }

        window.location.href = "./react-detail.html";
      });
    }

    const backButton = document.getElementById("backButton");

    if (backButton) {
      backButton.addEventListener("click", () => {
        window.location.href="./home.html"
      });
    }
  }

  /* =========================
     활동 상세 페이지
  ========================= */
  if (currentPage === "react-detail.html") {
    const backButton = document.getElementById("backButton");

    if (backButton) {
      backButton.addEventListener("click", () => {
        window.location.href = "./react.html";
      });
    }

    connectDetailFavoriteButton();
  }

  /* =========================
     활동 신청 페이지
  ========================= */
  if (currentPage === "react-reservation.html") {
    const backButton = document.getElementById("backButton");

    if (backButton) {
      backButton.addEventListener("click", () => {
        window.location.href = "./react-detail.html";
      });
    }
  }
});

/* 오늘 날짜 */
function displayTodayDate() {
  const todayDateElement = document.getElementById("todayDate");

  if (!todayDateElement) return;

  const today = new Date();

  const monthNames = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
  ];

  const day = String(today.getDate()).padStart(2, "0");
  const month = monthNames[today.getMonth()];
  const year = today.getFullYear();

  todayDateElement.textContent = `${day}. ${month} ${year}`;
}

/* 활동 목록 하트 */
function connectActivityHeartButtons() {
  const heartButtons = document.querySelectorAll(
    ".activity-heart-button"
  );

  heartButtons.forEach((button) => {
    button.addEventListener("click", (event) => {
      event.preventDefault();
      event.stopPropagation();

      const image = button.querySelector(".activity-heart-icon");

      if (!image) return;

      const isActive = button.classList.toggle("active");

      image.src = isActive
        ? "../assets/img/Favorite_fill.png"
        : "../assets/img/heart.png";

      image.alt = isActive ? "찜됨" : "찜하기";
    });
  });
}

/* 활동 상세 찜하기 */
function connectDetailFavoriteButton() {
  const favoriteButton =
    document.getElementById("favoriteButton");

  const favoriteIcon =
    favoriteButton?.querySelector(".favorite-icon");

  if (!favoriteButton || !favoriteIcon) return;

  favoriteButton.addEventListener("click", () => {
    const isActive =
      favoriteButton.classList.toggle("active");

    favoriteIcon.src = isActive
      ? "../assets/img/Favorite_fill.png"
      : "../assets/img/heart.png";

    favoriteIcon.alt = isActive ? "찜됨" : "찜하기";
  });
}