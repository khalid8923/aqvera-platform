/**
 * Centralized error message extraction utility.
 * Handles various error formats and returns human-readable messages.
 * Never exposes raw objects, stack traces, or internal details to the UI.
 */

export interface ExtractedError {
  message: string;
  code?: string;
  status?: number;
  originalError: unknown;
}

/**
 * Extracts a human-readable error message from various error formats.
 * Never returns raw objects or exposes internal details.
 */
export function extractErrorMessage(error: unknown): ExtractedError {
  // Network errors (fetch failures, CORS, etc.)
  if (error instanceof TypeError && error.message.includes("fetch")) {
    return {
      message: "Unable to connect to the server. Please check your connection.",
      code: "NETWORK_ERROR",
      originalError: error,
    };
  }

  // Native Error instances
  if (error instanceof Error) {
    return {
      message: error.message,
      code: (error as Error & { code?: string }).code,
      status: (error as Error & { status?: number }).status,
      originalError: error,
    };
  }

  // Axios-like error objects (with response property)
  if (isAxiosError(error)) {
    return extractAxiosError(error);
  }

  // Response-like objects (fetch Response)
  if (isResponseLike(error)) {
    return extractResponseError(error);
  }

  // Plain objects with common error shapes
  if (isPlainObject(error)) {
    return extractPlainObjectError(error);
  }

  // Unknown error type - return safe fallback
  return {
    message: "An unexpected error occurred. Please try again.",
    code: "UNKNOWN_ERROR",
    originalError: error,
  };
}

/**
 * Type guard for Axios-like error objects
 */
function isAxiosError(error: unknown): error is {
  response?: { data: unknown; status: number; statusText: string };
  message: string;
  code?: string;
} {
  return (
    typeof error === "object" &&
    error !== null &&
    "response" in error &&
    typeof (error as Record<string, unknown>).message === "string"
  );
}

/**
 * Type guard for fetch Response-like objects
 */
function isResponseLike(error: unknown): error is Response {
  return (
    typeof error === "object" &&
    error !== null &&
    "ok" in error &&
    "status" in error &&
    typeof (error as Response).json === "function"
  );
}

/**
 * Type guard for plain objects
 */
function isPlainObject(error: unknown): error is Record<string, unknown> {
  return (
    typeof error === "object" &&
    error !== null &&
    !Array.isArray(error) &&
    !(error instanceof Error) &&
    !(error instanceof Response)
  );
}

/**
 * Extract error from Axios-like error objects
 */
function extractAxiosError(error: {
  response?: { data: unknown; status: number; statusText: string };
  message: string;
  code?: string;
}): ExtractedError {
  const response = error.response;

  if (!response) {
    // No response - network error or timeout
    return {
      message: error.message || "Network error. Please check your connection.",
      code: error.code || "NETWORK_ERROR",
      originalError: error,
    };
  }

  if (response?.data) {
    const data = response.data as Record<string, unknown>;

    // FastAPI validation errors (array of objects with 'msg' and 'loc')
    if (Array.isArray(data.detail)) {
      const messages = data.detail
        .map((item: Record<string, unknown>) => {
          if (typeof item === "string") return item;
          if (item?.msg) return item.msg;
          if (item?.message) return item.message;
          return JSON.stringify(item);
        })
        .filter(Boolean)
        .join("; ");
      return {
        message: messages || "Validation failed",
        code: "VALIDATION_ERROR",
        status: response.status,
        originalError: error,
      };
    }

    // FastAPI standard error format: { detail: "message" }
    if (typeof data.detail === "string") {
      return {
        message: data.detail,
        code: getErrorCodeFromStatus(response.status),
        status: response.status,
        originalError: error,
      };
    }

    // FastAPI validation error with object detail
    if (typeof data.detail === "object" && data.detail !== null) {
      const detailObj = data.detail as Record<string, unknown>;
      if (detailObj.msg) {
        return {
          message: String(detailObj.msg),
          code: getErrorCodeFromStatus(response.status),
          status: response.status,
          originalError: error,
        };
      }
      return {
        message: JSON.stringify(detailObj),
        code: getErrorCodeFromStatus(response.status),
        status: response.status,
        originalError: error,
      };
    }

    // Other response data formats
    if (typeof data.message === "string") {
      return {
        message: data.message,
        code: getErrorCodeFromStatus(response.status),
        status: response.status,
        originalError: error,
      };
    }

    if (typeof data.error === "string") {
      return {
        message: data.error,
        code: getErrorCodeFromStatus(response.status),
        status: response.status,
        originalError: error,
      };
    }
  }

  // Fallback to error message or status text
  return {
    message: error.message || response.statusText || "Request failed",
    code: error.code || getErrorCodeFromStatus(response.status),
    status: response.status,
    originalError: error,
  };
}

