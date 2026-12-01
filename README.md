# Real-Time Hospital Bed and ICU Availability System

A complete working web application prototype designed for real-time monitoring, patient authentication, emergency matching, and reservation of hospital resources (General Beds, ICU Beds, Ventilators, and Emergency Trauma Capacity).

Built with **Python (Flask)**, **SQLite3**, **Vanilla CSS** (Dark Futuristic Healthcare Aesthetic), and **Vanilla JavaScript**.

---

## 📁 Complete Folder Structure

```text
hospital-resource-system/
│
├── app.py                      # Main Flask web server & REST API endpoints
├── database.py                 # SQLite database schema, user roles, emergency requests & seed data
├── requirements.txt            # Python project dependencies
├── README.md                   # Project documentation & execution guide
│
├── models/
│   └── matching.py             # Emergency Resource Matching Scoring Algorithm
│
├── templates/                  # HTML5 Jinja2 Templates
│   ├── index.html              # Main Real-Time Dashboard
│   ├── hospitals.html          # Hospital Directory & Search Page
│   ├── hospital_details.html   # Detailed Hospital Capacity & Breakdown View
│   ├── emergency.html          # Emergency Patient Intake & Matching Page
│   ├── patient_dashboard.html  # Patient Portal (Profile & Emergency Request Tracking)
│   ├── admin.html              # Hospital Admin Resource Update Console
│   ├── login.html              # Unified Login Authentication Page (Patient & Admin)
│   └── register.html           # Patient Account Registration Page
│
├── static/
│   ├── css/
│   │   └── style.css           # Dark futuristic healthcare theme (Cyan/Teal glow)
│   │
│   ├── js/
│   │   ├── dashboard.js        # Live dashboard filtering & stats update
│   │   ├── emergency.js        # AJAX emergency matching & bed reservation handler
│   │   └── admin.js            # Real-time resource update handler
│   │
│   └── images/
│       └── hospital-placeholder.png  # Hospital visual preview image
│
└── database/
    └── hospital.db             # Auto-generated SQLite Database File
```

---

## 📄 Patient & Admin Authentication Roles

### 👤 Patient Role
- **Login Credentials**: Username: `patient` | Password: `patient123`
- **Sign Up**: New patients can register at `/register` with full name, phone number, username, and password.
- **Capabilities**:
  - Run Emergency Resource Matching Algorithm.
  - Reserve emergency beds directly from matching results ("🚨 Reserve Bed").
  - View personal Patient Portal (`/patient-dashboard`) to track active reservation requests and admission status (`Pending Approval` / `Approved`).

### ⚙️ Admin Role
- **Login Credentials**: Username: `admin` | Password: `admin123`
- **Capabilities**:
  - Access Admin Management Console (`/admin`).
  - Update real-time bed, ICU, ventilator, and emergency room counts.
  - Review patient emergency bed requests.

---

## ⚡ Setup & Installation

### Step 1: Install Dependencies
Open a command prompt / terminal inside `hospital-resource-system` and run:

```bash
pip install -r requirements.txt
```

### Step 2: Run the Server

```bash
python app.py
```

Open your web browser and navigate to:
👉 **`http://127.0.0.1:5000`**

---

## 🧪 How to Test Patient Login & Bed Reservation

1. Go to **`http://127.0.0.1:5000/login`**.
2. Click **👤 Patient Login** (populates `patient` / `patient123`) and click **Log In**.
3. You will be redirected to the **Patient Portal** (`/patient-dashboard`).
4. Click **Emergency Match** (`/emergency`), enter location `Coimbatore`, and click **Find Best Match**.
5. Click **🚨 Reserve Bed / Request Admission** on the top matched hospital.
6. Return to your **Patient Portal** (`/patient-dashboard`) to view your new request status (**Pending Approval**).
