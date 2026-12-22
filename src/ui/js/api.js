// The one way the web app talks to the server (docs/api.md).
//   request(method, path, body?) -> Promise<json | null>: every call sends X-SimpleAdmin: 1 and the
//     session cookie (credentials "same-origin"; fetch adds the Origin on same-origin POSTs). A
//     non-2xx answer throws ApiError(code, message, status); a network failure throws
//     ApiError("network", ..., 0). 204 resolves to null. opts.signal (an AbortSignal) stops it:
//     ApiError("aborted", ..., 0).
//   openStats(onMessage, onClose) -> {close()}: the /ws/stats stream; onMessage gets each parsed
//     stats object, onClose(event) runs once when the socket ends for any reason other than close().
//   noteActivity(): the same for activity that isn't a request (keystrokes in the terminal).
//   onActivity(fn): fn() runs after every successful authenticated HTTP request, because each one
//     resets the server's idle timer (WebSocket traffic does not).
//   onStopping(fn): fn() runs when any request is answered 503 stopping (SimpleAdmin is stopping);
//     when it returns true that request never settles (see below).

export class ApiError extends Error {
  constructor(code, message, status, data) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
    this.data = data || {};
  }
}

let stoppingListener = null;
// fn() runs when any request is answered 503 stopping: it reached SimpleAdmin while it stopped.
// It returns true when the page has taken over (the Stopped screen, or an editor held for its
// unsaved text): that request then never settles, so no view shows an error, a toast or a retry
// for it. Otherwise (the shell isn't up yet) the request fails with code "stopping".
export function onStopping(fn) {
  stoppingListener = fn;
}
const NEVER = () => new Promise(() => {});
function takenOverByStopping(status, code) {
  return status === 503 && code === "stopping" && stoppingListener !== null && stoppingListener() === true;
}

let sessionEndedListener = null;
// fn() runs when any request is answered 401 not_logged_in: the session has ended.
export function onSessionEnded(fn) {
  sessionEndedListener = fn;
}

// Typing that sends no request (the editor) tells the server at most once a minute, so a long
// edit keeps the login and the server alive.
let lastTypingPing = 0;
export function noteTyping() {
  const now = Date.now();
  if (now - lastTypingPing < 60_000) return;
  lastTypingPing = now;
  request("POST", "/api/keepalive").catch(() => {});
}

let activityListener = null;
export function onActivity(fn) {
  activityListener = fn;
}

// Activity that isn't an HTTP request: typing in the terminal (the server counts it too).
export function noteActivity() {
  if (activityListener) activityListener();
}

// Paths that don't count as activity: the session probe needs no login.
const NOT_ACTIVITY = new Set(["/api/session", "/api/login"]);

export async function request(method, path, body, opts = {}) {
  const init = {
    signal: opts.signal,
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
  } catch (err) {
    if (err && err.name === "AbortError") throw new ApiError("aborted", "Stopped.", 0);
    throw new ApiError("network", "SimpleAdmin isn't answering.", 0);
  }
  let data = null;
  if (res.status !== 204) {
    let text;
    try {
      text = await res.text();
    } catch (err) {
      if (err && err.name === "AbortError") throw new ApiError("aborted", "Stopped.", 0);
      throw new ApiError("network", "SimpleAdmin isn't answering.", 0);
    }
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
    if (res.status === 401 && code === "not_logged_in" && sessionEndedListener) sessionEndedListener();
    if (takenOverByStopping(res.status, code)) return NEVER();
    throw new ApiError(code, message, res.status, data);
  }
  if (activityListener && !NOT_ACTIVITY.has(path) && !/[?&]auto=1(?:&|$)/.test(path)) activityListener();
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
// The files endpoints (docs/api.md, "Files"). Paths are relative to FILE_ROOT ("" is the top).
const withQuery = (path, params) => `${path}?${new URLSearchParams(params)}`;

function parseError(status, text) {
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = null;
  }
  const code = (data && typeof data.error === "string" && data.error) || `http_${status}`;
  const message = (data && typeof data.message === "string" && data.message) || `The server answered ${status}.`;
  return new ApiError(code, message, status, data);
}

