import os
from datetime import datetime
import pymongo
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from models.matching import resolve_location_coordinates, calculate_distance

# ---------------------------------------------------------
# MONGODB CONFIGURATION & CONNECTION HANDLER
# ---------------------------------------------------------
MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/')
DB_NAME = os.environ.get('MONGO_DB_NAME', 'hospital_db')

_mongo_client = None

def get_db():
    """
    Establishes and returns a MongoDB database instance using PyMongo.
    """
    global _mongo_client
    if _mongo_client is None:
        try:
            _mongo_client = pymongo.MongoClient(MONGO_URI, serverSelectionTimeoutMS=2500)
            _mongo_client.admin.command('ping')
        except Exception as e:
            # Fallback client instantiation if server is initializing
            _mongo_client = pymongo.MongoClient(MONGO_URI, serverSelectionTimeoutMS=2500)
    return _mongo_client[DB_NAME]

def get_db_connection():
    """Returns database connection for backward compatibility."""
    return get_db()

def _clean_doc(doc):
    """Converts MongoDB BSON Document to JSON-serializable Python dict."""
    if not doc:
        return None
    d = dict(doc)
    if '_id' in d:
        d['_id'] = str(d['_id'])
    return d

def get_next_sequence(sequence_name):
    """Generates auto-incrementing integer IDs for relational API compatibility."""
    db = get_db()
    try:
        res = db.counters.find_one_and_update(
            {'_id': sequence_name},
            {'$inc': {'seq': 1}},
            upsert=True,
            return_document=pymongo.ReturnDocument.AFTER
        )
        return res['seq']
    except Exception:
        counter_doc = db.counters.find_one({'_id': sequence_name})
        if not counter_doc:
            db.counters.insert_one({'_id': sequence_name, 'seq': 1})
            return 1
        new_seq = counter_doc.get('seq', 0) + 1
        db.counters.update_one({'_id': sequence_name}, {'$set': {'seq': new_seq}})
        return new_seq

# ---------------------------------------------------------
# STATUS CALCULATION LOGIC
# ---------------------------------------------------------
def calculate_status(available_icu, total_icu, available_beds, total_beds):
    """
    Calculates hospital availability status:
    - 'Available' (Green): Good ICU/bed availability
    - 'Limited'   (Yellow): Low availability
    - 'Full'      (Red): 0 ICU beds and 0 general beds available
    """
    if available_icu == 0 and available_beds == 0:
        return 'Full'
    
    icu_ratio = (available_icu / total_icu) if total_icu > 0 else 0
    bed_ratio = (available_beds / total_beds) if total_beds > 0 else 0
    
    if available_icu >= 2 or available_beds >= 5 or icu_ratio >= 0.20 or bed_ratio >= 0.20:
        return 'Available'
    else:
        return 'Limited'

