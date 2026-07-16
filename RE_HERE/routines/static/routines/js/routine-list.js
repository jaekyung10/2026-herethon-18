document.addEventListener("DOMContentLoaded", () => {
    const cards = document.querySelectorAll(
        "[data-routine-card]"
    );

    const deleteDock = document.getElementById(
        "routineDeleteDock"
    );

    const deleteConfirmButton = document.getElementById(
        "routineDeleteConfirm"
    );

    const deleteCancelButton = document.getElementById(
        "routineDeleteCancel"
    );

    let selectedCard = null;

    function clearSelection() {
        cards.forEach((card) => {
            card.classList.remove("routine-card--delete-selected");
        });

        selectedCard = null;

        if (deleteDock) {
            deleteDock.classList.remove(
                "routine-delete-dock--visible"
            );

            deleteDock.setAttribute(
                "aria-hidden",
                "true"
            );
        }
    }

    function selectCard(card) {
        clearSelection();

        selectedCard = card;

        card.classList.add(
            "routine-card--delete-selected"
        );

        if (deleteDock) {
            deleteDock.classList.add(
                "routine-delete-dock--visible"
            );

            deleteDock.setAttribute(
                "aria-hidden",
                "false"
            );
        }
    }

    function submitSelectedDelete() {
        if (!selectedCard) {
            return;
        }

        const form = selectedCard.querySelector(
            "[data-delete-form]"
        );

        if (form) {
            form.submit();
        }
    }

    cards.forEach((card) => {
        const selector = card.querySelector(
            "[data-delete-selector]"
        );

        selector?.addEventListener("click", (event) => {
            event.preventDefault();
            event.stopPropagation();

            /*
             * 이미 선택된 카드의 X를 한 번 더 누르면 삭제
             */
            if (selectedCard === card) {
                submitSelectedDelete();
                return;
            }

            selectCard(card);
        });
    });

    deleteConfirmButton?.addEventListener(
        "click",
        submitSelectedDelete
    );

    deleteCancelButton?.addEventListener(
        "click",
        clearSelection
    );
});