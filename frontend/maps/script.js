const API_BASE = "http://127.0.0.1:8000";

if (new URLSearchParams(location.search).get("embedded") === "1") {
    document.getElementById("backToRides").hidden = true;
}

const CENTER = [12.9716, 77.5946];
const CELL_DEG = 0.005;

const map = L.map("map").setView(CENTER, 14);

L.tileLayer(
    "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    {
        attribution: "&copy; OpenStreetMap contributors"
    }
).addTo(map);


// Study area boundary

L.circle(CENTER, {
    radius: 3000,
    color: "#800000",
    fillOpacity: 0.02,
    dashArray: "6, 6",
    interactive: false
}).addTo(map);


// Map layers

const riskZones = L.layerGroup().addTo(map);
const routeLines = L.layerGroup().addTo(map);
const markers = L.layerGroup().addTo(map);


// UI elements

const locationInput = document.getElementById("location");
const destinationInput = document.getElementById("destination");
const timeInput = document.getElementById("time");
const preferenceInput = document.getElementById("preference");

const searchButton = document.getElementById("searchBtn");
const message = document.getElementById("message");

const riskStatus = document.getElementById("riskStatus");
const riskExplanation = document.getElementById("riskExplanation");
const routesContainer = document.getElementById("routes");


// Default travel time

const now = new Date();

const localTime = new Date(
    now.getTime() - now.getTimezoneOffset() * 60000
);

timeInput.value = localTime.toISOString().slice(0, 16);


// Risk and route colours

const riskColors = {
    low: "#2e7d32",
    medium: "#f9a825",
    high: "#c62828",
    unknown: "#808080"
};

const routeColors = {
    shortest: "#1565c0",
    lower_risk: "#2e7d32",
    balanced: "#8e24aa"
};

const routeNames = {
    shortest: "Shortest Route",
    lower_risk: "Lower Risk Route",
    balanced: "Balanced Route"
};


// Layer controls

document.getElementById("riskLayer")
    .addEventListener("change", function () {

        if (this.checked) {
            map.addLayer(riskZones);
        } else {
            map.removeLayer(riskZones);
        }
    });

document.getElementById("routeLayer")
    .addEventListener("change", function () {

        if (this.checked) {
            map.addLayer(routeLines);
        } else {
            map.removeLayer(routeLines);
        }
    });


// Select locations by clicking the map

let selectingOrigin = true;

map.on("click", function (event) {

    if (searchButton.disabled) return;

    const coordinates =
        `${event.latlng.lat.toFixed(6)}, ` +
        `${event.latlng.lng.toFixed(6)}`;

    if (selectingOrigin) {

        locationInput.value = coordinates;
        message.textContent =
            "Starting location selected. Now click the destination.";

    } else {

        destinationInput.value = coordinates;
        message.textContent =
            "Destination selected. Click Check Historical Risk and Routes.";
    }

    selectingOrigin = !selectingOrigin;
});


// API response handler

async function fetchJSON(url, options = {}) {

    const response = await fetch(url, options);
    const data = await response.json();

    if (!response.ok) {

        throw new Error(
            typeof data.detail === "string"
                ? data.detail
                : `Request failed (${response.status})`
        );
    }

    return data;
}


// Location search

async function findLocation(value) {

    const parts = value.split(",").map(p => p.trim());

    if (
        parts.length === 2 &&
        parts.every(p => p !== "" && Number.isFinite(Number(p)))
    ) {

        const lat = Number(parts[0]);
        const lon = Number(parts[1]);

        if (
            lat < -90 || lat > 90 ||
            lon < -180 || lon > 180
        ) {
            throw new Error("Invalid coordinates.");
        }

        return { lat, lon };
    }

    const query = new URLSearchParams({
        format: "json",
        limit: "1",
        countrycodes: "in",
        q: value + ", Bengaluru"
    });

    const results = await fetchJSON(
        `https://nominatim.openstreetmap.org/search?${query}`
    );

    if (!results.length) {
        throw new Error("Location not found: " + value);
    }

    return {
        lat: Number(results[0].lat),
        lon: Number(results[0].lon)
    };
}


