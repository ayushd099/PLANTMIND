"""
Generates realistic synthetic datasets so the MVP has substantial data to
demo/train against out of the box:
  - maintenance_logs.csv       (~260 rows, 12 equipment units, recurring failures)
  - sops/*.txt                 (5 SOP/safety documents at varying compliance levels)
  - engineering_docs/*.txt     (P&ID summaries, work orders, inspection reports)

Run:  python scripts/generate_datasets.py
Output goes to backend/data/sample_datasets/
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)

OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "sample_datasets"
(OUT_DIR / "sops").mkdir(parents=True, exist_ok=True)
(OUT_DIR / "engineering_docs").mkdir(parents=True, exist_ok=True)

# ----------------------------------------------------------------------------
# 1. MAINTENANCE LOGS
# ----------------------------------------------------------------------------
EQUIPMENT = [
    ("PUMP-201", "Centrifugal Pump, Zone B Utilities"),
    ("PUMP-114", "Transfer Pump, Feed Line 3"),
    ("COMP-14", "Air Compressor, Line 3"),
    ("COMP-22", "Reciprocating Compressor, Utility Yard"),
    ("MTR-06", "Induction Motor, Conveyor 2"),
    ("MTR-19", "Induction Motor, Mixer Drive"),
    ("VLV-2214", "Control Valve, Line 14A"),
    ("VLV-3301", "Pressure Relief Valve, Boiler House"),
    ("TK-08", "Storage Tank, Utilities"),
    ("TK-15", "Chemical Storage Tank, Zone C"),
    ("CONV-04", "Belt Conveyor, Packaging Line"),
    ("BLR-02", "Boiler Unit 2, Steam Plant"),
]

FAILURE_LIBRARY = {
    "PUMP-201": [
        ("Bearing Failure", "Bearing seized during routine operation, excessive vibration noted beforehand.",
         "Replaced bearing (generic grade 6205), realigned shaft.", 4.5, 6),
        ("Bearing Failure", "Recurrence of bearing wear, grease sample showed contamination.",
         "Replaced bearing, flushed lubrication line.", 5.0, 6),
        ("Bearing Failure", "Third bearing failure this year, high temperature reading prior to failure.",
         "Replaced bearing again, escalated to reliability engineer.", 6.0, 6),
        ("Seal Leak", "Minor mechanical seal weep observed during inspection.",
         "Tightened gland packing, monitored for 48 hrs.", 1.0, 6),
    ],
    "PUMP-114": [
        ("Cavitation", "Unusual noise from pump casing, suction pressure below spec.",
         "Cleared partial blockage in suction strainer.", 2.5, 6),
        ("Cavitation", "Cavitation recurred after 2 months, suction line inspected.",
         "Adjusted suction valve throttling, logged for review.", 2.0, 6),
        ("Motor Overheat", "Motor tripped on thermal overload during peak flow.",
         "Cleaned motor cooling fins, checked load current.", 3.0, 6),
    ],
    "COMP-14": [
        ("Routine Service", "Scheduled preventive maintenance, no issues found.",
         "Replaced air filter, checked oil level.", 1.0, 6),
        ("Pressure Drop", "Discharge pressure below setpoint during shift.",
         "Replaced worn piston rings.", 5.0, 6),
    ],
    "COMP-22": [
        ("Valve Failure", "Discharge valve plate cracked, audible knocking sound.",
         "Replaced valve plate assembly.", 8.0, 6),
        ("Valve Failure", "Second discharge valve failure within 4 months.",
         "Replaced valve, sent failed unit for metallurgical review.", 7.5, 6),
        ("Vibration", "High vibration alarm triggered on condition monitoring system.",
         "Balanced rotating assembly.", 3.0, 6),
    ],
    "MTR-06": [
        ("Winding Insulation", "Insulation resistance test failed during PM check.",
         "Dried windings, retested, returned to service.", 4.0, 6),
        ("Bearing Noise", "Grinding noise reported by line operator.",
         "Replaced motor bearing.", 3.5, 6),
    ],
    "MTR-19": [
        ("Overload Trip", "Motor tripped on overload during mixer startup under full load.",
         "Verified overload relay settings, no fault found.", 1.5, 6),
        ("Overload Trip", "Second overload trip this quarter under similar startup conditions.",
         "Adjusted soft-starter ramp profile.", 1.5, 6),
        ("Overload Trip", "Third overload trip, same startup condition pattern confirmed.",
         "Escalated for VFD retrofit evaluation.", 2.0, 6),
    ],
    "VLV-2214": [
        ("Actuator Drift", "Valve position drifting from setpoint during operation.",
         "Recalibrated positioner.", 2.0, 6),
        ("Actuator Drift", "Drift recurred, positioner calibration not holding.",
         "Replaced positioner unit.", 3.0, 6),
    ],
    "VLV-3301": [
        ("Set Pressure Drift", "Relief valve found slightly below set pressure during annual test.",
         "Re-set to spec, re-tested and tagged.", 2.0, 12),
    ],
    "TK-08": [
        ("Corrosion", "Wall thickness reading below alert threshold at 2 inspection points.",
         "Logged for Q4 UT survey, no immediate repair.", 0.0, 12),
    ],
    "TK-15": [
        ("Level Sensor Fault", "Level transmitter reading erratic values.",
         "Replaced transmitter probe.", 1.0, 6),
        ("Level Sensor Fault", "Same transmitter model failed again after 5 months.",
         "Flagged vendor part quality issue, sourced alternate supplier.", 1.0, 6),
    ],
    "CONV-04": [
        ("Belt Misalignment", "Belt tracking off-center, edge wear visible.",
         "Realigned tracking rollers.", 2.0, 6),
        ("Belt Misalignment", "Misalignment recurred under high load condition.",
         "Tightened take-up tension, inspected idlers.", 2.5, 6),
        ("Motor Trip", "Drive motor tripped on overcurrent during jam clearance.",
         "Cleared jam, reset breaker.", 1.0, 6),
    ],
    "BLR-02": [
        ("PRV Calibration", "Pressure relief valve calibration certificate expired.",
         "Scheduled recalibration with third-party inspector.", 0.0, 12),
        ("Burner Fault", "Burner flame sensor intermittent fault during startup.",
         "Cleaned flame sensor, tested ignition sequence.", 2.0, 6),
    ],
}

TECHNICIANS = ["R. Sharma", "A. Verma", "S. Iyer", "P. Nair", "K. Reddy", "M. Joshi", "D. Bose"]

START_DATE = date(2024, 1, 1)
END_DATE = date(2026, 6, 30)


def random_date_between(start: date, end: date) -> date:
    delta = (end - start).days
    return start + timedelta(days=random.randint(0, delta))


def generate_maintenance_rows() -> list[dict]:
    rows = []
    for eq_id, eq_name in EQUIPMENT:
        failure_defs = FAILURE_LIBRARY.get(eq_id, [])
        for failure_type, desc_template, action, downtime, repeat_every_months in failure_defs:
            # Spread recurrences across the date range at roughly the given cadence,
            # with jitter, so avg-days-between-failures looks organic in the demo.
            n_occurrences = max(1, (END_DATE.year - START_DATE.year) * 12 // repeat_every_months)
            cursor = random_date_between(START_DATE, START_DATE + timedelta(days=60))
            for i in range(n_occurrences):
                jitter = random.randint(-10, 10)
                event_date = cursor + timedelta(days=repeat_every_months * 30 + jitter)
                if event_date > END_DATE:
                    break
                cursor = event_date
                rows.append({
                    "equipment_id": eq_id,
                    "equipment_name": eq_name,
                    "date": event_date.isoformat(),
                    "failure_type": failure_type,
                    "description": desc_template,
                    "technician": random.choice(TECHNICIANS),
                    "downtime_hours": round(downtime * random.uniform(0.8, 1.3), 1),
                    "action_taken": action,
                })

    # Add some one-off, non-recurring noise events so pattern detection has to
    # genuinely filter signal from noise (realistic dataset behaviour).
    noise_failures = [
        ("Minor Alarm", "False alarm triggered by sensor glitch.", "Reset alarm, logged event.", 0.5),
        ("Housekeeping", "Oil spill near equipment base, non-critical.", "Cleaned and inspected for leak source.", 0.5),
        ("Software Glitch", "HMI display froze momentarily.", "Rebooted HMI terminal.", 0.5),
    ]
    for _ in range(150):
        eq_id, eq_name = random.choice(EQUIPMENT)
        ftype, desc, action, downtime = random.choice(noise_failures)
        rows.append({
            "equipment_id": eq_id,
            "equipment_name": eq_name,
            "date": random_date_between(START_DATE, END_DATE).isoformat(),
            "failure_type": ftype,
            "description": desc,
            "technician": random.choice(TECHNICIANS),
            "downtime_hours": downtime,
            "action_taken": action,
        })

    rows.sort(key=lambda r: r["date"])
    return rows


def write_maintenance_csv():
    rows = generate_maintenance_rows()
    out_path = OUT_DIR / "maintenance_logs.csv"
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "equipment_id", "equipment_name", "date", "failure_type",
            "description", "technician", "downtime_hours", "action_taken",
        ])
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} maintenance log rows -> {out_path}")


# ----------------------------------------------------------------------------
# 2. SOP / SAFETY DOCUMENTS (varying compliance levels, for the Compliance module)
# ----------------------------------------------------------------------------
SOP_GOOD = """STANDARD OPERATING PROCEDURE
Document: SOP-CSE-004 | Confined Space Entry - Utility Tanks
Revision: Rev. 4 | Effective Date: 2026-01-15 | Approved by: Chief Safety Officer

