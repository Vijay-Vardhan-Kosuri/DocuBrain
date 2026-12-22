import axios from "axios";

export const api = axios.create({
  baseURL: "/api/v1",
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("docubrain_access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  const activeOrg = localStorage.getItem("docubrain_org_id");
  if (activeOrg) {
    config.headers["X-Organization-ID"] = activeOrg;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true;
      const refresh = localStorage.getItem("docubrain_refresh_token");
      if (refresh) {
        try {
          const res = await axios.post("/api/v1/auth/token/refresh/", { refresh });
          localStorage.setItem("docubrain_access_token", res.data.access);
          if (res.data.refresh) {
            localStorage.setItem("docubrain_refresh_token", res.data.refresh);
          }
          original.headers.Authorization = `Bearer ${res.data.access}`;
          return api(original);
        } catch {
          localStorage.removeItem("docubrain_access_token");
          localStorage.removeItem("docubrain_refresh_token");
        }
      }
    }
    return Promise.reject(error);
  }
);