export const filesApi = {
  list: (path) => request("GET", withQuery("/api/files", { path })),
  mkdir: (path, name) => request("POST", "/api/files/mkdir", { path, name }),
  rename: (path, name) => request("POST", "/api/files/rename", { path, name }),
  remove: (path) => request("POST", "/api/files/delete", { path }),
  newFile: (path, name) => request("POST", "/api/files/new", { path, name }),
  move: (from, to, name) => request("POST", "/api/files/move", { from, to, name: name || null }),
  copy: (from, to, name) => request("POST", "/api/files/copy", { from, to, name: name || null }),
  info: (path) => request("GET", withQuery("/api/files/info", { path })),
  // q: a name (* and ? wildcards) or, with content, also text in files; signal stops it
  // id names the search, so cancelSearch(id) stops exactly that one on the server
  search: (path, q, content, signal, id = "") => request("GET", withQuery("/api/files/search", { path, q, content: content ? "1" : "0", id }), undefined, { signal }),
  cancelSearch: (id) => request("POST", "/api/files/search/cancel", { id }),
  chmod: (path, mode, recursive) => request("POST", "/api/files/chmod", { path, mode, recursive }),
  chown: (path, owner, group, recursive) => request("POST", "/api/files/chown", { path, owner, group, recursive }),
  text: (path) => request("GET", withQuery("/api/files/text", { path })),
  save: (path, text, expect) => request("POST", "/api/files/text", { path, text, expect }),
  downloadUrl: (path) => withQuery("/api/files/download", { path }),
  // Streams one File as the request body. XMLHttpRequest, because fetch can't report upload
  // progress. onProgress(fraction 0..1). Resolves on 201; rejects with ApiError otherwise.
  // Returns {promise, abort()}.
  upload(path, file, { overwrite = false, onProgress } = {}) {
    const xhr = new XMLHttpRequest();
    const params = { path, name: file.name };
    if (overwrite) params.overwrite = "1";
    const promise = new Promise((resolve, reject) => {
      xhr.open("POST", withQuery("/api/files/upload", params));
      xhr.setRequestHeader("X-SimpleAdmin", "1");
      xhr.setRequestHeader("Content-Type", "application/octet-stream");
      xhr.upload.addEventListener("progress", (event) => {
        if (onProgress && event.lengthComputable && event.total > 0) onProgress(event.loaded / event.total);
      });
      xhr.addEventListener("load", () => {
        if (xhr.status === 201) {
          if (activityListener) activityListener();
          resolve();
        } else {
          const err = parseError(xhr.status, xhr.responseText);
          if (!takenOverByStopping(err.status, err.code)) reject(err);
        }
      });
      xhr.addEventListener("error", () => reject(new ApiError("network", "SimpleAdmin isn't answering.", 0)));
      xhr.addEventListener("abort", () => reject(new ApiError("aborted", "The upload was stopped.", 0)));
      xhr.send(file);
    });
    return { promise, abort: () => xhr.abort() };
  },
};

export const processesApi = {
  // auto: the page's own refresh, which the server doesn't count as activity
  list: (auto = false) => request("GET", auto ? "/api/processes?auto=1" : "/api/processes"),
  end: (pid, start, force) => request("POST", "/api/processes/end", { pid, start, force }),
  start: (command) => request("POST", "/api/processes/start", { command }),
  ports: (auto = false) => request("GET", auto ? "/api/processes/ports?auto=1" : "/api/processes/ports"),
  info: (pid, start) => request("GET", `/api/processes/info?${new URLSearchParams({ pid: String(pid), start })}`),
};

export const updatesApi = {
  // auto: the page's own look again while a check runs, which the server doesn't count as activity
  status: (auto = false) => request("GET", auto ? "/api/updates?auto=1" : "/api/updates"),
  check: () => request("POST", "/api/updates/check", {}),
  history: () => request("GET", "/api/updates/history"),  // Windows only
  apps: () => request("GET", "/api/updates/apps"),  // Windows only
  // ids empty: all of that source's updates
  install: (source, ids) => request("POST", "/api/updates/install", { source, ids }),
  // the page following an install: not activity either
  job: (since) => request("GET", `/api/updates/job?auto=1&since=${encodeURIComponent(since)}`),
};

export const powerApi = {
  status: () => request("GET", "/api/power"),
  request: (action) => request("POST", "/api/power", { action }),
};

export const servicesApi = {
  list: () => request("GET", "/api/services"),
  info: (id) => request("GET", `/api/services/info?id=${encodeURIComponent(id)}`),
  scheduled: () => request("GET", "/api/services/scheduled"),
  action: (id, action) => request("POST", "/api/services/action", { id, action }),
};

export const logsApi = {
  // q: {source, since, until, levels, q, mode, case, exclude, unit, pid, user, limit, skip}; empty
  // values are left out.
  search: (q) => {
    const params = new URLSearchParams();
    for (const [k, v] of Object.entries(q)) if (v !== undefined && v !== null && v !== "") params.set(k, String(v));
    return request("GET", `/api/logs?${params}`);
  },
  // New entries that match q as they come (WS /ws/logs): onMessage gets each {type, …} frame,
  // onClose the close event when the socket ends without close() being called.
  follow: (q, onMessage, onClose) => {
    const params = new URLSearchParams();
    for (const [k, v] of Object.entries(q)) if (v !== undefined && v !== null && v !== "") params.set(k, String(v));
    const scheme = location.protocol === "https:" ? "wss:" : "ws:";
    const ws = new WebSocket(`${scheme}//${location.host}/ws/logs?${params}`);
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
      if (!closedByUs) onClose(event);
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
  },
  // The files in /var/log that can be searched with source=file.
  files: () => request("GET", "/api/logs/files"),
  // The same query, counted over its whole range (by time, level and source).
  summary: (q) => {
    const params = new URLSearchParams();
    for (const [k, v] of Object.entries(q)) {
      if (v !== undefined && v !== null && v !== "" && !["limit", "skip", "before"].includes(k)) params.set(k, String(v));
    }
    return request("GET", `/api/logs/summary?${params}`);
  },
};

export const securityApi = {
  // auto: the page's own look again while the updates check runs (not activity)
  checks: (auto = false) => request("GET", auto ? "/api/security?auto=1" : "/api/security"),
};

export const usersApi = {
  list: () => request("GET", "/api/users"),
  create: (body) => request("POST", "/api/users", body),
  groups: (name, add, remove) => request("POST", userPath(name, "groups"), { add, remove }),
  password: (name, password) => request("POST", userPath(name, "password"), { password }),
  lock: (name, locked, endSessions) => request("POST", userPath(name, "lock"), locked ? { locked, end_sessions: endSessions } : { locked }),
  remove: (name, keepHome) => request("POST", userPath(name, "delete"), { keep_home: keepHome }),
};