1. PURPOSE
This procedure defines the safe entry process for confined space work inside utility
storage tanks and pits.

2. PERSONAL PROTECTIVE EQUIPMENT (PPE)
All personnel must wear a safety helmet, safety goggles, hand gloves, and safety shoes
(steel-toe) before approaching the work area. A full-body harness is mandatory for tank entry.

3. CONFINED SPACE ENTRY
An entry permit must be issued by the shift supervisor. Atmospheric testing (oxygen level,
LEL, H2S) must be performed and logged before entry, and a gas test must be repeated every
15 minutes for the duration of the work.

4. LOCKOUT-TAGOUT (LOTO)
All connected lines and rotating equipment must be isolated using the lockout/tagout
procedure per LOTO-STD-01 before entry. De-energize all electrical sources feeding the tank.

5. HOT WORK
If welding or any spark-generating activity is required inside the tank, a hot work permit
is mandatory and a dedicated fire watch with a fire extinguisher must be present.

6. EMERGENCY RESPONSE
Emergency contact numbers for the control room and site clinic are posted at the tank
entrance. In case of incident, use the assembly point near Gate 2 and follow the
evacuation procedure. A trained first-aider must be on standby.

7. RISK ASSESSMENT
A job safety analysis (JSA) must be completed and reviewed before every entry.

