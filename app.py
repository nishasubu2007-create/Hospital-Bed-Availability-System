import os
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
import database
from models.matching import match_emergency_resources, resolve_location_coordinates

app = Flask(__name__)
app.secret_key = 'hospital_realtime_emergency_secret_key_2026'

# Ensure database tables and seed data are initialized
database.init_db()

# ---------------------------------------------------------
# PAGE ROUTES
# ---------------------------------------------------------

@app.route('/')
def index():
    """Main Dashboard page displaying summary cards and real-time hospital bed availability."""
    hospitals = database.get_all_hospitals()
    stats = {
        'total_hospitals': len(hospitals),
        'total_avail_beds': sum(h['available_beds'] for h in hospitals),
        'total_avail_icu': sum(h['available_icu'] for h in hospitals),
        'total_avail_ventilators': sum(h['available_ventilators'] for h in hospitals),
        'total_avail_emergency': sum(h['available_emergency'] for h in hospitals)
    }
    return render_template('index.html', hospitals=hospitals, stats=stats)

@app.route('/hospitals')
def hospital_list():
    """Search and filter hospital list page with smart proximity fallback."""
    location_query = request.args.get('location', '').strip()
    bed_type = request.args.get('bed_type', 'all')
    status_filter = request.args.get('status', 'all')

    hospitals = database.search_hospitals(
        location=location_query,
        bed_type=bed_type,
        status_filter=status_filter
    )

    return render_template(
        'hospitals.html',
        hospitals=hospitals,
        current_location=location_query,
        current_bed_type=bed_type,
        current_status=status_filter
    )

@app.route('/hospital/<int:hospital_id>')
def hospital_detail(hospital_id):
    """Detailed view for a single hospital showing real-time resource breakdowns and live route map."""
    hospital = database.get_hospital_by_id(hospital_id)
    if not hospital:
        flash('Hospital not found.', 'danger')
        return redirect(url_for('hospital_list'))
    
    initial_origin = request.args.get('origin', '').strip()
    patient_name = request.args.get('patient_name', '').strip()
    patient_phone = request.args.get('patient_phone', '').strip()

    return render_template(
        'hospital_details.html',
        hospital=hospital,
        initial_origin=initial_origin,
        patient_name=patient_name,
        patient_phone=patient_phone
    )

@app.route('/api/geocode')
def api_geocode():
    """Geocodes any location string in India to lat, lon coordinates."""
    q = request.args.get('q', '').strip()
    if not q:
        return jsonify({'status': 'error', 'message': 'Location query required'}), 400
    coords = resolve_location_coordinates(q)
    return jsonify({
        'status': 'success',
        'query': q,
        'latitude': coords[0],
        'longitude': coords[1]
    })

@app.route('/emergency')
def emergency():
    """Emergency Resource Matching interface."""
    hospitals = database.get_all_hospitals()
    return render_template('emergency.html', hospitals=hospitals)

@app.route('/patient-dashboard')
def patient_dashboard():
    """Patient portal showing submitted emergency bed requests and current status."""
    if not session.get('logged_in'):
        flash('Please login or submit an emergency request to view patient dashboard.', 'warning')
        return redirect(url_for('login'))
        
    user_id = session.get('user_id')
    user = database.get_user_by_id(user_id) if user_id else None
    patient_requests = database.get_patient_requests(user_id) if user_id else database.get_all_emergency_requests()
    
    return render_template('patient_dashboard.html', user=user, requests=patient_requests)

@app.route('/admin')
def admin():
    """Admin portal to manage real-time hospital resource availability and view requests."""
    if not session.get('logged_in') or session.get('role') != 'admin':
        flash('Admin authorization required to access Admin Management Portal.', 'danger')
        return redirect(url_for('login'))
        
    hospitals = database.get_all_hospitals()
    all_requests = database.get_all_emergency_requests()
    return render_template('admin.html', hospitals=hospitals, requests=all_requests)

