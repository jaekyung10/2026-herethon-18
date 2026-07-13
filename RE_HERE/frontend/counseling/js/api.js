/* =========================
   상담 API 기본 설정
========================= */

// 백엔드 주소 입력
// 예: "https://example.com"
const BASE_URL = "";

/* =========================
   로그인 토큰 가져오기
========================= */

function getAccessToken() {
  return (
    localStorage.getItem("accessToken") ||
    localStorage.getItem("access_token") ||
    localStorage.getItem("token") ||
    ""
  );
}

/* =========================
   공통 API 요청 함수
========================= */

async function requestAPI(endpoint, options = {}) {
  const token = getAccessToken();

  const headers = {
    ...options.headers,
  };

  // FormData가 아니라면 JSON으로 전송
  if (!(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }

  // 로그인 토큰이 있으면 Authorization 헤더 추가
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  const contentType = response.headers.get("content-type");

  let responseData = null;

  // 204는 응답 본문이 없음
  if (response.status !== 204) {
    if (contentType?.includes("application/json")) {
      responseData = await response.json();
    } else {
      responseData = await response.text();
    }
  }

  // 오류 응답 처리
  if (!response.ok) {
    let errorMessage =
      `요청에 실패했습니다. (${response.status})`;

    if (
      typeof responseData === "string" &&
      responseData.trim()
    ) {
      errorMessage = responseData;
    }

    if (
      responseData &&
      typeof responseData === "object"
    ) {
      errorMessage =
        responseData.message ||
        responseData.detail ||
        responseData.error ||
        getFirstErrorMessage(responseData) ||
        errorMessage;
    }

    const error = new Error(errorMessage);

    error.status = response.status;
    error.data = responseData;

    throw error;
  }

  return responseData;
}

/* =========================
   첫 번째 오류 메시지 찾기
========================= */

function getFirstErrorMessage(errorData) {
  if (
    !errorData ||
    typeof errorData !== "object"
  ) {
    return null;
  }

  for (const value of Object.values(errorData)) {
    if (Array.isArray(value) && value.length > 0) {
      return String(value[0]);
    }

    if (typeof value === "string") {
      return value;
    }

    if (value && typeof value === "object") {
      const nestedMessage =
        getFirstErrorMessage(value);

      if (nestedMessage) {
        return nestedMessage;
      }
    }
  }

  return null;
}

/* =========================
   ID 검증
========================= */

function validateCounselorId(counselorId) {
  if (
    counselorId === null ||
    counselorId === undefined ||
    counselorId === ""
  ) {
    throw new Error("상담사 ID가 없습니다.");
  }
}

/* =========================
   상담사 목록 조회
========================= */

/**
 * GET /counseling/
 *
 * category:
 * - all
 * - trauma
 * - anxiety
 * - relationship
 * - legal
 *
 * sort:
 * - name
 * - popular
 */
async function getCounselors({
  category = "all",
  sort = "name",
} = {}) {
  const params = new URLSearchParams();

  if (category && category !== "all") {
    params.set("category", category);
  }

  if (sort) {
    params.set("sort", sort);
  }

  const queryString = params.toString();

  const endpoint = queryString
    ? `/counseling/?${queryString}`
    : "/counseling/";

  return requestAPI(endpoint, {
    method: "GET",
  });
}

/* =========================
   상담사 상세 조회
========================= */

/**
 * GET /counseling/{counselor_id}/
 */
async function getCounselorDetail(counselorId) {
  validateCounselorId(counselorId);

  return requestAPI(
    `/counseling/${counselorId}/`,
    {
      method: "GET",
    }
  );
}

/* =========================
   상담 신청 페이지 조회
========================= */

/**
 * GET /counseling/{counselor_id}/apply/
 */
async function getCounselingApplyInfo(
  counselorId
) {
  validateCounselorId(counselorId);

  return requestAPI(
    `/counseling/${counselorId}/apply/`,
    {
      method: "GET",
    }
  );
}

/* =========================
   상담 신청 등록
========================= */

/**
 * POST /counseling/{counselor_id}/apply/
 *
 * payload 예시:
 * {
 *   applicant_name: "홍길동",
 *   applicant_phone: "01012345678",
 *   reservation_mode: "chat",
 *   reservation_date: "2026-07-20",
 *   reservation_hour: "09:00",
 *   message: "상담받고 싶은 내용"
 * }
 */
async function applyForCounseling(
  counselorId,
  payload
) {
  validateCounselorId(counselorId);

  if (
    !payload ||
    typeof payload !== "object"
  ) {
    throw new Error(
      "상담 신청 정보가 없습니다."
    );
  }

  validateCounselingPayload(payload);

  return requestAPI(
    `/counseling/${counselorId}/apply/`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

/* =========================
   상담 신청 데이터 검증
========================= */

function validateCounselingPayload(payload) {
  const requiredFields = [
    "applicant_name",
    "applicant_phone",
    "reservation_mode",
    "reservation_date",
    "reservation_hour",
  ];

  const missingFields = requiredFields.filter(
    (field) => {
      const value = payload[field];

      return (
        value === null ||
        value === undefined ||
        String(value).trim() === ""
      );
    }
  );

  if (missingFields.length > 0) {
    throw new Error(
      "필수 상담 신청 정보를 모두 입력해 주세요."
    );
  }

  if (
    payload.message === undefined ||
    payload.message === null
  ) {
    payload.message = "";
  }
}

/* =========================
   내 상담 기록 조회
========================= */

/**
 * GET /counseling/history/
 *
 * 로그인 필요
 */
async function getCounselingHistory() {
  return requestAPI(
    "/counseling/history/",
    {
      method: "GET",
    }
  );
}