// Study area validation

function validateLocation(location) {

    const distance = map.distance(
        CENTER,
        [location.lat, location.lon]
    );

    if (distance > 3000) {

        throw new Error(
            "Please select locations within the central " +
            "Bengaluru study area."
        );
    }
}


// Connect to Risk API

async function getRisk(location, time) {

    const params = new URLSearchParams({
        lat: location.lat,
        lon: location.lon,
        time: time
    });

    return fetchJSON(
        `${API_BASE}/risk/?${params}`
    );
}


// Display assessed risk zone

function drawRiskZone(location, result) {

    const lat = Math.floor(
        location.lat / CELL_DEG + 1e-9
    ) * CELL_DEG;

    const lon = Math.floor(
        location.lon / CELL_DEG + 1e-9
    ) * CELL_DEG;

    const color =
        riskColors[result.risk_level] || riskColors.unknown;

    L.rectangle(
        [
            [lat, lon],
            [lat + CELL_DEG, lon + CELL_DEG]
        ],
        {
            color: color,
            fillColor: color,
            fillOpacity: 0.25,
            weight: 2
        }
    )
    .bindPopup(
        `Historical risk: ${result.risk_level}`
    )
    .addTo(riskZones);
}


// Format risk scores

function formatRisk(score) {

    if (score === null || score === undefined) {
        return "Unknown";
    }

    return Number(score).toFixed(4) + " / 1";
}


// Display risk information

function displayRisk(originRisk, destinationRisk) {

    riskStatus.textContent =
        `Origin: ${originRisk.risk_level.toUpperCase()} | ` +
        `Destination: ${destinationRisk.risk_level.toUpperCase()}`;

    riskExplanation.textContent =
        `Origin score: ${formatRisk(originRisk.risk_score)}. ` +
        `Destination score: ${formatRisk(destinationRisk.risk_score)}. ` +
        `Origin coverage: ${originRisk.coverage}. ` +
        `Destination coverage: ${destinationRisk.coverage}. ` +
        originRisk.limitations;
}


// Connect to Routing API

async function getRoutes(origin, destination, time) {

    return fetchJSON(`${API_BASE}/routing/`, {

        method: "POST",

        headers: {
            "Content-Type": "application/json"
        },

        body: JSON.stringify({
            origin: origin,
            destination: destination,
            time: time,
            preference: preferenceInput.value
        })
    });
}


// Display actual routes

function displayRoutes(result) {

    routesContainer.replaceChildren();
    routeLines.clearLayers();

    const drawnRoutes = [];

    result.routes.forEach(route => {

        const color = routeColors[route.route_type];

        const coordinates = route.geometry.map(point => [
            point.lat,
            point.lon
        ]);

        const line = L.polyline(coordinates, {
            color: color,
            weight: 5,
            opacity: 0.8
        }).addTo(routeLines);

        line.bindPopup(
            routeNames[route.route_type]
        );

        drawnRoutes.push(line);

        const card = document.createElement("div");
        card.className = "route-card";
        card.style.borderLeft = `5px solid ${color}`;

        const heading = document.createElement("h3");
        heading.textContent = routeNames[route.route_type];

        const distance = document.createElement("p");
        distance.textContent =
            `Distance: ${route.distance_km.toFixed(3)} km`;

        const risk = document.createElement("p");
        risk.textContent =
            `Historical risk score: ${formatRisk(route.risk_score)}`;

        const button = document.createElement("button");
        button.textContent = "View Route";

        button.addEventListener("click", function () {

            if (!map.hasLayer(routeLines)) {
                map.addLayer(routeLines);
                document.getElementById("routeLayer").checked = true;
            }

            line.bringToFront();
            map.fitBounds(line.getBounds(), {
                padding: [30, 30]
            });
            line.openPopup();
        });

        card.append(heading, distance, risk, button);
        routesContainer.appendChild(card);
    });

    if (drawnRoutes.length) {

        map.fitBounds(
            L.featureGroup(drawnRoutes).getBounds(),
            { padding: [30, 30] }
        );
    }

    const warning = document.createElement("p");
    warning.textContent = result.limitations;
    routesContainer.appendChild(warning);
}


