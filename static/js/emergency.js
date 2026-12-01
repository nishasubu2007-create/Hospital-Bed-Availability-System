/**
 * Real-Time Hospital Bed & ICU Availability System
 * Emergency Matching Logic - Form submit, match ranking, bed reservations, & live route maps
 */

document.addEventListener('DOMContentLoaded', () => {
    const emergencyForm = document.getElementById('emergencyMatchForm');
    const resultsContainer = document.getElementById('matchResults');
    const loadingSpinner = document.getElementById('matchLoading');

    // Quick location helper
    window.setAccidentLoc = function(city) {
        const input = document.getElementById('accidentLocation') || document.getElementById('emergencyLocation');
        if (input) input.value = city;
    };

    // Live GPS Location Detector on Emergency Page
    const useGpsBtn = document.getElementById('useGpsBtnEmergency');
    const gpsStatus = document.getElementById('gpsStatusEmergency');
    if (useGpsBtn) {
        useGpsBtn.addEventListener('click', () => {
            if ('geolocation' in navigator) {
                if (gpsStatus) gpsStatus.innerHTML = '<span style="color: var(--cyan-primary);"><i class="fa-solid fa-spinner fa-spin"></i> Fetching live GPS location...</span>';
                navigator.geolocation.getCurrentPosition(
                    (pos) => {
                        const lat = pos.coords.latitude;
                        const lng = pos.coords.longitude;
                        const locInput = document.getElementById('accidentLocation');
                        if (locInput) locInput.value = `${lat.toFixed(4)}, ${lng.toFixed(4)}`;
                        if (gpsStatus) gpsStatus.innerHTML = `<span style="color: #10b981; font-weight: 600;"><i class="fa-solid fa-circle-check"></i> Live GPS Acquired (${lat.toFixed(3)}, ${lng.toFixed(3)})</span>`;
                        // Auto submit form to match nearest hospitals!
                        if (emergencyForm) {
                            const pName = document.getElementById('patientName');
                            const pPhone = document.getElementById('patientPhone');
                            if (!pName.value) pName.value = 'Emergency Patient';
                            if (!pPhone.value) pPhone.value = '+91 98765 43210';
                            emergencyForm.dispatchEvent(new Event('submit'));
                        }
                    },
                    (err) => {
                        console.warn('[GPS Error]', err);
                        if (gpsStatus) gpsStatus.innerHTML = '<span style="color: #ef4444;"><i class="fa-solid fa-triangle-exclamation"></i> GPS permission denied. Type city manually.</span>';
                    },
                    { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 }
                );
            } else {
                alert('Geolocation is not supported by your browser.');
            }
        });
    }

    if (emergencyForm) {
        emergencyForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            let patientName = document.getElementById('patientName') ? document.getElementById('patientName').value.trim() : '';
            let patientPhone = document.getElementById('patientPhone') ? document.getElementById('patientPhone').value.trim() : '';
            const locationInput = document.getElementById('accidentLocation') || document.getElementById('emergencyLocation');
            const location = locationInput ? locationInput.value.trim() : 'Chennai';
            const emergency_level = document.getElementById('emergencyLevel').value;
            const required_resource = document.getElementById('requiredResource').value;
            
            const icuCheck = document.getElementById('requireICU') || document.getElementById('icuRequired');
            const ventCheck = document.getElementById('requireVentilator') || document.getElementById('ventilatorRequired');
            const icu_required = icuCheck ? icuCheck.checked : false;
            const ventilator_required = ventCheck ? ventCheck.checked : false;

            if (!location) {
                alert('Please enter your Accident / Patient Location before proceeding.');
                return;
            }

            if (!patientName) {
                patientName = 'Emergency Patient';
                const pElem = document.getElementById('patientName');
                if (pElem) pElem.value = patientName;
            }
            if (!patientPhone) {
                patientPhone = '+91 98765 43210';
                const pElem = document.getElementById('patientPhone');
                if (pElem) pElem.value = patientPhone;
            }

            // Show Loading UI
            if (loadingSpinner) loadingSpinner.style.display = 'block';
            if (resultsContainer) resultsContainer.innerHTML = '';

            try {
                const response = await fetch('/api/emergency-match', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        patient_name: patientName,
                        patient_phone: patientPhone,
                        location: location,
                        emergency_level: emergency_level,
                        required_resource: required_resource,
                        icu_required: icu_required,
                        ventilator_required: ventilator_required
                    })
                });

                const data = await response.json();

                if (loadingSpinner) loadingSpinner.style.display = 'none';

                if (data.status === 'success' && data.results && data.results.length > 0) {
                    renderEmergencyResults(data.results, data.is_patient_logged_in, emergency_level, required_resource, patientName, patientPhone, location);
                } else {
                    resultsContainer.innerHTML = `
                        <div class="alert alert-warning" style="text-align: center; padding: 24px;">
                            <i class="fa-solid fa-triangle-exclamation" style="font-size: 1.8rem; margin-bottom: 8px;"></i><br>
                            No matching hospitals found for location "<strong>${location}</strong>". Try searching for Coimbatore, Chennai, Bangalore, Puducherry, or Hyderabad.
                        </div>
                    `;
                }

            } catch (error) {
                console.error('[Emergency] Error calling matching API:', error);
                if (loadingSpinner) loadingSpinner.style.display = 'none';
                resultsContainer.innerHTML = `
                    <div class="alert alert-danger">
                        Failed to calculate matching algorithm. Please check your connection and try again.
                    </div>
                `;
            }
        });
    }

    function renderEmergencyResults(results, isPatientLoggedIn, emergencyLevel, requiredResource, patientName, patientPhone, location) {
        let html = `
            <div style="background: #d1fae5; border: 1px solid var(--border-green); padding: 14px 20px; border-radius: var(--radius-sm); margin-bottom: 20px; color: var(--emerald-dark); font-size: 0.95rem; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;">
                <div>
                    👤 <strong>Patient:</strong> <span style="color: var(--emerald-dark); font-weight: 700;">${patientName}</span> (${patientPhone}) &bull; Location: <strong>${location}</strong>
                </div>
                <span class="badge badge-available"><span class="badge-dot"></span> Real-Time Matching Active</span>
            </div>
            <h3 style="margin-bottom: 20px; color: var(--emerald-dark);"><i class="fa-solid fa-square-poll-vertical"></i> Nearest Ranked Hospitals (${results.length} Evaluated)</h3>
        `;

        results.forEach((item, index) => {
            const h = item.hospital;
            const isBest = index === 0 || item.is_best_match;
            const score = item.match_score;
            const distance = item.distance_km;

            let badgeClass = 'badge-available';
            if (h.status === 'Limited') badgeClass = 'badge-limited';
            if (h.status === 'Full') badgeClass = 'badge-full';

            const checksHtml = (item.checks || []).map(chk => {
                const isFail = chk.startsWith('✗') || chk.startsWith('⚠');
                return `<li class="check-item ${isFail ? 'fail' : 'pass'}">${chk}</li>`;
            }).join('');

            // Escape strings for inline onclick
            const safeHospitalName = h.name.replace(/'/g, "\\'");
            const safePatientName = patientName.replace(/'/g, "\\'");
            const safeLocation = location.replace(/'/g, "\\'");

            html += `
                <div class="match-card ${isBest ? 'best-match' : ''}" id="match-card-${h.id}">
                    ${isBest ? '<div class="best-match-tag">★ TOP RECOMMENDATION</div>' : ''}
                    
                    <div class="match-header">
                        <div>
                            <a href="/hospital/${h.id}?origin=${encodeURIComponent(location)}&patient_name=${encodeURIComponent(patientName)}&patient_phone=${encodeURIComponent(patientPhone)}" style="color: inherit; text-decoration: none;">
                                <div class="hospital-name">${h.name}</div>
                            </a>
                            <div class="hospital-location">
                                <span><i class="fa-solid fa-location-dot" style="color: var(--emerald-primary);"></i> ${h.location} (${distance} km away from ${location})</span>
                                <span class="badge ${badgeClass}" style="margin-left: 10px;" id="badge-match-${h.id}">${h.status}</span>
                            </div>
                        </div>
                        <div class="match-score-badge">
                            ${score}% Match
                        </div>
                    </div>

                    <p style="font-size: 0.88rem; color: var(--text-muted); margin-bottom: 12px;">
                        ${h.address}
                    </p>

                    <ul class="check-list">
                        ${checksHtml}
                    </ul>

                    <div class="resource-pill-grid" style="margin-top: 16px;">
                        <div class="resource-pill">
                            <div class="resource-label">Available ICU</div>
                            <div class="resource-count" id="count-icu-${h.id}" style="color: #10b981;">${h.available_icu} / ${h.total_icu}</div>
                        </div>
                        <div class="resource-pill">
                            <div class="resource-label">Ventilators</div>
                            <div class="resource-count" id="count-vent-${h.id}" style="color: #d97706;">${h.available_ventilators} / ${h.total_ventilators}</div>
                        </div>
                        <div class="resource-pill">
                            <div class="resource-label">Emergency Beds</div>
                            <div class="resource-count" id="count-emerg-${h.id}" style="color: #ef4444;">${h.available_emergency} / ${h.total_emergency}</div>
                        </div>
                        <div class="resource-pill">
                            <div class="resource-label">General Beds</div>
                            <div class="resource-count" id="count-beds-${h.id}">${h.available_beds} / ${h.total_beds}</div>
                        </div>
                    </div>

                    <div id="reserve-msg-${h.id}" style="margin-top: 12px;"></div>

                    <div style="display: flex; gap: 10px; margin-top: 16px; flex-wrap: wrap;">
                        <button id="book-btn-${h.id}" onclick="reserveBed(${h.id}, '${safeHospitalName}', '${emergencyLevel}', '${requiredResource}', '${safePatientName}', '${patientPhone}', '${safeLocation}')" class="btn btn-primary" style="flex: 1.5; font-weight: 700;">
                            🚨 Reserve Bed & Admit (${patientName})
                        </button>
                        <a href="/hospital/${h.id}?origin=${encodeURIComponent(location)}&patient_name=${encodeURIComponent(patientName)}&patient_phone=${encodeURIComponent(patientPhone)}#routeMapSection" class="btn btn-secondary" style="flex: 1; text-align: center;">
                            <i class="fa-solid fa-route"></i> 🗺️ Live Route Map
                        </a>
                        <a href="tel:${h.contact}" class="btn btn-secondary" style="padding: 10px 14px;">
                            <i class="fa-solid fa-phone"></i> Call
                        </a>
                    </div>
                </div>
            `;
        });

        resultsContainer.innerHTML = html;
        resultsContainer.scrollIntoView({ behavior: 'smooth' });
    }

    // Global reservation handler
    window.reserveBed = async function(hospitalId, hospitalName, emergencyLevel, requiredResource, patientName, patientPhone, patientLocation) {
        const msgBox = document.getElementById(`reserve-msg-${hospitalId}`);
        const bookBtn = document.getElementById(`book-btn-${hospitalId}`);
        
        if (!patientName || patientName.trim() === '') {
            patientName = prompt('Enter Patient Full Name for Admission:', 'Ramesh Kumar');
            if (!patientName) return;
        }

        if (!patientPhone || patientPhone.trim() === '') {
            patientPhone = prompt('Enter Patient Emergency Contact Phone:', '+91 98765 43210');
            if (!patientPhone) return;
        }

        if (bookBtn) {
            bookBtn.disabled = true;
            bookBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Reserving Bed...';
        }

        if (msgBox) msgBox.innerHTML = '<div style="color: var(--emerald-primary);"><i class="fa-solid fa-spinner fa-spin"></i> Submitting admission reservation to ' + hospitalName + '...</div>';

        try {
            const response = await fetch('/api/reserve-bed', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    hospital_id: hospitalId,
                    patient_name: patientName,
                    patient_phone: patientPhone,
                    emergency_level: emergencyLevel,
                    required_resource: requiredResource,
                    location: patientLocation || 'Chennai'
                })
            });

            const data = await response.json();

            if (response.ok && (data.status === 'success' || data.status === 'Approved')) {
                // Update on-card resource counts
                if (data.updated_hospital) {
                    const uh = data.updated_hospital;
                    const icuElem = document.getElementById(`count-icu-${hospitalId}`);
                    const ventElem = document.getElementById(`count-vent-${hospitalId}`);
                    const emergElem = document.getElementById(`count-emerg-${hospitalId}`);
                    const bedsElem = document.getElementById(`count-beds-${hospitalId}`);
                    if (icuElem) icuElem.textContent = `${uh.available_icu} / ${uh.total_icu}`;
                    if (ventElem) ventElem.textContent = `${uh.available_ventilators} / ${uh.total_ventilators}`;
                    if (emergElem) emergElem.textContent = `${uh.available_emergency} / ${uh.total_emergency}`;
                    if (bedsElem) bedsElem.textContent = `${uh.available_beds} / ${uh.total_beds}`;
                }

                if (msgBox) {
                    msgBox.innerHTML = `
                        <div style="background: #d1fae5; border: 2px solid #059669; border-radius: 8px; padding: 14px; color: #064e3b; margin-top: 8px;">
                            <div style="font-weight: 700; font-size: 1.05rem; margin-bottom: 4px;">
                                <i class="fa-solid fa-circle-check" style="color: #059669;"></i> Bed Reserved! Request #${data.request_id} (Approved)
                            </div>
                            <p style="margin: 0 0 8px 0; font-size: 0.9rem;">
                                Emergency bed successfully locked for <strong>${patientName}</strong> at <strong>${hospitalName}</strong>.
                            </p>
                            <div style="display: flex; gap: 8px; flex-wrap: wrap;">
                                <a href="/hospital/${hospitalId}#routeMapSection" class="btn btn-primary" style="padding: 6px 12px; font-size: 0.85rem;">
                                    🗺️ View Live Route & GPS Navigation
                                </a>
                                <a href="/patient-dashboard" class="btn btn-secondary" style="padding: 6px 12px; font-size: 0.85rem;">
                                    👤 Open Patient Portal
                                </a>
                            </div>
                        </div>
                    `;
                }

                if (bookBtn) {
                    bookBtn.disabled = false;
                    bookBtn.className = 'btn btn-secondary';
                    bookBtn.innerHTML = '<i class="fa-solid fa-check"></i> Reserved';
                }

            } else {
                if (msgBox) {
                    msgBox.innerHTML = `<div class="alert alert-danger" style="margin-bottom: 0; padding: 10px;">${data.message || 'Error reserving bed.'}</div>`;
                }
                if (bookBtn) {
                    bookBtn.disabled = false;
                    bookBtn.innerHTML = '🚨 Try Again';
                }
            }

        } catch (err) {
            console.error('[Reserve] Error:', err);
            if (msgBox) {
                msgBox.innerHTML = '<div class="alert alert-danger" style="margin-bottom: 0; padding: 10px;">Network error while reserving bed.</div>';
            }
            if (bookBtn) {
                bookBtn.disabled = false;
                bookBtn.innerHTML = '🚨 Try Again';
            }
        }
    };
});
