document.addEventListener("DOMContentLoaded", () => {
    const wheel =
        document.getElementById("routineClockWheel");

    const currentTimeElement =
        document.getElementById("routineCurrentTime");

    const clockNumbers =
        document.querySelectorAll(".clock-number");

    const arcContainer =
        document.getElementById("routineArcs");

    const routineDataElements =
        document.querySelectorAll(
            "#routineClockData [data-start]"
        );

    if (
        !wheel ||
        !currentTimeElement ||
        clockNumbers.length !== 12
    ) {
        console.error(
            "루틴 시계 요소를 찾을 수 없습니다."
        );
        return;
    }

    const WHEEL_SIZE = 595;
    const WHEEL_CENTER = WHEEL_SIZE / 2;
    const NUMBER_RADIUS = 151;

    const MINUTES_PER_STEP = 5;
    const DEGREES_PER_STEP = 2.5;

    /*
     * 원호 끝에서 아이콘을 얼마나 안쪽에 표시할지 결정한다.
     * 숫자가 작을수록 원호 끝에 더 가까워진다.
     */
    const ICON_END_OFFSET_MINUTES = 8;

    /*
     * 피그마 기준 작은 아이콘 크기
     */
    const ICON_BACKGROUND_RADIUS = 17;
    const ICON_FONT_SIZE = 14;

    const initialTime =
        currentTimeElement.dataset.initialTime ||
        "00:00";

    const INITIAL_TOTAL_MINUTES =
        timeStringToMinutes(initialTime);

    let isDragging = false;
    let previousPointerAngle = 0;
    let currentRotation = 0;

    function timeStringToMinutes(timeString) {
        if (
            !timeString ||
            !timeString.includes(":")
        ) {
            return 0;
        }

        const [hour, minute] =
            timeString
                .split(":")
                .map(Number);

        if (
            Number.isNaN(hour) ||
            Number.isNaN(minute)
        ) {
            return 0;
        }

        return hour * 60 + minute;
    }

    function normalizeMinutes(totalMinutes) {
        const minutesPerDay =
            24 * 60;

        return (
            (
                totalMinutes %
                    minutesPerDay +
                minutesPerDay
            ) %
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

    /*
     * 루틴 제목에 따라 목록 화면과 동일한
     * 대표 이모지를 반환한다.
     *
     * 정해진 유형에 해당하지 않는 루틴은
     * 사용자가 직접 생성한 루틴으로 보고 ➕를 표시한다.
     */
    function getRoutineEmoji(title) {
        const normalizedTitle =
            String(title || "")
                .trim()
                .replace(/\s+/g, " ");

        if (
            normalizedTitle.includes("채소") ||
            normalizedTitle.includes("식사") ||
            normalizedTitle.includes("저녁")
        ) {
            return "🥕";
        }

        if (
            normalizedTitle.includes("산책") ||
            normalizedTitle.includes("걷기")
        ) {
            return "🚶";
        }

        if (
            normalizedTitle.includes("우유")
        ) {
            return "🥛";
        }

        if (
            normalizedTitle.includes("감정일기") ||
            normalizedTitle.includes("감정 일기") ||
            normalizedTitle.includes("일기")
        ) {
            return "📕";
        }

        if (
            normalizedTitle.includes("목욕") ||
            normalizedTitle.includes("반신욕")
        ) {
            return "🛁";
        }

        if (
            normalizedTitle.includes("취침") ||
            normalizedTitle.includes("수면") ||
            normalizedTitle.includes("잠자기") ||
            normalizedTitle.includes("잠들기")
        ) {
            return "🛏️";
        }

        if (
            normalizedTitle.includes("기상") ||
            normalizedTitle.includes("일어나기")
        ) {
            return "☀️";
        }

        if (
            normalizedTitle.includes("약") ||
            normalizedTitle.includes("영양제")
        ) {
            return "💊";
        }

        if (
            normalizedTitle.includes("물") ||
            normalizedTitle.includes("수분")
        ) {
            return "💧";
        }

        /*
         * 직접 생성한 루틴
         */
        return "➕";
    }

    function placeClockNumbers() {
        clockNumbers.forEach(
            (numberElement, index) => {
                const angleDegrees =
                    -90 + index * 30;

                const angleRadians =
                    angleDegrees *
                    (Math.PI / 180);

                const x =
                    WHEEL_CENTER +
                    NUMBER_RADIUS *
                    Math.cos(angleRadians);

                const y =
                    WHEEL_CENTER +
                    NUMBER_RADIUS *
                    Math.sin(angleRadians);

                numberElement.style.left =
                    `${x - 38}px`;

                numberElement.style.top =
                    `${y - 15.5}px`;
            }
        );
    }

    function createRoutineArcIcon({
        title,
        startMinutes,
        durationMinutes,
        radius,
        isCompleted,
    }) {
        if (!arcContainer) {
            return;
        }

        /*
         * 아이콘을 원호 가운데가 아닌 끝부분에 배치한다.
         *
         * 예:
         * 23:00~23:30이면 23:22 지점에 아이콘 표시
         */
        const safeOffset =
            Math.min(
                ICON_END_OFFSET_MINUTES,
                Math.max(
                    durationMinutes / 3,
                    1
                )
            );

        const iconMinutes =
            startMinutes +
            durationMinutes -
            safeOffset;

        /*
         * 12시간 기준:
         * 720분 = 360도
         */
        const iconAngleDegrees =
            (
                normalizeMinutes(
                    iconMinutes
                ) %
                720
            ) *
            0.5 -
            90;

        const iconAngleRadians =
            iconAngleDegrees *
            (Math.PI / 180);

        const x =
            WHEEL_CENTER +
            radius *
            Math.cos(
                iconAngleRadians
            );

        const y =
            WHEEL_CENTER +
            radius *
            Math.sin(
                iconAngleRadians
            );

        /*
         * 배경 원과 이모지를 하나의 SVG 그룹으로 묶는다.
         * 시계를 돌릴 때 그룹을 반대 방향으로 회전시켜
         * 이모지가 항상 똑바로 보이도록 한다.
         */
        const iconGroup =
            document.createElementNS(
                "http://www.w3.org/2000/svg",
                "g"
            );

        iconGroup.classList.add(
            "routine-arc-icon-group"
        );

        iconGroup.dataset.x =
            String(x);

        iconGroup.dataset.y =
            String(y);

        iconGroup.setAttribute(
            "transform",
            `translate(${x} ${y})`
        );

        const iconBackground =
            document.createElementNS(
                "http://www.w3.org/2000/svg",
                "circle"
            );

        iconBackground.setAttribute(
            "cx",
            "0"
        );

        iconBackground.setAttribute(
            "cy",
            "0"
        );

        iconBackground.setAttribute(
            "r",
            String(
                ICON_BACKGROUND_RADIUS
            )
        );

        iconBackground.classList.add(
            "routine-arc-icon-bg"
        );

        if (isCompleted) {
            iconBackground.classList.add(
                "routine-arc-icon-bg--completed"
            );
        }

        const iconText =
            document.createElementNS(
                "http://www.w3.org/2000/svg",
                "text"
            );

        iconText.setAttribute(
            "x",
            "0"
        );

        iconText.setAttribute(
            "y",
            "1"
        );

        iconText.setAttribute(
            "text-anchor",
            "middle"
        );

        iconText.setAttribute(
            "dominant-baseline",
            "middle"
        );

        iconText.setAttribute(
            "font-size",
            String(ICON_FONT_SIZE)
        );

        iconText.classList.add(
            "routine-arc-icon-text"
        );

        iconText.textContent =
            getRoutineEmoji(title);

        iconGroup.appendChild(
            iconBackground
        );

        iconGroup.appendChild(
            iconText
        );

        arcContainer.appendChild(
            iconGroup
        );
    }

    function createRoutineArcs() {
        if (!arcContainer) {
            return;
        }

        arcContainer.innerHTML = "";

        routineDataElements.forEach(
            (dataElement, index) => {
                const title =
                    dataElement.dataset
                        .title || "";

                const startMinutes =
                    timeStringToMinutes(
                        dataElement.dataset
                            .start
                    );

                let endMinutes =
                    timeStringToMinutes(
                        dataElement.dataset
                            .end
                    );

                const isCompleted =
                    dataElement.dataset
                        .completed ===
                    "true";

                /*
                 * 종료 시간이 없으면
                 * 기본 1시간으로 표시한다.
                 */
                if (
                    !dataElement.dataset.end
                ) {
                    endMinutes =
                        startMinutes + 60;
                }

                /*
                 * 자정을 넘기는 루틴 처리
                 *
                 * 예:
                 * 23:30 ~ 00:00
                 */
                if (
                    endMinutes <=
                    startMinutes
                ) {
                    endMinutes +=
                        24 * 60;
                }

                const durationMinutes =
                    Math.min(
                        endMinutes -
                            startMinutes,
                        12 * 60
                    );

                /*
                 * 12시간 = 720분 = 360도
                 * 1분 = 0.5도
                 */
                const startAngle =
                    (
                        normalizeMinutes(
                            startMinutes
                        ) %
                        720
                    ) *
                    0.5;

                const durationAngle =
                    Math.max(
                        durationMinutes *
                            0.5,
                        4
                    );

                /*
                 * 완료 루틴은 안쪽 원호,
                 * 예정 루틴은 바깥쪽 원호에 표시한다.
                 */
                const radius =
                    isCompleted
                        ? 214
                        : 265;

                const circle =
                    document.createElementNS(
                        "http://www.w3.org/2000/svg",
                        "circle"
                    );

                circle.setAttribute(
                    "cx",
                    String(WHEEL_CENTER)
                );

                circle.setAttribute(
                    "cy",
                    String(WHEEL_CENTER)
                );

                circle.setAttribute(
                    "r",
                    String(radius)
                );

                circle.setAttribute(
                    "pathLength",
                    "360"
                );

                circle.classList.add(
                    "routine-arc-svg"
                );

                if (isCompleted) {
                    circle.classList.add(
                        "routine-arc-svg--completed"
                    );
                } else if (
                    index % 2 === 0
                ) {
                    circle.classList.add(
                        "routine-arc-svg--orange"
                    );
                } else {
                    circle.classList.add(
                        "routine-arc-svg--yellow"
                    );
                }

                circle.style
                    .strokeDasharray =
                    `${durationAngle} ${
                        360 -
                        durationAngle
                    }`;

                /*
                 * SVG circle 기본 시작점은 3시 방향이므로
                 * 12시 방향 기준으로 -90도 보정한다.
                 */
                circle.style.transform =
                    `rotate(${
                        startAngle - 90
                    }deg)`;

                arcContainer.appendChild(
                    circle
                );

                createRoutineArcIcon({
                    title,
                    startMinutes,
                    durationMinutes,
                    radius,
                    isCompleted,
                });
            }
        );
    }

    function getPointerAngle(event) {
        const parentRect =
            wheel.parentElement
                .getBoundingClientRect();

        const centerX =
            parentRect.left +
            43 +
            WHEEL_CENTER;

        const centerY =
            parentRect.top +
            115 +
            WHEEL_CENTER;

        return (
            Math.atan2(
                event.clientY -
                    centerY,
                event.clientX -
                    centerX
            ) *
            (180 / Math.PI)
        );
    }

    function normalizeAngleDifference(
        angle
    ) {
        let normalized = angle;

        while (normalized > 180) {
            normalized -= 360;
        }

        while (normalized < -180) {
            normalized += 360;
        }

        return normalized;
    }

    function updateCurrentTime() {
        const rotationSteps =
            Math.round(
                currentRotation /
                    DEGREES_PER_STEP
            );

        const changedMinutes =
            rotationSteps *
            MINUTES_PER_STEP;

        const selectedMinutes =
            INITIAL_TOTAL_MINUTES -
            changedMinutes;

        const formattedTime =
            formatTime(
                selectedMinutes
            );

        currentTimeElement.textContent =
            formattedTime;

        currentTimeElement.dateTime =
            formattedTime;
    }

    function renderClock() {
        wheel.style.transform =
            `rotate(${currentRotation}deg)`;

        /*
         * 숫자는 시계와 반대 방향으로 회전시켜
         * 항상 똑바로 보이게 한다.
         */
        clockNumbers.forEach(
            (numberElement) => {
                numberElement.style
                    .transform =
                    `rotate(${
                        -currentRotation
                    }deg)`;
            }
        );

        /*
         * 원호 아이콘도 시계와 반대 방향으로 회전시켜
         * 이모지가 기울어지지 않도록 한다.
         */
        const iconGroups =
            document.querySelectorAll(
                ".routine-arc-icon-group"
            );

        iconGroups.forEach(
            (iconGroup) => {
                const x =
                    iconGroup.dataset.x ||
                    "0";

                const y =
                    iconGroup.dataset.y ||
                    "0";

                iconGroup.setAttribute(
                    "transform",
                    `translate(${x} ${y}) ` +
                    `rotate(${
                        -currentRotation
                    })`
                );
            }
        );

        updateCurrentTime();
    }

    function handlePointerDown(event) {
        if (
            event.pointerType ===
                "mouse" &&
            event.button !== 0
        ) {
            return;
        }

        isDragging = true;

        previousPointerAngle =
            getPointerAngle(event);

        wheel.classList.add(
            "is-dragging"
        );

        wheel.setPointerCapture(
            event.pointerId
        );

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

        currentRotation +=
            angleDifference;

        previousPointerAngle =
            newPointerAngle;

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
            ) *
            DEGREES_PER_STEP;

        renderClock();

        wheel.classList.remove(
            "is-dragging"
        );

        if (
            wheel.hasPointerCapture(
                event.pointerId
            )
        ) {
            wheel.releasePointerCapture(
                event.pointerId
            );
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
    createRoutineArcs();
    renderClock();
});