# ---------------------------------------------------------
# INITIALIZATION & SEEDING (MONGODB)
# ---------------------------------------------------------
def init_db():
    """Initializes MongoDB collections, indexes, and seed sample dataset."""
    db = get_db()
    
    try:
        # Create unique index on username for users collection
        db.users.create_index('username', unique=True)
        db.users.create_index('id', unique=True)
        db.hospitals.create_index('id', unique=True)
        db.emergency_requests.create_index('id', unique=True)
    except Exception as e:
        print(f"[MongoDB Init] Index warning: {e}")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Seed Sample Hospitals if collection is empty
    if db.hospitals.count_documents({}) == 0:
        sample_hospitals = [
            # BANGALORE / BENGALURU HOSPITALS (KARNATAKA)
            {'id': 1, 'name': 'Manipal Hospital (Indiranagar)', 'location': 'Bangalore (Karnataka)', 'address': '98 HAL Old Airport Rd, Kodihalli, Indiranagar, Bengaluru', 'contact': '+91 80 2502 4444', 'latitude': 12.9780, 'longitude': 77.6400, 'total_beds': 100, 'available_beds': 50, 'total_icu': 30, 'available_icu': 15, 'total_ventilators': 15, 'available_ventilators': 8, 'total_emergency': 20, 'available_emergency': 10, 'status': 'Available', 'last_updated': now},
            {'id': 2, 'name': 'Narayana Health City (Bommasandra)', 'location': 'Bangalore (Karnataka)', 'address': '258/A Bommasandra Industrial Area, Anekal Taluk, Bengaluru', 'contact': '+91 80 7122 2222', 'latitude': 12.8120, 'longitude': 77.6950, 'total_beds': 200, 'available_beds': 120, 'total_icu': 60, 'available_icu': 35, 'total_ventilators': 30, 'available_ventilators': 15, 'total_emergency': 40, 'available_emergency': 20, 'status': 'Available', 'last_updated': now},
            {'id': 3, 'name': 'Fortis Hospital (Bannerghatta Road)', 'location': 'Bangalore (Karnataka)', 'address': '154/9 Bannerghatta Main Rd, Opposite IIMB, Bengaluru', 'contact': '+91 80 6621 4444', 'latitude': 12.8940, 'longitude': 77.5970, 'total_beds': 120, 'available_beds': 60, 'total_icu': 35, 'available_icu': 18, 'total_ventilators': 18, 'available_ventilators': 8, 'total_emergency': 25, 'available_emergency': 12, 'status': 'Available', 'last_updated': now},
            {'id': 4, 'name': 'Sunrise Health Institute (Indiranagar)', 'location': 'Bangalore (Karnataka)', 'address': '88 Indiranagar Main Rd, Bengaluru', 'contact': '+91 80 4115 5555', 'latitude': 12.9780, 'longitude': 77.6400, 'total_beds': 50, 'available_beds': 25, 'total_icu': 15, 'available_icu': 8, 'total_ventilators': 8, 'available_ventilators': 4, 'total_emergency': 10, 'available_emergency': 6, 'status': 'Available', 'last_updated': now},

            # HYDERABAD HOSPITALS (TELANGANA)
            {'id': 5, 'name': 'Apollo Hospitals (Jubilee Hills)', 'location': 'Hyderabad (Telangana)', 'address': 'Road No 72, Jubilee Hills, Hyderabad, Telangana', 'contact': '+91 40 2360 7777', 'latitude': 17.4325, 'longitude': 78.4071, 'total_beds': 90, 'available_beds': 45, 'total_icu': 20, 'available_icu': 10, 'total_ventilators': 10, 'available_ventilators': 6, 'total_emergency': 15, 'available_emergency': 8, 'status': 'Available', 'last_updated': now},
            {'id': 6, 'name': 'Yashoda Hospital (Secunderabad)', 'location': 'Hyderabad (Telangana)', 'address': 'Alexander Rd, Secunderabad, Hyderabad, Telangana', 'contact': '+91 40 4567 4567', 'latitude': 17.4399, 'longitude': 78.4983, 'total_beds': 80, 'available_beds': 32, 'total_icu': 16, 'available_icu': 7, 'total_ventilators': 8, 'available_ventilators': 4, 'total_emergency': 12, 'available_emergency': 6, 'status': 'Available', 'last_updated': now},
            {'id': 7, 'name': 'NIMS - Nizam Institute of Medical Sciences', 'location': 'Hyderabad (Telangana)', 'address': 'Punjagutta, Hyderabad, Telangana', 'contact': '+91 40 2348 9000', 'latitude': 17.4229, 'longitude': 78.4554, 'total_beds': 110, 'available_beds': 25, 'total_icu': 22, 'available_icu': 5, 'total_ventilators': 12, 'available_ventilators': 3, 'total_emergency': 18, 'available_emergency': 5, 'status': 'Available', 'last_updated': now},
            {'id': 8, 'name': 'Continental Hospitals (Gachibowli)', 'location': 'Hyderabad (Telangana)', 'address': 'IT Financial District, Nanakramguda, Gachibowli, Hyderabad', 'contact': '+91 40 6700 0000', 'latitude': 17.4401, 'longitude': 78.3489, 'total_beds': 70, 'available_beds': 30, 'total_icu': 14, 'available_icu': 6, 'total_ventilators': 6, 'available_ventilators': 3, 'total_emergency': 10, 'available_emergency': 5, 'status': 'Available', 'last_updated': now},

            # PUDUCHERRY
            {'id': 9, 'name': 'JIPMER Emergency & Super Speciality Hospital', 'location': 'Puducherry', 'address': 'JIPMER Campus, Dhanvantari Nagar, Puducherry', 'contact': '+91 413 229 6000', 'latitude': 11.9530, 'longitude': 79.7980, 'total_beds': 150, 'available_beds': 65, 'total_icu': 30, 'available_icu': 14, 'total_ventilators': 12, 'available_ventilators': 7, 'total_emergency': 25, 'available_emergency': 12, 'status': 'Available', 'last_updated': now},
            {'id': 10, 'name': 'Indira Gandhi Medical College (IGMCRI)', 'location': 'Puducherry', 'address': 'Vazhudavur Road, Kathirkamam, Puducherry', 'contact': '+91 413 227 7542', 'latitude': 11.9510, 'longitude': 79.8010, 'total_beds': 80, 'available_beds': 35, 'total_icu': 15, 'available_icu': 6, 'total_ventilators': 8, 'available_ventilators': 4, 'total_emergency': 12, 'available_emergency': 6, 'status': 'Available', 'last_updated': now},
            {'id': 11, 'name': 'Mahatma Gandhi Medical College & Hospital', 'location': 'Puducherry', 'address': 'Pondy-Cuddalore Main Rd, Pillaiyarkuppam, Puducherry', 'contact': '+91 413 261 5449', 'latitude': 11.8320, 'longitude': 79.8050, 'total_beds': 70, 'available_beds': 28, 'total_icu': 12, 'available_icu': 5, 'total_ventilators': 6, 'available_ventilators': 3, 'total_emergency': 10, 'available_emergency': 5, 'status': 'Available', 'last_updated': now},

            # CHENNAI HOSPITALS (TAMIL NADU)
            {'id': 12, 'name': 'Apollo Speciality Hospital (Greams Lane)', 'location': 'Chennai', 'address': '21 Greams Lane, Thousand Lights, Chennai', 'contact': '+91 44 2829 0200', 'latitude': 13.0612, 'longitude': 80.2520, 'total_beds': 75, 'available_beds': 38, 'total_icu': 15, 'available_icu': 8, 'total_ventilators': 8, 'available_ventilators': 5, 'total_emergency': 12, 'available_emergency': 7, 'status': 'Available', 'last_updated': now},
            {'id': 13, 'name': 'Rajiv Gandhi Government General Hospital', 'location': 'Chennai', 'address': 'EVR Periyar Salai, Park Town, Chennai', 'contact': '+91 44 2530 5000', 'latitude': 13.0815, 'longitude': 80.2785, 'total_beds': 120, 'available_beds': 15, 'total_icu': 25, 'available_icu': 3, 'total_ventilators': 15, 'available_ventilators': 1, 'total_emergency': 20, 'available_emergency': 4, 'status': 'Available', 'last_updated': now},
            {'id': 14, 'name': 'MIOT International Emergency Hospital', 'location': 'Chennai', 'address': '4/112 Mount Poonamallee Rd, Manapakkam, Chennai', 'contact': '+91 44 4200 2288', 'latitude': 13.0136, 'longitude': 80.1770, 'total_beds': 60, 'available_beds': 24, 'total_icu': 12, 'available_icu': 6, 'total_ventilators': 6, 'available_ventilators': 3, 'total_emergency': 10, 'available_emergency': 5, 'status': 'Available', 'last_updated': now},
            {'id': 15, 'name': 'SIMS Hospital (Vadapalani)', 'location': 'Chennai', 'address': '1 Jawaharlal Nehru Salai, Vadapalani, Chennai', 'contact': '+91 44 4921 1455', 'latitude': 13.0500, 'longitude': 80.2120, 'total_beds': 50, 'available_beds': 20, 'total_icu': 10, 'available_icu': 4, 'total_ventilators': 5, 'available_ventilators': 2, 'total_emergency': 8, 'available_emergency': 3, 'status': 'Available', 'last_updated': now},
            {'id': 16, 'name': 'Fortis Malar Hospital (Adyar)', 'location': 'Chennai', 'address': '52 1st Main Rd, Gandhi Nagar, Adyar, Chennai', 'contact': '+91 44 4289 2222', 'latitude': 13.0012, 'longitude': 80.2565, 'total_beds': 40, 'available_beds': 12, 'total_icu': 8, 'available_icu': 2, 'total_ventilators': 4, 'available_ventilators': 1, 'total_emergency': 6, 'available_emergency': 2, 'status': 'Available', 'last_updated': now},

            # COIMBATORE HOSPITALS (TAMIL NADU)
            {'id': 17, 'name': 'City Care Hospital (Peelamedu)', 'location': 'Coimbatore', 'address': '124 Avinashi Road, Peelamedu, Coimbatore', 'contact': '+91 422 257 1234', 'latitude': 11.0280, 'longitude': 77.0010, 'total_beds': 50, 'available_beds': 25, 'total_icu': 10, 'available_icu': 5, 'total_ventilators': 5, 'available_ventilators': 2, 'total_emergency': 10, 'available_emergency': 4, 'status': 'Available', 'last_updated': now},
            {'id': 18, 'name': 'Kovai Medical Center & Hospital', 'location': 'Coimbatore', 'address': '999 Avanashi Road, Coimbatore', 'contact': '+91 422 432 3800', 'latitude': 11.0420, 'longitude': 77.0350, 'total_beds': 80, 'available_beds': 42, 'total_icu': 15, 'available_icu': 12, 'total_ventilators': 8, 'available_ventilators': 5, 'total_emergency': 12, 'available_emergency': 8, 'status': 'Available', 'last_updated': now},
            {'id': 19, 'name': 'Ganga Hospital & Emergency Center', 'location': 'Coimbatore', 'address': '313 Mettupalayam Road, Saibaba Colony, Coimbatore', 'contact': '+91 422 244 5678', 'latitude': 11.0250, 'longitude': 76.9450, 'total_beds': 45, 'available_beds': 18, 'total_icu': 8, 'available_icu': 4, 'total_ventilators': 4, 'available_ventilators': 3, 'total_emergency': 8, 'available_emergency': 5, 'status': 'Available', 'last_updated': now},
            {'id': 20, 'name': 'Government Medical College Hospital', 'location': 'Coimbatore', 'address': '100 Hospital Road, RS Puram, Coimbatore', 'contact': '+91 422 221 0000', 'latitude': 11.0060, 'longitude': 76.9530, 'total_beds': 100, 'available_beds': 0, 'total_icu': 20, 'available_icu': 0, 'total_ventilators': 10, 'available_ventilators': 0, 'total_emergency': 15, 'available_emergency': 0, 'status': 'Full', 'last_updated': now},

            # MADURAI, TRICHY, SALEM
            {'id': 21, 'name': 'Government Rajaji Hospital', 'location': 'Madurai', 'address': 'Goripalayam, Madurai', 'contact': '+91 452 253 2535', 'latitude': 9.9320, 'longitude': 78.1310, 'total_beds': 90, 'available_beds': 30, 'total_icu': 18, 'available_icu': 6, 'total_ventilators': 10, 'available_ventilators': 4, 'total_emergency': 15, 'available_emergency': 6, 'status': 'Available', 'last_updated': now},
            {'id': 22, 'name': 'Kauvery Hospital', 'location': 'Trichy', 'address': '12 Royal Road, Cantonment, Tiruchirappalli', 'contact': '+91 431 407 7777', 'latitude': 10.8050, 'longitude': 78.6850, 'total_beds': 55, 'available_beds': 22, 'total_icu': 10, 'available_icu': 5, 'total_ventilators': 5, 'available_ventilators': 2, 'total_emergency': 8, 'available_emergency': 4, 'status': 'Available', 'last_updated': now},
            {'id': 23, 'name': 'Government Mohan Kumaramangalam Hospital', 'location': 'Salem', 'address': 'Steel Plant Road, Salem', 'contact': '+91 427 221 1000', 'latitude': 11.6643, 'longitude': 78.1460, 'total_beds': 70, 'available_beds': 20, 'total_icu': 12, 'available_icu': 3, 'total_ventilators': 6, 'available_ventilators': 2, 'total_emergency': 10, 'available_emergency': 3, 'status': 'Available', 'last_updated': now},

            # ANDHRA PRADESH BORDER HOSPITALS
            {'id': 24, 'name': 'SVIMS - Sri Venkateswara Medical Institute', 'location': 'Tirupati (Andhra Pradesh)', 'address': 'Alipiri Road, Tirupati, Andhra Pradesh', 'contact': '+91 877 228 7777', 'latitude': 13.6350, 'longitude': 79.4050, 'total_beds': 85, 'available_beds': 40, 'total_icu': 16, 'available_icu': 8, 'total_ventilators': 8, 'available_ventilators': 4, 'total_emergency': 12, 'available_emergency': 6, 'status': 'Available', 'last_updated': now},
            {'id': 25, 'name': 'Government District Head Quarters Hospital', 'location': 'Chittoor (Andhra Pradesh)', 'address': 'Hospital Road, Chittoor, Andhra Pradesh', 'contact': '+91 8572 222 100', 'latitude': 13.2170, 'longitude': 79.1000, 'total_beds': 50, 'available_beds': 15, 'total_icu': 8, 'available_icu': 2, 'total_ventilators': 4, 'available_ventilators': 1, 'total_emergency': 8, 'available_emergency': 2, 'status': 'Available', 'last_updated': now},

            # KERALA HOSPITALS
            {'id': 26, 'name': 'Amrita Institute of Medical Sciences', 'location': 'Kochi (Kerala)', 'address': 'Amrita Lane, Edappally, Kochi, Kerala', 'contact': '+91 484 285 1234', 'latitude': 10.0326, 'longitude': 76.2995, 'total_beds': 80, 'available_beds': 40, 'total_icu': 18, 'available_icu': 8, 'total_ventilators': 10, 'available_ventilators': 5, 'total_emergency': 14, 'available_emergency': 7, 'status': 'Available', 'last_updated': now},
            {'id': 27, 'name': 'Government Medical College Hospital', 'location': 'Thiruvananthapuram (Kerala)', 'address': 'Medical College Road, Trivandrum, Kerala', 'contact': '+91 471 252 8300', 'latitude': 8.5241, 'longitude': 76.9366, 'total_beds': 90, 'available_beds': 35, 'total_icu': 20, 'available_icu': 6, 'total_ventilators': 12, 'available_ventilators': 4, 'total_emergency': 15, 'available_emergency': 6, 'status': 'Available', 'last_updated': now},

            # MUMBAI & DELHI HOSPITALS
            {'id': 28, 'name': 'Lilavati Hospital & Research Centre', 'location': 'Mumbai (Maharashtra)', 'address': 'A-791, Bandra Reclamation, Bandra West, Mumbai', 'contact': '+91 22 2675 1000', 'latitude': 19.0512, 'longitude': 72.8285, 'total_beds': 75, 'available_beds': 35, 'total_icu': 15, 'available_icu': 7, 'total_ventilators': 8, 'available_ventilators': 4, 'total_emergency': 12, 'available_emergency': 6, 'status': 'Available', 'last_updated': now},
            {'id': 29, 'name': 'AIIMS - All India Institute of Medical Sciences', 'location': 'New Delhi', 'address': 'Sri Aurobindo Marg, Ansari Nagar, New Delhi', 'contact': '+91 11 2658 8500', 'latitude': 28.5672, 'longitude': 77.2100, 'total_beds': 150, 'available_beds': 50, 'total_icu': 35, 'available_icu': 12, 'total_ventilators': 20, 'available_ventilators': 8, 'total_emergency': 25, 'available_emergency': 10, 'status': 'Available', 'last_updated': now}
        ]
        
        for h in sample_hospitals:
            h['status'] = calculate_status(h['available_icu'], h['total_icu'], h['available_beds'], h['total_beds'])
            
        db.hospitals.insert_many(sample_hospitals)
        db.counters.update_one({'_id': 'hospital_id'}, {'$set': {'seq': 30}}, upsert=True)
        print("[MongoDB Init] Seeded 29 sample hospitals successfully.")

    # Seed Default User Accounts if empty
    if db.users.count_documents({}) == 0:
        sample_users = [
            {'id': 1, 'username': 'admin', 'password': 'admin123', 'name': 'Hospital Administrator', 'email': 'admin@medavail.org', 'phone': '+91 98765 00001', 'role': 'admin', 'created_at': now},
            {'id': 2, 'username': 'patient', 'password': 'patient123', 'name': 'Rahul Sharma (Patient)', 'email': 'rahul.sharma@example.com', 'phone': '+91 98765 43210', 'role': 'patient', 'created_at': now}
        ]
        db.users.insert_many(sample_users)
        db.counters.update_one({'_id': 'user_id'}, {'$set': {'seq': 2}}, upsert=True)
        print("[MongoDB Init] Seeded default admin and patient users successfully.")

