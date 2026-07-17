document.addEventListener("DOMContentLoaded", () => {
    const routineModal = document.getElementById("routineModal");
    const openButton = document.getElementById("openRoutineModal");
    const closeButton = document.getElementById("closeRoutineModal");
    const backdrop = document.getElementById("closeRoutineBackdrop");
    const submitButton = document.getElementById("submitRoutine");

    const options = document.querySelectorAll(".routine-option");

    const recommendTitle = document.getElementById(
        "recommendRoutineTitle"
    );

    const recommendIcon = document.getElementById(
        "recommendedRoutineIcon"
    );

    let selectedOption = null;

    if (!routineModal || !openButton || !submitButton) {
        console.error("추천 루틴 모달 요소를 찾지 못했습니다.");
        return;
    }

    function resetSelection() {
        options.forEach((option) => {
            option.classList.remove("routine-option--selected");
            option.setAttribute("aria-pressed", "false");
        });

        selectedOption = null;
        submitButton.disabled = true;
    }

    function openModal() {
        resetSelection();

        routineModal.hidden = false;
        routineModal.setAttribute("aria-hidden", "false");

        document.body.style.overflow = "hidden";
    }

    function closeModal() {
        routineModal.hidden = true;
        routineModal.setAttribute("aria-hidden", "true");

        document.body.style.overflow = "";
    }

    openButton.addEventListener("click", openModal);

    closeButton?.addEventListener("click", () => {
        closeModal();
        resetSelection();
    });

    backdrop?.addEventListener("click", () => {
        closeModal();
        resetSelection();
    });

    options.forEach((option) => {
        option.setAttribute("aria-pressed", "false");

        option.addEventListener("click", () => {
            options.forEach((item) => {
                item.classList.remove("routine-option--selected");
                item.setAttribute("aria-pressed", "false");
            });

            option.classList.add("routine-option--selected");
            option.setAttribute("aria-pressed", "true");

            selectedOption = option;
            submitButton.disabled = false;
        });
    });

    submitButton.addEventListener("click", () => {
        if (!selectedOption) {
            return;
        }

        const selectedText =
            selectedOption.dataset.name?.trim() ||
            selectedOption
                .querySelector(".routine-option__text")
                ?.textContent
                ?.trim();

        const selectedIcon =
            selectedOption.dataset.icon?.trim() ||
            selectedOption
                .querySelector(".routine-option__icon")
                ?.textContent
                ?.trim();

        if (recommendTitle && selectedText) {
            recommendTitle.textContent = selectedText;
            recommendTitle.title = selectedText;
        }

        if (recommendIcon && selectedIcon) {
            recommendIcon.textContent = selectedIcon;
        }

        closeModal();
        resetSelection();
    });

    document.addEventListener("keydown", (event) => {
        if (
            event.key === "Escape" &&
            routineModal.hidden === false
        ) {
            closeModal();
            resetSelection();
        }
    });
});