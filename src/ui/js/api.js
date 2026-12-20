// The one way the web app talks to the server (docs/api.md).
//   request(method, path, body?) -> Promise<json | null>: every call sends X-SimpleAdmin: 1 and the
//     session cookie (credentials "same-origin"; fetch adds the Origin on same-origin POSTs). A
//     non-2xx answer throws ApiError(code, message, status); a network failure throws
//     ApiError("network", ..., 0). 204 resolves to null.
//   openStats(onMessage, onClose) -> {close()}: the /ws/stats stream; onMessage gets each parsed
//     stats object, onClose(event) runs once when the socket ends for any reason other than close().
//   onActivity(fn): fn() runs after every successful authenticated HTTP request, because each one
//     resets the server's idle timer (WebSocket traffic does not).

export class ApiError extends Error {
  constructor(code, message, status, data) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
    this.data = data || {};
  }
}

let activityListener = null;
export function onActivity(fn) {
  activityListener = fn;
}

// Paths that don't count as activity: the session probe needs no login.
const NOT_ACTIVITY = new Set(["/api/session", "/api/login"]);

export async function request(method, path, body) {
  const init = {
    method,
    credentials: "same-origin",
    cache: "no-store",
    headers: { "X-SimpleAdmin": "1", Accept: "application/json" },
  };
  if (body !== undefined) {
    init.headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(body);
  }
  let res;
  try {
    res = await fetch(path, init);
  } catch {
    throw new ApiError("network", "SimpleAdmin isn't answering.", 0);
  }
  let data = null;
  if (res.status !== 204) {
    const text = await res.text();
    if (text) {
      try {
        data = JSON.parse(text);
      } catch {
        data = null;
      }
    }
  }
  if (!res.ok) {
    const code = (data && typeof data.error === "string" && data.error) || `http_${res.status}`;
    const message = (data && typeof data.message === "string" && data.message) || `The server answered ${res.status}.`;
    throw new ApiError(code, message, res.status, data);
  }
  if (activityListener && !NOT_ACTIVITY.has(path)) activityListener();
  return data;
}

export function openStats(onMessage, onClose) {
  const scheme = location.protocol === "https:" ? "wss:" : "ws:";
  const ws = new WebSocket(`${scheme}//${location.host}/ws/stats`);
  let closedByUs = false;
  ws.addEventListener("message", (event) => {
    let frame;
    try {
      frame = JSON.parse(event.data);
    } catch {
      return;
    }
    if (frame && typeof frame === "object") onMessage(frame);
  });
  ws.addEventListener("close", (event) => {
    if (!closedByUs && onClose) onClose(event);
  });
  return {
    close() {
      closedByUs = true;
      try {
        ws.close(1000);
      } catch {
        // already closed
      }
    },
  };
}

// The users endpoints (docs/api.md, "Users and groups"). Every change is a POST; the password only
// ever goes into a request body here.
const userPath = (name, action) => `/api/users/${encodeURIComponent(name)}/${action}`;
export const securityApi = {
  checks: () => request("GET", "/api/security"),
};

export const usersApi = {
  list: () => request("GET", "/api/users"),
  create: (body) => request("POST", "/api/users", body),
  groups: (name, add, remove) => request("POST", userPath(name, "groups"), { add, remove }),
  password: (name, password) => request("POST", userPath(name, "password"), { password }),
  lock: (name, locked, endSessions) => request("POST", userPath(name, "lock"), locked ? { locked, end_sessions: endSessions } : { locked }),
  remove: (name, keepHome) => request("POST", userPath(name, "delete"), { keep_home: keepHome }),
};