# ---------------------------------------------------------
# HOSPITAL QUERIES & RESOURCE MANAGEMENT
# ---------------------------------------------------------
def get_all_hospitals():
    """Fetches all hospital records from MongoDB."""
    db = get_db()
    docs = list(db.hospitals.find().sort('id', 1))
    return [_clean_doc(d) for d in docs]

def get_hospital_by_id(hospital_id):
    """Fetches a single hospital by integer ID."""
    db = get_db()
    try:
        h_id = int(hospital_id)
        doc = db.hospitals.find_one({'id': h_id})
        return _clean_doc(doc)
    except (ValueError, TypeError):
        return None

def filter_hospitals(location_query=None, bed_type=None, status_filter=None):
    """Filters hospitals based on location, bed type, and availability status."""
    db = get_db()
    hospitals = list(db.hospitals.find())
    results = [_clean_doc(h) for h in hospitals]

    if location_query and location_query.strip():
        patient_coords = resolve_location_coordinates(location_query)
        for h in results:
            h['distance_km'] = calculate_distance(
                patient_coords[0], patient_coords[1],
                h['latitude'], h['longitude']
            )
        results.sort(key=lambda x: x.get('distance_km', 9999))
    else:
        for h in results:
            h['distance_km'] = 0.0

    if bed_type and bed_type != 'all':
        if bed_type == 'icu':
            results = [h for h in results if h.get('available_icu', 0) > 0]
        elif bed_type == 'ventilator':
            results = [h for h in results if h.get('available_ventilators', 0) > 0]
        elif bed_type == 'emergency':
            results = [h for h in results if h.get('available_emergency', 0) > 0]
        elif bed_type == 'general':
            results = [h for h in results if h.get('available_beds', 0) > 0]

    if status_filter and status_filter != 'all':
        target_status = status_filter.capitalize()
        results = [h for h in results if h.get('status', '').lower() == target_status.lower()]

    return results

