"""
Comprehensive Seed Data Generator for Community Scam Map.
Seeds realistic scam incidents across:
- Multiple Cities & PIN Codes (Bengaluru, Mumbai, Delhi, Hyderabad, Pune, Chennai, Kolkata, Ahmedabad, Jaipur, Lucknow, Kochi)
- All 4 Identifier Types (Phone, UPI, URL, SMS Sender ID)
- All 12 Scam Types (Digital Arrest, KYC Phishing, UPI Refund QR, Investment Group, Courier Customs, Task Job, Lottery, Loan App, Power Cut, Fake Care, OTP Call, Sextortion)
- Full Range of Trust Levels & Verdicts:
    1. Most Likely Scam (Score >= 7.0, Corroborated Multi-Victim)
    2. Likely Scam (Score 4.0 - 6.5, Corroborated with Proof)
    3. Unverified (Score 2.5 - 3.5, Recent Single Report)
    4. Auto-Rejected (Score < 2.5, Flagged for Moderator Audit)
    5. Business Dispute Under Review (Protected from KNOWN_SCAM)
    6. Verified Official Entity & Helplines (Pre-whitelisted Safe Harbor)
- Triggers active SPIKE alert in 560102 and NEW_TYPE alert in 560038
"""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from datetime import datetime, timedelta, timezone
from backend.app.database import SessionLocal, init_db
from backend.app.models import Report, IdentifierSummary, Challenge, ModerationAudit
from backend.app.trust_engine import trust_engine
from backend.app.normalization import normalize_identifier, mask_identifier
from backend.app.geo_areas import AREA_DATABASE