8. TRAINING
Only trained personnel certified in confined space entry may perform this task.

Document control: this SOP is reviewed annually. Prepared by: HSE Department.
"""

SOP_MEDIUM = """OPERATING PROCEDURE
Compressor Yard - Routine Maintenance Access
Rev 2

Purpose: This document describes access procedure for compressor yard maintenance.

PPE: Technicians must wear safety helmet and hand gloves while working in the yard.

Electrical: Only qualified electrician may work near the compressor control panel.
Live wire hazards exist near the main breaker - use caution.

Machine Guarding: Do not remove machine guards on rotating equipment while running.
Pinch point hazards exist near the belt drive.

Reporting: Any incident should be reported to the shift supervisor via the control room.

Prepared by: Maintenance Dept, effective date not specified.
"""

SOP_POOR = """Work Instruction - Conveyor Belt Inspection

Walk along the conveyor line and check for visible wear on the belt surface.
Note any misalignment and report to maintenance team.
Check motor for unusual sound.
Clean the area around the conveyor if dirty.

Contact maintenance if issue found.
"""

SOP_CHEMICAL = """SAFE HANDLING PROCEDURE
Document: SOP-CHEM-011 | Chemical Storage Tank Handling
Revision Rev.2 | Approved by: Plant Manager

1. Material Safety Data Sheet (MSDS) for each stored chemical must be available at the
   tank farm office and reviewed before any transfer operation.

2. PPE: Chemical-resistant gloves, safety goggles, and respirator are mandatory when
   handling corrosive or volatile substances.

3. Spill containment trays must be inspected weekly. In case of spill, use the
   designated spill kit and follow the disposal procedure for hazardous waste.

4. Fire extinguisher (dry chemical type) must be mounted within 10 meters of the tank farm.

5. Training: Only competent persons who have completed chemical handling training may
   operate the transfer pumps.

6. Risk assessment (HIRA) for this area was last conducted in 2025 and is due for renewal.
"""

SOP_ELECTRICAL = """MAINTENANCE PROCEDURE
Document: SOP-ELEC-007 | Motor Control Center (MCC) Maintenance
Rev. 3 | Prepared by: Electrical Maintenance | Effective Date: 2025-11-01

1. Before any work on the MCC, lockout-tagout (LOTO) must be applied to the incoming
   breaker and verified with a voltage tester before touching any component.

2. Arc flash PPE category 2 (face shield, arc-rated gloves, hard hat) is required for
   any work inside an energized panel.

3. Only a qualified electrician may open panel doors on live sections.

4. In case of electrical emergency, contact the control room immediately using the
   emergency contact list posted on the MCC room door. Nearest fire extinguisher
   (CO2 type, suitable for electrical fires) is located at the room entrance.

5. All isolation work must be documented in the isolation register with approver
   signature before re-energizing.
