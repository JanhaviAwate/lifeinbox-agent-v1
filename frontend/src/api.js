const TOKEN_KEY = "lifeinbox_token";

export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (t) => localStorage.setItem(TOKEN_KEY, t);
export const clearToken = () => localStorage.removeItem(TOKEN_KEY);

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

async function request(path, { method = "GET", body } = {}) {
  const headers = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  const res = await fetch(path, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  if (res.status === 204) return null;

  let data = null;
  try {
    data = await res.json();
  } catch {
    /* non-JSON body */
  }

  if (!res.ok) {
    if (res.status === 401 && token) {
      clearToken();
      window.dispatchEvent(new Event("lifeinbox:logout"));
    }
    const detail = data?.detail;
    const message = Array.isArray(detail)
      ? detail.map((d) => d.msg).join(", ")
      : detail || `Request failed (${res.status})`;
    throw new ApiError(message, res.status);
  }
  return data;
}

export const api = {
  register: (b) => request("/api/auth/register", { method: "POST", body: b }),
  login: (b) => request("/api/auth/login", { method: "POST", body: b }),
  me: () => request("/api/auth/me"),

  dashboard: () => request("/api/dashboard"),

  goals: () => request("/api/goals"),
  goal: (id) => request(`/api/goals/${id}`),
  updateGoal: (id, b) => request(`/api/goals/${id}`, { method: "PATCH", body: b }),
  deleteGoal: (id) => request(`/api/goals/${id}`, { method: "DELETE" }),

  tasks: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v)
    ).toString();
    return request(`/api/tasks${qs ? `?${qs}` : ""}`);
  },
  createTask: (b) => request("/api/tasks", { method: "POST", body: b }),
  updateTask: (id, b) => request(`/api/tasks/${id}`, { method: "PATCH", body: b }),
  deleteTask: (id) => request(`/api/tasks/${id}`, { method: "DELETE" }),

  startRun: (message) => request("/api/agent/runs", { method: "POST", body: { message } }),
  resumeRun: (id, value) =>
    request(`/api/agent/runs/${id}/resume`, { method: "POST", body: { value } }),
};
