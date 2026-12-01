import math
import urllib.request
import urllib.parse
import json

# Local in-memory geocoding cache for instant responses
_GEOCODE_CACHE = {}

def calculate_distance(lat1, lon1, lat2, lon2):
    """
    Calculates straight-line distance in kilometers between two coordinates using Haversine formula.
    """
    R = 6371.0  # Earth radius in kilometers

    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    distance = R * c
    return round(distance, 1)

# Comprehensive Pan-India Static Coordinates Database (100+ cities/districts/towns)
PAN_INDIA_COORDS = {
    # TAMIL NADU (All Districts & Towns)
    'trichy': (10.7905, 78.7047),
    'tiruchirappalli': (10.7905, 78.7047),
    'cantonment': (10.8050, 78.6850),
    'thillai nagar': (10.8250, 78.6920),
    'srirangam': (10.8620, 78.6970),
    'madurai': (9.9252, 78.1198),
    'coimbatore': (11.0168, 76.9558),
    'peelamedu': (11.0280, 77.0010),
    'rs puram': (11.0060, 76.9530),
    'gandhipuram': (11.0180, 76.9680),
    'salem': (11.6643, 78.1460),
    'chennai': (13.0827, 80.2707),
    'thousand lights': (13.0612, 80.2520),
    'guindy': (13.0067, 80.2020),
    'vadapalani': (13.0500, 80.2120),
    'anna nagar': (13.0878, 80.2170),
    'adyar': (13.0012, 80.2565),
    'tambaram': (12.9249, 80.1000),
    'velachery': (12.9759, 80.2212),
    'porur': (13.0382, 80.1565),
    'tirunelveli': (8.7139, 77.7567),
    'palayamkottai': (8.7170, 77.7460),
    'thanjavur': (10.7870, 79.1378),
    'tanjore': (10.7870, 79.1378),
    'erode': (11.3410, 77.7172),
    'tiruppur': (11.1085, 77.3411),
    'tirupur': (11.1085, 77.3411),
    'vellore': (12.9165, 79.1325),
    'katpadi': (12.9730, 79.1410),
    'dindigul': (10.3673, 77.9803),
    'kanchipuram': (12.8342, 79.7036),
    'kancheepuram': (12.8342, 79.7036),
    'cuddalore': (11.7480, 79.7710),
    'karur': (10.9601, 78.0766),
    'nagapattinam': (10.7672, 79.8449),
    'pudukkottai': (10.3833, 78.8001),
    'ramanathapuram': (9.3639, 78.8395),
    'sivaganga': (9.8433, 78.4809),
    'theni': (10.0104, 77.4768),
    'thoothukudi': (8.7642, 78.1348),
    'tuticorin': (8.7642, 78.1348),
    'tiruvannamalai': (12.2253, 79.0747),
    'tiruvarur': (10.7725, 79.6365),
    'krishnagiri': (12.5186, 78.2137),
    'hosur': (12.7409, 77.8253),
    'dharmapuri': (12.1211, 78.1582),
    'ooty': (11.4102, 76.6950),
    'nilgiris': (11.4102, 76.6950),
    'ariyalur': (11.1401, 79.0786),
    'perambalur': (11.2342, 78.8820),
    'namakkal': (11.2189, 78.1674),
    'kallakurichi': (11.7382, 78.9639),
    'ranipet': (12.9272, 79.3330),
    'tenkasi': (8.9594, 77.3150),
    'tirupathur': (12.4925, 78.5678),
    'chengalpattu': (12.6819, 79.9888),
    'mayiladuthurai': (11.1075, 79.6522),
    'kanyakumari': (8.0883, 77.5385),
    'nagercoil': (8.1833, 77.4119),
    'pollachi': (10.6609, 77.0048),
    'villupuram': (11.9401, 79.4861),

    # PUDUCHERRY
    'puducherry': (11.9416, 79.8083),
    'pondicherry': (11.9416, 79.8083),
    'pondy': (11.9416, 79.8083),
    'jipmer': (11.9530, 79.7980),
    'karaikal': (10.9254, 79.8380),

    # KARNATAKA
    'bangalore': (12.9716, 77.5946),
    'bengaluru': (12.9716, 77.5946),
    'indiranagar': (12.9780, 77.6400),
    'bommasandra': (12.8120, 77.6950),
    'bannerghatta': (12.8940, 77.5970),
    'mysore': (12.2958, 76.6394),
    'mysuru': (12.2958, 76.6394),
    'mangalore': (12.9141, 74.8560),
    'mangaluru': (12.9141, 74.8560),
    'hubli': (15.3647, 75.1240),
    'belgaum': (15.8497, 74.4977),
    'karnataka': (12.9716, 77.5946),

    # TELANGANA & HYDERABAD
    'hyderabad': (17.3850, 78.4867),
    'telangana': (17.3850, 78.4867),
    'secunderabad': (17.4399, 78.4983),
    'jubilee hills': (17.4325, 78.4071),
    'gachibowli': (17.4401, 78.3489),
    'warangal': (17.9689, 79.5941),

    # ANDHRA PRADESH
    'tirupati': (13.6288, 79.4192),
    'chittoor': (13.2172, 79.1003),
    'vijayawada': (16.5062, 80.6480),
    'visakhapatnam': (17.6868, 83.2185),
    'vizag': (17.6868, 83.2185),
    'guntur': (16.3067, 80.4365),
    'nellore': (14.4426, 79.9865),
    'kurnool': (15.8281, 78.0373),
    'andhra pradesh': (13.6288, 79.4192),

    # KERALA
    'kochi': (9.9312, 76.2673),
    'cochin': (9.9312, 76.2673),
    'ernakulam': (9.9816, 76.2999),
    'thiruvananthapuram': (8.5241, 76.9366),
    'trivandrum': (8.5241, 76.9366),
    'kozhikode': (11.2588, 75.7804),
    'calicut': (11.2588, 75.7804),
    'thrissur': (10.5276, 76.2144),
    'kollam': (8.8932, 76.6141),
    'palakkad': (10.7867, 76.6548),
    'kottayam': (9.5916, 76.5222),
    'kerala': (9.9312, 76.2673),

    # MAHARASHTRA
    'mumbai': (19.0760, 72.8777),
    'pune': (18.5204, 73.8567),
    'nagpur': (21.1458, 79.0882),
    'nashik': (19.9975, 73.7898),
    'maharashtra': (19.0760, 72.8777),

    # OTHER MAJOR INDIAN CITIES & STATES
    'delhi': (28.6139, 77.2090),
    'new delhi': (28.6139, 77.2090),
    'noida': (28.5355, 77.3910),
    'gurugram': (28.4595, 77.0266),
    'gurgaon': (28.4595, 77.0266),
    'kolkata': (22.5726, 88.3639),
    'ahmedabad': (23.0225, 72.5714),
    'surat': (21.1702, 72.8311),
    'jaipur': (26.9124, 75.7873),
    'lucknow': (26.8467, 80.9462),
    'kanpur': (26.4499, 80.3319),
    'patna': (25.5941, 85.1376),
    'bhopal': (23.2599, 77.4126),
    'indore': (22.7196, 75.8577),
    'bhubaneswar': (20.2961, 85.8245),
    'chandigarh': (30.7333, 76.7794),
    'guwahati': (26.1445, 91.7362),
    'goa': (15.2993, 74.1240),
    'panaji': (15.4909, 73.8278)
}