# ---------------------------------------------------------
# AUTHENTICATION ROUTES
# ---------------------------------------------------------

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handles User & Admin Login."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        
        user = database.authenticate_user(username, password)
        if user:
            session['logged_in'] = True
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['user'] = user['name']
            session['role'] = user['role']
            
            flash(f"Welcome back, {user['name']}!", 'success')
            if user['role'] == 'admin':
                return redirect(url_for('admin'))
            else:
                return redirect(url_for('patient_dashboard'))
        else:
            flash('Invalid username or password credentials.', 'danger')
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Handles Patient Registration."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        
        if not username or not password or not name or not phone:
            flash('Please fill in all required fields.', 'danger')
            return render_template('register.html')
            
        new_user = database.register_user(username, password, name, phone, email, role='patient')
        if new_user:
            session['logged_in'] = True
            session['user_id'] = new_user['id']
            session['username'] = new_user['username']
            session['user'] = new_user['name']
            session['role'] = new_user['role']
            
            flash('Registration successful! Welcome to MedAvail.', 'success')
            return redirect(url_for('patient_dashboard'))
        else:
            flash('Username already exists. Please choose another username.', 'danger')
            
    return render_template('register.html')

@app.route('/logout')
def logout():
    """Clears session data and logs out user."""
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('index'))

# ---------------------------------------------------------
# REST API ENDPOINTS
# ---------------------------------------------------------

@app.route('/api/stats')
def api_stats():
    """API endpoint returning live hospital capacity stats."""
    hospitals = database.get_all_hospitals()
    return jsonify({
        'total_hospitals': len(hospitals),
        'total_avail_beds': sum(h['available_beds'] for h in hospitals),
        'total_avail_icu': sum(h['available_icu'] for h in hospitals),
        'total_avail_ventilators': sum(h['available_ventilators'] for h in hospitals),
        'total_avail_emergency': sum(h['available_emergency'] for h in hospitals)
    })

@app.route('/api/hospitals')
def api_hospitals():
    """API returning list of hospitals in JSON format."""
    hospitals = database.get_all_hospitals()
    return jsonify(hospitals)

@app.route('/api/emergency-match', methods=['POST'])
def api_emergency_match():
    """API executing Emergency Resource Matching Algorithm."""
    data = request.json or {}
    patient_location = data.get('location', 'Chennai')
    emergency_level = data.get('emergency_level', 'Critical')
    required_resource = data.get('required_resource', 'icu')
    icu_required = data.get('require_icu', True)
    ventilator_required = data.get('require_ventilator', False)

    hospitals = database.get_all_hospitals()
    matched_results = match_emergency_resources(
        hospitals=hospitals,
        patient_location=patient_location,
        required_resource=required_resource,
        icu_required=icu_required,
        ventilator_required=ventilator_required,
        emergency_level=emergency_level
    )
    
    return jsonify({
        'status': 'success',
        'total_matched': len(matched_results),
        'results': matched_results,
        'is_patient_logged_in': session.get('logged_in') and session.get('role') == 'patient'
    })

