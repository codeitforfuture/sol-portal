# SOL IV-Year Dissertation Marks Management Portal

A secure, decoupled full-stack web application designed for the School of Open Learning (SOL), University of Delhi, to manage the evaluation and marks entry of IV-Year dissertation students.

## 🏗️ Architecture
*   **Frontend:** Vanilla HTML/CSS/JavaScript (Hosted on Netlify)
*   **Backend:** Python Flask REST API (Hosted on Render)
*   **Database:** SQLite (via SQLAlchemy ORM)
*   **Security:** JWT (JSON Web Tokens) for stateless authentication and Role-Based Access Control (RBAC).

## 🚀 How to Run Locally

### 1. Backend Setup
```bash
cd backend
python -m venv venv
# Activate venv (Windows: .\venv\Scripts\activate | Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env
python seed.py    # Creates sample users and data
python wsgi.py    # Starts backend on http://127.0.0.1:5000