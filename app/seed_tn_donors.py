"""Idempotent Tamil Nadu demo donor data (25 donors across TN districts).

These records are safe demo/community accounts (no real personal data).
They are inserted only when missing, so they remain stable across restarts.
"""

from __future__ import annotations

from datetime import date

from app.extensions import db
from app.models import User

DEFAULT_DONOR_PASSWORD = "Donor@12345"

# 25 donors covering major Tamil Nadu districts.
TN_DONORS = [
    # full_name, email, phone, blood_group, city(district), area, gender, dob
    ("Arun Kumar", "tn.donor01@bloodlink.local", "9876501001", "O+", "Chennai", "T. Nagar", "male", date(1996, 5, 12)),
    ("Priya Lakshmi", "tn.donor02@bloodlink.local", "9876501002", "A+", "Coimbatore", "Gandhipuram", "female", date(1998, 8, 3)),
    ("Karthik Raja", "tn.donor03@bloodlink.local", "9876501003", "B+", "Madurai", "Anna Nagar", "male", date(1995, 1, 21)),
    ("Divya Bharathi", "tn.donor04@bloodlink.local", "9876501004", "AB+", "Tiruchirappalli", "Srirangam", "female", date(1999, 11, 9)),
    ("Senthil Nathan", "tn.donor05@bloodlink.local", "9876501005", "O-", "Salem", "Fairlands", "male", date(1992, 4, 30)),
    ("Meena Kumari", "tn.donor06@bloodlink.local", "9876501006", "A-", "Tirunelveli", "Palayamkottai", "female", date(1997, 2, 14)),
    ("Vigneshwaran S", "tn.donor07@bloodlink.local", "9876501007", "B-", "Tiruppur", "Avinashi Road", "male", date(1994, 7, 18)),
    ("Anitha R", "tn.donor08@bloodlink.local", "9876501008", "AB-", "Erode", "Perundurai Road", "female", date(2000, 3, 6)),
    ("Suresh Babu", "tn.donor09@bloodlink.local", "9876501009", "O+", "Vellore", "Katpadi", "male", date(1991, 12, 25)),
    ("Keerthana M", "tn.donor10@bloodlink.local", "9876501010", "A+", "Thoothukudi", "Millerpuram", "female", date(1998, 6, 1)),
    ("Prakash V", "tn.donor11@bloodlink.local", "9876501011", "B+", "Thanjavur", "Medical College Road", "male", date(1993, 9, 10)),
    ("Nandhini S", "tn.donor12@bloodlink.local", "9876501012", "O+", "Dindigul", "Nehruji Nagar", "female", date(1996, 10, 27)),
    ("Manikandan P", "tn.donor13@bloodlink.local", "9876501013", "A+", "Kanchipuram", "Little Kanchipuram", "male", date(1990, 8, 15)),
    ("Sowmya R", "tn.donor14@bloodlink.local", "9876501014", "B-", "Tiruvallur", "Avadi", "female", date(1997, 1, 5)),
    ("Ramesh K", "tn.donor15@bloodlink.local", "9876501015", "AB+", "Cuddalore", "Manjakuppam", "male", date(1989, 4, 2)),
    ("Harini V", "tn.donor16@bloodlink.local", "9876501016", "O-", "Kanyakumari", "Nagercoil", "female", date(1999, 12, 19)),
    ("Ajith Kumar", "tn.donor17@bloodlink.local", "9876501017", "A-", "Namakkal", "Paramathi Road", "male", date(1995, 5, 8)),
    ("Pavithra D", "tn.donor18@bloodlink.local", "9876501018", "B+", "Karur", "Thanthonimalai", "female", date(2001, 2, 22)),
    ("Balaji T", "tn.donor19@bloodlink.local", "9876501019", "O+", "Sivaganga", "Karaikudi", "male", date(1994, 3, 11)),
    ("Revathi K", "tn.donor20@bloodlink.local", "9876501020", "A+", "Virudhunagar", "Sivakasi", "female", date(1996, 7, 29)),
    ("Gokul R", "tn.donor21@bloodlink.local", "9876501021", "B+", "Ranipet", "Walajapet", "male", date(1998, 9, 4)),
    ("Saranya P", "tn.donor22@bloodlink.local", "9876501022", "O-", "Tenkasi", "Shencottai", "female", date(1997, 11, 16)),
    ("Muthu Selvan", "tn.donor23@bloodlink.local", "9876501023", "AB+", "Krishnagiri", "Hosur", "male", date(1992, 6, 20)),
    ("Deepa N", "tn.donor24@bloodlink.local", "9876501024", "A+", "Nagapattinam", "Mayiladuthurai Road", "female", date(1999, 4, 7)),
    ("Vijay Anand", "tn.donor25@bloodlink.local", "9876501025", "O+", "Ramanathapuram", "Paramakudi", "male", date(1993, 1, 30)),
]


def ensure_tamilnadu_donors(password: str = DEFAULT_DONOR_PASSWORD) -> dict:
    """Create the 25 TN demo donors if they do not already exist.

    Returns counts so callers can log/report safely.
    """
    created = 0
    existing = 0
    for full_name, email, phone, blood_group, city, area, gender, dob in TN_DONORS:
        email_norm = email.lower().strip()
        user = User.query.filter_by(email=email_norm).first()
        if user:
            existing += 1
            # Keep key fields consistent (safe demo data).
            user.full_name = full_name
            user.phone = phone
            user.blood_group = blood_group
            user.city = city
            user.area = area
            user.gender = gender
            user.date_of_birth = dob
            user.is_donor = True
            user.is_available = True
            user.status = "active"
            user.role = "user"
            user.email_verified = True
            continue

        user = User(
            full_name=full_name,
            email=email_norm,
            phone=phone,
            blood_group=blood_group,
            city=city,
            area=area,
            gender=gender,
            date_of_birth=dob,
            is_donor=True,
            is_available=True,
            status="active",
            role="user",
            email_verified=True,
        )
        user.set_password(password)
        db.session.add(user)
        created += 1

    db.session.commit()
    return {"created": created, "existing": existing, "total": len(TN_DONORS)}
