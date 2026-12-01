/**
 * Real-Time Hospital Bed & ICU Availability System
 * Live Patient Location Map Tracker & Navigation Handler
 */

let trackerMap = null;
let patientMarker = null;
let hospitalMarker = null;
let ambulanceMarker = null;
let routePolyline = null;
let animationFrameId = null;

// Create Modal DOM dynamically if not exists
function ensureMapModalExists() {
    if (document.getElementById('mapTrackerModal')) return;

    const modalHtml = `
        <div id="mapTrackerModal" class="map-modal-overlay" style="display:none;">
            <div class="map-modal-content">
                <div class="map-modal-header">
                    <div class="map-modal-title">
                        <i class="fa-solid fa-truck-medical"></i> Live Patient Route & Navigation Tracker
                    </div>
                    <button type="button" class="map-modal-close" onclick="closeMapTrackerModal()">&times;</button>
                </div>
                
                <div class="map-modal-body">
                    <!-- Telemetry Header Banner -->
                    <div id="mapTelemetryBanner" class="map-telemetry-banner">
                        <div class="telemetry-item">
                            <div class="telemetry-label">Patient</div>
                            <div id="mapPatientName" class="telemetry-value">Loading...</div>
                        </div>
                        <div class="telemetry-item">
                            <div class="telemetry-label">Destination Hospital</div>
                            <div id="mapHospitalName" class="telemetry-value">Loading...</div>
                        </div>
                        <div class="telemetry-item">
                            <div class="telemetry-label">Distance</div>
                            <div id="mapDistance" class="telemetry-value">-- km</div>
                        </div>
                        <div class="telemetry-item">
                            <div class="telemetry-label">Estimated Travel Time</div>
                            <div id="mapETA" class="telemetry-value">-- mins</div>
                        </div>
                    </div>

                    <!-- Interactive Map View -->
                    <div id="mapContainer" style="height: 420px; width: 100%; border-radius: 12px; margin-top: 16px; border: 2px solid #a7f3d0;"></div>

                    <!-- Actions Footer -->
                    <div class="map-modal-actions">
                        <a id="googleMapsBtn" href="#" target="_blank" class="btn btn-primary" style="flex: 1; padding: 12px 20px; font-weight: 700;">
                            <i class="fa-solid fa-map-location-dot"></i> Open in Google Maps Turn-by-Turn Navigation
                        </a>
                        <button type="button" class="btn btn-secondary" onclick="closeMapTrackerModal()">
                            Close Tracker
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `;

    document.body.insertAdjacentHTML('beforeend', modalHtml);
}

// Global function to open tracking modal by request ID or raw telemetry coordinates
window.openMapTrackerModal = async function(requestIdOrObj) {
    ensureMapModalExists();

    const modal = document.getElementById('mapTrackerModal');
    modal.style.display = 'flex';

    let telemetry = null;

    if (typeof requestIdOrObj === 'object') {
        telemetry = requestIdOrObj;
    } else {
        try {
            const res = await fetch(`/api/request-tracking/${requestIdOrObj}`);
            const json = await res.json();
            if (json.status === 'success') {
                telemetry = json.data;
            }
        } catch (err) {
            console.error('[MapTracker] Failed to load tracking data:', err);
        }
    }

    if (!telemetry) {
        alert('Unable to load live location tracking data for this patient request.');
        closeMapTrackerModal();
        return;
    }

    // Populate Telemetry Information
    document.getElementById('mapPatientName').textContent = telemetry.patient_name || 'Emergency Patient';
    document.getElementById('mapHospitalName').textContent = telemetry.hospital_name || 'Hospital';
    document.getElementById('mapDistance').textContent = `${telemetry.distance_km || 0} km`;
    document.getElementById('mapETA').textContent = `${telemetry.eta_minutes || 10} mins`;

    const gmapsUrl = telemetry.google_maps_url || 
        `https://www.google.com/maps/dir/?api=1&origin=${telemetry.patient_lat},${telemetry.patient_lng}&destination=${telemetry.hospital_lat},${telemetry.hospital_lng}&travelmode=driving`;
    
    document.getElementById('googleMapsBtn').setAttribute('href', gmapsUrl);

    // Initialize or Reset Leaflet Map
    setTimeout(() => {
        initLeafletMap(
            [telemetry.patient_lat || 13.0827, telemetry.patient_lng || 80.2707],
            [telemetry.hospital_lat || 13.0827, telemetry.hospital_lng || 80.2707],
            telemetry.patient_name,
            telemetry.hospital_name
        );
    }, 150);
};