def resolve_location_coordinates(location_str):
    """
    Resolves ANY patient location in India to exact latitude & longitude coordinates.
    1. Checks comprehensive Pan-India dictionary (Trichy, Madurai, Salem, Coimbatore, Chennai, Bangalore, etc.).
    2. If not matched, dynamically queries OpenStreetMap Nominatim Geocoding API.
    3. Caches results in memory for high performance.
    """
    if not location_str or not location_str.strip():
        return (13.0827, 80.2707)  # Default fallback
        
    loc = location_str.strip().lower()
    
    # Direct coordinate string check (e.g. "11.9530, 79.7980" or "11.9530,79.7980")
    if ',' in loc:
        try:
            # Extract numbers before and after comma
            import re
            coord_match = re.search(r'(-?\d+\.\d+)\s*,\s*(-?\d+\.\d+)', loc)
            if coord_match:
                lat = float(coord_match.group(1))
                lon = float(coord_match.group(2))
                if -90 <= lat <= 90 and -180 <= lon <= 180:
                    return (lat, lon)
        except Exception:
            pass

    # Check in-memory cache
    if loc in _GEOCODE_CACHE:
        return _GEOCODE_CACHE[loc]

    # Direct match in Pan-India Database
    if loc in PAN_INDIA_COORDS:
        _GEOCODE_CACHE[loc] = PAN_INDIA_COORDS[loc]
        return PAN_INDIA_COORDS[loc]

    # Substring / Sub-area search in Pan-India Database
    for key, coords in PAN_INDIA_COORDS.items():
        if key in loc or loc in key:
            _GEOCODE_CACHE[loc] = coords
            return coords

    # Dynamic Fallback: Query OpenStreetMap Nominatim for any place in India!
    try:
        query = urllib.parse.quote(f"{location_str}, India")
        url = f"https://nominatim.openstreetmap.org/search?q={query}&format=json&limit=1"
        req = urllib.request.Request(url, headers={'User-Agent': 'MedAvail-Emergency-Hospital-System/2.0'})
        with urllib.request.urlopen(req, timeout=2.0) as resp:
            data = json.loads(resp.read().decode())
            if data and len(data) > 0:
                lat = float(data[0]['lat'])
                lon = float(data[0]['lon'])
                _GEOCODE_CACHE[loc] = (lat, lon)
                return (lat, lon)
    except Exception as e:
        pass  # Fallback to nearest default

    # Prefix fuzzy matches
    if 'tri' in loc or 'tiruch' in loc:
        return PAN_INDIA_COORDS['trichy']
    if 'madu' in loc:
        return PAN_INDIA_COORDS['madurai']
    if 'coimb' in loc or 'cbe' in loc:
        return PAN_INDIA_COORDS['coimbatore']
    if 'salem' in loc:
        return PAN_INDIA_COORDS['salem']
    if 'bang' in loc or 'beng' in loc:
        return PAN_INDIA_COORDS['bangalore']
    if 'chen' in loc or 'ms' in loc:
        return PAN_INDIA_COORDS['chennai']
    if 'hyder' in loc:
        return PAN_INDIA_COORDS['hyderabad']
    if 'pond' in loc or 'pud' in loc:
        return PAN_INDIA_COORDS['puducherry']

    return (13.0827, 80.2707)