"""


def write_sop_files():
    sops = {
        "SOP_Confined_Space_Entry_v4.txt": SOP_GOOD,
        "SOP_Compressor_Yard_Access_v2.txt": SOP_MEDIUM,
        "WI_Conveyor_Belt_Inspection.txt": SOP_POOR,
        "SOP_Chemical_Storage_Handling_v2.txt": SOP_CHEMICAL,
        "SOP_MCC_Electrical_Maintenance_v3.txt": SOP_ELECTRICAL,
    }
    for name, content in sops.items():
        (OUT_DIR / "sops" / name).write_text(content.strip(), encoding="utf-8")
    print(f"Wrote {len(sops)} SOP/safety documents -> {OUT_DIR / 'sops'}")


# ----------------------------------------------------------------------------
# 3. ENGINEERING / GENERAL DOCUMENTS (for the Expert Copilot RAG demo)
# ----------------------------------------------------------------------------
ENG_DOCS = {
    "PID_Summary_PUMP-201_RevC.txt": """P&ID Summary - PUMP-201, Revision C
Zone B Utilities, Line 14A

PUMP-201 is a centrifugal pump rated for 45 m3/hr at 30m head, driven by a 15kW induction
motor (MTR tag not applicable, integral drive). Suction is fed from Tank TK-08 via Line 14A
through control valve VLV-2214. Discharge feeds the utility header toward the boiler house.

OEM specification calls for bearing lubrication (grease type EP2) every 2,000 operating
hours, using sealed high-temperature bearing part number BRG-6205-HT. A generic-grade
bearing must not be substituted, as it is rated for lower thermal tolerance and has been
linked to premature failure in similar duty applications.

Isolation points: manual isolation valve upstream of VLV-2214, and electrical isolation at
local MCC panel MCC-B3, breaker 14.
""",
    "WorkOrder_WO-88213.txt": """Work Order WO-88213
Equipment: PUMP-201 | Date: 2026-06-11 | Technician: R. Sharma
Type: Corrective Maintenance

Description: Pump bearing seized during routine operation. Excessive vibration was noted
by the shift operator approximately 6 hours before failure but was not escalated.

Action Taken: Replaced bearing using standard stock (grade 6205, generic, non-OEM-spec).
Downtime recorded: 4.5 hours. Pump realigned and returned to service.

Note: This is the second bearing failure recorded for PUMP-201 in the last 7 months.
Recommend reliability review of lubrication interval and bearing part specification.
""",
    "InspectionReport_TK-08_Q2_2026.txt": """Inspection Report - Storage Tank TK-08
Inspection Type: Quarterly Ultrasonic Thickness (UT) Survey
Inspector: A. Verma | Date: 2026-06-02

Findings: Wall thickness measured at 8 grid points around the tank shell. Average reading
6.1mm, down from 6.3mm in the Q1 2026 survey and 6.6mm one year ago. This corresponds to
an estimated corrosion rate of approximately 0.4mm/year.

The internal alert threshold for this tank class is 5.5mm. At the current corrosion rate,
the tank is projected to reach the alert threshold within approximately 18 months.

Recommendation: Schedule a targeted UT thickness survey in Q4 2026 and flag this tank for
the next OISD-STD-118 compliance review cycle. No immediate repair required at this time.
""",
    "FactoryAct_Compliance_Submission_Jun2026.txt": """Regulatory Submission Summary
Reference: Factory Act Section 21 - Boiler House Periodic Safety Audit
Submission Window: Due 30-Jun-2026

Scope: Annual safety audit covering pressure vessel certification, relief valve
calibration records, and boiler operator competency certificates for the Steam Plant
(Equipment BLR-02).

Status: Audit evidence package is being compiled. Pressure relief valve calibration
certificate for BLR-02 (VLV-3301) is currently outstanding - recalibration was scheduled
following the last inspection but the certificate has not yet been received from the
third-party inspection agency.

Action Required: Follow up with inspection agency and obtain signed calibration
certificate before the submission deadline to avoid a compliance gap finding.
""",
    "OISD_Guideline_Note_Storage_Tanks.txt": """Internal Reference Note - OISD-STD-118 Storage Tank Guidelines

OISD-STD-118 requires periodic corrosion monitoring for atmospheric and low-pressure
storage tanks in the utility and process areas. For tanks storing utility water or mild
chemicals, a minimum of one ultrasonic thickness survey every 6 months is required, with
full internal inspection every 5 years or sooner if corrosion trends indicate accelerated
wall loss.

Tanks flagged with a corrosion rate above 0.3mm/year should be moved to a 3-month
monitoring cadence until the trend stabilizes. TK-08 currently falls into this category
based on the Q2 2026 inspection report and should be prioritized accordingly.
""",
}


def write_engineering_docs():
    for name, content in ENG_DOCS.items():
        (OUT_DIR / "engineering_docs" / name).write_text(content.strip(), encoding="utf-8")
    print(f"Wrote {len(ENG_DOCS)} engineering/reference documents -> {OUT_DIR / 'engineering_docs'}")


if __name__ == "__main__":
    write_maintenance_csv()
    write_sop_files()
    write_engineering_docs()
    print("\nAll sample datasets generated successfully.")
