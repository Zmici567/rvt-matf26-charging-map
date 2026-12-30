// The page doesn't know where the API is: it comes from the address, ?api=http://...
const API_URL = new URLSearchParams(location.search).get("api");
const SERBIA_CENTER = [44.0165, 21.0059];

const status = document.querySelector("#status");

// The map of Serbia, with OpenStreetMap tiles. The markers go into one group, so they are easy to clear.
const map = L.map("map").setView(SERBIA_CENTER, 7);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: "&copy; OpenStreetMap contributors",
}).addTo(map);

const markers = L.markerClusterGroup({
  showCoverageOnHover: false,
  spiderfyOnMaxZoom: true,
  disableClusteringAtZoom: 16,
  maxClusterRadius: 50,
}).addTo(map);

// Legenda za boje markera
const legend = L.control({ position: "bottomright" });

legend.onAdd = function () {
  const div = L.DomUtil.create("div", "map-legend");

  div.innerHTML = `
    <strong>Verifikacija punjača</strong><br>
    <span class="legend-dot" style="background-color: #28a745;"></span>
    Verifikovan<br>
    <span class="legend-dot" style="background-color: #2878d0;"></span>
    Nije verifikovan / N/A
  `;

  return div;
};

legend.addTo(map);

// The popup for one charger: naziv, adresa, grad i poštanski broj, broj priključaka, verifikovan, ID.
// "N/A" when a value is missing. textContent, not innerHTML: the text comes from OCM.
const popupFor = (charger) => {
  const town = charger.townRaw?.trim() || charger.town;
  const verified = charger.isRecentlyVerified === undefined ? "N/A" : charger.isRecentlyVerified ? "Da" : "Ne";

  const rows = [
    ["Naziv", charger.title],
    ["Adresa", charger.addressLine1],
    ["Grad i poštanski broj", `${town ?? "N/A"}, ${charger.postcode ?? "N/A"}`],
    ["Broj priključaka", charger.numberOfPoints],
    ["Verifikovan", verified],
    ["ID", charger.chargerId],
  ];

  const popup = document.createElement("div");
  for (const [label, value] of rows) {
    const line = document.createElement("div");
    const name = document.createElement("strong");
    name.textContent = `${label}: `;
    line.append(name, String(value ?? "N/A"));
    popup.append(line);
  }
  return popup;
};

// One marker per charger, the map zoomed to them, and "Prikazano N punjača" in the status line.
const showChargers = (data) => {
  markers.clearLayers();
  const points = [];

  for (const charger of data.chargers) {
    // A charger without coordinates can't be put on the map.
    if (charger.latitude === undefined || charger.longitude === undefined) {
      continue;
    }
    const point = [charger.latitude, charger.longitude];
    
    const markerColor = charger.isRecentlyVerified === true ? "#28a745" : "#2878d0";

const icon = L.divIcon({
  className: "charger-marker",
  html: `
    <svg width="32" height="42" viewBox="0 0 32 42" xmlns="http://www.w3.org/2000/svg">
      <path
        d="M16 1C7.7 1 1 7.7 1 16c0 10 15 25 15 25s15-15 15-25C31 7.7 24.3 1 16 1Z"
        fill="${markerColor}"
        stroke="white"
        stroke-width="2"
      />
      <circle cx="16" cy="16" r="5" fill="white"/>
    </svg>
  `,
  iconSize: [32, 42],
  iconAnchor: [16, 42],
  popupAnchor: [0, -40],
});

L.marker(point, { icon })
  .bindPopup(popupFor(charger))
  .addTo(markers);

    points.push(point);
  }

  if (points.length > 0) {
    map.fitBounds(points, { maxZoom: 15 });
  }
  status.textContent = `Prikazano ${points.length} punjača`;
};

const loadChargers = async (town) => {
  status.textContent = "Učitavanje...";

  const params = town.trim() ? new URLSearchParams({ town: town.trim() }) : "";
  const response = await fetch(`${API_URL}/chargers${params ? `?${params}` : ""}`);
  const data = await response.json();

  // 400 (no town) comes back as JSON with a message, not as an exception.
  if (!response.ok) {
    throw new Error(data.message ?? `HTTP ${response.status}`);
  }

  showChargers(data);
};

document.querySelector("#search").addEventListener("submit", (event) => {
  event.preventDefault();
  loadChargers(document.querySelector("#town").value).catch((error) => {
    status.textContent = `Greška: ${error.message}. Detalji su u konzoli browsera.`;
  });
});

// With an API address, search right away for the town already in the field (Beograd), as in lesson 07.
if (API_URL) {
  document.querySelector("#search").requestSubmit();
} else {
  status.textContent = "Dodaj ?api=<URL iz npm run url> na kraj adrese stranice.";
}
