document.addEventListener("DOMContentLoaded", () => {
  // 현재 페이지 이름 확인
  const currentPage = window.location.pathname.split("/").pop();

  // 주소에 있는 상담사 id 확인
  const queryParams = new URLSearchParams(window.location.search);
  const counselorId = queryParams.get("id");

  // 오늘 날짜 표시
  displayTodayDate();

  /* =========================
     counseling.html
     상담사 목록 페이지
  ========================= */
  if (currentPage === "counseling.html") {
    const counselorCards =
      document.querySelectorAll(".counselor-card");

    counselorCards.forEach((card) => {
      card.addEventListener("click", (event) => {
        // 하트 버튼 또는 온/오프라인 버튼 클릭 시 이동하지 않음
        if (
          event.target.closest(".heart-button") ||
          event.target.closest(".reservation-button")
        ) {
          return;
        }

        const selectedCounselorId =
          card.dataset.counselorId;

        window.location.href =
          `./counselor.html?id=${selectedCounselorId}`;
      });
    });

    // 상담사 목록 하트
    const heartButtons =
      document.querySelectorAll(".heart-button");

    heartButtons.forEach((button) => {
      button.addEventListener("click", (event) => {
        event.preventDefault();
        event.stopPropagation();

        const image = button.querySelector(".heart-icon");

        if (!image) return;

        const isActive =
          button.classList.toggle("active");

        image.src = isActive
          ? "../assets/img/Favorite_fill.png"
          : "../assets/img/heart.png";

        image.alt = isActive ? "찜됨" : "찜하기";
      });
    });

    // 상담 분야 필터
    const categoryButtons =
      document.querySelectorAll(".category-button");

    categoryButtons.forEach((button) => {
      button.addEventListener("click", () => {
        categoryButtons.forEach((item) => {
          item.classList.remove("active");
        });

        button.classList.add("active");
      });
    });
    const backButton = document.getElementById("backButton");

    if (backButton) {
      backButton.addEventListener("click", () => {
        window.location.href="./home.html";
      });
    }
  }

  /* =========================
     counselor.html
     상담사 상세 페이지
  ========================= */
  if (currentPage === "counselor.html") {
    const backButton =
      document.getElementById("backButton");

    if (backButton) {
      backButton.addEventListener("click", () => {
        window.location.href = "./counseling.html";
      });
    }

    const applyButton =
      document.getElementById("applyButton");

    if (applyButton) {
      applyButton.href = counselorId
        ? `./counseling-reservation.html?id=${counselorId}`
        : "./counseling-reservation.html";
    }

    // 상담사 상세 찜하기
    const favoriteButton =
      document.getElementById("favoriteButton");

    const favoriteIcon =
      favoriteButton?.querySelector(".favorite-icon");

    if (favoriteButton && favoriteIcon) {
      favoriteButton.addEventListener("click", () => {
        const isActive =
          favoriteButton.classList.toggle("active");

        favoriteIcon.src = isActive
          ? "../assets/img/Favorite_fill.png"
          : "../assets/img/heart.png";

        favoriteIcon.alt = isActive
          ? "찜됨"
          : "찜하기";
      });
    }
  }

  /* =========================
     counseling-reservation.html
     상담 신청 페이지
  ========================= */
  if (currentPage === "counseling-reservation.html") {
    const backButton =
      document.getElementById("backButton");

    if (backButton) {
      backButton.addEventListener("click", () => {
        window.location.href = counselorId
          ? `./counselor.html?id=${counselorId}`
          : "./counselor.html";
      });
    }

    // 상담 방식 선택
    const optionButtons =
      document.querySelectorAll(".option-button");

    optionButtons.forEach((button) => {
      button.addEventListener("click", () => {
        optionButtons.forEach((item) => {
          item.classList.remove("active");
        });

        button.classList.add("active");
      });
    });
  }
});

/* =========================
   오늘 날짜 표시 함수
========================= */

function displayTodayDate() {
  const todayDateElement =
    document.getElementById("todayDate");

  if (!todayDateElement) return;

  const today = new Date();

  const monthNames = [
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
  ];

  const day = String(today.getDate()).padStart(2, "0");
  const month = monthNames[today.getMonth()];
  const year = today.getFullYear();

  todayDateElement.textContent =
    `${day}. ${month} ${year}`;
}
const sortButton = document.getElementById("sortButton");
const sortMenu = document.getElementById("sortMenu");
const sortText = document.getElementById("sortText");
const sortOptions = document.querySelectorAll(".sort-option");

if (sortButton && sortMenu && sortText) {
  sortButton.addEventListener("click", (event) => {
    event.stopPropagation();

    const isOpen = sortMenu.classList.toggle("show");

    sortButton.setAttribute(
      "aria-expanded",
      String(isOpen)
    );
  });

  sortOptions.forEach((option) => {
    option.addEventListener("click", (event) => {
      event.stopPropagation();

      sortOptions.forEach((item) => {
        item.classList.remove("active");
      });

      option.classList.add("active");

      sortText.textContent = option.textContent.trim();

      sortMenu.classList.remove("show");

      sortButton.setAttribute(
        "aria-expanded",
        "false"
      );
    });
  });

  document.addEventListener("click", () => {
    sortMenu.classList.remove("show");

    sortButton.setAttribute(
      "aria-expanded",
      "false"
    );
  });
}