def decrement_hospital_resource(hospital_id, resource_type):
    """Decrements hospital resource when an emergency bed is reserved."""
    db = get_db()
    hospital = get_hospital_by_id(hospital_id)
    if not hospital:
        return False

    res_lower = str(resource_type).lower()
    field_to_dec = 'available_beds'
    if 'icu' in res_lower:
        field_to_dec = 'available_icu'
    elif 'ventilator' in res_lower:
        field_to_dec = 'available_ventilators'
    elif 'emergency' in res_lower:
        field_to_dec = 'available_emergency'

    curr_val = hospital.get(field_to_dec, 0)
    if curr_val <= 0:
        return False

    new_val = max(0, curr_val - 1)
    
    avail_icu = new_val if field_to_dec == 'available_icu' else hospital.get('available_icu', 0)
    avail_beds = new_val if field_to_dec == 'available_beds' else hospital.get('available_beds', 0)
    new_status = calculate_status(avail_icu, hospital.get('total_icu', 0), avail_beds, hospital.get('total_beds', 0))
    
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    db.hospitals.update_one(
        {'id': int(hospital_id)},
        {
            '$set': {
                field_to_dec: new_val,
                'status': new_status,
                'last_updated': now
            }
        }
    )
    return True

def increment_hospital_resource(hospital_id, resource_type):
    """Increments hospital resource when a patient is discharged."""
    db = get_db()
    hospital = get_hospital_by_id(hospital_id)
    if not hospital:
        return False

    res_lower = str(resource_type).lower()
    field_to_inc = 'available_beds'
    total_field = 'total_beds'

    if 'icu' in res_lower:
        field_to_inc = 'available_icu'
        total_field = 'total_icu'
    elif 'ventilator' in res_lower:
        field_to_inc = 'available_ventilators'
        total_field = 'total_ventilators'
    elif 'emergency' in res_lower:
        field_to_inc = 'available_emergency'
        total_field = 'total_emergency'

    curr_val = hospital.get(field_to_inc, 0)
    tot_val = hospital.get(total_field, 100)
    new_val = min(tot_val, curr_val + 1)

    avail_icu = new_val if field_to_inc == 'available_icu' else hospital.get('available_icu', 0)
    avail_beds = new_val if field_to_inc == 'available_beds' else hospital.get('available_beds', 0)
    new_status = calculate_status(avail_icu, hospital.get('total_icu', 0), avail_beds, hospital.get('total_beds', 0))

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    db.hospitals.update_one(
        {'id': int(hospital_id)},
        {
            '$set': {
                field_to_inc: new_val,
                'status': new_status,
                'last_updated': now
            }
        }
    )
    return True

