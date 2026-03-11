import axios from "axios";

const stripTrailingSlash = (value) => value.replace(/\/+$/, "");

export const resolveApiBaseUrl = () => {
  const configuredBaseUrl = process.env.REACT_APP_API_BASE_URL || process.env.REACT_APP_BACKEND_URL;

  if (!configuredBaseUrl) {
    throw new Error("Missing REACT_APP_API_BASE_URL or REACT_APP_BACKEND_URL");
  }

  const normalized = stripTrailingSlash(configuredBaseUrl.trim());
  return normalized.endsWith("/api") ? normalized : `${normalized}/api`;
};

export const apiBaseUrl = resolveApiBaseUrl();

export const apiClient = axios.create({
  baseURL: apiBaseUrl,
  timeout: 30000,
});