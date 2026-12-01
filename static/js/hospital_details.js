/**
 * Real-Time Hospital Bed & ICU Availability System
 * Pan-India Live GPS & City-to-Hospital Route Navigation Script
 */

document.addEventListener('DOMContentLoaded', () => {
    // Hospital meta data embedded from template
    const hospData = window.HOSPITAL_DATA || {};
    const hospLat = parseFloat(hospData.latitude) || 13.0827;
    const hospLng = parseFloat(hospData.longitude) || 80.2707;
    const hospName = hospData.name || 'Hospital';
    const hospAddress = hospData.address || '';
    const hospContact = hospData.contact || '';
    const hospId = hospData.id;

    // Check URL parameters for origin / patient info
    const urlParams = new URLSearchParams(window.location.search);
    const initialOriginParam = urlParams.get('origin') || window.INITIAL_ORIGIN || '';
    const initialPatientName = urlParams.get('patient_name') || window.INITIAL_PATIENT_NAME || '';
    const initialPatientPhone = urlParams.get('patient_phone') || window.INITIAL_PATIENT_PHONE || '';

    // State
    let userLat = null;
    let userLng = null;
    let userLocationName = initialOriginParam || 'Detecting Location...';
    let map = null;
    let userMarker = null;
    let hospitalMarker = null;
    let routeLine = null;

    // Elements
    const mapElement = document.getElementById('hospitalRouteMap');
    const distElement = document.getElementById('liveDistanceText');
    const etaElement = document.getElementById('liveEtaText');
    const userLocBadge = document.getElementById('userLocationBadge');
    const gmapsBtn = document.getElementById('openGoogleMapsBtn');
    const detectGpsBtn = document.getElementById('detectGpsBtn');
    const originInput = document.getElementById('originLocationInput');
    const originUpdateBtn = document.getElementById('originUpdateBtn');
    const bookingForm = document.getElementById('directBookingForm');
    const bookingSuccessBox = document.getElementById('bookingSuccessNotification');
    const bookingMsgBox = document.getElementById('bookingErrorMsg');

    // Pre-populate patient name & phone if in URL
    if (initialPatientName) {
        const nameInput = document.getElementById('bookPatientName');
        if (nameInput && (!nameInput.value || nameInput.value === '')) nameInput.value = initialPatientName;
    }
    if (initialPatientPhone) {
        const phoneInput = document.getElementById('bookPatientPhone');
        if (phoneInput && (!phoneInput.value || phoneInput.value === '')) phoneInput.value = initialPatientPhone;
    }

    // Initialize Map
    if (mapElement && typeof L !== 'undefined') {
        initMap();
    }

    function initMap() {
        // Initial center on Hospital
        map = L.map('hospitalRouteMap', {
            zoomControl: true,
            scrollWheelZoom: true
        }).setView([hospLat, hospLng], 12);

        // OpenStreetMap Carto / Standard Tile Layer
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '&copy; OpenStreetMap contributors',
            maxZoom: 19
        }).addTo(map);

        // Hospital Custom Red Pin Icon
        const hospitalIcon = L.divIcon({
            className: 'custom-hospital-pin',
            html: `
                <div style="
                    background: #dc2626;
                    color: #ffffff;
                    width: 38px;
                    height: 38px;
                    border-radius: 50% 50% 50% 0;
                    transform: rotate(-45deg);
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    border: 3px solid #ffffff;
                    box-shadow: 0 4px 14px rgba(220, 38, 38, 0.5);
                ">
                    <i class="fa-solid fa-hospital" style="transform: rotate(45deg); font-size: 16px;"></i>
                </div>
            `,
            iconSize: [38, 38],
            iconAnchor: [19, 38],
            popupAnchor: [0, -38]
        });

        hospitalMarker = L.marker([hospLat, hospLng], { icon: hospitalIcon }).addTo(map);
        hospitalMarker.bindPopup(`
            <div style="font-family: inherit; padding: 4px;">
                <strong style="color: #064e3b; font-size: 1.05rem;">${hospName}</strong>
                <p style="margin: 4px 0; font-size: 0.85rem; color: #4b5563;">${hospAddress}</p>
                <div style="margin-top: 6px; font-weight: 700; color: #059669; font-size: 0.85rem;">
                    📞 <a href="tel:${hospContact}">${hospContact}</a>
                </div>
            </div>
        `).openPopup();

        // If an initial origin was passed (e.g. "trichy" or any place), resolve and display it!
        if (initialOriginParam && initialOriginParam.trim() !== '') {
            geocodeAndSetOrigin(initialOriginParam);
        } else {
            // Otherwise attempt device GPS
            requestLiveUserLocation();
        }
    }

    // Geocode any place string in India
    async function geocodeAndSetOrigin(placeQuery) {
        if (!placeQuery || !placeQuery.trim()) return;

        if (originInput) originInput.value = placeQuery;
        if (userLocBadge) userLocBadge.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Locating "${placeQuery}" in India...`;

        try {
            const res = await fetch(`/api/geocode?q=${encodeURIComponent(placeQuery)}`);
            const data = await res.json();

            if (res.ok && data.status === 'success') {
                userLat = data.latitude;
                userLng = data.longitude;
                userLocationName = placeQuery;
                updateRouteOnMap(userLat, userLng, `Starting Point: ${placeQuery}`);
            } else {
                // Fallback to client-side OSM query
                clientGeocodeOSM(placeQuery);
            }
        } catch (err) {
            clientGeocodeOSM(placeQuery);
        }
    }

    // Fallback Client-side OSM Geocoding
    async function clientGeocodeOSM(placeQuery) {
        try {
            const resp = await fetch(`https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(placeQuery + ', India')}&format=json&limit=1`);
            const data = await resp.json();
            if (data && data.length > 0) {
                userLat = parseFloat(data[0].lat);
                userLng = parseFloat(data[0].lon);
                userLocationName = placeQuery;
                updateRouteOnMap(userLat, userLng, `Starting Point: ${placeQuery}`);
            } else {
                useFallbackLocation();
            }
        } catch (e) {
            useFallbackLocation();
        }
    }

    // Live Device GPS Geolocation
    function requestLiveUserLocation() {
        if (userLocBadge) userLocBadge.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Requesting Device GPS...';

        if ('geolocation' in navigator) {
            navigator.geolocation.getCurrentPosition(
                (pos) => {
                    userLat = pos.coords.latitude;
                    userLng = pos.coords.longitude;
                    userLocationName = 'Your Live GPS Location';
                    if (originInput) originInput.value = 'Live Device GPS';
                    updateRouteOnMap(userLat, userLng, userLocationName);
                },
                (err) => {
                    console.warn('[Map] GPS not available or denied. Defaulting to hospital city location.', err);
                    if (initialOriginParam) {
                        geocodeAndSetOrigin(initialOriginParam);
                    } else {
                        geocodeAndSetOrigin(hospData.location || 'Trichy');
                    }
                },
                { enableHighAccuracy: true, timeout: 8000, maximumAge: 60000 }
            );
        } else {
            geocodeAndSetOrigin(hospData.location || 'Trichy');
        }
    }

    function useFallbackLocation() {
        userLat = hospLat + 0.025;
        userLng = hospLng + 0.025;
        userLocationName = hospData.location ? `${hospData.location} City Area` : 'Trichy';
        updateRouteOnMap(userLat, userLng, userLocationName);
    }

    function calculateHaversineDistance(lat1, lon1, lat2, lon2) {
        const R = 6371.0;
        const dLat = (lat2 - lat1) * Math.PI / 180;
        const dLon = (lon2 - lon1) * Math.PI / 180;
        const a = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
                  Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
                  Math.sin(dLon / 2) * Math.sin(dLon / 2);
        const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
        return parseFloat((R * c).toFixed(1));
    }

    function updateRouteOnMap(pLat, pLng, locLabel) {
        if (!map) return;

        // 1. User Pulsing Marker Icon
        const userIcon = L.divIcon({
            className: 'custom-user-gps-pin',
            html: `
                <div style="position: relative;">
                    <div style="
                        width: 24px;
                        height: 24px;
                        background: #059669;
                        border: 3px solid #ffffff;
                        border-radius: 50%;
                        box-shadow: 0 0 14px rgba(5, 150, 105, 0.9);
                    "></div>
                    <div style="
                        position: absolute;
                        top: -7px;
                        left: -7px;
                        width: 38px;
                        height: 38px;
                        border-radius: 50%;
                        border: 2px solid #10b981;
                        opacity: 0.8;
                        animation: pulseGps 1.8s infinite ease-out;
                    "></div>
                </div>
            `,
            iconSize: [24, 24],
            iconAnchor: [12, 12]
        });

        if (userMarker) {
            userMarker.setLatLng([pLat, pLng]);
        } else {
            userMarker = L.marker([pLat, pLng], { icon: userIcon }).addTo(map);
        }

        userMarker.bindPopup(`
            <div style="padding: 4px; font-family: inherit;">
                <strong style="color: #059669;">📍 ${locLabel}</strong>
                <p style="margin: 4px 0 0 0; font-size: 0.82rem; color: #4b5563;">Coordinates: ${pLat.toFixed(4)}, ${pLng.toFixed(4)}</p>
                <div style="margin-top: 4px; font-size: 0.78rem; color: #047857; font-weight: 600;">Direct route calculated to ${hospName}</div>
            </div>
        `);

        // 2. Draw Polyline Route
        if (routeLine) {
            map.removeLayer(routeLine);
        }

        routeLine = L.polyline([[pLat, pLng], [hospLat, hospLng]], {
            color: '#059669',
            weight: 5,
            opacity: 0.85,
            dashArray: '10, 10',
            lineJoin: 'round'
        }).addTo(map);

        // Fit map bounds around both markers
        const bounds = L.latLngBounds([[pLat, pLng], [hospLat, hospLng]]);
        map.fitBounds(bounds, { padding: [60, 60], maxZoom: 15 });

        // Calculate Distance & ETA
        const distanceKm = calculateHaversineDistance(pLat, pLng, hospLat, hospLng);
        const etaMinutes = Math.max(2, Math.round((distanceKm / 40.0) * 60) + 3);

        if (distElement) distElement.textContent = `${distanceKm} km`;
        if (etaElement) etaElement.textContent = `~${etaMinutes} mins (Emergency Speed)`;
        if (userLocBadge) userLocBadge.innerHTML = `<i class="fa-solid fa-location-crosshairs" style="color: #059669;"></i> ${locLabel} (${pLat.toFixed(3)}, ${pLng.toFixed(3)}) &bull; Route: <strong>${distanceKm} km</strong>`;

        // Update Google Maps direct turn-by-turn navigation button link
        if (gmapsBtn) {
            gmapsBtn.href = `https://www.google.com/maps/dir/?api=1&origin=${pLat},${pLng}&destination=${hospLat},${hospLng}&travelmode=driving`;
            gmapsBtn.style.display = 'inline-flex';
        }

        // Pre-fill location in direct booking form
        const locInput = document.getElementById('bookPatientLocation');
        if (locInput) {
            locInput.value = userLocationName.replace('Your Live GPS Location', hospData.location || 'Current Location');
        }
    }

    // Set Origin via quick buttons or search
    window.setOriginLocation = function(placeName) {
        geocodeAndSetOrigin(placeName);
    };

    if (originUpdateBtn && originInput) {
        originUpdateBtn.addEventListener('click', (e) => {
            e.preventDefault();
            const val = originInput.value.trim();
            if (val) {
                geocodeAndSetOrigin(val);
            }
        });

        originInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                const val = originInput.value.trim();
                if (val) {
                    geocodeAndSetOrigin(val);
                }
            }
        });
    }

    // Detect GPS button listener
    if (detectGpsBtn) {
        detectGpsBtn.addEventListener('click', (e) => {
            e.preventDefault();
            requestLiveUserLocation();
        });
    }

    // Direct Bed Booking Submission Form
    if (bookingForm) {
        bookingForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            let patientName = document.getElementById('bookPatientName').value.trim();
            let patientPhone = document.getElementById('bookPatientPhone').value.trim();
            const bedType = document.getElementById('bookBedType').value;
            const emergencyLevel = document.getElementById('bookEmergencyLevel').value;
            const patientLocation = document.getElementById('bookPatientLocation').value.trim() || userLocationName;
            const bookSubmitBtn = document.getElementById('bookSubmitBtn');

            if (!patientName) {
                patientName = 'Emergency Patient';
                document.getElementById('bookPatientName').value = patientName;
            }
            if (!patientPhone) {
                patientPhone = '+91 98765 43210';
                document.getElementById('bookPatientPhone').value = patientPhone;
            }

            if (bookSubmitBtn) {
                bookSubmitBtn.disabled = true;
                bookSubmitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Confirming Bed Reservation...';
            }

            if (bookingMsgBox) bookingMsgBox.style.display = 'none';

            try {
                const response = await fetch('/api/reserve-bed', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        hospital_id: hospId,
                        patient_name: patientName,
                        patient_phone: patientPhone,
                        required_resource: bedType,
                        emergency_level: emergencyLevel,
                        location: patientLocation,
                        patient_lat: userLat,
                        patient_lng: userLng
                    })
                });

                const data = await response.json();

                if (response.ok && (data.status === 'success' || data.status === 'Approved')) {
                    // Update on-page capacity breakdown live!
                    if (data.updated_hospital) {
                        updateOnPageHospitalCounts(data.updated_hospital);
                    }

                    // Show success notification card
                    if (bookingSuccessBox) {
                        bookingSuccessBox.style.display = 'block';
                        bookingSuccessBox.innerHTML = `
                            <div style="background: #d1fae5; border: 2px solid #059669; border-radius: 12px; padding: 20px; color: #064e3b; margin-top: 16px;">
                                <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 10px;">
                                    <i class="fa-solid fa-circle-check" style="font-size: 1.8rem; color: #059669;"></i>
                                    <div>
                                        <h4 style="margin: 0; color: #064e3b; font-size: 1.2rem;">Bed Reservation Confirmed!</h4>
                                        <div style="font-size: 0.9rem; color: #047857;">Admission Request <strong>#${data.request_id}</strong> &bull; Status: <strong>APPROVED</strong></div>
                                    </div>
                                </div>
                                <p style="font-size: 0.95rem; margin-bottom: 12px;">
                                    A <strong>${bedType.toUpperCase()}</strong> bed has been reserved for <strong>${patientName}</strong> at <strong>${hospName}</strong>. The hospital's live available capacity has been updated.
                                </p>
                                <div style="display: flex; gap: 10px; flex-wrap: wrap;">
                                    <a href="/patient-dashboard" class="btn btn-primary" style="padding: 8px 16px; font-size: 0.9rem;">
                                        <i class="fa-solid fa-user"></i> View in Patient Portal
                                    </a>
                                    <a href="${gmapsBtn ? gmapsBtn.href : '#'}" target="_blank" class="btn btn-secondary" style="padding: 8px 16px; font-size: 0.9rem;">
                                        <i class="fa-solid fa-diamond-turn-right"></i> Start GPS Navigation
                                    </a>
                                </div>
                            </div>
                        `;
                        bookingSuccessBox.scrollIntoView({ behavior: 'smooth' });
                    }

                    // Reset button
                    if (bookSubmitBtn) {
                        bookSubmitBtn.disabled = false;
                        bookSubmitBtn.innerHTML = '<i class="fa-solid fa-check"></i> Bed Reserved Successfully!';
                        setTimeout(() => {
                            bookSubmitBtn.innerHTML = '<i class="fa-solid fa-bed-pulse"></i> Book Another Bed / Add Patient';
                        }, 5000);
                    }

                } else {
                    if (bookingMsgBox) {
                        bookingMsgBox.style.display = 'block';
                        bookingMsgBox.innerHTML = `<div class="alert alert-danger">${data.message || 'Failed to reserve bed.'}</div>`;
                    }
                    if (bookSubmitBtn) {
                        bookSubmitBtn.disabled = false;
                        bookSubmitBtn.innerHTML = '🚨 Confirm Bed Reservation';
                    }
                }

            } catch (err) {
                console.error('[Booking] Error:', err);
                if (bookingMsgBox) {
                    bookingMsgBox.style.display = 'block';
                    bookingMsgBox.innerHTML = '<div class="alert alert-danger">Network error connecting to hospital database.</div>';
                }
                if (bookSubmitBtn) {
                    bookSubmitBtn.disabled = false;
                    bookSubmitBtn.innerHTML = '🚨 Confirm Bed Reservation';
                }
            }
        });
    }

    // Updates live bed breakdown numbers and progress bars on the page
    function updateOnPageHospitalCounts(h) {
        const generalCountElem = document.getElementById('count-available-beds');
        const icuCountElem = document.getElementById('count-available-icu');
        const ventCountElem = document.getElementById('count-available-ventilators');
        const emergCountElem = document.getElementById('count-available-emergency');

        if (generalCountElem) generalCountElem.textContent = `${h.available_beds} / ${h.total_beds} Available`;
        if (icuCountElem) icuCountElem.textContent = `${h.available_icu} / ${h.total_icu} Available`;
        if (ventCountElem) ventCountElem.textContent = `${h.available_ventilators} / ${h.total_ventilators} Available`;
        if (emergCountElem) emergCountElem.textContent = `${h.available_emergency} / ${h.total_emergency} Available`;

        // Update progress bars
        const bedBar = document.getElementById('bar-available-beds');
        const icuBar = document.getElementById('bar-available-icu');
        const ventBar = document.getElementById('bar-available-ventilators');
        const emergBar = document.getElementById('bar-available-emergency');

        if (bedBar && h.total_beds > 0) bedBar.style.width = `${Math.round((h.available_beds / h.total_beds) * 100)}%`;
        if (icuBar && h.total_icu > 0) icuBar.style.width = `${Math.round((h.available_icu / h.total_icu) * 100)}%`;
        if (ventBar && h.total_ventilators > 0) ventBar.style.width = `${Math.round((h.available_ventilators / h.total_ventilators) * 100)}%`;
        if (emergBar && h.total_emergency > 0) emergBar.style.width = `${Math.round((h.available_emergency / h.total_emergency) * 100)}%`;

        // Update status badge
        const badgeElem = document.getElementById('hospitalStatusBadge');
        if (badgeElem && h.status) {
            badgeElem.className = `badge badge-${h.status.toLowerCase()}`;
            badgeElem.innerHTML = `<span class="badge-dot"></span> ${h.status}`;
        }
    }
});