def update_hospital_resources(hospital_id, avail_beds, avail_icu, avail_vent, avail_emerg):
    """Direct updates for hospital available counts by hospital admin."""
    db = get_db()
    hospital = get_hospital_by_id(hospital_id)
    if not hospital:
        return False

    avail_beds = max(0, min(hospital.get('total_beds', 100), avail_beds))
    avail_icu = max(0, min(hospital.get('total_icu', 50), avail_icu))
    avail_vent = max(0, min(hospital.get('total_ventilators', 30), avail_vent))
    avail_emerg = max(0, min(hospital.get('total_emergency', 20), avail_emerg))

    new_status = calculate_status(avail_icu, hospital.get('total_icu', 0), avail_beds, hospital.get('total_beds', 0))
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    db.hospitals.update_one(
        {'id': int(hospital_id)},
        {
            '$set': {
                'available_beds': avail_beds,
                'available_icu': avail_icu,
                'available_ventilators': avail_vent,
                'available_emergency': avail_emerg,
                'status': new_status,
                'last_updated': now
            }
        }
    )
    return True

def discharge_patient_request(request_id):
    """Marks emergency request status as 'Discharged' and increments bed resource back."""
    req = get_emergency_request_by_id(request_id)
    if not req:
        return False

    db = get_db()
    db.emergency_requests.update_one(
        {'id': int(request_id)},
        {'$set': {'status': 'Discharged'}}
    )

    increment_hospital_resource(req['hospital_id'], req['required_resource'])
    return True