def seed():
    init_db()
    db = SessionLocal()
    
    print("Purging old records...")
    db.query(Report).delete()
    db.query(IdentifierSummary).delete()
    db.query(Challenge).delete()
    db.query(ModerationAudit).delete()
    db.commit()

    now = datetime.now(timezone.utc)
    print("Seeding database with multi-city, multi-channel, multi-severity scam data...")

    # Helper function to add a report
    def create_report(
        rep_id: str,
        case_id: str,
        occurred_delta_hours: float,
        reporter_id: str,
        ip: str,
        channel: str,
        scam_type: str,
        id_type: str,
        id_val: str,
        pincode: str,
        note: str,
        amount: float = 0.0,
        utr: str = None,
        has_screenshot: bool = False,
        is_accepted: bool = True,
        trust_score: float = 2.5,
        trust_rank: str = "UNVERIFIED",
        trust_reason: str = "Community report"
    ):
        norm_t, norm_v = normalize_identifier(id_type, id_val)
        occ_dt = now - timedelta(hours=occurred_delta_hours)
        area_info = AREA_DATABASE.get(pincode, {"area": "Urban Area", "city": "Metro"})

        cred_score = trust_score * 10.0 if trust_score <= 10.0 else trust_score
        abuse_score = 75.0 if not is_accepted else (5.0 if cred_score >= 70.0 else 15.0)
        assess = "POTENTIAL_COORDINATED_ABUSE" if not is_accepted else ("CREDIBLE" if cred_score >= 65.0 else "LOW_CONFIDENCE")
        conf_lvl = "HIGH" if cred_score >= 70.0 else ("MEDIUM" if cred_score >= 40.0 else "LOW")

        r = Report(
            report_id=rep_id,
            case_id=case_id,
            occurred_at=occ_dt,
            reported_at=occ_dt + timedelta(minutes=10),
            reporter_id=reporter_id,
            ip_prefix=ip,
            channel=channel,
            scam_type=scam_type,
            identifier_type=norm_t,
            identifier_value=id_val,
            normalized_value=norm_v,
            masked_display_value=mask_identifier(norm_t, norm_v, 1),
            pincode=pincode,
            locality=area_info["area"],
            city=area_info["city"],
            note=note,
            has_screenshot=has_screenshot,
            amount_lost_inr=amount,
            extracted_utr=utr,
            is_accepted=is_accepted,
            trust_score=cred_score,
            trust_rank=trust_rank,
            trust_reason=trust_reason,
            credibility_score=cred_score,
            abuse_risk_score=abuse_score,
            confidence_level=conf_lvl,
            assessment=assess,
            reason_codes="CORROBORATED_REPORT" if is_accepted else "FLAGGED_ABUSE"
        )
        db.add(r)
        return r

    # Helper to finalize summary
    def build_summary(id_type: str, id_val: str, is_challenged: bool = False, challenge_id: str = None):
        norm_t, norm_v = normalize_identifier(id_type, id_val)
        v = trust_engine.compute_identifier_verdict(db, norm_t, norm_v)
        case_id = f"case_{norm_t}_{abs(hash(norm_v)) % 100000000}"
        
        # Determine first seen / last seen
        reps = db.query(Report).filter(Report.normalized_value == norm_v, Report.is_accepted == True).all()
        f_seen = min((r.occurred_at for r in reps), default=now)
        l_seen = max((r.occurred_at for r in reps), default=now)

        summary = IdentifierSummary(
            identifier_type=norm_t,
            normalized_value=norm_v,
            case_id=case_id,
            raw_report_count=v["raw_report_count"],
            accepted_report_count=v["accepted_report_count"],
            distinct_reporters=v["distinct_reporters"],
            first_seen=f_seen,
            last_seen=l_seen,
            primary_scam_type=v["primary_scam_type"],
            verdict=v["verdict"],
            confidence_score=v["confidence_score"],
            is_challenged=is_challenged,
            active_challenge_id=challenge_id
        )
        db.add(summary)
        db.commit()

    # =========================================================================
    # 1. MOST LIKELY SCAM (Rank: MOST_LIKELY_SCAM, Score >= 7.0)
    # =========================================================================

    # 1A. Phone: +91 98765 43210 (Digital Arrest Scam - Bengaluru HSR Layout 560102)
    # 6 independent citizens from different IP subnets, 12-digit UTR, matches I4C advisory
    cid_da = "case_phone_9876543210"
    da_reporters = [
        ("r_da_01", "103.21.58", "Video call on WhatsApp from man dressed as Mumbai police officer demanding digital arrest bond", 12, 150000.0, "324567890123", True, 7.5, "MOST_LIKELY_SCAM", "Corroborated with valid payment receipt UTR"),
        ("r_da_02", "14.139.12", "Threatened that illegal narcotics were seized in a FedEx package bound for Taiwan", 28, 50000.0, "324567890124", True, 7.5, "MOST_LIKELY_SCAM", "Corroborated with payment receipt"),
        ("r_da_03", "49.207.18", "Kept on Skype call for 5 hours claiming CBI inquiry and money laundering investigation", 48, 0.0, None, False, 7.0, "MOST_LIKELY_SCAM", "Corroborated pattern"),
        ("r_da_04", "157.48.91", "Sent fake Supreme Court arrest warrant PDF with national emblem", 60, 0.0, None, True, 7.0, "MOST_LIKELY_SCAM", "Corroborated evidence"),
        ("r_da_05", "106.51.22", "Demanded instant RTGS transfer to RBI verification account to cancel arrest order", 72, 75000.0, "324567890125", True, 7.5, "MOST_LIKELY_SCAM", "Corroborated with valid UTR"),
        ("r_da_06", "182.73.44", "Posed as Crime Branch inspector demanding bank balance verification", 96, 0.0, None, False, 7.0, "MOST_LIKELY_SCAM", "Corroborated multi-victim")
    ]
    for rep in da_reporters:
        create_report(
            rep_id=f"rep_{rep[0]}",
            case_id=cid_da,
            occurred_delta_hours=rep[3],
            reporter_id=rep[0],
            ip=rep[1],
            channel="Phone call",
            scam_type="digital-arrest",
            id_type="phone",
            id_val="+91 98765 43210",
            pincode="560102",
            note=rep[2],
            amount=rep[4],
            utr=rep[5],
            has_screenshot=rep[6],
            trust_score=rep[7],
            trust_rank=rep[8],
            trust_reason=rep[9]
        )
    build_summary("phone", "+91 98765 43210")

    # 1B. UPI: refund.care@okaxis (UPI Refund QR Code Scam - Bengaluru Koramangala 560034)
    # 4 independent reports, valid UTRs
    cid_upi1 = "case_upi_refundcare"
    upi1_reporters = [
        ("r_rf_01", "103.50.11", "Seller on OLX sent QR code saying scan to receive advance payment, debited ₹25,000", 8, 25000.0, "421098765432", True, 8.0, "MOST_LIKELY_SCAM", "Verified UPI payment UTR"),
        ("r_rf_02", "14.140.22", "Scammer sent 'PhonePe Refund' QR code that deducted money instead of crediting", 20, 18500.0, "421098765433", True, 8.0, "MOST_LIKELY_SCAM", "Verified UPI payment UTR"),
        ("r_rf_03", "49.205.33", "False promise of air ticket cancellation refund via Google Pay QR", 36, 12000.0, None, True, 7.5, "MOST_LIKELY_SCAM", "Screenshot verified"),
        ("r_rf_04", "106.50.44", "Sent QR code claiming cashback reward on Paytm", 52, 5000.0, None, False, 7.0, "MOST_LIKELY_SCAM", "Corroborated scam pattern")
    ]
    for rep in upi1_reporters:
        create_report(
            rep_id=f"rep_{rep[0]}",
            case_id=cid_upi1,
            occurred_delta_hours=rep[3],
            reporter_id=rep[0],
            ip=rep[1],
            channel="QR code",
            scam_type="upi-refund-qr",
            id_type="upi",
            id_val="refund.care@okaxis",
            pincode="560034",
            note=rep[2],
            amount=rep[4],
            utr=rep[5],
            has_screenshot=rep[6],
            trust_score=rep[7],
            trust_rank=rep[8],
            trust_reason=rep[9]
        )
    build_summary("upi", "refund.care@okaxis")

    # 1C. URL: https://sbi-kyc-verify.in (Fake Bank KYC Update Link - Bengaluru Whitefield 560066)
    # Listed in cybercrime threat list, 4 independent reports
    cid_url1 = "case_url_sbikyc"
    url1_reporters = [
        ("r_url_01", "103.60.10", "Phishing link sent via SMS claiming SBI YONO account will be blocked tonight", 14, 45000.0, "523456789012", True, 8.5, "MOST_LIKELY_SCAM", "Phishing link verified & external advisory"),
        ("r_url_02", "14.141.20", "Fake SBI netbanking page stole netbanking password and OTP", 30, 20000.0, None, True, 8.0, "MOST_LIKELY_SCAM", "Matches phishing threat intelligence"),
        ("r_url_03", "49.204.30", "SMS threatening PAN card unlinking if form on link is not filled", 55, 0.0, None, False, 7.5, "MOST_LIKELY_SCAM", "Corroborated phishing domain"),
        ("r_url_04", "157.49.40", "Exact clone of SBI YONO login portal", 70, 0.0, None, False, 7.5, "MOST_LIKELY_SCAM", "Corroborated phishing domain")
    ]
    for rep in url1_reporters:
        create_report(
            rep_id=f"rep_{rep[0]}",
            case_id=cid_url1,
            occurred_delta_hours=rep[3],
            reporter_id=rep[0],
            ip=rep[1],
            channel="Fake website",
            scam_type="fake-kyc-link",
            id_type="url",
            id_val="https://sbi-kyc-verify.in",
            pincode="560066",
            note=rep[2],
            amount=rep[4],
            utr=rep[5],
            has_screenshot=rep[6],
            trust_score=rep[7],
            trust_rank=rep[8],
            trust_reason=rep[9]
        )
    build_summary("url", "https://sbi-kyc-verify.in")

    # 1D. Sender ID: AX-ALERTS (Imposter Bank OTP / Security Alert - Bengaluru Indiranagar 560038)
    cid_snd1 = "case_snd_axalerts"
    snd1_reporters = [
        ("r_snd_01", "103.70.15", "SMS claiming credit card transaction of ₹48,999 initiated, call helpline to cancel", 6, 48999.0, "623456789012", True, 7.8, "MOST_LIKELY_SCAM", "Imposter sender ID with loss proof"),
        ("r_snd_02", "14.142.25", "Fake urgent security alert asking for debit card CVV verification", 22, 0.0, None, True, 7.2, "MOST_LIKELY_SCAM", "Corroborated spoofed sender ID"),
        ("r_snd_03", "49.203.35", "Fraudulent message pretending to be Axis Bank fraud protection cell", 40, 0.0, None, False, 7.0, "MOST_LIKELY_SCAM", "Corroborated report")
    ]
    for rep in snd1_reporters:
        create_report(
            rep_id=f"rep_{rep[0]}",
            case_id=cid_snd1,
            occurred_delta_hours=rep[3],
            reporter_id=rep[0],
            ip=rep[1],
            channel="SMS or WhatsApp",
            scam_type="otp-call",
            id_type="sender_id",
            id_val="AX-ALERTS",
            pincode="560038",
            note=rep[2],
            amount=rep[4],
            utr=rep[5],
            has_screenshot=rep[6],
            trust_score=rep[7],
            trust_rank=rep[8],
            trust_reason=rep[9]
        )
    build_summary("sender_id", "AX-ALERTS")

    # =========================================================================
    # 2. LIKELY SCAM (Rank: LIKELY_SCAM, Score 4.0 - 6.5)
    # =========================================================================

    # 2A. Phone: +91 98200 44556 (WhatsApp VIP Investment Group - Mumbai Bandra West 400050)
    cid_inv = "case_phone_inv_mumbai"
    create_report("rep_inv_01", cid_inv, 16, "r_mum_01", "103.80.20", "SMS or WhatsApp", "investment-group", "phone", "+91 98200 44556", "400050", "Added to 'Goldman VIP Wealth' WhatsApp group with fake screenshots of 400% returns", 35000.0, "723456789012", True, True, 5.5, "LIKELY_SCAM", "Corroborated with deposit proof")
    create_report("rep_inv_02", cid_inv, 42, "r_mum_02", "14.143.30", "SMS or WhatsApp", "investment-group", "phone", "+91 98200 44556", "400050", "Promised institutional IPO allotment on fake app, blocked when tried to withdraw", 20000.0, None, True, True, 5.0, "LIKELY_SCAM", "Corroborated investment scam")
    build_summary("phone", "+91 98200 44556")

    # 2B. UPI: taskrewards@ybl (Work-From-Home Task Deposit Scam - Hyderabad Madhapur 500081)
    cid_task = "case_upi_task_hyd"
    create_report("rep_tsk_01", cid_task, 18, "r_hyd_01", "103.90.25", "SMS or WhatsApp", "job-offer", "upi", "taskrewards@ybl", "500081", "Offered ₹250 per Google Maps review, asked for ₹10,000 prepaid crypto recharge to unlock payout", 10000.0, "823456789012", True, True, 5.5, "LIKELY_SCAM", "Payment receipt verified")
    create_report("rep_tsk_02", cid_task, 50, "r_hyd_02", "49.202.40", "SMS or WhatsApp", "job-offer", "upi", "taskrewards@ybl", "500081", "Telegram task admin demanded ₹15,000 security deposit for executive tier tasks", 15000.0, None, True, True, 5.0, "LIKELY_SCAM", "Corroborated task fraud")
    build_summary("upi", "taskrewards@ybl")

    # 2C. URL: https://telegram-vip-earning.com (Fake Investment Portal - Kolkata Salt Lake 700091)
    cid_earn = "case_url_earn_kol"
    create_report("rep_kol_01", cid_earn, 24, "r_kol_01", "103.95.10", "Fake website", "investment-group", "url", "https://telegram-vip-earning.com", "700091", "Portal shows fake crypto balance increasing every second but requires recharge to withdraw", 15000.0, None, True, True, 5.0, "LIKELY_SCAM", "Screenshot verified")
    create_report("rep_kol_02", cid_earn, 62, "r_kol_02", "14.144.20", "Fake website", "investment-group", "url", "https://telegram-vip-earning.com", "700091", "Fake web wallet created by Telegram group admins", 0.0, None, True, True, 4.5, "LIKELY_SCAM", "Corroborated domain")
    build_summary("url", "https://telegram-vip-earning.com")

    # 2D. Sender ID: BZ-ELECTR ('Power Cut Tonight' SMS - Delhi Hauz Khas 110016)
    cid_elec = "case_snd_elec_del"
    create_report("rep_del_01", cid_elec, 10, "r_del_01", "103.85.30", "SMS or WhatsApp", "electricity-disconnection", "sender_id", "BZ-ELECTR", "110016", "SMS sent: 'Dear consumer your electricity power will be disconnected at 9:30 PM tonight, call electricity officer immediately'", 0.0, None, True, True, 5.0, "LIKELY_SCAM", "Screenshot evidence")
    create_report("rep_del_02", cid_elec, 34, "r_del_02", "49.201.45", "SMS or WhatsApp", "electricity-disconnection", "sender_id", "BZ-ELECTR", "110016", "Asked to download QuickSupport APK file to update electricity bill", 0.0, None, True, True, 4.5, "LIKELY_SCAM", "Corroborated electricity scam")
    build_summary("sender_id", "BZ-ELECTR")

    # 2E. Phone: +91 97111 22334 (Customs Parcel Fine Imposter - Delhi Hauz Khas 110016)
    cid_cust = "case_phone_cust_del"
    create_report("rep_cst_01", cid_cust, 15, "r_del_03", "103.85.35", "Phone call", "courier-customs", "phone", "+91 97111 22334", "110016", "Automated IVR call claiming parcel held at Indira Gandhi International Airport customs", 25000.0, "923456789012", True, True, 5.5, "LIKELY_SCAM", "Customs imposter verified")
    create_report("rep_cst_02", cid_cust, 45, "r_del_04", "14.145.40", "Phone call", "courier-customs", "phone", "+91 97111 22334", "110016", "Demanded customs penalty clearance via UPI to avoid arrest by narcotics bureau", 0.0, None, True, True, 4.8, "LIKELY_SCAM", "Corroborated customs threat")
    build_summary("phone", "+91 97111 22334")

    # 2F. Phone: +91 98200 44557 (Video Call Blackmail Extortion - Mumbai Bandra West 400050)
    cid_sext = "case_phone_sext_mum"
    create_report("rep_sxt_01", cid_sext, 14, "r_mum_03", "103.80.25", "Phone call", "sextortion", "phone", "+91 98200 44557", "400050", "Brief video call with morphed footage, threatened to upload to YouTube and send to Facebook contacts", 15000.0, None, True, True, 5.2, "LIKELY_SCAM", "Extortion chat screenshot")
    create_report("rep_sxt_02", cid_sext, 48, "r_mum_04", "49.200.50", "Phone call", "sextortion", "phone", "+91 98200 44557", "400050", "Impersonating Delhi police cyber cell officer demanding deletion fee for viral clip", 10000.0, None, True, True, 4.8, "LIKELY_SCAM", "Corroborated blackmail pattern")
    build_summary("phone", "+91 98200 44557")

    # 2G. Phone: +91 94400 88990 (Instant Loan App Harassment - Pune Viman Nagar 411014)
    cid_loan = "case_phone_loan_pune"
    create_report("rep_ln_01", cid_loan, 20, "r_pune_01", "103.75.10", "Phone call", "loan-app-harassment", "phone", "+91 94400 88990", "411014", "Unregistered loan app agent abusing and threatening to circulate edited contact photos", 5000.0, None, True, True, 5.0, "LIKELY_SCAM", "Audio/chat evidence")
    create_report("rep_ln_02", cid_loan, 55, "r_pune_02", "14.146.50", "Phone call", "loan-app-harassment", "phone", "+91 94400 88990", "411014", "Sending threatening WhatsApp voice notes demanding triple interest on 7-day loan", 0.0, None, True, True, 4.6, "LIKELY_SCAM", "Corroborated loan harassment")
    build_summary("phone", "+91 94400 88990")

    # =========================================================================
    # 3. UNVERIFIED (Rank: UNVERIFIED, Score 2.5 - 3.5, Single Recent Report)
    # =========================================================================

    # 3A. Phone: +91 99000 11223 (Power Cut SMS - Bengaluru Jayanagar 560011)
    cid_unv1 = "case_phone_unv_jayanagar"
    create_report("rep_unv_01", cid_unv1, 5, "r_jay_01", "103.65.12", "SMS or WhatsApp", "electricity-disconnection", "phone", "+91 99000 11223", "560011", "Received SMS stating power will be cut tonight, number listed for electricity officer", 0.0, None, False, True, 2.8, "UNVERIFIED", "Unverified: Awaiting corroboration")
    build_summary("phone", "+91 99000 11223")

    # 3B. UPI: support.billpay@icici (Fake Customer Care - Chennai Adyar 600020)
    cid_unv2 = "case_upi_unv_adyar"
    create_report("rep_unv_02", cid_unv2, 7, "r_che_01", "103.60.22", "UPI request", "fake-customer-care", "upi", "support.billpay@icici", "600020", "Searched Google for airline customer support, was directed to this UPI handle for ticket refund", 0.0, None, False, True, 2.5, "UNVERIFIED", "Unverified: Single community submission")
    build_summary("upi", "support.billpay@icici")

    # 3C. URL: https://pm-lottery-gift.org (Lottery Prize Phishing - Ahmedabad Satellite 380015)
    cid_unv3 = "case_url_unv_ahmedabad"
    create_report("rep_unv_03", cid_unv3, 9, "r_ahm_01", "103.55.33", "SMS or WhatsApp", "lottery-prize", "url", "https://pm-lottery-gift.org", "380015", "WhatsApp message offering free ₹50,000 cash subsidy via government scheme", 0.0, None, False, True, 2.5, "UNVERIFIED", "Unverified: Initial report")
    build_summary("url", "https://pm-lottery-gift.org")

    # 3D. Sender ID: JD-REWARD (Lottery Prize SMS - Jaipur Malviya Nagar 302017)
    cid_unv4 = "case_snd_unv_jaipur"
    create_report("rep_unv_04", cid_unv4, 11, "r_jai_01", "103.45.44", "SMS or WhatsApp", "lottery-prize", "sender_id", "JD-REWARD", "302017", "SMS claiming you won a new car in promotional lucky draw", 0.0, None, False, True, 2.5, "UNVERIFIED", "Unverified: Initial submission")
    build_summary("sender_id", "JD-REWARD")

    # 3E. Phone: +91 98888 66666 (Fake Customer Care - Lucknow Gomti Nagar 226010)
    cid_unv5 = "case_phone_unv_lucknow"
    create_report("rep_unv_05", cid_unv5, 12, "r_luc_01", "103.35.55", "Phone call", "fake-customer-care", "phone", "+91 98888 66666", "226010", "Caller claimed to be LPG gas cylinder agency demanding KYC update fee", 0.0, None, False, True, 2.5, "UNVERIFIED", "Unverified: Awaiting corroboration")
    build_summary("phone", "+91 98888 66666")

    # 3F. Phone: +91 97455 33221 (Customs Courier Call - Kochi Kakkanad 682030)
    cid_unv6 = "case_phone_unv_kochi"
    create_report("rep_unv_06", cid_unv6, 15, "r_koc_01", "103.25.66", "Phone call", "courier-customs", "phone", "+91 97455 33221", "682030", "Automated call regarding international parcel detention", 0.0, None, False, True, 2.5, "UNVERIFIED", "Unverified: Single submission")
    build_summary("phone", "+91 97455 33221")

    # =========================================================================
    # 4. AUTO-REJECTED SAMPLE (Score < 2.5, is_accepted = False)
    # Displayed in Moderator Console for audit review!
    # =========================================================================
    cid_rej = "case_phone_spammer_elec"
    for i in range(5):
        create_report(
            rep_id=f"rep_rej_{i+1}",
            case_id=cid_rej,
            occurred_delta_hours=1.0 + (i * 0.1),
            reporter_id="r_lone_spammer_bot",
            ip="192.168.1",
            channel="Phone call",
            scam_type="loan-app-harassment",
            id_type="phone",
            id_val="+91 99999 00002",
            pincode="560100", # Electronic City
            note="Spam repeated report with identical copy-paste story",
            amount=0.0,
            utr=None,
            has_screenshot=False,
            is_accepted=False,
            trust_score=0.4,
            trust_rank="REJECTED",
            trust_reason="Rejected: Burst anomaly and repeated reports by same user"
        )
    build_summary("phone", "+91 99999 00002")

    # =========================================================================
    # 5. BUSINESS DISPUTE / CHALLENGED (Status: under_review, Protected)
    # =========================================================================
    cid_chal = "case_upi_fastloan_chal"
    # Add 3 accepted reports
    for idx, (r_id, ip_p) in enumerate([("r_ch1", "103.11.1"), ("r_ch2", "103.11.2"), ("r_ch3", "14.1.2.3")]):
        create_report(
            rep_id=f"rep_chal_{idx+1}",
            case_id=cid_chal,
            occurred_delta_hours=18 + idx * 8,
            reporter_id=r_id,
            ip=ip_p,
            channel="UPI request",
            scam_type="loan-app-harassment",
            id_type="upi",
            id_val="fastloan@paytm",
            pincode="560034", # Koramangala
            note="Collection agent aggressive call alleging overdue loan",
            amount=5000.0,
            has_screenshot=True,
            is_accepted=True,
            trust_score=3.5,
            trust_rank="UNVERIFIED",
            trust_reason="Under dispute observation"
        )

    # Add active challenge
    chal_obj = Challenge(
        challenge_id="chal_fastloan_889",
        identifier_type="upi",
        identifier_value="fastloan@paytm",
        normalized_value="fastloan@paytm",
        claimant_name="FastLoan Financial Services Ltd",
        contact_email="legal@fastloan.example.com",
        proof_note="RBI registered NBFC partner ID and authorized collection partner license attached.",
        status="under_review"
    )
    db.add(chal_obj)
    db.commit()
    build_summary("upi", "fastloan@paytm", is_challenged=True, challenge_id="chal_fastloan_889")

    # =========================================================================
    # 6. ACTIVE ALERTS TRIGGERS
    # =========================================================================
    # 6A. Trigger SPIKE Alert in 560102 (HSR Layout)
    # Add 6 reports clustered in the last 24 hours
    for k in range(6):
        create_report(
            rep_id=f"rep_spike_hsr_{k+1}",
            case_id="case_cluster_spike_hsr",
            occurred_delta_hours=2.0 + k * 3.0,
            reporter_id=f"r_spike_user_{k+1}",
            ip=f"103.55.{k+12}",
            channel="Phone call",
            scam_type="digital-arrest",
            id_type="phone",
            id_val=f"+91 99000 5566{k}",
            pincode="560102",
            note="Fake Mumbai police digital arrest threat call",
            amount=10000.0 if k == 0 else 0.0,
            has_screenshot=(k % 2 == 0),
            is_accepted=True,
            trust_score=3.5,
            trust_rank="UNVERIFIED",
            trust_reason="Independent report in active spike cluster"
        )

    # 6B. Trigger NEW_TYPE Alert in 560038 (Indiranagar)
    # A novel scam type (job-offer) occurred 2 hours ago with 0 prior occurrences in 30 days
    create_report(
        rep_id="rep_newtype_indi_01",
        case_id="case_newtype_job_indi",
        occurred_delta_hours=2.0,
        reporter_id="r_indi_job_victim",
        ip="122.166.44",
        channel="SMS or WhatsApp",
        scam_type="job-offer",
        id_type="phone",
        id_val="+91 98888 77777",
        pincode="560038",
        note="Novel Telegram task scam: Paid ₹500 initially, then demanded ₹25,000 to withdraw earnings",
        amount=25000.0,
        has_screenshot=True,
        is_accepted=True,
        trust_score=3.8,
        trust_rank="UNVERIFIED",
        trust_reason="Novel category incident"
    )

    db.commit()

    print("\n=======================================================")
    print("SEEDING COMPLETE!")
    print(f"Total Reports: {db.query(Report).count()}")
    print(f"Accepted Reports: {db.query(Report).filter(Report.is_accepted == True).count()}")
    print(f"Flagged / Rejected Reports: {db.query(Report).filter(Report.is_accepted == False).count()}")
    print(f"Unique Identifiers Tracked: {db.query(IdentifierSummary).count()}")
    print(f"Active Challenges: {db.query(Challenge).count()}")
    print("=======================================================\n")
    db.close()

if __name__ == "__main__":
    seed()
