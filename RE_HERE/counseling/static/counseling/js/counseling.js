document.addEventListener("DOMContentLoaded", () => {
  // 오늘 날짜 표시
  displayTodayDate();

  /* =========================
     상담 유형 선택
  ========================= */

  const optionButtons =
    document.querySelectorAll(".option-button");

  const reservationMode =
    document.getElementById("reservationMode");

  if (optionButtons.length > 0) {
    optionButtons.forEach((button) => {
      button.addEventListener("click", () => {
        optionButtons.forEach((item) => {
          item.classList.remove("active");
        });

        button.classList.add("active");

        if (reservationMode) {
          reservationMode.value =
            button.dataset.consultationType;
        }
      });
    });
  }

  /* =========================
     정렬 메뉴
  ========================= */

  const sortButton =
    document.getElementById("sortButton");

  const sortMenu =
    document.getElementById("sortMenu");

  const sortText =
    document.getElementById("sortText");

  const sortOptions =
    document.querySelectorAll(".sort-option");

  if (sortButton && sortMenu && sortText) {
    sortButton.addEventListener("click", (event) => {
      event.stopPropagation();

      const isOpen =
        sortMenu.classList.toggle("show");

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

        sortText.textContent =
          option.textContent.trim();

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
});

/* =========================
   오늘 날짜 표시
========================= */

function displayTodayDate() {
  const todayDateElement =
    document.getElementById("todayDate");

  if (!todayDateElement) {
    return;
  }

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

  const day =
    String(today.getDate()).padStart(2, "0");

  const month =
    monthNames[today.getMonth()];

  const year =
    today.getFullYear();

  todayDateElement.textContent =
    `${day}. ${month} ${year}`;
}