# ---------------------------------------------------------
# USER AUTHENTICATION & PATIENT FUNCTIONS
# ---------------------------------------------------------
def authenticate_user(username, password):
    """Authenticates user against MongoDB users collection."""
    db = get_db()
    doc = db.users.find_one({'username': username, 'password': password})
    return _clean_doc(doc)

def register_user(username, password, name, phone, email="", role="patient"):
    """Registers a new user in MongoDB users collection."""
    db = get_db()
    if db.users.find_one({'username': username}):
        return None

    user_id = get_next_sequence('user_id')
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    user_doc = {
        'id': user_id,
        'username': username,
        'password': password,
        'name': name,
        'email': email,
        'phone': phone,
        'role': role,
        'created_at': now
    }

    try:
        db.users.insert_one(user_doc)
        return {'id': user_id, 'username': username, 'name': name, 'role': role}
    except Exception as e:
        print(f"[MongoDB Register User Error]: {e}")
        return None

def get_user_by_id(user_id):
    """Fetches user record by user ID."""
    db = get_db()
    try:
        doc = db.users.find_one({'id': int(user_id)})
        return _clean_doc(doc)
    except (ValueError, TypeError):
        return None

# ---------------------------------------------------------
# EMERGENCY REQUEST FUNCTIONS
# ---------------------------------------------------------
def create_emergency_request(user_id, patient_name, patient_phone, hospital_id, hospital_name, emergency_level, required_resource, patient_location="Chennai", patient_lat=None, patient_lng=None):
    """Submits emergency reservation request document into MongoDB."""
    db = get_db()
    hospital = get_hospital_by_id(hospital_id)
    h_lat = hospital.get('latitude', 13.0827) if hospital else 13.0827
    h_lng = hospital.get('longitude', 80.2707) if hospital else 80.2707

    if patient_lat is None or patient_lng is None or patient_lat == 0:
        p_coords = resolve_location_coordinates(patient_location)
        patient_lat, patient_lng = p_coords[0], p_coords[1]

    req_id = get_next_sequence('request_id')
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    request_doc = {
        'id': req_id,
        'user_id': user_id,
        'patient_name': patient_name,
        'patient_phone': patient_phone,
        'patient_location': patient_location,
        'patient_lat': patient_lat,
        'patient_lng': patient_lng,
        'hospital_id': int(hospital_id),
        'hospital_name': hospital_name,
        'hospital_lat': h_lat,
        'hospital_lng': h_lng,
        'emergency_level': emergency_level,
        'required_resource': required_resource,
        'status': 'Approved',
        'created_at': now
    }

    db.emergency_requests.insert_one(request_doc)
    decrement_hospital_resource(hospital_id, required_resource)
    return req_id

