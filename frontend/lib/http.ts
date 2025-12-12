/**
 * Centralized HTTP client for Football Club Platform
 * Configured with correct base URL and trailing slash handling
 */

import axios from 'axios';
import { API_URL as versionedBaseUrl } from './api';

// Determine base URL:
// - If NEXT_PUBLIC_API_URL is set, use it (development mode with direct backend access)
// - Otherwise, use relative URLs (production mode with nginx reverse proxy)
const envApiUrl = process.env.NEXT_PUBLIC_API_URL;
const useRelativeUrls = !envApiUrl || envApiUrl === '';
const base = useRelativeUrls ? '/api/v1' : versionedBaseUrl.replace(/\/+$/, '');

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
    if (typeof window !== 'undefined') {
      const token = localStorage.getItem('access_token');
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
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
          const refreshToken = localStorage.getItem('refresh_token');
          if (refreshToken) {
            const response = await axios.post(`${base}/auth/refresh`, {
              refresh_token: refreshToken
            });

            localStorage.setItem('access_token', response.data.access_token);
            originalRequest.headers.Authorization = `Bearer ${response.data.access_token}`;
            return http(originalRequest);
          }
        } catch (refreshError) {
          localStorage.removeItem('access_token');
          localStorage.removeItem('refresh_token');
          window.location.href = '/login';
          return Promise.reject(refreshError);
        }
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
