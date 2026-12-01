/**
 * Real-Time Hospital Bed & ICU Availability System
 * Admin Panel Logic - Resource updates, real-time synchronization & patient discharge
 */

document.addEventListener('DOMContentLoaded', () => {
    const updateForms = document.querySelectorAll('.admin-update-form');

    updateForms.forEach(form => {
        form.addEventListener('submit', async (e) => {
            e.preventDefault();

            const hospitalId = form.dataset.hospitalId;
            const beds = form.querySelector('[name="available_beds"]').value;
            const icu = form.querySelector('[name="available_icu"]').value;
            const ventilators = form.querySelector('[name="available_ventilators"]').value;
            const emergency = form.querySelector('[name="available_emergency"]').value;
            const statusMessage = document.getElementById(`status-msg-${hospitalId}`);

            if (statusMessage) {
                statusMessage.innerHTML = '<span style="color: var(--emerald-primary);"><i class="fa-solid fa-spinner fa-spin"></i> Updating database...</span>';
            }

            try {
                const response = await fetch('/api/admin/update-resource', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        hospital_id: hospitalId,
                        available_beds: beds,
                        available_icu: icu,
                        available_ventilators: ventilators,
                        available_emergency: emergency
                    })
                });

                const data = await response.json();

                if (data.status === 'success') {
                    if (statusMessage) {
                        statusMessage.innerHTML = '<span style="color: #059669; font-weight: 600;">✓ Updated Just now!</span>';
                        setTimeout(() => {
                            statusMessage.innerHTML = '';
                        }, 4000);
                    }

                    // Update local badge UI if available on page
                    const badgeElem = document.getElementById(`badge-hospital-${hospitalId}`);
                    const timeElem = document.getElementById(`time-hospital-${hospitalId}`);
                    
                    if (badgeElem && data.hospital) {
                        badgeElem.textContent = data.hospital.status;
                        badgeElem.className = `badge badge-${data.hospital.status.toLowerCase()}`;
                    }

                    if (timeElem) {
                        timeElem.textContent = 'Just now';
                    }

                } else {
                    if (statusMessage) {
                        statusMessage.innerHTML = `<span style="color: #ef4444;">✗ Error: ${data.message}</span>`;
                    }
                }

            } catch (err) {
                console.error('[Admin] Resource update failed:', err);
                if (statusMessage) {
                    statusMessage.innerHTML = '<span style="color: #ef4444;">✗ Network error occurred.</span>';
                }
            }
        });
    });

    // Patient Discharge & Bed Release Handler
    window.dischargePatient = async function(requestId) {
        if (!confirm(`Confirm patient discharge for Request #${requestId}? This will release the bed and increment available hospital bed capacity.`)) {
            return;
        }

        try {
            const response = await fetch(`/api/admin/discharge/${requestId}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });

            const data = await response.json();
            if (response.ok && data.status === 'success') {
                alert(`✅ Patient #${requestId} discharged successfully. Hospital bed capacity has been restored!`);
                window.location.reload();
            } else {
                alert(`Error: ${data.message || 'Failed to discharge patient.'}`);
            }
        } catch (err) {
            console.error('[Admin] Discharge error:', err);
            alert('Failed to connect to server.');
        }
    };
});
