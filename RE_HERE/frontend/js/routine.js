document.addEventListener("DOMContentLoaded", () => {
    const wheel = document.getElementById("routineClockWheel");
    const currentTimeElement =
        document.getElementById("routineCurrentTime");
    const clockNumbers =
        document.querySelectorAll(".clock-number");

    if (!wheel || !currentTimeElement || clockNumbers.length !== 12) {
        console.error("루틴 시계 요소를 찾을 수 없습니다.");
        return;
    }

    const WHEEL_SIZE = 595;
    const WHEEL_CENTER = WHEEL_SIZE / 2;

    const NUMBER_RADIUS = 151;

    const INITIAL_TOTAL_MINUTES = 19 * 60 + 30;

    const MINUTES_PER_STEP = 5;
    const DEGREES_PER_STEP = 2.5;

    let isDragging = false;
    let previousPointerAngle = 0;
    let currentRotation = 0;

    function placeClockNumbers() {
        clockNumbers.forEach((numberElement, index) => {
           
            const angleDegrees = -90 + index * 30;
            const angleRadians =
                angleDegrees * (Math.PI / 180);

            const x =
                WHEEL_CENTER +
                NUMBER_RADIUS * Math.cos(angleRadians);

            const y =
                WHEEL_CENTER +
                NUMBER_RADIUS * Math.sin(angleRadians);

            numberElement.style.left = `${x - 38}px`;
            numberElement.style.top = `${y - 15.5}px`;
        });
    }

    function getPointerAngle(event) {
        
        const parentRect =
            wheel.parentElement.getBoundingClientRect();

        const centerX =
            parentRect.left + 43 + WHEEL_CENTER;

        const centerY =
            parentRect.top + 115 + WHEEL_CENTER;

        return (
            Math.atan2(
                event.clientY - centerY,
                event.clientX - centerX
            ) *
            (180 / Math.PI)
        );
    }

    function normalizeAngleDifference(angle) {
        let normalized = angle;

        while (normalized > 180) {
            normalized -= 360;
        }

        while (normalized < -180) {
            normalized += 360;
        }

        return normalized;
    }

    function normalizeMinutes(totalMinutes) {
        const minutesPerDay = 24 * 60;

        return (
            (totalMinutes % minutesPerDay + minutesPerDay) %
            minutesPerDay
        );
    }

    function formatTime(totalMinutes) {
        const normalized =
            normalizeMinutes(totalMinutes);

        const hour =
            Math.floor(normalized / 60);

        const minute =
            normalized % 60;

        return (
            `${String(hour).padStart(2, "0")}:` +
            `${String(minute).padStart(2, "0")}`
        );
    }

    function updateCurrentTime() {

        const rotationSteps =
            Math.round(
                currentRotation / DEGREES_PER_STEP
            );

        const changedMinutes =
            rotationSteps * MINUTES_PER_STEP;

        const selectedMinutes =
            INITIAL_TOTAL_MINUTES - changedMinutes;

        const formattedTime =
            formatTime(selectedMinutes);

        currentTimeElement.textContent =
            formattedTime;

        currentTimeElement.dateTime =
            formattedTime;
    }

    function renderClock() {
        wheel.style.transform =
            `rotate(${currentRotation}deg)`;

        clockNumbers.forEach((numberElement) => {
            numberElement.style.transform =
                `rotate(${-currentRotation}deg)`;
        });

        updateCurrentTime();
    }

    function handlePointerDown(event) {
        if (
            event.pointerType === "mouse" &&
            event.button !== 0
        ) {
            return;
        }

        isDragging = true;

        previousPointerAngle =
            getPointerAngle(event);

        wheel.classList.add("is-dragging");

        wheel.setPointerCapture(event.pointerId);

        event.preventDefault();
    }

    function handlePointerMove(event) {
        if (!isDragging) {
            return;
        }

        const newPointerAngle =
            getPointerAngle(event);

        const angleDifference =
            normalizeAngleDifference(
                newPointerAngle -
                previousPointerAngle
            );

        currentRotation += angleDifference;
        previousPointerAngle = newPointerAngle;

        renderClock();
    }

    function handlePointerEnd(event) {
        if (!isDragging) {
            return;
        }

        isDragging = false;

        currentRotation =
            Math.round(
                currentRotation /
                DEGREES_PER_STEP
            ) * DEGREES_PER_STEP;

        renderClock();

        wheel.classList.remove("is-dragging");

        if (wheel.hasPointerCapture(event.pointerId)) {
            wheel.releasePointerCapture(event.pointerId);
        }
    }

    wheel.addEventListener(
        "pointerdown",
        handlePointerDown
    );

    wheel.addEventListener(
        "pointermove",
        handlePointerMove
    );

    wheel.addEventListener(
        "pointerup",
        handlePointerEnd
    );

    wheel.addEventListener(
        "pointercancel",
        handlePointerEnd
    );

    placeClockNumbers();
    renderClock();
});

const homeButton = document.getElementById("homeButton");

homeButton.addEventListener("click", () => {
    window.location.href = "./home.html";
});