/**
 * Centralized HTTP client for Football Club Platform
 * Configured with correct base URL and trailing slash handling
 */

import axios from 'axios';
import { API_URL as versionedBaseUrl } from './api';
import {
  clearSessionStorage,
  getAccessToken,
  refreshAccessToken,
} from './auth/session';

// Always resolve the base through lib/api so browser-side hostname overrides apply
// consistently across fetch() and axios consumers.
const base = versionedBaseUrl.replace(/\/+$/, '');

// Create axios instance with normalized baseURL
export const http = axios.create({
  baseURL: base,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor for auth
http.interceptors.request.use(
  (config) => {
    const token = getAccessToken();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    // Add request ID for tracking
    config.headers['X-Request-ID'] = `req_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor for error handling
http.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    // Handle 401 (token expired)
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      if (typeof window !== 'undefined') {
        try {
          const refreshedToken = await refreshAccessToken();
          if (refreshedToken) {
            originalRequest.headers.Authorization = `Bearer ${refreshedToken}`;
            return http(originalRequest);
          }
        } catch (refreshError) {
          clearSessionStorage();
          window.location.href = '/login';
          return Promise.reject(refreshError);
        }

        clearSessionStorage();
        window.location.href = '/login';
      }
    }

    // Handle network errors
    if (!error.response) {
      error.message = 'Connection error. Please check your internet connection.';
    }

    return Promise.reject(error);
  }
);

export default http;
