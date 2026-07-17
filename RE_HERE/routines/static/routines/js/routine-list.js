document.addEventListener("DOMContentLoaded", () => {
    const deleteButtons =
        document.querySelectorAll("[data-delete-button]");

    const openModalButton =
        document.getElementById("openRoutineModal");

    const closeModalButton =
        document.getElementById("closeRoutineModal");

    const overlay =
        document.getElementById("routineTemplateOverlay");

    const optionButtons =
        document.querySelectorAll("[data-template-option]");

    const templateForm =
        document.getElementById("routineTemplateForm");

    const submitButton =
        document.getElementById("routineTemplateSubmit");

    const titleInput =
        document.getElementById("selectedRoutineTitle");

    const startInput =
        document.getElementById("selectedRoutineStart");

    const endInput =
        document.getElementById("selectedRoutineEnd");

    const searchParams =
        new URLSearchParams(window.location.search);

    const shouldOpenAddModal =
        searchParams.get("open") === "add";

    let selectedOption = null;

    /*
     * 쓰레기통 클릭 시 확인 페이지 없이 즉시 삭제
     */
    deleteButtons.forEach((button) => {
        button.addEventListener("click", (event) => {
            event.preventDefault();
            event.stopPropagation();

            const card =
                button.closest("[data-manage-card]");

            const deleteForm =
                card?.querySelector("[data-delete-form]");

            deleteForm?.submit();
        });
    });

    function resetTemplateSelection() {
        selectedOption = null;

        optionButtons.forEach((button) => {
            button.classList.remove(
                "routine-template-option--selected"
            );

            button.setAttribute(
                "aria-pressed",
                "false"
            );
        });

        if (titleInput) {
            titleInput.value = "";
        }

        if (startInput) {
            startInput.value = "";
        }

        if (endInput) {
            endInput.value = "";
        }

        if (submitButton) {
            submitButton.disabled = true;

            submitButton.classList.remove(
                "routine-template-submit--pressed"
            );
        }
    }

    function openModal() {
        if (!overlay) {
            return;
        }

        overlay.classList.add(
            "routine-template-overlay--visible"
        );

        overlay.setAttribute(
            "aria-hidden",
            "false"
        );

        document.body.classList.add("modal-open");

        const firstOption =
            optionButtons.item(0);

        window.setTimeout(() => {
            firstOption?.focus();
        }, 50);
    }

    function closeModal() {
        if (!overlay) {
            return;
        }

        overlay.classList.remove(
            "routine-template-overlay--visible"
        );

        overlay.setAttribute(
            "aria-hidden",
            "true"
        );

        document.body.classList.remove("modal-open");

        resetTemplateSelection();

        /*
         * 자동 팝업용 open=add 파라미터 제거
         */
        if (searchParams.has("open")) {
            searchParams.delete("open");

            const newQuery =
                searchParams.toString();

            const newUrl =
                `${window.location.pathname}` +
                `${newQuery ? `?${newQuery}` : ""}`;

            window.history.replaceState(
                {},
                "",
                newUrl
            );
        }

        openModalButton?.focus();
    }

    openModalButton?.addEventListener(
        "click",
        openModal
    );

    closeModalButton?.addEventListener(
        "click",
        closeModal
    );

    overlay?.addEventListener("click", (event) => {
        if (event.target === overlay) {
            closeModal();
        }
    });

    document.addEventListener("keydown", (event) => {
        if (
            event.key === "Escape" &&
            overlay?.classList.contains(
                "routine-template-overlay--visible"
            )
        ) {
            closeModal();
        }
    });

    optionButtons.forEach((option) => {
        option.addEventListener("click", () => {
            optionButtons.forEach((button) => {
                button.classList.remove(
                    "routine-template-option--selected"
                );

                button.setAttribute(
                    "aria-pressed",
                    "false"
                );
            });

            selectedOption = option;

            option.classList.add(
                "routine-template-option--selected"
            );

            option.setAttribute(
                "aria-pressed",
                "true"
            );

            if (titleInput) {
                titleInput.value =
                    option.dataset.title || "";
            }

            if (startInput) {
                startInput.value =
                    option.dataset.start || "";
            }

            if (endInput) {
                endInput.value =
                    option.dataset.end || "";
            }

            if (submitButton) {
                submitButton.disabled = false;
            }
        });
    });

    templateForm?.addEventListener(
        "submit",
        (event) => {
            if (!selectedOption) {
                event.preventDefault();
                return;
            }

            if (submitButton) {
                submitButton.classList.add(
                    "routine-template-submit--pressed"
                );

                /*
                 * 중복 제출 방지
                 */
                submitButton.disabled = true;
            }
        }
    );

    /*
     * 예정 루틴이 없을 때:
     * ?mode=edit&open=add로 들어오면 팝업 자동 실행
     */
    if (shouldOpenAddModal) {
        openModal();
    }
});