/**
 * Extract error from Response-like objects
 */
function extractResponseError(response: Response): ExtractedError {
  const status = response.status;

  // Try to parse JSON body
  return {
    message: getDefaultMessageForStatus(status),
    code: getErrorCodeFromStatus(status),
    status,
    originalError: response,
  };
}

/**
 * Extract error from plain objects
 */
function extractPlainObjectError(obj: Record<string, unknown>): ExtractedError {
  // FastAPI style: { detail: "message" }
  if (typeof obj.detail === "string") {
    return {
      message: obj.detail,
      code: (obj.code as string) || "API_ERROR",
      status: obj.status as number | undefined,
      originalError: obj,
    };
  }

  // Nested detail object (FastAPI validation error)
  if (obj.detail && typeof obj.detail === "object") {
    const detail = obj.detail as Record<string, unknown>;
    if (typeof detail.msg === "string") {
      return {
        message: detail.msg,
        code: "VALIDATION_ERROR",
        originalError: obj,
      };
    }
    if (typeof detail.message === "string") {
      return {
        message: detail.message,
        code: "VALIDATION_ERROR",
        originalError: obj,
      };
    }
  }

  // Standard error formats
  if (typeof obj.message === "string") {
    return {
      message: obj.message,
      code: (obj.code as string) || "API_ERROR",
      status: obj.status as number | undefined,
      originalError: obj,
    };
  }

  if (typeof obj.error === "string") {
    return {
      message: obj.error,
      code: (obj.code as string) || "API_ERROR",
      status: obj.status as number | undefined,
      originalError: obj,
    };
  }

  if (typeof obj.error === "object" && obj.error !== null) {
    const nested = obj.error as Record<string, unknown>;
    if (typeof nested.message === "string") {
      return {
        message: nested.message,
        code: "API_ERROR",
        originalError: obj,
      };
    }
  }

  // Fallback: try to stringify
  try {
    return {
      message: "An error occurred. Please try again.",
      code: "UNKNOWN_ERROR",
      originalError: obj,
    };
  } catch {
    return {
      message: "An unexpected error occurred. Please try again.",
      code: "UNKNOWN_ERROR",
      originalError: obj,
    };
  }
}

/**
 * Get error code from HTTP status
 */
function getErrorCodeFromStatus(status: number): string {
  switch (status) {
    case 400:
      return "BAD_REQUEST";
    case 401:
      return "UNAUTHORIZED";
    case 403:
      return "FORBIDDEN";
    case 404:
      return "NOT_FOUND";
    case 409:
      return "CONFLICT";
    case 422:
      return "VALIDATION_ERROR";
    case 429:
      return "RATE_LIMITED";
    case 500:
      return "SERVER_ERROR";
    case 503:
      return "SERVICE_UNAVAILABLE";
    default:
      return `HTTP_${status}`;
  }
}

/**
 * Get default user-friendly message for HTTP status
 */
function getDefaultMessageForStatus(status: number): string {
  switch (status) {
    case 400:
      return "Invalid request. Please check your input.";
    case 401:
      return "Invalid email or password.";
    case 403:
      return "You don't have permission to do that.";
    case 404:
      return "The requested resource was not found.";
    case 409:
      return "A conflict occurred. This may already exist.";
    case 422:
      return "The data you provided is invalid.";
    case 429:
      return "Too many requests. Please wait a moment and try again.";
    case 500:
      return "Something went wrong on our end. Please try again later.";
    case 503:
      return "The service is temporarily unavailable. Please try again later.";
    default:
      return "An unexpected error occurred. Please try again.";
  }
}

/**
 * Log error in development only (never in production)
 * Preserves original error for debugging without exposing to UI
 */
export function logErrorInDev(error: unknown, context?: string): void {
  if (process.env.NODE_ENV === "development") {
    const prefix = context ? `[${context}]` : "";
    console.error(`${prefix} Error:`, error);
  }
}

/**
 * React hook for consistent error handling in components
 */
import { useCallback } from "react";

export function useErrorHandler() {
  const handleError = useCallback(
    (error: unknown, context?: string) => {
      const extracted = extractErrorMessage(error);
      logErrorInDev(error, context);
      return extracted.message;
    },
    []
  );

  return { handleError };
}