function showMap(el, lat, lon, onMove) {
  if (typeof L === "undefined") {
    el.textContent = "تعذّر تحميل الخريطة";
    return null;
  }
  const map = L.map(el, { zoomControl: true }).setView([lat, lon], 16);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: "&copy; OpenStreetMap contributors",
  }).addTo(map);
  const icon = L.divIcon({ className: "pin", html: "<span></span>", iconSize: [22, 22], iconAnchor: [11, 11] });
  const marker = L.marker([lat, lon], { icon: icon, draggable: !!onMove, keyboard: false, alt: "موقع البلاغ", title: "موقع البلاغ" }).addTo(map);
  if (onMove) {
    marker.on("dragend", () => {
      const p = marker.getLatLng();
      onMove(p.lat, p.lng);
    });
  }
  setTimeout(() => map.invalidateSize(), 60);
  return { map: map, marker: marker };
}

function addNearby(m, c) {
  if (!m || typeof L === "undefined") return;
  const nb = c.nearby || {};
  if (m.layer) m.layer.clearLayers(); else m.layer = L.layerGroup().addTo(m.map);
  const pts = [[c.latitude, c.longitude]];
  [["hospital", "مستشفى", "#FF9E94"], ["police", "مركز أمني", "#8EC5F5"], ["fire_station", "دفاع مدني", "#F2C14E"]].forEach(([k, label, color]) => {
    const f = nb[k];
    if (!f) return;
    L.circleMarker([f.lat, f.lon], { radius: 8, color: "#fff", weight: 2, fillColor: color, fillOpacity: 1 })
      .addTo(m.layer).bindTooltip(label + ": " + f.name, { permanent: true, direction: "top" });
    pts.push([f.lat, f.lon]);
  });
  if (pts.length > 1) m.map.fitBounds(pts, { padding: [30, 30], maxZoom: 16 });
  else m.map.setView(pts[0], 16);
}