// Main search button

searchButton.addEventListener("click", async function () {

    const originValue = locationInput.value.trim();
    const destinationValue = destinationInput.value.trim();

    if (!originValue || !destinationValue || !timeInput.value) {

        message.textContent =
            "Please enter both locations and travel time.";

        return;
    }

    searchButton.disabled = true;

    markers.clearLayers();
    riskZones.clearLayers();
    routeLines.clearLayers();

    riskStatus.textContent = "Loading historical risk...";
    riskExplanation.textContent = "";
    routesContainer.textContent = "Calculating routes...";
    message.textContent = "Processing request...";

    try {

        const time = new Date(timeInput.value).toISOString();

        const origin = await findLocation(originValue);
        validateLocation(origin);

        // Avoid rapid consecutive geocoding requests
        await new Promise(resolve => setTimeout(resolve, 1100));

        const destination = await findLocation(destinationValue);
        validateLocation(destination);

        L.marker([origin.lat, origin.lon])
            .bindPopup("Starting Location")
            .addTo(markers);

        L.marker([destination.lat, destination.lon])
            .bindPopup("Destination")
            .addTo(markers);

        map.fitBounds([
            [origin.lat, origin.lon],
            [destination.lat, destination.lon]
        ], { padding: [30, 30] });

        const [originRisk, destinationRisk] = await Promise.all([
            getRisk(origin, time),
            getRisk(destination, time)
        ]);

        displayRisk(originRisk, destinationRisk);

        drawRiskZone(origin, originRisk);
        drawRiskZone(destination, destinationRisk);

        const result = await getRoutes(
            origin,
            destination,
            time
        );

        displayRoutes(result);

        message.textContent =
            "Historical risk assessment and routes loaded successfully.";

    } catch (error) {

        message.textContent = error.message;

        if (riskStatus.textContent === "Loading historical risk...") {
            riskStatus.textContent = "Risk assessment unavailable.";
        }

        routesContainer.textContent =
            "Route recommendations could not be loaded.";

    } finally {

        searchButton.disabled = false;
    }
});

console.log("SafeHer live safety map loaded.");

const allRiskZones = L.layerGroup().addTo(map);

async function loadAllRiskZones() {

    try {

        const result = await fetchJSON(
            `${API_BASE}/risk/zones`
        );

        allRiskZones.clearLayers();

        result.zones.forEach(zone => {

            const color =
                riskColors[zone.risk_level] ||
                riskColors.unknown;

            L.rectangle(
                [
                    [zone.cell_lat, zone.cell_lon],
                    [
                        zone.cell_lat + zone.cell_size,
                        zone.cell_lon + zone.cell_size
                    ]
                ],
                {
                    color: color,
                    fillColor: color,
                    fillOpacity: 0.25,
                    weight: 1
                }
            )
            .bindPopup(
                `Historical risk: ${zone.risk_level}<br>` +
                `Score: ${formatRisk(zone.risk_score)}`
            )
            .addTo(allRiskZones);
        });

        console.log(
            "Risk zones loaded:",
            result.total_zones
        );

    } catch (error) {

        console.error("Risk zones failed:", error);
        message.textContent =
            "Unable to load historical risk zones.";
    }
}

document.getElementById("riskLayer")
    .addEventListener("change", function () {

        if (this.checked) {
            map.addLayer(allRiskZones);
        } else {
            map.removeLayer(allRiskZones);
        }
    });

loadAllRiskZones();