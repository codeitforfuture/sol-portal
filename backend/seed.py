import os
from datetime import date
from app import create_app
from extensions import db
from models import UserAccount, Faculty, AcademicSession, Programme, Student, Allocation, MarksRecord

env = os.getenv("FLASK_ENV", "development").lower()
if env not in ("development", "production", "testing"):
    env = "development"
app = create_app(env)

with app.app_context():
    if UserAccount.query.first():
        print("Data already exists — skipping seed.")
        raise SystemExit(0)

    tic = UserAccount(full_name="TIC Administrator", email="admin@sol.du.ac.in", role="TIC", is_active=True)
    tic.set_password("Admin@12345")
    principal = UserAccount(full_name="Principal, SOL", email="principal@sol.du.ac.in", role="PRINCIPAL", is_active=True)
    principal.set_password("Password@123")

    db.session.add_all([tic, principal])
    db.session.flush()

    faculty_defs = [
        ("Dr. Anil Sharma", "internal1@sol.du.ac.in", "INTERNAL", "EMP-I-001"),
        ("Dr. Meera Iyer", "internal2@sol.du.ac.in", "INTERNAL", "EMP-I-002"),
        ("Prof. Rajesh Verma", "external1@sol.du.ac.in", "EXTERNAL", "EMP-E-001"),
        ("Dr. Sunita Rao", "external2@sol.du.ac.in", "EXTERNAL", "EMP-E-002"),
    ]
    for name, email, cat, code in faculty_defs:
        u = UserAccount(full_name=name, email=email, role="INTERNAL" if cat == "INTERNAL" else "EXTERNAL", is_active=True)
        u.set_password("Password@123")
        db.session.add(u)
        db.session.flush()
        db.session.add(Faculty(user_id=u.user_id, faculty_category=cat, employee_code=code))

    session = AcademicSession(session_name="2025-26", start_date=date(2025, 7, 1), end_date=date(2026, 6, 30), is_active=True)
    prog1 = Programme(programme_name="BA (Hons) English", programme_code="BAE")
    prog2 = Programme(programme_name="BA (Hons) Political Science", programme_code="BAP")
    db.session.add_all([session, prog1, prog2])
    db.session.commit()

    students = [
        ("ENR2025001", "SOL001", "Aarav Mehta", prog1, "UPC-ENG-401", "Dissertation"),
        ("ENR2025002", "SOL002", "Diya Kapoor", prog1, "UPC-ENG-401", "Dissertation"),
        ("ENR2025003", "SOL003", "Rohan Singh", prog1, "UPC-ENG-401", "Dissertation"),
        ("ENR2025004", "SOL004", "Priya Nair", prog1, "UPC-ENG-401", "Dissertation"),
        ("ENR2025005", "SOL005", "Kabir Joshi", prog2, "UPC-POL-401", "Dissertation"),
        ("ENR2025006", "SOL006", "Ananya Gupta", prog2, "UPC-POL-401", "Dissertation"),
        ("ENR2025007", "SOL007", "Vikram Desai", prog2, "UPC-POL-401", "Dissertation"),
        ("ENR2025008", "SOL008", "Isha Reddy", prog2, "UPC-POL-401", "Dissertation"),
        ("ENR2025009", "SOL009", "Arjun Bhatt", prog1, "UPC-ENG-401", "Dissertation"),
        ("ENR2025010", "SOL010", "Sneha Patel", prog2, "UPC-POL-401", "Dissertation"),
    ]
    for enr, roll, name, prog, upc, subj in students:
        db.session.add(Student(session_id=session.session_id, programme_id=prog.programme_id, enrollment_no=enr, sol_roll_no=roll, student_name=name, upc=upc, subject_name=subj))
    db.session.commit()

    all_students = Student.query.order_by(Student.student_id).all()
    internal_fac = Faculty.query.filter_by(faculty_category="INTERNAL").all()
    external_fac = Faculty.query.filter_by(faculty_category="EXTERNAL").all()

    for idx, s in enumerate(all_students):
        i_fac = internal_fac[idx % len(internal_fac)]
        e_fac = external_fac[idx % len(external_fac)]
        db.session.add(Allocation(student_id=s.student_id, faculty_id=i_fac.faculty_id, category="INTERNAL", assigned_by=tic.user_id, is_active=True))
        db.session.add(Allocation(student_id=s.student_id, faculty_id=e_fac.faculty_id, category="EXTERNAL", assigned_by=tic.user_id, is_active=True))
        if idx < 2:
            db.session.add(MarksRecord(student_id=s.student_id, faculty_id=i_fac.faculty_id, category="INTERNAL", marks_value=250, submission_status="SUBMITTED"))
            db.session.add(MarksRecord(student_id=s.student_id, faculty_id=e_fac.faculty_id, category="EXTERNAL", marks_value=80, submission_status="SUBMITTED"))
        else:
            db.session.add(MarksRecord(student_id=s.student_id, faculty_id=i_fac.faculty_id, category="INTERNAL", submission_status="DRAFT"))
            db.session.add(MarksRecord(student_id=s.student_id, faculty_id=e_fac.faculty_id, category="EXTERNAL", submission_status="DRAFT"))
    db.session.commit()

    print("Seed complete.")
    print("  TIC:       admin@sol.du.ac.in / Admin@12345")
    print("  Internal:  internal1@sol.du.ac.in / Password@123")
    print("  External:  external1@sol.du.ac.in / Password@123")
    print("  Principal: principal@sol.du.ac.in / Password@123")