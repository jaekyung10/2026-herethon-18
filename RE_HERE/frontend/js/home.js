document.addEventListener("DOMContentLoaded", () => {
    const routineModal = document.getElementById("routineModal");
    const openButton = document.getElementById("openRoutineModal");
    const closeButton = document.getElementById("closeRoutineModal");
    const backdrop = document.getElementById("closeRoutineBackdrop");
    const submitButton = document.getElementById("submitRoutine");

    console.log("모달:", routineModal);
    console.log("열기 버튼:", openButton);

    if (!routineModal || !openButton) {
        console.error("모달 또는 열기 버튼을 찾지 못했습니다.");
        return;
    }

    function openModal() {
        routineModal.hidden = false;
        document.body.style.overflow = "hidden";
    }

    function closeModal() {
        routineModal.hidden = true;
        document.body.style.overflow = "";
    }

    openButton.addEventListener("click", openModal);
    closeButton?.addEventListener("click", closeModal);
    backdrop?.addEventListener("click", closeModal);
    submitButton?.addEventListener("click", closeModal);
});