@app.route('/api/reserve-bed', methods=['POST'])
def api_reserve_bed():
    """API endpoint allowing patients (including guests) to request an emergency bed reservation & decrement hospital bed count"""
    data = request.json or {}
    hospital_id = data.get('hospital_id')
    emergency_level = data.get('emergency_level', 'Critical')
    required_resource = data.get('required_resource', 'ICU')
    patient_location = data.get('location', '').strip() or 'Chennai'
    patient_lat = data.get('patient_lat')
    patient_lng = data.get('patient_lng')
    
    hospital = database.get_hospital_by_id(hospital_id)
    if not hospital:
        return jsonify({'status': 'error', 'message': 'Hospital not found.'}), 404
        
    patient_name = data.get('patient_name', '').strip() or 'Emergency Patient'
    patient_phone = data.get('patient_phone', '').strip() or '+91 98765 43210'

    # Auto-login guest users so emergency bed reservations work seamlessly without blocking!
    if not session.get('logged_in'):
        user_id = None
        session['logged_in'] = True
        session['user'] = patient_name
        session['username'] = patient_name.lower().replace(' ', '_')
        session['role'] = 'patient'
    else:
        user_id = session.get('user_id')

    # 1. Create emergency reservation request with coordinates
    req_id = database.create_emergency_request(
        user_id=user_id,
        patient_name=patient_name,
        patient_phone=patient_phone,
        hospital_id=hospital_id,
        hospital_name=hospital['name'],
        emergency_level=emergency_level,
        required_resource=required_resource,
        patient_location=patient_location,
        patient_lat=patient_lat,
        patient_lng=patient_lng
    )
    
    # 2. Automatically decrement hospital available bed/ICU/ventilator count in database!
    database.decrement_hospital_resource(hospital_id, required_resource)
    
    # Fetch tracking object for response
    tracking_info = database.get_emergency_request_by_id(req_id)
    updated_hospital = database.get_hospital_by_id(hospital_id)
    
    return jsonify({
        'status': 'success',
        'admission_status': 'Approved',
        'message': f"Emergency reservation request #{req_id} confirmed at {hospital['name']}! Bed reserved successfully.",
        'request_id': req_id,
        'tracking': tracking_info,
        'updated_hospital': updated_hospital
    })

@app.route('/api/hospital/<int:hospital_id>/data')
def api_hospital_data(hospital_id):
    """API returning live status and coordinates of a hospital."""
    h = database.get_hospital_by_id(hospital_id)
    if not h:
        return jsonify({'status': 'error', 'message': 'Hospital not found'}), 404
    return jsonify({'status': 'success', 'hospital': h})

@app.route('/api/request-tracking/<int:request_id>')
def api_request_tracking(request_id):
    """API returning live tracking telemetry between patient location and hospital location."""
    req_data = database.get_emergency_request_by_id(request_id)
    if not req_data:
        return jsonify({'status': 'error', 'message': 'Request not found'}), 404
    return jsonify({'status': 'success', 'data': req_data})

@app.route('/api/admin/discharge/<int:request_id>', methods=['POST'])
def api_admin_discharge(request_id):
    """Admin endpoint to discharge a patient and release/increment their bed back to availability."""
    if not session.get('logged_in') or session.get('role') != 'admin':
        return jsonify({'status': 'error', 'message': 'Admin authorization required.'}), 403
        
    success = database.discharge_patient_request(request_id)
    if success:
        return jsonify({'status': 'success', 'message': f'Patient #{request_id} discharged. Bed returned to hospital availability.'})
    return jsonify({'status': 'error', 'message': 'Failed to discharge patient request.'}), 400

@app.route('/api/admin/update-resource', methods=['POST'])
def api_update_resource():
    """API updating resource counts for a hospital from Admin Dashboard."""
    if not session.get('logged_in') or session.get('role') != 'admin':
        return jsonify({'status': 'error', 'message': 'Admin authorization required.'}), 403
        
    data = request.json or {}
    hospital_id = data.get('hospital_id')
    try:
        avail_beds = int(data.get('available_beds', 0))
        avail_icu = int(data.get('available_icu', 0))
        avail_vent = int(data.get('available_ventilators', 0))
        avail_emerg = int(data.get('available_emergency', 0))
        
        database.update_hospital_resources(hospital_id, avail_beds, avail_icu, avail_vent, avail_emerg)
        updated_h = database.get_hospital_by_id(hospital_id)
        return jsonify({'status': 'success', 'message': 'Hospital capacity updated in real-time!', 'hospital': updated_h})
    except (ValueError, TypeError):
        return jsonify({'status': 'error', 'message': 'Invalid resource numbers.'}), 400

if __name__ == '__main__':
    print("Starting Real-Time Hospital Bed & ICU Availability System...")
    app.run(host='0.0.0.0', port=5000, debug=True)
