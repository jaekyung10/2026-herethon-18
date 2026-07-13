/* =========================
   API 기본 설정
========================= */

// 백엔드 주소 입력
// 예: "https://example.com"
const BASE_URL = "";

/* =========================
   토큰 관리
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

  /*
    FormData가 아닌 경우에만 JSON 헤더를 설정한다.
    FormData에 Content-Type을 직접 설정하면
    boundary 문제로 파일 전송이 실패할 수 있다.
  */
  if (!(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }

  // 로그인 토큰이 있을 때만 Authorization 추가
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  // 응답 본문 읽기
  const contentType = response.headers.get("content-type");

  let responseData = null;

  if (response.status !== 204) {
    if (contentType?.includes("application/json")) {
      responseData = await response.json();
    } else {
      responseData = await response.text();
    }
  }

  // HTTP 오류 처리
  if (!response.ok) {
    let errorMessage = `요청에 실패했습니다. (${response.status})`;

    if (typeof responseData === "string" && responseData) {
      errorMessage = responseData;
    }

    if (responseData && typeof responseData === "object") {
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
   객체에서 첫 오류 메시지 찾기
========================= */

function getFirstErrorMessage(errorData) {
  if (!errorData || typeof errorData !== "object") {
    return null;
  }

  for (const value of Object.values(errorData)) {
    if (Array.isArray(value) && value.length > 0) {
      return String(value[0]);
    }

    if (typeof value === "string") {
      return value;
    }
  }

  return null;
}

/* =========================
   활동 API
========================= */

/**
 * 활동 공고 목록 조회
 *
 * GET /re-acts/
 * GET /re-acts/?category=environment
 */
async function getActivities(category = "all") {
  const params = new URLSearchParams();

  if (category && category !== "all") {
    params.set("category", category);
  }

  const queryString = params.toString();

  const endpoint = queryString
    ? `/re-acts/?${queryString}`
    : "/re-acts/";

  return requestAPI(endpoint, {
    method: "GET",
  });
}

/**
 * 활동 상세 조회
 *
 * GET /re-acts/{activity_id}/
 */
async function getActivityDetail(activityId) {
  validateId(activityId, "활동");

  return requestAPI(`/re-acts/${activityId}/`, {
    method: "GET",
  });
}

/**
 * 활동 신청 페이지 정보 조회
 *
 * GET /re-acts/{activity_id}/apply/
 */
async function getActivityApplyInfo(activityId) {
  validateId(activityId, "활동");

  return requestAPI(`/re-acts/${activityId}/apply/`, {
    method: "GET",
  });
}

/**
 * 활동 신청 등록
 *
 * POST /re-acts/{activity_id}/apply/
 *
 * payload 예시:
 * {
 *   preferred_date: "2026-07-20",
 *   name: "홍길동",
 *   phone: "01012345678"
 * }
 */
async function applyForActivity(activityId, payload) {
  validateId(activityId, "활동");

  if (!payload || typeof payload !== "object") {
    throw new Error("활동 신청 정보가 없습니다.");
  }

  return requestAPI(`/re-acts/${activityId}/apply/`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * 내 활동 신청 내역 조회
 *
 * GET /re-acts/my/
 */
async function getMyActivities() {
  return requestAPI("/re-acts/my/", {
    method: "GET",
  });
}

/* =========================
   상담 API
========================= */

/**
 * 상담사 목록 조회
 *
 * GET /counseling/
 * GET /counseling/?category=trauma&sort=name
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

/**
 * 상담사 상세 조회
 *
 * GET /counseling/{counselor_id}/
 */
async function getCounselorDetail(counselorId) {
  validateId(counselorId, "상담사");

  return requestAPI(`/counseling/${counselorId}/`, {
    method: "GET",
  });
}

/**
 * 상담 신청 페이지 정보 조회
 *
 * GET /counseling/{counselor_id}/apply/
 */
async function getCounselingApplyInfo(counselorId) {
  validateId(counselorId, "상담사");

  return requestAPI(
    `/counseling/${counselorId}/apply/`,
    {
      method: "GET",
    }
  );
}

/**
 * 상담 신청 등록
 *
 * POST /counseling/{counselor_id}/apply/
 */
async function applyForCounseling(counselorId, payload) {
  validateId(counselorId, "상담사");

  if (!payload || typeof payload !== "object") {
    throw new Error("상담 신청 정보가 없습니다.");
  }

  return requestAPI(
    `/counseling/${counselorId}/apply/`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

/**
 * 내 상담 기록 조회
 *
 * GET /counseling/history/
 */
async function getCounselingHistory() {
  return requestAPI("/counseling/history/", {
    method: "GET",
  });
}

/* =========================
   ID 검증
========================= */

function validateId(id, label) {
  if (id === null || id === undefined || id === "") {
    throw new Error(`${label} ID가 없습니다.`);
  }
}