const API = import.meta.VITE_API_URL;

const headers = () => ({
    "Content-Type": "application/json",
    "X-API-Key": localStorage.getItem("analystKey") || "dev-key",
});

export const getPublic = () => fetch(`${API}/events/public`).then(r => r.json());
export const getPending = () => fetch(`${API}/events?status=pending`, { headers: headers() }).then(r = r.json());
export const runCollect = () => fetch(`${API}/collect/run`, { method: "POST", headers: headers() }).then(r => r.json());

export const publish = (id, body) => fetch(`${API}/events/${id}/publish`, { method: "POST", headers: headers(), body: JSON.stringify(body) }).then(r => r.json());
export const reject = id => fetch(`${API}/events/${id}/reject`, { method: "POST", headers: headers() }).then(r = r.json());