window.closeMapTrackerModal = function() {
    const modal = document.getElementById('mapTrackerModal');
    if (modal) modal.style.display = 'none';
    if (animationFrameId) cancelAnimationFrame(animationFrameId);
};

function initLeafletMap(pCoords, hCoords, patientName, hospitalName) {
    if (typeof L === 'undefined') {
        console.error('Leaflet JS is not loaded.');
        return;
    }

    if (trackerMap) {
        trackerMap.remove();
        trackerMap = null;
    }

    // Center map between patient & hospital
    const midLat = (pCoords[0] + hCoords[0]) / 2;
    const midLng = (pCoords[1] + hCoords[1]) / 2;

    trackerMap = L.map('mapContainer').setView([midLat, midLng], 12);

    // Add clean OpenStreetMap tile layer
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '&copy; OpenStreetMap contributors'
    }).addTo(trackerMap);

    // Patient Icon (Red Emergency Pulse)
    const patientIcon = L.divIcon({
        className: 'custom-map-icon patient-icon',
        html: '<div class="pulse-ring"></div><i class="fa-solid fa-person-dots-from-line"></i>',
        iconSize: [36, 36],
        iconAnchor: [18, 18]
    });

    // Hospital Icon (Green Cross)
    const hospitalIcon = L.divIcon({
        className: 'custom-map-icon hospital-icon',
        html: '<i class="fa-solid fa-hospital"></i>',
        iconSize: [40, 40],
        iconAnchor: [20, 20]
    });

    // Moving Ambulance Icon
    const ambulanceIcon = L.divIcon({
        className: 'custom-map-icon ambulance-icon',
        html: '<i class="fa-solid fa-truck-medical"></i>',
        iconSize: [34, 34],
        iconAnchor: [17, 17]
    });

    // Add Patient Marker
    patientMarker = L.marker(pCoords, { icon: patientIcon })
        .addTo(trackerMap)
        .bindPopup(`<b>Patient Location</b><br>${patientName}`);

    // Add Hospital Marker
    hospitalMarker = L.marker(hCoords, { icon: hospitalIcon })
        .addTo(trackerMap)
        .bindPopup(`<b>Destination Hospital</b><br>${hospitalName}`);

    // Draw Polyline Route
    const latlngs = [pCoords, hCoords];
    routePolyline = L.polyline(latlngs, {
        color: '#059669',
        weight: 5,
        opacity: 0.85,
        dashArray: '8, 8'
    }).addTo(trackerMap);

    // Fit map bounds to show full route
    const bounds = L.latLngBounds([pCoords, hCoords]);
    trackerMap.fitBounds(bounds, { padding: [50, 50] });

    // Animated Ambulance moving along route
    ambulanceMarker = L.marker(pCoords, { icon: ambulanceIcon }).addTo(trackerMap);

    let progress = 0;
    function animateAmbulance() {
        progress += 0.003;
        if (progress > 1) progress = 0;

        const currentLat = pCoords[0] + (hCoords[0] - pCoords[0]) * progress;
        const currentLng = pCoords[1] + (hCoords[1] - pCoords[1]) * progress;

        ambulanceMarker.setLatLng([currentLat, currentLng]);
        animationFrameId = requestAnimationFrame(animateAmbulance);
    }

    if (animationFrameId) cancelAnimationFrame(animationFrameId);
    animateAmbulance();
}
