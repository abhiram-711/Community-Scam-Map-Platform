"""
Seed Data Generator for Local Development and Demonstrations.
Creates realistic scam reports, adversarial attack attempts, and verified businesses.
"""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from datetime import datetime, timedelta, timezone
from backend.app.database import SessionLocal, init_db
from backend.app.models import Report, IdentifierSummary, Challenge
from backend.app.trust_engine import trust_engine
from backend.app.normalization import normalize_identifier, mask_identifier

def seed():
    init_db()
    db = SessionLocal()
    
    # Clean old data
    db.query(Report).delete()
    db.query(IdentifierSummary).delete()
    db.query(Challenge).delete()
    db.commit()

    now = datetime.now(timezone.utc)
    print("Seeding database with realistic scam incidents and adversarial test cases...")

    # Case 1: Real Genuine Scam Wave - Digital Arrest (+91 98765 43210)
    # 7 distinct reporters across distinct IPs in HSR Layout (560102)
    scam_number = "+91 98765 43210"
    norm_type, norm_val = normalize_identifier("phone", scam_number)
    case_id = f"case_phone_{abs(hash(norm_val)) % 100000000}"

    reporters = [
        ("r_user_01", "103.21.58", "Video call from man in police uniform claiming narcotics parcel", 2),
        ("r_user_02", "14.139.12", "Threatened with digital arrest for FedEx courier in my name", 3),
        ("r_user_03", "49.207.18", "Demanded ₹2 lakh transfer to RBI verification account", 1),
        ("r_user_04", "157.48.91", "Kept on Skype call for 4 hours claiming CBI inquiry", 4),
        ("r_user_05", "106.51.22", "Sent fake arrest warrant PDF on WhatsApp with police logo", 2),
        ("r_user_06", "182.73.44", "Pretended to be Mumbai crime branch officer", 5),
        ("r_user_07", "117.211.8", "Demanded instant RTGS transfer to avoid immediate raid", 1),
    ]

    for idx, (rep_id, ip, note, days_ago) in enumerate(reporters):
        occ_time = now - timedelta(days=days_ago, hours=idx * 2)
        r = Report(
            report_id=f"rep_da_{idx+1:03d}",
            case_id=case_id,
            occurred_at=occ_time,
            reported_at=occ_time + timedelta(minutes=15),
            reporter_id=rep_id,
            ip_prefix=ip,
            channel="Phone call",
            scam_type="digital-arrest",
            identifier_type=norm_type,
            identifier_value=scam_number,
            normalized_value=norm_val,
            masked_display_value=mask_identifier(norm_type, norm_val, idx + 1),
            pincode="560102",
            locality="HSR Layout",
            city="Bengaluru",
            note=note,
            has_screenshot=(idx % 2 == 0),
            amount_lost_inr=50000.0 if idx == 0 else 0.0,
            is_accepted=True,
            is_merged=(idx > 0),
            trust_score=1.0,
            trust_reason="Independent report with distinct signals"
        )
        db.add(r)
    db.commit()

    # Compute summary for Case 1
    v1 = trust_engine.compute_identifier_verdict(db, norm_type, norm_val)
    s1 = IdentifierSummary(
        identifier_type=norm_type,
        normalized_value=norm_val,
        case_id=case_id,
        raw_report_count=v1["raw_report_count"],
        accepted_report_count=v1["accepted_report_count"],
        distinct_reporters=v1["distinct_reporters"],
        first_seen=now - timedelta(days=5),
        last_seen=now - timedelta(days=1),
        primary_scam_type="digital-arrest",
        verdict=v1["verdict"],
        confidence_score=v1["confidence_score"],
        is_challenged=False
    )
    db.add(s1)

    # Case 2: Adversarial Attack - 1 user reporting 6 times (+91 91234 56789)
    # Should result in distinct_reporters = 1, SUSPICIOUS, never KNOWN_SCAM!
    spam_number = "+91 91234 56789"
    n_type2, n_val2 = normalize_identifier("phone", spam_number)
    case_id2 = f"case_phone_{abs(hash(n_val2)) % 100000000}"
    for i in range(6):
        occ_time = now - timedelta(hours=i * 2 + 1)
        r = Report(
            report_id=f"rep_spam_{i+1:03d}",
            case_id=case_id2,
            occurred_at=occ_time,
            reported_at=occ_time + timedelta(minutes=5),
            reporter_id="r_lone_spammer", # Same reporter!
            ip_prefix="49.206.11",
            channel="SMS or WhatsApp",
            scam_type="investment-group",
            identifier_type=n_type2,
            identifier_value=spam_number,
            normalized_value=n_val2,
            masked_display_value=mask_identifier(n_type2, n_val2, 1), # Distinct is 1
            pincode="560038",
            locality="Indiranagar",
            city="Bengaluru",
            note=f"Spam repeated report attempt {i+1}",
            is_accepted=True,
            is_merged=(i > 0),
            trust_score=0.3,
            trust_reason="Repeat report by same user"
        )
        db.add(r)
    db.commit()

    v2 = trust_engine.compute_identifier_verdict(db, n_type2, n_val2)
    s2 = IdentifierSummary(
        identifier_type=n_type2,
        normalized_value=n_val2,
        case_id=case_id2,
        raw_report_count=v2["raw_report_count"],
        accepted_report_count=v2["accepted_report_count"],
        distinct_reporters=v2["distinct_reporters"],
        first_seen=now - timedelta(hours=12),
        last_seen=now - timedelta(hours=1),
        primary_scam_type="investment-group",
        verdict=v2["verdict"], # Expect SUSPICIOUS
        confidence_score=v2["confidence_score"],
        is_challenged=False
    )
    db.add(s2)

    # Case 3: Phishing UPI ID with active challenge under review
    # UPI: fastloan@paytm
    upi_val = "fastloan@paytm"
    n_type3, n_val3 = normalize_identifier("upi", upi_val)
    case_id3 = f"case_upi_{abs(hash(n_val3)) % 100000000}"
    
    # 3 independent reports
    for idx, (u_id, ip) in enumerate([("r_u1", "103.11.1"), ("r_u2", "103.11.2"), ("r_u3", "14.1.2.3")]):
        r = Report(
            report_id=f"rep_upi_{idx+1}",
            case_id=case_id3,
            occurred_at=now - timedelta(days=idx+1),
            reported_at=now - timedelta(days=idx+1),
            reporter_id=u_id,
            ip_prefix=ip,
            channel="UPI request",
            scam_type="upi-refund-qr",
            identifier_type=n_type3,
            identifier_value=upi_val,
            normalized_value=n_val3,
            masked_display_value=mask_identifier(n_type3, n_val3, 3),
            pincode="560034",
            locality="Koramangala",
            city="Bengaluru",
            note="Fake refund QR request sent on WhatsApp",
            is_accepted=True,
            is_merged=(idx > 0),
            trust_score=0.9,
            trust_reason="Independent report"
        )
        db.add(r)
    db.commit()

    # Add active challenge
    chal = Challenge(
        challenge_id="chal_test_001",
        identifier_type=n_type3,
        identifier_value=upi_val,
        normalized_value=n_val3,
        claimant_name="FastLoan Financial Services Ltd",
        contact_email="legal@fastloan.example.com",
        proof_note="Registered NBFC partner ID and authorization letter attached.",
        status="under_review"
    )
    db.add(chal)
    db.commit()

    v3 = trust_engine.compute_identifier_verdict(db, n_type3, n_val3)
    s3 = IdentifierSummary(
        identifier_type=n_type3,
        normalized_value=n_val3,
        case_id=case_id3,
        raw_report_count=v3["raw_report_count"],
        accepted_report_count=v3["accepted_report_count"],
        distinct_reporters=v3["distinct_reporters"],
        first_seen=now - timedelta(days=3),
        last_seen=now - timedelta(days=1),
        primary_scam_type="upi-refund-qr",
        verdict=v3["verdict"], # Expect SUSPICIOUS because challenged!
        confidence_score=v3["confidence_score"],
        is_challenged=True,
        active_challenge_id="chal_test_001"
    )
    db.add(s3)

    # Case 4: Recent Spike in HSR Layout (560102) to trigger SPIKE alert
    # Add 6 reports in last 24 hours
    for k in range(6):
        occ_time = now - timedelta(hours=k * 3 + 1)
        r = Report(
            report_id=f"rep_spike_{k+1}",
            case_id="case_spike_cluster",
            occurred_at=occ_time,
            reported_at=occ_time,
            reporter_id=f"r_spike_user_{k+1}",
            ip_prefix=f"103.55.{k+10}",
            channel="Phone call",
            scam_type="digital-arrest",
            identifier_type="phone",
            identifier_value=f"+91 99000 1122{k}",
            normalized_value=f"+91990001122{k}",
            masked_display_value=f"99XXXXX22{k}",
            pincode="560102",
            locality="HSR Layout",
            city="Bengaluru",
            note="Fake police video call scam attempt",
            is_accepted=True,
            is_merged=False,
            trust_score=1.0,
            trust_reason="Independent report"
        )
        db.add(r)

    # Case 5: NEW_TYPE in Indiranagar (560038)
    # Add a job-offer scam occurred 2 hours ago (never seen in 560038 before)
    r_new_type = Report(
        report_id="rep_newtype_01",
        case_id="case_newtype_job",
        occurred_at=now - timedelta(hours=2),
        reported_at=now - timedelta(hours=2),
        reporter_id="r_job_victim",
        ip_prefix="122.166.4",
        channel="SMS or WhatsApp",
        scam_type="job-offer",
        identifier_type="phone",
        identifier_value="+91 98888 77777",
        normalized_value="+919888877777",
        masked_display_value="98XXXXX777",
        pincode="560038",
        locality="Indiranagar",
        city="Bengaluru",
        note="Telegram task job scam asking for deposit before withdrawing profit",
        is_accepted=True,
        is_merged=False,
        trust_score=1.0,
        trust_reason="Independent report"
    )
    db.add(r_new_type)

    # Add 1 digital-arrest in Indiranagar to bring total to 8 reports with diverse types
    r_indi_da = Report(
        report_id="rep_indi_da_01",
        case_id="case_indi_da",
        occurred_at=now - timedelta(hours=4),
        reported_at=now - timedelta(hours=4),
        reporter_id="r_indi_da_user",
        ip_prefix="122.166.9",
        channel="Phone call",
        scam_type="digital-arrest",
        identifier_type="phone",
        identifier_value="+91 98888 66666",
        normalized_value="+919888866666",
        masked_display_value="98XXXXX666",
        pincode="560038",
        locality="Indiranagar",
        city="Bengaluru",
        note="Imposter Skype call claiming customs parcel seized with illegal contents",
        is_accepted=True,
        is_merged=False,
        trust_score=1.0,
        trust_reason="Independent report"
    )
    db.add(r_indi_da)

    # Additional clusters across major metro hubs for rich multi-city map demonstration
    metro_seeds = [
        # Hauz Khas, Delhi (110016)
        ("110016", "Hauz Khas", "Delhi", "courier-customs", "Phone call", "+91 97111 22334", "Fake DHL customs call claiming drugs fine", 4),
        ("110016", "Hauz Khas", "Delhi", "fake-kyc-link", "SMS or WhatsApp", "+91 97111 22335", "SMS warning power cut unless KYC updated", 2),
        # Bandra West, Mumbai (400050)
        ("400050", "Bandra West", "Mumbai", "investment-group", "SMS or WhatsApp", "+91 98200 44556", "VIP stock trading WhatsApp group", 5),
        ("400050", "Bandra West", "Mumbai", "sextortion", "Phone call", "+91 98200 44557", "Video call extortion threat", 2),
        # Madhapur, Hyderabad (500081)
        ("500081", "Madhapur", "Hyderabad", "job-offer", "SMS or WhatsApp", "+91 94400 88990", "Part-time YouTube likes hotel reviews job", 4),
        ("500081", "Madhapur", "Hyderabad", "upi-refund-qr", "UPI request", "+91 94400 88991", "QR code sent on OLX claiming advance payment", 3),
    ]

    for pcode, loc, cty, stype, chan, ival, nte, cnt in metro_seeds:
        norm_t, norm_v = normalize_identifier("phone", ival)
        for sub_i in range(cnt):
            sub_occ = now - timedelta(days=sub_i % 3 + 1, hours=sub_i * 3)
            r_seed = Report(
                report_id=f"rep_{pcode}_{stype[:4]}_{sub_i+1}",
                case_id=f"case_{pcode}_{stype}",
                occurred_at=sub_occ,
                reported_at=sub_occ,
                reporter_id=f"r_rep_{pcode}_{sub_i+1}",
                ip_prefix=f"103.{int(pcode[:3]) % 100}.{sub_i+10}",
                channel=chan,
                scam_type=stype,
                identifier_type=norm_t,
                identifier_value=ival,
                normalized_value=norm_v,
                masked_display_value=mask_identifier(norm_t, norm_v, sub_i + 1),
                pincode=pcode,
                locality=loc,
                city=cty,
                note=nte,
                is_accepted=True,
                is_merged=(sub_i > 0),
                trust_score=1.0,
                trust_reason="Community reported incident"
            )
            db.add(r_seed)

    db.commit()

    print("Seed complete!")
    print(f"Total reports: {db.query(Report).count()}")
    print(f"Total summaries: {db.query(IdentifierSummary).count()}")
    print(f"Total challenges: {db.query(Challenge).count()}")
    db.close()

if __name__ == "__main__":
    seed()
