"""
Database Seed Script
Run from the backend/ directory: python seed.py
Creates tables and populates with sample HCPs, brochures, and one example interaction.
"""
import sys
import os
import datetime

# Ensure the parent directory is in the path so `app` package can be imported
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import engine, SessionLocal, Base
from app.models import HCP, ProductBrochure, Interaction


def seed_database():
    print("🔄 Recreating database tables...")
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # ── Seed Healthcare Professionals ──
        hcps = [
            HCP(
                name="Dr. Michael Patel",
                specialty="Cardiology",
                hospital="Metro Heart & Vascular Institute",
                email="michael.patel@metroheart.com",
                phone="555-0120",
            ),
            HCP(
                name="Dr. Sarah Jenkins",
                specialty="Oncology",
                hospital="St. Jude Cancer Research Center",
                email="s.jenkins@stjude.org",
                phone="555-0133",
            ),
            HCP(
                name="Dr. Emily Stone",
                specialty="Pediatrics",
                hospital="Children's Wellness Clinic",
                email="emily.stone@childrens.org",
                phone="555-0145",
            ),
            HCP(
                name="Dr. David Kim",
                specialty="Neurology",
                hospital="Central Neuroscience Lab",
                email="d.kim@centralneuro.org",
                phone="555-0156",
            ),
            HCP(
                name="Dr. Lisa Warren",
                specialty="Endocrinology",
                hospital="Endocrine Care Associates",
                email="lisa.warren@endocrinecare.com",
                phone="555-0178",
            ),
        ]
        print("👤 Seeding HCPs...")
        db.add_all(hcps)
        db.commit()

        # ── Seed Product Brochures ──
        brochures = [
            ProductBrochure(name="CardioVast 10mg Brochure", product_category="Cardiovascular"),
            ProductBrochure(name="OncoShield Treatment Guide", product_category="Oncology"),
            ProductBrochure(name="Pediatrix Growth Guide", product_category="Pediatrics"),
            ProductBrochure(name="NeuroMax Efficacy Report", product_category="Neurology"),
            ProductBrochure(name="DiaShield Treatment Guide", product_category="Endocrinology"),
        ]
        print("📄 Seeding product brochures...")
        db.add_all(brochures)
        db.commit()

        # ── Seed a Sample Completed Interaction ──
        patel = db.query(HCP).filter_by(name="Dr. Michael Patel").first()
        if patel:
            interaction = Interaction(
                hcp_id=patel.id,
                date=datetime.datetime.utcnow() - datetime.timedelta(days=2),
                sentiment="Positive",
                summary="Discussed clinical trial outcomes of CardioVast 10mg. Doctor requested copies of the patient efficacy handbook.",
                brochures_shared='["CardioVast 10mg Brochure"]',
                followup_date=datetime.datetime.utcnow() + datetime.timedelta(days=7),
                followup_notes="Deliver printed efficacy handbooks to his office.",
                status="Completed",
            )
            db.add(interaction)
            db.commit()

        print("✅ Database seeded successfully!")
        print(f"   → {len(hcps)} HCPs")
        print(f"   → {len(brochures)} Product Brochures")
        print(f"   → 1 Sample Interaction")

    except Exception as e:
        print(f"❌ Error during seeding: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