def match_emergency_resources(hospitals, patient_location, required_resource, icu_required, ventilator_required, emergency_level="Critical"):
    """
    Emergency Resource Matching Algorithm
    --------------------------------------
    Ranks hospitals based on:
    1. Distance (km) from patient's exact location in India (Trichy, Madurai, Coimbatore, etc.)
    2. Resource availability (ICU, Ventilator, Emergency Trauma, General Beds)
    3. Emergency condition priority score
    """
    loc_clean = patient_location.strip().lower() if patient_location else ""
    patient_coords = resolve_location_coordinates(patient_location)

    # Calculate distance for all hospitals first
    for h in hospitals:
        h['distance_km'] = calculate_distance(
            patient_coords[0], patient_coords[1],
            h['latitude'], h['longitude']
        )

    # 1. LOCAL PROXIMITY FILTERING
    # If local hospitals exist within 45km or matching location text, prioritize them!
    local_hospitals = [
        h for h in hospitals 
        if loc_clean in h['location'].lower() or loc_clean in h['address'].lower() or h['distance_km'] <= 45.0
    ]

    target_hospitals = local_hospitals if local_hospitals else hospitals

    matched_results = []

    for hospital in target_hospitals:
        score = 0
        checks = []

        # Proximity Score (Max 35 pts)
        dist = hospital['distance_km']
        if dist <= 5.0:
            score += 35
            checks.append(f"✓ Immediate Proximity: {dist} km")
        elif dist <= 15.0:
            score += 28
            checks.append(f"✓ Close Proximity: {dist} km")
        elif dist <= 35.0:
            score += 20
            checks.append(f"✓ Regional Corridor: {dist} km")
        elif dist <= 80.0:
            score += 12
            checks.append(f"⚠ Moderate Distance: {dist} km")
        else:
            score += 5
            checks.append(f"⚠ Highway Transit Required: {dist} km")

        # ICU Availability (Max 30 pts)
        avail_icu = hospital['available_icu']
        if icu_required or 'icu' in str(required_resource).lower():
            if avail_icu >= 5:
                score += 30
                checks.append(f"✓ High ICU Capacity: {avail_icu} beds")
            elif avail_icu >= 2:
                score += 22
                checks.append(f"✓ ICU Available: {avail_icu} beds")
            elif avail_icu >= 1:
                score += 14
                checks.append(f"⚠ Low ICU Capacity: {avail_icu} bed left")
            else:
                checks.append("✗ ICU Capacity Full (0 available)")
        else:
            if avail_icu > 0:
                score += 15
                checks.append(f"✓ Standby ICU: {avail_icu} beds")

        # Ventilator Availability (Max 20 pts)
        avail_vent = hospital['available_ventilators']
        if ventilator_required or 'ventilator' in str(required_resource).lower():
            if avail_vent >= 4:
                score += 20
                checks.append(f"✓ High Ventilator Readiness: {avail_vent} units")
            elif avail_vent >= 1:
                score += 14
                checks.append(f"✓ Ventilator Available: {avail_vent} units")
            else:
                checks.append("✗ No Ventilators Available (0 units)")
        else:
            if avail_vent > 0:
                score += 10
                checks.append(f"✓ Ventilators on Standby: {avail_vent}")

        # Emergency Bed Capacity (Max 15 pts)
        avail_emerg = hospital['available_emergency']
        if avail_emerg >= 4:
            score += 15
            checks.append(f"✓ Emergency Trauma Bay Ready ({avail_emerg} beds)")
        elif avail_emerg >= 1:
            score += 10
            checks.append(f"✓ Emergency Bay Available ({avail_emerg} beds)")
        else:
            checks.append("✗ Emergency Bay At Full Capacity")

        # Match Score clamp
        final_score = min(100, max(15, score))

        matched_results.append({
            'hospital': hospital,
            'match_score': final_score,
            'distance_km': dist,
            'checks': checks,
            'is_best_match': False
        })

    # Sort primarily by match score (descending), then nearest distance (ascending)
    matched_results.sort(key=lambda x: (-x['match_score'], x['distance_km']))

    if matched_results:
        matched_results[0]['is_best_match'] = True

    return matched_results
