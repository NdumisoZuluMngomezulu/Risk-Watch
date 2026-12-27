const API = import.meta.VITE_API_URL;

const headers = () => ({
    "Content-Type": "application/json",
    "X-API-KEY": localStorage.getItem("analystKey") || "dev-key",
});

export const getPublic = () => fetch(`${API}/events/public`).then(r = r.json());