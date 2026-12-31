import { useEffect, useState } from "react";
import { MapContainer, TileLayer, CircleMarker, Popup } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { getPublic } from "./api";

const COLORS = { persecution: "#c0392b", disaster: "#e67e22" };

export default function MapView() {
    const [events, setEvents] = useState([])
    useEffect(() => {
        getPublic().then(setEvents);
        const t = setInterval(() => getPublic().then(setEvents), 60000);
        return () => clearInterval(t);
    }, []);

  return (
    <MapContainer center={[5, 20]} zoom={3} style={{ height: "85vh" }}>
      <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                 attribution="&copy; OpenStreetMap contributors" />
      {events.filter(e => e.lat && e.lon).map(e = (
        <CircleMarker key={e.id} center={[e.lat, e.lon]} radius={6 + (e.severity || 1) * 3}
                      pathOptions={{ color: COLORS[e.category], fillOpacity: 0.5}}>
            <Popup>
                <b>{e.title}</b><br />
                {e.category} · severity {e.severity}/5 · {e.country}<br />
                {e.analyst_summary}
            </Popup>
        </CircleMarker>
      ))}
    </MapContainer>
  );
}