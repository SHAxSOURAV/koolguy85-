import type { FetchBaseQueryError } from "@reduxjs/toolkit/query";
import type { ApiErrorBody, ValidationErrorItem } from "@/types/auth";

/**
 * Turns an RTK Query error (including FastAPI's 422 `detail` array) into a
 * single human readable line.
 */
export function getApiErrorMessage(error: unknown, fallback = "Something went wrong. Please try again."): string {
  if (!error) return fallback;

  const fetchError = error as FetchBaseQueryError;

  if (typeof fetchError === "object" && "status" in fetchError) {
    if (fetchError.status === "FETCH_ERROR") {
      return "Cannot reach the server. Please check your connection.";
    }

    const body = fetchError.data as ApiErrorBody | string | undefined;

    if (typeof body === "string") return body;

    if (body?.detail) {
      if (typeof body.detail === "string") return body.detail;
      if (Array.isArray(body.detail)) {
        return (body.detail as ValidationErrorItem[])
          .map((item) => {
            const field = item.loc?.filter((part) => part !== "body").join(".");
            return field ? `${field}: ${item.msg}` : item.msg;
          })
          .join(", ");
      }
    }

    if (body?.message) return body.message;
  }

  if (error instanceof Error) return error.message;

  return fallback;
}
