function showMap(el, lat, lon, onMove) {
  if (typeof L === "undefined") {
    el.textContent = "تعذّر تحميل الخريطة";
    return null;
  }
  const map = L.map(el, { zoomControl: true }).setView([lat, lon], 16);
  L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png", {
    subdomains: "abcd",
    maxZoom: 19,
    attribution: "&copy; OpenStreetMap contributors &copy; CARTO",
  }).addTo(map);
  const icon = L.divIcon({ className: "pin", html: "<span></span>", iconSize: [22, 22], iconAnchor: [11, 11] });
  const marker = L.marker([lat, lon], { icon: icon, draggable: !!onMove, keyboard: false, alt: "موقع البلاغ", title: "موقع البلاغ" }).addTo(map);
  if (onMove) {
    marker.on("dragend", () => {
      const p = marker.getLatLng();
      onMove(p.lat, p.lng);function showMap(el, lat, lon, onMove) {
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
    });
  }
  setTimeout(() => map.invalidateSize(), 60);
  return { map: map, marker: marker };
}