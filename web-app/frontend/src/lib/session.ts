// Client-side session id + event tracking (Phase 2C event integration).
// Every tracked user action is POSTed to the backend /api/events endpoint,
// which persists it to the user_events table for the data pipeline.

import { http } from "./api";

const SESSION_KEY = "session-id";

export function getSessionId(): string {
  if (typeof window === "undefined") return "00000000-0000-0000-0000-000000000000";
  let sid = window.localStorage.getItem(SESSION_KEY);
  if (!sid) {
    sid = crypto.randomUUID();
    window.localStorage.setItem(SESSION_KEY, sid);
  }
  return sid;
}

function deviceType(): "mobile" | "tablet" | "desktop" {
  if (typeof window === "undefined") return "desktop";
  const w = window.innerWidth;
  if (w <= 768) return "mobile";
  if (w <= 1024) return "tablet";
  return "desktop";
}

export type EventType =
  | "page_view"
  | "product_view"
  | "add_to_cart"
  | "remove_from_cart"
  | "checkout_start"
  | "order_created"
  | "search"
  | "review_submitted"
  | "recommendation_click";

// Fire-and-forget: tracking must never block or break the UI.
export function trackEvent(
  event_type: EventType,
  data: Record<string, unknown> = {},
): void {
  if (typeof window === "undefined") return;
  http
    .post("/events", {
      event_type,
      session_id: getSessionId(),
      data,
      page_url: window.location.pathname,
      device_type: deviceType(),
    })
    .catch(() => {
      /* swallow — analytics failures are non-critical */
    });
}