def _enrich_request_coords(req_dict):
    """Calculates distance, ETA telemetry, and Google Maps navigation link."""
    if not req_dict:
        return None

    if not req_dict.get('patient_location'):
        req_dict['patient_location'] = 'Chennai'
    if not req_dict.get('patient_lat') or not req_dict.get('patient_lng'):
        p_coords = resolve_location_coordinates(req_dict['patient_location'])
        req_dict['patient_lat'] = p_coords[0]
        req_dict['patient_lng'] = p_coords[1]
    if not req_dict.get('hospital_lat') or not req_dict.get('hospital_lng'):
        req_dict['hospital_lat'] = 13.0827
        req_dict['hospital_lng'] = 80.2707

    dist = calculate_distance(
        req_dict['patient_lat'], req_dict['patient_lng'],
        req_dict['hospital_lat'], req_dict['hospital_lng']
    )
    req_dict['distance_km'] = dist
    req_dict['eta_minutes'] = max(2, int((dist / 40.0) * 60) + 3)
    req_dict['google_maps_url'] = f"https://www.google.com/maps/dir/?api=1&origin={req_dict['patient_lat']},{req_dict['patient_lng']}&destination={req_dict['hospital_lat']},{req_dict['hospital_lng']}&travelmode=driving"
    return req_dict

