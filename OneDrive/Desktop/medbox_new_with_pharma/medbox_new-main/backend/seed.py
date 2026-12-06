"""Seed data — mirrors the frontend's src/data/seed.js so a fresh
backend and a fresh frontend agree on what the demo library looks like."""
from datetime import datetime, timedelta

from backend import models
from backend.security import hash_password


def seed_if_empty(db):
    # Default local-demo patient account. It is kept separate from the
    # manufacturer account below so each sign-in opens the correct portal.
    demo_patient = (
        db.query(models.User).filter(models.User.id == "u-patient-demo-hi").first()
        or db.query(models.User).filter(models.User.email == "hi@gmail.com").first()
    )
    if not demo_patient:
        demo_patient = models.User(id="u-patient-demo-hi")
        db.add(demo_patient)
    demo_patient.email = "hi@gmail.com"
    demo_patient.password_hash = hash_password("trees")
    demo_patient.display_name = "Demo Patient"
    demo_patient.role = "primary_user"
    db.commit()

    # A deliberately simple local-demo account for presenting the separate
    # manufacturer portal.  Keep this outside the empty-database block so it
    # is also added to existing developer databases on their next restart.
    # Do not use these credentials outside a local/demo environment.
    demo_pharma = (
        db.query(models.User).filter(models.User.id == "u-pharma-demo-hello").first()
        or db.query(models.User).filter(models.User.email == "hello@gmail.com").first()
    )
    if not demo_pharma:
        demo_pharma = models.User(id="u-pharma-demo-hello")
        db.add(demo_pharma)
    demo_pharma.email = "hello@gmail.com"
    demo_pharma.password_hash = hash_password("world")
    demo_pharma.display_name = "MedBox Pharma"
    demo_pharma.role = "pharma"
    db.commit()

    if db.query(models.User).count() == 0:
        db.add_all(
            [
                models.User(
                    id="u-maya-001",
                    email="maya.lin@medbox.health",
                    password_hash=hash_password("securePass123"),
                    display_name="Maya Lin",
                    role="primary_user",
                ),
                models.User(
                    id="u-caregiver-002",
                    email="dr.jenkins@medbox.health",
                    password_hash=hash_password("caregiverPass123"),
                    display_name="Dr. Sarah Jenkins",
                    role="caregiver",
                ),
            ]
        )
        db.commit()

    if db.query(models.Medicine).count() == 0:
        meds = [
            models.Medicine(
                id="m-paracetamol",
                name="Paracetamol",
                strength="500 mg",
                form="Tablet",
                frequency="daily",
                time="8:00 PM",
                instructions="1 tablet · after dinner",
                color="mint",
                expiry="Nov 2027",
                stock=4,
                max_stock=30,
                added_at="2026-06-02",
            ),
            models.Medicine(
                id="m-vitamind",
                name="Vitamin D3",
                strength="1000 IU",
                form="Softgel",
                frequency="weekly",
                time="9:00 AM",
                instructions="1 softgel · Sundays, with breakfast",
                color="lime",
                expiry="Jan 2028",
                stock=18,
                max_stock=60,
                added_at="2026-05-14",
            ),
            models.Medicine(
                id="m-amlodipine",
                name="Amlodipine",
                strength="5 mg",
                form="Tablet",
                frequency="daily",
                time="9:00 AM",
                instructions="1 tablet · every morning",
                color="coral",
                expiry="Mar 2027",
                stock=2,
                max_stock=30,
                added_at="2026-04-28",
            ),
        ]
        db.add_all(meds)
        db.commit()

        db.add_all(
            [
                models.Reminder(
                    id="rem-1",
                    med_id="m-paracetamol",
                    med_name="Paracetamol",
                    dosage="500 mg",
                    quantity="1 tablet",
                    time="8:00 PM",
                    frequency="daily",
                    is_active=True,
                ),
                models.Reminder(
                    id="rem-2",
                    med_id="m-amlodipine",
                    med_name="Amlodipine",
                    dosage="5 mg",
                    quantity="1 tablet",
                    time="9:00 AM",
                    frequency="daily",
                    is_active=True,
                ),
            ]
        )
        db.commit()

    if db.query(models.Vital).count() == 0:
        for i in range(6, -1, -1):
            d = datetime.now() - timedelta(days=i)
            db.add(
                models.Vital(
                    date=d.strftime("%a"),
                    bp_systolic=120 + (i % 5),
                    bp_diastolic=80 + (i % 3),
                    glucose=95 + (i % 7),
                    pulse=72 + (i % 4),
                )
            )
        db.commit()
