/**
 * Real-Time Hospital Bed & ICU Availability System
 * Dashboard Logic - Handles homepage emergency matching, bed reservations, and live filtering
 */

document.addEventListener('DOMContentLoaded', () => {
    console.log('[Dashboard] Initialized real-time update listeners.');

    // Element references
    const searchInput = document.getElementById('dashboardSearch');
    const tableRows = document.querySelectorAll('#hospitalTableBody tr');
    const homeForm = document.getElementById('homeEmergencyForm');
    const homeResultsContainer = document.getElementById('homeMatchResults');
    const homeLoading = document.getElementById('homeMatchLoading');

    // Live search filter for dashboard table
    if (searchInput) {
        searchInput.addEventListener('input', (e) => {
            const query = e.target.value.toLowerCase().trim();

            tableRows.forEach(row => {
                const text = row.textContent.toLowerCase();
                if (text.includes(query)) {
                    row.style.display = '';
                } else {
                    row.style.display = 'none';
                }
            });
        });
    }

    // Live GPS Button on Homepage
    const gpsHomeBtn = document.getElementById('useGpsHomeBtn');
    const homeLocInput = document.getElementById('homeLocation');
    if (gpsHomeBtn && homeLocInput) {
        gpsHomeBtn.addEventListener('click', () => {
            if ('geolocation' in navigator) {
                gpsHomeBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Getting GPS...';
                navigator.geolocation.getCurrentPosition(
                    (pos) => {
                        const lat = pos.coords.latitude;
                        const lng = pos.coords.longitude;
                        homeLocInput.value = `${lat.toFixed(4)}, ${lng.toFixed(4)}`;
                        gpsHomeBtn.innerHTML = '<i class="fa-solid fa-check"></i> GPS Set';
                        // Auto submit homepage match form
                        if (homeForm) {
                            const pName = document.getElementById('homePatientName');
                            const pPhone = document.getElementById('homePatientPhone');
                            if (!pName.value) pName.value = 'Emergency Patient';
                            if (!pPhone.value) pPhone.value = '+91 98765 43210';
                            homeForm.dispatchEvent(new Event('submit'));
                        }
                    },
                    (err) => {
                        alert('GPS permission denied. Please enter location manually.');
                        gpsHomeBtn.innerHTML = '<i class="fa-solid fa-crosshairs"></i> 📍 Use Live GPS';
                    },
                    { enableHighAccuracy: true, timeout: 8000 }
                );
            } else {
                alert('Geolocation is not supported by your browser.');
            }
        });
    }

    // Homepage Emergency Intake & Match Submission
    if (homeForm) {
        homeForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            let patientName = document.getElementById('homePatientName').value.trim();
            let patientPhone = document.getElementById('homePatientPhone').value.trim();
            const location = document.getElementById('homeLocation').value.trim();
            const emergencyLevel = document.getElementById('homeEmergencyLevel').value;
            const requiredResource = document.getElementById('homeRequiredResource').value;

            if (!location) {
                alert('Please enter your Current City / Location!');
                return;
            }

            // Auto-fill default patient details if left blank for instant search
            if (!patientName) {
                patientName = 'Emergency Patient';
                document.getElementById('homePatientName').value = patientName;
            }
            if (!patientPhone) {
                patientPhone = '+91 98765 43210';
                document.getElementById('homePatientPhone').value = patientPhone;
            }

            homeLoading.style.display = 'block';
            homeResultsContainer.innerHTML = '';

            try {
                const response = await fetch('/api/emergency-match', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        patient_name: patientName,
                        patient_phone: patientPhone,
                        location: location,
                        emergency_level: emergencyLevel,
                        required_resource: requiredResource
                    })
                });

                const data = await response.json();
                homeLoading.style.display = 'none';

                if (response.ok && data.results && data.results.length > 0) {
                    renderHomeMatchResults(data.results, patientName, patientPhone, emergencyLevel, requiredResource, location);
                } else {
                    homeResultsContainer.innerHTML = `
                        <div class="alert alert-warning" style="text-align: center;">
                            <i class="fa-solid fa-triangle-exclamation"></i> No hospital resources found matching location "${location}". Try another city.
                        </div>
                    `;
                }
            } catch (err) {
                console.error('[Dashboard] Match error:', err);
                homeLoading.style.display = 'none';
                homeResultsContainer.innerHTML = `
                    <div class="alert alert-danger">An error occurred while evaluating emergency hospital matching.</div>
                `;
            }
        });
    }

    // Render Matching Results on Homepage
    function renderHomeMatchResults(results, patientName, patientPhone, emergencyLevel, requiredResource, location) {
        let html = `
            <div style="margin-bottom: 16px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;">
                <h4 style="color: var(--text-main); margin: 0;">
                    <i class="fa-solid fa-square-poll-vertical" style="color: var(--cyan-primary);"></i> Top Recommended Hospitals Nearest to "${location}"
                </h4>
                <span style="font-size: 0.85rem; color: var(--cyan-primary); font-weight: 600;">
                    Patient: ${patientName} (${patientPhone})
                </span>
            </div>
            <div class="hospital-grid">
        `;

        results.slice(0, 3).forEach((item, index) => {
            const h = item.hospital;
            const isTop = index === 0;

            html += `
                <div class="hospital-card" style="${isTop ? 'border: 2px solid var(--cyan-primary); box-shadow: 0 0 20px rgba(0, 242, 254, 0.25);' : ''}">
                    <div>
                        <div class="hospital-card-header">
                            <div>
                                <a href="/hospital/${h.id}?origin=${encodeURIComponent(location)}&patient_name=${encodeURIComponent(patientName)}&patient_phone=${encodeURIComponent(patientPhone)}" style="color: inherit; text-decoration: none;">
                                    <div class="hospital-name">${h.name}</div>
                                </a>
                                <div class="hospital-location">
                                    <i class="fa-solid fa-location-dot" style="color: var(--emerald-primary);"></i> ${h.location}
                                    <span style="color: var(--emerald-primary); font-weight: 700; margin-left: 6px;">(${item.distance_km} km away from ${location})</span>
                                </div>
                            </div>
                            <div>
                                <span class="badge ${h.status === 'Available' ? 'badge-available' : 'badge-limited'}" style="font-size: 0.85rem;">
                                    ${item.match_score}% Match
                                </span>
                            </div>
                        </div>

                        <p style="font-size: 0.82rem; color: var(--text-muted); margin: 6px 0;">${h.address}</p>

                        <div class="resource-pill-grid">
                            <div class="resource-pill">
                                <div class="resource-label">General</div>
                                <div class="resource-count">${h.available_beds} / ${h.total_beds}</div>
                            </div>
                            <div class="resource-pill">
                                <div class="resource-label">ICU Beds</div>
                                <div class="resource-count" style="color: #10b981;">${h.available_icu} / ${h.total_icu}</div>
                            </div>
                            <div class="resource-pill">
                                <div class="resource-label">Ventilators</div>
                                <div class="resource-count" style="color: #f59e0b;">${h.available_ventilators} / ${h.total_ventilators}</div>
                            </div>
                            <div class="resource-pill">
                                <div class="resource-label">Emergency</div>
                                <div class="resource-count" style="color: #ef4444;">${h.available_emergency} / ${h.total_emergency}</div>
                            </div>
                        </div>
                    </div>

                    <div style="margin-top: 16px; display: flex; gap: 8px; flex-wrap: wrap;">
                        <button type="button" class="btn btn-primary" style="flex: 1.5; padding: 10px; font-weight: 700;" onclick="admitPatientFromHome(${h.id}, '${h.name.replace(/'/g, "\\'")}', '${patientName.replace(/'/g, "\\'")}', '${patientPhone.replace(/'/g, "\\'")}', '${emergencyLevel}', '${requiredResource}', '${location.replace(/'/g, "\\'")}')">
                            🚨 Admit Patient (${patientName})
                        </button>
                        <a href="/hospital/${h.id}?origin=${encodeURIComponent(location)}&patient_name=${encodeURIComponent(patientName)}&patient_phone=${encodeURIComponent(patientPhone)}#routeMapSection" class="btn btn-secondary" style="flex: 1; text-align: center; padding: 10px; font-size: 0.88rem;">
                            <i class="fa-solid fa-route"></i> 🗺️ Route Map
                        </a>
                    </div>
                </div>
            `;
        });

        html += `</div>`;
        homeResultsContainer.innerHTML = html;
    }

    // Direct Hospital Bed Reservation Handler
    window.admitPatientFromHome = async function(hospitalId, hospitalName, patientName, patientPhone, emergencyLevel, requiredResource, location) {
        if (!confirm(`Confirm admission for patient "${patientName}" at ${hospitalName}?`)) {
            return;
        }

        try {
            const res = await fetch('/api/reserve-bed', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    hospital_id: hospitalId,
                    patient_name: patientName,
                    patient_phone: patientPhone,
                    emergency_level: emergencyLevel,
                    required_resource: requiredResource,
                    location: location || 'Chennai'
                })
            });

            const data = await res.json();
            if (res.ok) {
                alert(`✅ ADMISSION CONFIRMED!\n\nPatient Name: ${patientName}\nHospital: ${hospitalName}\nRequest Status: ${data.status}\nRequest ID: #${data.request_id}\n\nThe hospital emergency desk has been notified.`);
                window.location.href = '/patient-dashboard';
            } else {
                alert(`Error reserving bed: ${data.message || 'Failed to request admission.'}`);
            }
        } catch (err) {
            console.error('[Dashboard] Bed reservation error:', err);
            alert('An error occurred while connecting to the hospital database.');
        }
    };
});