def get_emergency_request_by_id(request_id):
    """Fetches single emergency request details by ID."""
    db = get_db()
    try:
        r_id = int(request_id)
        doc = db.emergency_requests.find_one({'id': r_id})
        if not doc:
            return None
        r = _clean_doc(doc)
        h = get_hospital_by_id(r.get('hospital_id'))
        if h:
            r['hospital_address'] = h.get('address', '')
            r['hospital_contact'] = h.get('contact', '')
            r['hospital_lat'] = h.get('latitude', 13.0827)
            r['hospital_lng'] = h.get('longitude', 80.2707)
        return _enrich_request_coords(r)
    except (ValueError, TypeError):
        return None

def get_patient_requests(user_id):
    """Fetches emergency requests submitted by a specific patient."""
    db = get_db()
    docs = list(db.emergency_requests.find({'user_id': user_id}).sort('id', -1))
    results = []
    for d in docs:
        r = _clean_doc(d)
        h = get_hospital_by_id(r.get('hospital_id'))
        if h:
            r['hospital_lat'] = h.get('latitude', 13.0827)
            r['hospital_lng'] = h.get('longitude', 80.2707)
        results.append(_enrich_request_coords(r))
    return results

def get_all_emergency_requests():
    """Fetches all emergency requests for admin portal."""
    db = get_db()
    docs = list(db.emergency_requests.find().sort('id', -1))
    results = []
    for d in docs:
        r = _clean_doc(d)
        h = get_hospital_by_id(r.get('hospital_id'))
        if h:
            r['hospital_address'] = h.get('address', '')
            r['hospital_contact'] = h.get('contact', '')
            r['hospital_lat'] = h.get('latitude', 13.0827)
            r['hospital_lng'] = h.get('longitude', 80.2707)
        results.append(_enrich_request_coords(r))
    return results

def update_request_status(request_id, new_status):
    """Updates status of an emergency request ('Approved', 'Completed', 'Cancelled')."""
    db = get_db()
    try:
        r_id = int(request_id)
        db.emergency_requests.update_one({'id': r_id}, {'$set': {'status': new_status}})
        return True
    except (ValueError, TypeError):
        return False
