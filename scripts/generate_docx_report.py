"""
Generate Corrected Maharashtra Policy Simulator Project Report (.docx)
Academic Year: 2026-27 | D Y Patil Education Society, Kolhapur
"""

import os
from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_cell_shading(cell, color_hex):
    shading_xml = f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>'
    cell._tc.get_or_add_tcPr().append(parse_xml(shading_xml))

def create_and_format_table(doc, col_widths, headers, data, align_cols=None):
    table = doc.add_table(rows=len(data) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    # Header Row
    hdr_cells = table.rows[0].cells
    for i, title in enumerate(headers):
        hdr_cells[i].text = title
        set_cell_shading(hdr_cells[i], "1F4E79") # Deep Blue
        set_cell_margins(hdr_cells[i], top=120, bottom=120, left=150, right=150)
        p = hdr_cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT if (not align_cols or align_cols[i] == 'L') else (
            WD_ALIGN_PARAGRAPH.RIGHT if align_cols[i] == 'R' else WD_ALIGN_PARAGRAPH.CENTER
        )
        for run in p.runs:
            run.font.bold = True
            run.font.color.rgb = RGBColor(255, 255, 255)
            run.font.name = 'Calibri'
            run.font.size = Pt(10)

    # Data Rows
    for r_idx, row_data in enumerate(data):
        row_cells = table.rows[r_idx + 1].cells
        bg_color = "F2F5F8" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_data):
            row_cells[c_idx].text = str(val)
            if bg_color != "FFFFFF":
                set_cell_shading(row_cells[c_idx], bg_color)
            set_cell_margins(row_cells[c_idx], top=80, bottom=80, left=150, right=150)
            p = row_cells[c_idx].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if (not align_cols or align_cols[c_idx] == 'L') else (
                WD_ALIGN_PARAGRAPH.RIGHT if align_cols[c_idx] == 'R' else WD_ALIGN_PARAGRAPH.CENTER
            )
            for run in p.runs:
                run.font.name = 'Calibri'
                run.font.size = Pt(9.5)
                run.font.color.rgb = RGBColor(51, 51, 51)

    # Apply Column Widths
    for row in table.rows:
        for idx, width in enumerate(col_widths):
            row.cells[idx].width = Inches(width)
    return table

def build_report():
    doc = docx.Document()

    # Page Margins: 1 inch on all sides (Standard Academic)
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # Base Styles
    style_normal = doc.styles['Normal']
    style_normal.font.name = 'Calibri'
    style_normal.font.size = Pt(11)
    style_normal.font.color.rgb = RGBColor(34, 34, 34)
    style_normal.paragraph_format.line_spacing = 1.15
    style_normal.paragraph_format.space_after = Pt(6)

    # -------------------------------------------------------------------------
    # COVER PAGE
    # -------------------------------------------------------------------------
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(36)
    p_title.paragraph_format.space_after = Pt(12)
    run_title = p_title.add_run("MAHARASHTRA POLICY SIMULATOR")
    run_title.font.name = 'Calibri'
    run_title.font.size = Pt(24)
    run_title.font.bold = True
    run_title.font.color.rgb = RGBColor(31, 78, 121)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(24)
    run_sub = p_sub.add_run("An Agent-Based Policy Uptake, Behavioral Progression, and Fiscal Impact Simulation Platform for the Maharashtra Higher Education EBC Scholarship Scheme")
    run_sub.font.size = Pt(13)
    run_sub.font.italic = True
    run_sub.font.color.rgb = RGBColor(89, 89, 89)

    p_proj = doc.add_paragraph()
    p_proj.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_proj.paragraph_format.space_after = Pt(36)
    r = p_proj.add_run("Project Report Submitted in Partial Fulfillment of the Requirements\nfor the Course\n")
    r.font.size = Pt(11)
    r_bold = p_proj.add_run("Project (23CSEU7J12)\n")
    r_bold.font.size = Pt(12)
    r_bold.font.bold = True
    r2 = p_proj.add_run("in\nComputer Science and Engineering")
    r2.font.size = Pt(12)

    p_by = doc.add_paragraph()
    p_by.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_by.paragraph_format.space_after = Pt(12)
    r_by = p_by.add_run("Submitted by")
    r_by.font.size = Pt(11)
    r_by.font.italic = True

    # Student Names Table
    students_data = [
        ("Himani Patil", "PRN: 2023025121"),
        ("Shravani Pawar", "PRN: 2023025154"),
        ("Diya Kurane", "PRN: [MISSING — ACTION REQUIRED: Please supply PRN]"),
        ("Vardayini Chougoule", "PRN: 2023025023"),
        ("Samayra Patil", "PRN: 2023025134"),
    ]
    create_and_format_table(doc, [3.0, 3.2], ["Student Candidate Name", "Permanent Registration Number (PRN)"], students_data, align_cols=['L', 'L'])

    p_guide = doc.add_paragraph()
    p_guide.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_guide.paragraph_format.space_before = Pt(30)
    p_guide.paragraph_format.space_after = Pt(6)
    r_g1 = p_guide.add_run("Under the Guidance of\n")
    r_g1.font.size = Pt(11)
    r_g1.font.italic = True
    r_g2 = p_guide.add_run("Mr. Avinash Powar\n")
    r_g2.font.size = Pt(13)
    r_g2.font.bold = True
    r_g3 = p_guide.add_run("Assistant Professor, Department of Computer Science & Engineering")
    r_g3.font.size = Pt(11)

    p_inst = doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_inst.paragraph_format.space_before = Pt(36)
    p_inst.paragraph_format.space_after = Pt(0)
    r_inst1 = p_inst.add_run("DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING\n")
    r_inst1.font.size = Pt(12)
    r_inst1.font.bold = True
    r_inst2 = p_inst.add_run("SCHOOL OF ENGINEERING AND MANAGEMENT\n")
    r_inst2.font.size = Pt(13)
    r_inst2.font.bold = True
    r_inst2.font.color.rgb = RGBColor(31, 78, 121)
    r_inst3 = p_inst.add_run("D Y PATIL EDUCATION SOCIETY (DEEMED TO BE UNIVERSITY), KOLHAPUR\n")
    r_inst3.font.size = Pt(11)
    r_inst3.font.bold = True
    r_inst4 = p_inst.add_run("Academic Year: 2026–27")
    r_inst4.font.size = Pt(11)

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # CERTIFICATE
    # -------------------------------------------------------------------------
    p_cert_title = doc.add_paragraph()
    p_cert_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cert_title.paragraph_format.space_before = Pt(12)
    p_cert_title.paragraph_format.space_after = Pt(18)
    r_cert = p_cert_title.add_run("CERTIFICATE")
    r_cert.font.size = Pt(18)
    r_cert.font.bold = True
    r_cert.font.color.rgb = RGBColor(31, 78, 121)

    p_cert_body = doc.add_paragraph()
    p_cert_body.paragraph_format.line_spacing = 1.3
    p_cert_body.paragraph_format.space_after = Pt(14)
    p_cert_body.add_run(
        "This is to certify that the project entitled “Maharashtra Policy Simulator” is a bonafide work carried out by:\n\n"
        "• Himani Patil (PRN: 2023025121)\n"
        "• Shravani Pawar (PRN: 2023025154)\n"
        "• Diya Kurane (PRN: [MISSING PRN — ACTION REQUIRED: Please supply PRN])\n"
        "• Vardayini Chougoule (PRN: 2023025023)\n"
        "• Samayra Patil (PRN: 2023025134)\n\n"
        "Final Year Bachelor of Technology students in Computer Science and Engineering, in partial fulfillment of the requirements "
        "for the course Project (23CSEU7J12) during the academic year 2026–27 at School of Engineering and Management, "
        "D Y Patil Education Society (Deemed to be University), Kolhapur.\n\n"
        "The project work has been completed under our direct supervision and guidance, and the results presented in this report "
        "have been verified against the current codebase."
    )

    doc.add_paragraph().paragraph_format.space_before = Pt(36)

    # Certificate Signatures Table
    t_cert_sig = doc.add_table(rows=2, cols=2)
    t_cert_sig.alignment = WD_TABLE_ALIGNMENT.CENTER
    c00 = t_cert_sig.rows[0].cells[0]
    c01 = t_cert_sig.rows[0].cells[1]
    c10 = t_cert_sig.rows[1].cells[0]
    c11 = t_cert_sig.rows[1].cells[1]

    c00.text = "Signature: ___________________________\nMr. Avinash Powar\nProject Guide & Assistant Professor\nDepartment of CSE"
    c01.text = "Signature: ___________________________\nExternal Examiner\nName: _______________________________\nDesignation: ________________________"
    c10.text = "\n\nSignature: ___________________________\nHead of Department\nDepartment of CSE\nSchool of Engg. & Management"
    c11.text = "\n\nSignature: ___________________________\nDr. A. S. Patil\nDirector\nDYPSEM, Kolhapur"

    for r in t_cert_sig.rows:
        for c in r.cells:
            c.width = Inches(3.2)
            for p in c.paragraphs:
                p.paragraph_format.line_spacing = 1.15
                for run in p.runs:
                    run.font.size = Pt(10)

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # DECLARATION
    # -------------------------------------------------------------------------
    p_dec_title = doc.add_paragraph()
    p_dec_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_dec_title.paragraph_format.space_after = Pt(18)
    r_dec = p_dec_title.add_run("DECLARATION")
    r_dec.font.size = Pt(18)
    r_dec.font.bold = True
    r_dec.font.color.rgb = RGBColor(31, 78, 121)

    p_dec_body = doc.add_paragraph()
    p_dec_body.paragraph_format.line_spacing = 1.25
    p_dec_body.paragraph_format.space_after = Pt(20)
    p_dec_body.add_run(
        "We hereby declare that the project entitled “Maharashtra Policy Simulator” submitted to the School of Engineering "
        "and Management, D Y Patil Education Society (Deemed to be University), Kolhapur, is an authentic record of original "
        "academic work carried out by us under the supervision of Mr. Avinash Powar, Assistant Professor, Department of Computer "
        "Science and Engineering.\n\n"
        "We confirm that the implementation details, test suite statistics, database schemas, and architectural workflows "
        "presented in this report strictly reflect the verified state of the working application. All external software packages, "
        "statistical datasets, and regulatory references have been duly credited.\n\n"
        "To the best of our knowledge, this work has not formed the basis for the award of any other degree, diploma, fellowship, "
        "or associate award from any other university or institution."
    )

    doc.add_paragraph().paragraph_format.space_before = Pt(24)

    dec_headers = ["Candidate Name", "Permanent Reg. No.", "Signature"]
    dec_data = [
        ["Himani Patil", "2023025121", "___________________________"],
        ["Shravani Pawar", "2023025154", "___________________________"],
        ["Diya Kurane", "[MISSING PRN]", "___________________________"],
        ["Vardayini Chougoule", "2023025023", "___________________________"],
        ["Samayra Patil", "2023025134", "___________________________"]
    ]
    create_and_format_table(doc, [2.2, 1.8, 2.4], dec_headers, dec_data, align_cols=['L', 'C', 'C'])

    p_place = doc.add_paragraph()
    p_place.paragraph_format.space_before = Pt(30)
    p_place.add_run("Place: Kolhapur\nDate:    ___________________________")

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # ACKNOWLEDGEMENT
    # -------------------------------------------------------------------------
    p_ack_title = doc.add_paragraph()
    p_ack_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ack_title.paragraph_format.space_after = Pt(18)
    r_ack = p_ack_title.add_run("ACKNOWLEDGEMENT")
    r_ack.font.size = Pt(18)
    r_ack.font.bold = True
    r_ack.font.color.rgb = RGBColor(31, 78, 121)

    p_ack_body = doc.add_paragraph()
    p_ack_body.paragraph_format.line_spacing = 1.25
    p_ack_body.add_run(
        "We express our profound gratitude to our project guide, Mr. Avinash Powar, Assistant Professor in the Department of "
        "Computer Science and Engineering, for his invaluable guidance, technical reviews, and constant encouragement throughout "
        "the architecture, implementation, and verification phases of this project. His critical feedback ensured that our behavioral "
        "modeling, policy calculations, and technical documentation remained rigorous and defensible.\n\n"
        "We extend our sincere thanks to the Head of Department, Computer Science & Engineering, and the faculty members of the "
        "department for providing excellent laboratory computing facilities and academic support.\n\n"
        "We are grateful to Dr. A. S. Patil, Director, School of Engineering and Management, and the management of D Y Patil "
        "Education Society (Deemed to be University), Kolhapur, for providing an inspiring environment for final-year engineering research.\n\n"
        "We also acknowledge the Directorate of Technical Education (DTE), Government of Maharashtra, and the MahaDBT scholarship "
        "administration for publicly publishing the scholarship resolutions and guidelines that formed the legal foundation for our "
        "rule engine. Finally, we thank our families and peers for their continuous moral support.\n\n"
        "Project Team Members:\n"
        "• Himani Patil  • Shravani Pawar  • Diya Kurane  • Vardayini Chougoule  • Samayra Patil"
    )

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # ABSTRACT
    # -------------------------------------------------------------------------
    p_abs_title = doc.add_paragraph()
    p_abs_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_abs_title.paragraph_format.space_after = Pt(18)
    r_abs = p_abs_title.add_run("ABSTRACT")
    r_abs.font.size = Pt(18)
    r_abs.font.bold = True
    r_abs.font.color.rgb = RGBColor(31, 78, 121)

    p_abs = doc.add_paragraph()
    p_abs.paragraph_format.line_spacing = 1.25
    p_abs.add_run(
        "The Maharashtra Policy Simulator is an agent-based policy simulation and fiscal analytics platform designed to analyze "
        "statutory compliance, behavioral progression, peer-to-peer knowledge diffusion, and fiscal impact under the Rajarshi "
        "Chhatrapati Shahu Maharaj Shikshan Shulk Shishyavrutti Yojna (EBC Scheme) in Maharashtra higher technical education. "
        "Conventional administrative evaluation systems assess static eligibility criteria based solely on submitted documents, "
        "failing to account for real-world application barriers such as lack of scheme awareness, complex documentation procedures, "
        "digital illiteracy, and low institutional trust. This project bridges that critical analytical gap by modeling the entire "
        "student behavioral journey through a multi-agent simulation framework.\n\n"
        "The platform implements four distinct policy simulation modes: Statutory DTE (reflecting official gender-differentiated "
        "tuition and examination fee reimbursement rules under an ₹8,00,000 annual family income ceiling), Legacy PoC (historical "
        "uniform 50% tuition reimbursement baseline), Override (allowing user-specified uniform reimbursement rates), and "
        "Counterfactual (enabling exploratory policy sensitivity analysis on income ceilings, attendance thresholds, and reimbursement tiers). "
        "The system generates multi-attribute synthetic student personas across all 36 Maharashtra administrative districts, utilizing an "
        "epistemic provenance hierarchy that grounds Dhule in the official 2010–11 Educational Census and Mumbai City in empirical DES data, "
        "while providing calibrated provisional demographic baselines for the remaining 34 districts. Each persona encompasses 31 distinct "
        "attributes spanning demographics, academic performance, economic standing, psychological traits, and behavioral priors.\n\n"
        "Cognitive student agents execute an iterative Observe–Reason–Interact–Act–Update cycle. Peer communication occurs over a "
        "bounded synthetic social graph (maximum degree k ≤ 2) where homophily drives interaction along institutional, stream, caste, "
        "and gender affinities. Social dialogues address scheme awareness, document readiness, institutional trust, and portal navigation, "
        "enabling peer influence to dynamically alter application intentions. The backend features dual LLM reasoning: a deterministic, "
        "zero-cost offline StubLLMProvider and an optional Google Gemini API provider with automated stub fallback. Multi-step cohort runs "
        "(1 to 5 rounds) track student transitions from Uninformed to Aware, Collecting Documents, and Applied stages.\n\n"
        "The software architecture comprises a modular Python FastAPI backend and a responsive React 18 + Vite frontend. Persistence is "
        "engineered using modern SQLAlchemy 2.0 and SQLite, featuring 12 simulation domain tables and 4 isolated authentication tables. "
        "The public REST API exposes health, scheme data, all 36 districts, and simulation endpoints, validated by an automated test suite "
        "of 286 passing tests with zero failures. The system serves as a transparent, exploratory research tool for academic evaluation "
        "and evidence-based policy formulation."
    )

    p_kw = doc.add_paragraph()
    p_kw.paragraph_format.space_before = Pt(12)
    r_kw = p_kw.add_run("Keywords: ")
    r_kw.font.bold = True
    p_kw.add_run("Policy Simulation, Agent-Based Modeling, EBC Scholarship, Synthetic Personas, Peer Influence, Cognitive Agent, Fiscal Impact, FastAPI, React, SQLite, SQLAlchemy 2.0, Gemini LLM.")

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # TABLE OF CONTENTS
    # -------------------------------------------------------------------------
    p_toc_title = doc.add_paragraph()
    p_toc_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_toc_title.paragraph_format.space_after = Pt(18)
    r_toc = p_toc_title.add_run("TABLE OF CONTENTS")
    r_toc.font.size = Pt(18)
    r_toc.font.bold = True
    r_toc.font.color.rgb = RGBColor(31, 78, 121)

    toc_headers = ["Chapter / Section", "Title", "Page No."]
    toc_data = [
        ["", "Certificate", "ii"],
        ["", "Declaration", "iii"],
        ["", "Acknowledgement", "iv"],
        ["", "Abstract", "v"],
        ["Chapter 1", "INTRODUCTION", "1"],
        ["1.1", "Background and Regulatory Context", "1"],
        ["1.2", "Motivation and Research Drivers", "2"],
        ["1.3", "Problem Statement", "3"],
        ["1.4", "Project Objectives", "3"],
        ["1.5", "Scope of the Project", "4"],
        ["1.6", "Expected Academic and Policy Outcomes", "5"],
        ["1.7", "Organization of the Report", "5"],
        ["Chapter 2", "PRESENT PRACTICES AND TECHNOLOGY CONTEXT", "6"],
        ["2.1", "Analysis of Existing Administrative Systems", "6"],
        ["2.2", "Technology Stack and Implementation Baseline", "7"],
        ["2.3", "Proposed Simulation Platform Overview", "8"],
        ["2.4", "Comparative Analysis: Conventional vs. Agent-Based Approach", "9"],
        ["2.5", "Regulatory Policy Context and Legal Safeguards", "10"],
        ["Chapter 3", "INFORMATION GATHERING AND REQUIREMENT SOURCES", "11"],
        ["3.1", "Primary Requirement Sources and Policy Baselines", "11"],
        ["3.2", "Requirement Taxonomy and Separation of Concerns", "12"],
        ["3.3", "Epistemic Grounding and Synthetic Assumptions", "12"],
        ["3.4", "Requirement Traceability Matrix", "13"],
        ["Chapter 4", "PROJECT SCOPE AND BOUNDARIES", "14"],
        ["4.1", "In-Scope Functional Capabilities", "14"],
        ["4.2", "Explicitly Out-of-Scope and Unimplemented Features", "15"],
        ["4.3", "User Personas and Operational Target Classes", "16"],
        ["4.4", "Execution Environment and Deployment Specifications", "16"],
        ["4.5", "System Constraints and Epistemic Safeguards", "17"],
        ["Chapter 5", "REQUIREMENTS SPECIFICATION AND FEASIBILITY STUDY", "18"],
        ["5.1", "Functional Requirements Specification (FR-01 to FR-16)", "18"],
        ["5.2", "Non-Functional Requirements Specification", "20"],
        ["5.3", "REST API Interface Specifications", "21"],
        ["5.4", "Input Validation and Boundary Enforcements", "22"],
        ["5.5", "Multi-Dimensional Feasibility Study", "23"],
        ["Chapter 6", "SYSTEM ARCHITECTURE AND DESIGN", "25"],
        ["6.1", "High-Level Modular System Architecture", "25"],
        ["6.2", "End-to-End Simulation Execution Flowchart", "26"],
        ["6.3", "Cognitive Agent Cycle Workflow (Observe-Reason-Interact-Act-Update)", "27"],
        ["6.4", "Use Case Analysis and User Interactions", "28"],
        ["6.5", "System Sequence Architecture", "29"],
        ["6.6", "Data Flow Diagrams (DFD Level 0 and Level 1)", "30"],
        ["6.7", "Data Persistence and Relational Schema Design (Figure 6.8 ER Diagram)", "31"],
        ["6.8", "Social Network Topology and Interaction Design", "34"],
        ["6.9", "Effort Estimation and Work Breakdown Structure", "35"],
        ["Chapter 7", "IMPLEMENTATION AND SYSTEM MODULES", "36"],
        ["7.1", "Implementation Environment and Runtime Dependencies", "36"],
        ["7.2", "Policy Simulation Engine and Modes", "37"],
        ["7.3", "Synthetic Student Persona Generation", "39"],
        ["7.4", "Statewide District Configuration and Demographic Baselines", "41"],
        ["7.5", "Cognitive Agent and Dual LLM Provider Architecture", "43"],
        ["7.6", "Social Network and Peer Interaction Engine", "44"],
        ["7.7", "Multi-Step Cohort Simulation and Progression Funnel", "45"],
        ["7.8", "Financial Reconciliation and Impact Analysis", "46"],
        ["7.9", "Relational Database Persistence Layer", "47"],
        ["7.10", "Internal Administrative Lifecycle Service", "48"],
        ["7.11", "Internal Analytics and Scenario Comparison Modules", "49"],
        ["7.12", "Public REST API Contract and Validation Rules", "50"],
        ["7.13", "React 18 + Vite Frontend Architecture and UI Components", "52"],
        ["Chapter 8", "TESTING AND VERIFICATION", "54"],
        ["8.1", "Testing Strategy and Verification Levels", "54"],
        ["8.2", "Automated Test Suite Execution Results (286 Passing Tests)", "55"],
        ["8.3", "Representative Verification Test Cases (TC-01 to TC-10)", "57"],
        ["8.4", "System Verification Artifacts and Submission Checklist", "58"],
        ["Chapter 9", "RISK ANALYSIS AND MITIGATION", "59"],
        ["9.1", "Comprehensive Project Risk Register and Mitigations", "59"],
        ["9.2", "Residual System Risks and Evaluation Limitations", "61"],
        ["Chapter 10", "LIMITATIONS AND FUTURE SCOPE", "62"],
        ["10.1", "Current System Limitations", "62"],
        ["10.2", "Roadmap and Future Scope", "63"],
        ["10.3", "Conclusion", "64"],
        ["Chapter 11", "USER MANUAL AND OPERATIONAL GUIDE", "65"],
        ["11.1", "Purpose and System Overview", "65"],
        ["11.2", "Prerequisites and Environment Setup", "65"],
        ["11.3", "Application Startup Procedures", "66"],
        ["11.4", "Dashboard Navigation and User Interface Layout", "67"],
        ["11.5", "Configuring and Executing a Policy Simulation", "68"],
        ["11.6", "Interpreting Simulation Results and Behavioral Metrics", "69"],
        ["11.7", "Troubleshooting Common Operational Issues", "70"],
        ["11.8", "Visual Interface Placeholders and Screenshot Index", "71"],
        ["Chapter 12", "BIBLIOGRAPHY AND REFERENCES", "72"],
        ["Appendix A", "Public API Schema Specification (Request and Response Payloads)", "74"],
        ["Appendix B", "Submission Verification and Academic Integrity Checklist", "76"]
    ]
    # Add TOC entries to table
    create_and_format_table(doc, [1.4, 4.4, 0.8], toc_headers, toc_data, align_cols=['L', 'L', 'C'])

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # CHAPTER 1: INTRODUCTION
    # -------------------------------------------------------------------------
    h1 = doc.add_heading("CHAPTER 1", level=1)
    h1.paragraph_format.space_before = Pt(12)
    doc.add_heading("1. INTRODUCTION", level=2)

    doc.add_heading("1.1 Background and Regulatory Context", level=3)
    doc.add_paragraph(
        "Higher technical and professional education serves as an essential engine of socioeconomic mobility in India. "
        "However, tuition fees in technical degree programs—including engineering, pharmacy, architecture, and management—impose "
        "severe financial burdens on households with modest incomes. In the State of Maharashtra, the Government administers "
        "several targeted scholarship and fee-reimbursement programs to promote educational access. Foremost among these initiatives "
        "is the Rajarshi Chhatrapati Shahu Maharaj Shikshan Shulk Shishyavrutti Yojna (commonly termed the EBC Scholarship Scheme), "
        "implemented under the auspices of the Directorate of Technical Education (DTE), Department of Higher & Technical Education."
    )
    doc.add_paragraph(
        "Under the governing resolutions of the Government of Maharashtra, the EBC scheme provides statutory fee concessions to eligible "
        "students belonging to Economically Backward Classes who are admitted to approved professional undergraduate and postgraduate courses. "
        "The statutory criteria stipulate that candidates must be domiciled in Maharashtra, secured admission through the State Centralized "
        "Admission Process (CAP), enrolled in eligible Government, Aided, or Private-Unaided non-deemed institutions, maintain an annual family "
        "income not exceeding ₹8,00,000, sustain an institutional attendance rate of at least 50.0%, and have successfully cleared the "
        "previous academic year. Additionally, statutory rules enforce a family quota restriction (limiting eligibility to at most two "
        "beneficiaries per family) and prohibit concurrent receipt of duplicate fee concessions."
    )
    doc.add_paragraph(
        "A transformative regulatory enhancement within the scheme is the gender-differentiated fee relief framework. "
        "In accordance with State policy directives promoting female participation in technical education, eligible female students "
        "receive 100% reimbursement of both tuition and examination fees. For eligible male students, tuition fee assistance is calibrated: "
        "male students with family incomes up to ₹2,50,000 in Government or Aided colleges receive 100% tuition relief, whereas those in "
        "Private-Unaided colleges receive 50% tuition relief. Male students with family incomes between ₹2,50,000 and ₹8,00,000 receive 50% "
        "tuition relief regardless of institution tier. Examination fee reimbursement for male students is modeled provisionally at 50%."
    )

    doc.add_heading("1.2 Motivation and Research Drivers", level=3)
    doc.add_paragraph(
        "In traditional public administration and policy research, scholarship schemes are predominantly evaluated using static "
        "eligibility calculators or retrospective audit ledgers. A static eligibility calculator accepts a student profile and returns a "
        "binary yes/no determination based on published criteria. While mathematically precise, this conventional paradigm suffers from a "
        "profound blind spot: it assumes that every legally eligible student automatically applies, possesses the requisite documents, and "
        "navigates the complex administrative machinery to receive the benefit."
    )
    doc.add_paragraph(
        "Empirical social research and administrative field reports reveal a very different reality. Substantial numbers of statutorily "
        "eligible students fail to receive scheme benefits due to implementation-level frictions. These frictions include:\n"
        "1. Awareness Deficits: Students, particularly first-generation collegiate entrants from rural talukas, are frequently unaware "
        "of scheme deadlines, portals, or specific entitlement categories.\n"
        "2. Documentation Readiness Friction: Securing official income certificates from the Tehsildar, domicile certificates, caste/ration "
        "affidavits, and CAP allotment letters involves multi-office bureaucratic hurdles.\n"
        "3. Institutional Trust Gaps: Apprehension regarding portal scrutiny rejections, disbursement delays, or data misuse creates inertia.\n"
        "4. Digital Literacy and Navigation Constraints: Complex multi-step online forms and biometric authentication hurdles deter vulnerable students.\n"
        "5. Social and Peer Dynamics: Information, encouragement, and procedural know-how diffuse naturally through student social networks. "
        "A student surrounded by informed, document-ready peers is significantly more likely to overcome application barriers."
    )
    doc.add_paragraph(
        "These structural realities motivated the development of the Maharashtra Policy Simulator: an agent-based simulation platform "
        "that combines legal policy rules with behavioral decision models and peer-to-peer social networks to explore how policy reforms, "
        "outreach interventions, and demographic disparities influence actual scholarship uptake and public fiscal impact."
    )

    doc.add_heading("1.3 Problem Statement", level=3)
    doc.add_paragraph(
        "Statutorily eligible college students in Maharashtra frequently fail to realize scholarship entitlements due to behavioral, "
        "informational, and administrative frictions that cannot be diagnosed or simulated by conventional rule calculators. "
        "Policy analysts and educational administrators lack a controlled, repeatable computational platform to evaluate how eligibility "
        "thresholds, reimbursement tier changes, and targeted non-financial interventions (such as awareness campaigns or documentation assistance) "
        "interact with student social networks to determine realized uptake and fiscal expenditures. "
        "Therefore, an agent-based policy simulation system is required to model synthetic student populations, evaluate multi-mode policy "
        "rules, simulate cognitive decision-making, model peer information diffusion, and compute reconciled financial impact."
    )

    doc.add_heading("1.4 Project Objectives", level=3)
    doc.add_paragraph(
        "The overarching aim of this final-year engineering project is to design, implement, and verify a modular agent-based policy "
        "simulation platform for the Maharashtra EBC higher education scholarship scheme. The specific technical objectives are:\n\n"
        "1. Policy Rule Engine: Implement a deterministic policy calculation engine modeling the statutory DTE rules, including gender-differentiated "
        "tuition and examination fee relief, CAP validation, and family beneficiary constraints.\n"
        "2. Configurable Policy Modes: Support four operational simulation modes—Statutory DTE, Legacy PoC baseline, Override reimbursement, "
        "and Counterfactual parameter exploration.\n"
        "3. Synthetic Persona Generator: Develop an empirical-grounded synthetic population generator producing multi-attribute student personas "
        "with reproducible random seeding across Maharashtra districts.\n"
        "4. Statewide District Demographics: Model demographic, academic, and economic baseline profiles across all 36 Maharashtra districts, "
        "preserving empirical provenance distinctions.\n"
        "5. Cognitive Agent Architecture: Implement an Observe–Reason–Interact–Act–Update cognitive loop for synthetic student agents.\n"
        "6. Dual LLM Provider Layer: Build an offline, deterministic, zero-cost StubLLMProvider alongside an optional Google Gemini API provider "
        "with automated fallback handling.\n"
        "7. Social Network Diffusion: Model a bounded synthetic peer social network (k ≤ 2) incorporating homophily-based tie formation and "
        "asymmetric knowledge diffusion across four dialogue topics.\n"
        "8. Multi-Step Cohort Engine: Execute 1 to 5 round cohort simulations tracking student state evolution from Uninformed to Applied.\n"
        "9. Reconciled Fiscal Impact: Compute cohort-level tuition relief, examination fee relief, and net student-payable balances.\n"
        "10. Relational Persistence Schema: Design and implement an isolated SQLAlchemy 2.0 relational schema on SQLite to persist policy configs, "
        "simulation runs, interaction traces, and aggregate results.\n"
        "11. REST API Interface: Expose FastAPI endpoints with strict Pydantic schema validation for health, schemes, districts, and simulation execution.\n"
        "12. Interactive React Dashboard: Deliver a responsive React 18 + Vite dashboard featuring policy controls, an SVG district map, "
        "KPI cards, persona inspection tables, and interactive social network graphs."
    )

    doc.add_heading("1.5 Scope of the Project", level=3)
    doc.add_paragraph(
        "The project encompasses the design and development of an academic simulation software prototype. "
        "The in-scope boundaries comprise: (a) modeling the DTE-administered EBC fee reimbursement scheme; (b) simulating synthetic student cohorts "
        "ranging from 1 to 50 personas per run (default: 10 personas); (c) supporting single-district simulations across all 36 Maharashtra districts; "
        "(d) evaluating statutory eligibility and computing financial relief; (e) simulating cognitive behavioral reasoning and peer dialogues; "
        "(f) persisting audit records in local SQLite; and (g) providing a web dashboard for interactive exploration."
    )
    doc.add_paragraph(
        "Strict Non-Scope Boundaries: The project does not submit real applications to the MahaDBT government portal, does not process real "
        "identifiable student data, does not make official scholarship grant decisions, and does not claim operational government deployment. "
        "Furthermore, statewide population scale of 1,000 personas and automated email report delivery are explicitly out of scope for the current system."
    )

    doc.add_heading("1.6 Expected Academic and Policy Outcomes", level=3)
    doc.add_paragraph(
        "The expected outcome is a technically sound, fully verified software system that demonstrates the utility of agent-based modeling in "
        "educational public policy. Academically, the project provides a reference architecture for integrating large language model reasoning "
        "with deterministic rule engines and bounded social networks. Operationally, it enables policy researchers to observe the simulated "
        "consequences of policy rule adjustments in a risk-free, transparent computational environment."
    )

    doc.add_heading("1.7 Organization of the Report", level=3)
    doc.add_paragraph(
        "This project report is structured into twelve comprehensive chapters:\n"
        "• Chapter 1 introduces the project background, motivation, problem definition, objectives, and scope.\n"
        "• Chapter 2 examines existing administrative practices, technology stacks, and compares conventional versus agent-based paradigms.\n"
        "• Chapter 3 details information gathering sources, requirement taxonomy, and epistemic data grounding.\n"
        "• Chapter 4 establishes in-scope capabilities, out-of-scope boundaries, user roles, and operational constraints.\n"
        "• Chapter 5 presents the formal functional, non-functional, and API requirements specification alongside a feasibility study.\n"
        "• Chapter 6 details system design, UML workflows, sequence architecture, DFDs, and the relational database ER diagram (Figure 6.8).\n"
        "• Chapter 7 describes the complete technical implementation of the policy engine, personas, agents, network, and React frontend.\n"
        "• Chapter 8 provides the verified automated test suite execution report (286 passed tests) and representative test cases.\n"
        "• Chapter 9 analyzes project risks, failure modes, and mitigation strategies.\n"
        "• Chapter 10 articulates current system limitations, conclusions, and future research directions.\n"
        "• Chapter 11 provides an operational User Manual with verified startup commands and result interpretation guides.\n"
        "• Chapter 12 records academic citations and official technical references.\n"
        "• Appendices A & B supply the formal JSON API contract and submission checklist."
    )

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # CHAPTER 2: PRESENT PRACTICES AND TECHNOLOGY CONTEXT
    # -------------------------------------------------------------------------
    doc.add_heading("CHAPTER 2", level=1)
    doc.add_heading("2. PRESENT PRACTICES AND TECHNOLOGY CONTEXT", level=2)

    doc.add_heading("2.1 Analysis of Existing Administrative Systems", level=3)
    doc.add_paragraph(
        "The administrative delivery of higher education scholarships in Maharashtra relies primarily on the MahaDBT (Direct Benefit Transfer) "
        "portal—a state-level enterprise e-governance infrastructure. Under the standard workflow, an applicant registers on the portal, "
        "manually enters demographic and academic details, uploads supporting certificates issued by revenue and collegiate authorities, "
        "and submits an application for institutional scrutiny. Scrutiny officers verify physical and scanned documents against published Government "
        "Resolutions (GRs) before recommending the application for departmental approval and treasury disbursement."
    )
    doc.add_paragraph(
        "While MahaDBT functions effectively as a transaction processing portal, it is not designed to perform predictive, behavioral, or "
        "counterfactual simulation. Administrative officers and academic researchers cannot use MahaDBT to answer crucial 'what-if' policy questions: "
        "What happens to total budget outlays if the lower income slab is raised from ₹2.5L to ₹4.0L? How does peer encouragement influence rural female "
        "enrolment? If document assistance centers are established, how many marginal applicants will cross the threshold from document collection to "
        "successful submission? The existing infrastructure records what has already happened, but offers no computational framework to model the "
        "behavioral dynamics that determine who gets left behind."
    )

    doc.add_heading("2.2 Technology Stack and Implementation Baseline", level=3)
    doc.add_paragraph(
        "To address these analytical challenges, the Maharashtra Policy Simulator is constructed upon a modern, modular, open-source technology stack. "
        "The backend leverages Python 3.12, selected for its mature scientific computing ecosystem, dataclass support, and robust machine learning libraries. "
        "FastAPI delivers high-performance asynchronous HTTP routing, automated OpenAPI documentation, and strict schema validation powered by Pydantic v2. "
        "The persistence layer utilizes modern SQLAlchemy 2.0 DeclarativeBase with an embedded SQLite database (simulator.db), enforcing foreign key "
        "constraints via engine connection events. The frontend interface is developed with React 18 and Vite 6, using standard component-level CSS and "
        "SVG vector mapping. Automated testing is driven by Pytest, ensuring zero-regression across simulation and service boundaries."
    )

    # Technology Stack Table
    tech_headers = ["Layer / Subsystem", "Technology / Framework", "Specific Architectural Role"]
    tech_data = [
        ["Runtime Language", "Python 3.12.10", "Core simulation engine, persona generator, and service orchestration"],
        ["API Framework", "FastAPI >= 0.115.0", "Asynchronous REST endpoints, CORS handling, and HTTP error routing"],
        ["Data Validation", "Pydantic >= 2.10.0", "Typed schema validation for API request bodies and response DTOs"],
        ["Persistence / ORM", "SQLAlchemy >= 2.0.30", "Modern 2.0 mapped_column ORM entities, session management, and queries"],
        ["Relational Database", "SQLite 3.x (simulator.db)", "Local embedded ACID storage with PRAGMA foreign_keys=ON enforcement"],
        ["Cognitive AI Layer", "Google Gemini API (3.1-flash-lite)", "Optional real-time generative reasoning, intentions, and peer dialogue"],
        ["Offline LLM Stub", "StubLLMProvider (Custom)", "Deterministic, zero-cost rules-grounded psychological reasoning engine"],
        ["Frontend UI", "React 18.3 + Vite 6.0", "Component-based interactive dashboard, state management, and SVG mapping"],
        ["Security / Crypto", "Argon2id + SHA-256", "Hardware-resistant password hashing and secure token generation"],
        ["Automated Testing", "Pytest >= 8.3.0", "Comprehensive test suite covering 286 unit and integration test cases"],
        ["Data Ingestion", "OpenPyXL / Census Adapter", "Grounded demographic ingestion for Dhule 2010–11 educational tables"]
    ]
    create_and_format_table(doc, [1.6, 2.2, 2.8], tech_headers, tech_data, align_cols=['L', 'L', 'L'])

    doc.add_heading("2.3 Proposed Simulation Platform Overview", level=3)
    doc.add_paragraph(
        "The proposed Maharashtra Policy Simulator couples a legal rule engine with agent-based behavioral modeling. "
        "When an analyst triggers a simulation, the system initializes synthetic student agents populated with demographic, academic, and economic "
        "attributes derived from empirical district tables. The policy engine evaluates statutory eligibility under the configured policy mode. "
        "Each agent then engages in a multi-step cognitive loop: observing its eligibility, reasoning about perceived bureaucratic barriers, "
        "exchanging knowledge across a synthetic social network, updating its internal awareness and readiness, and taking action to progress through "
        "the application funnel. Cohort outcomes are aggregated into macro KPIs, fiscal expenditures, and demographic disparity breakdowns."
    )

    doc.add_heading("2.4 Comparative Analysis: Conventional vs. Agent-Based Approach", level=3)
    doc.add_paragraph(
        "Table 2.2 highlights the fundamental architectural differences between conventional administrative portals and the agent-based simulation approach."
    )

    # Comparative Table
    comp_headers = ["Analytical Dimension", "Conventional Administrative Portal / Calculator", "Maharashtra Policy Simulator (Agent-Based)"]
    comp_data = [
        ["Eligibility Assessment", "Static, single-instance verification against published criteria", "Multi-stage evaluation embedded within longitudinal student lifecycles"],
        ["Behavioral Representation", "Implicit assumption of 100% awareness and perfect document readiness", "Explicit modeling of awareness gaps, document friction, and institutional trust"],
        ["Peer Influence Dynamics", "Ignored; applicants are modeled as isolated independent actors", "Bounded social graph (k ≤ 2) modeling asymmetric knowledge and trust diffusion"],
        ["Policy Experimentation", "Rigid; requires formal IT code changes or database reconfiguration", "Four configurable simulation modes: Statutory, Legacy PoC, Override, Counterfactual"],
        ["Financial Modeling", "Records actual past disbursements or single applicant estimates", "Aggregates tuition relief, exam fee relief, and net student-payable burdens"],
        ["Data Provenance", "Live PII citizen records subject to strict privacy constraints", "Fully synthetic citizen personas derived from aggregated census baselines"],
        ["Primary Purpose", "Transaction processing, document verification, and treasury payout", "Hypothetical policy analysis, sensitivity testing, and academic exploration"],
        ["Failure Diagnosis", "Binary rejection notice without behavioral explanation", "Granular barrier attribution, inner monologue traces, and dropout funnel analysis"]
    ]
    create_and_format_table(doc, [1.6, 2.4, 2.6], comp_headers, comp_data, align_cols=['L', 'L', 'L'])

    doc.add_heading("2.5 Regulatory Policy Context and Legal Safeguards", level=3)
    doc.add_paragraph(
        "The statutory rules encoded within the simulation engine strictly mirror the directives of the Directorate of Technical Education, Maharashtra. "
        "The statutory income ceiling of ₹8,00,000 per annum, the Centralized Admission Process (CAP) mandatory criterion, and the exclusion of deemed "
        "or private universities reflect current regulatory frameworks. However, policy modeling requires epistemic honesty regarding areas of regulatory "
        "interpretation. In particular, while female students are statutorily entitled to 100% tuition and examination fee reimbursement, the examination fee "
        "reimbursement for male students varies across specific departmental circulars. In this implementation, male examination fee relief is modeled "
        "provisionally at 50% for eligible students. The software explicitly labels this parameter as provisional, and the report recommends that analysts "
        "verify the latest applicable Government Resolution (GR) before applying simulation findings to real-world budget planning."
    )

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # CHAPTER 3: INFORMATION GATHERING AND REQUIREMENT SOURCES
    # -------------------------------------------------------------------------
    doc.add_heading("CHAPTER 3", level=1)
    doc.add_heading("3. INFORMATION GATHERING AND REQUIREMENT SOURCES", level=2)

    doc.add_heading("3.1 Primary Requirement Sources and Policy Baselines", level=3)
    doc.add_paragraph(
        "The functional and architectural requirements for the Maharashtra Policy Simulator were synthesized from five primary sources:\n\n"
        "1. Official Government Notifications: Circulars and scheme guidelines published on the DTE Maharashtra portal and MahaDBT portal "
        "defining scheme codes (RCSMS-EBC), income eligibility thresholds, attendance requirements, and institution categories.\n"
        "2. Empirical Census Datasets: The official 2010–11 Dhule Educational Census table (Dhule_Education_Social_Community_Services_2010_11.xlsx) "
        "and Directorate of Economics & Statistics (DES) tables for Mumbai City, providing ground-truth empirical priors for demographic distributions.\n"
        "3. Academic Literature: Research publications in the Journal of Artificial Societies and Social Simulation (JASSS) and Computational Urban Science "
        "on synthetic population generation, homophily-based tie formation, and agent-based policy modeling.\n"
        "4. Software Architecture Specifications: The backend and frontend technical handoff specifications establishing Pydantic data contracts, "
        "API schema bounds, and transaction boundaries.\n"
        "5. Automated Test Evidence: The project test suite comprising 286 passing automated tests verifying policy edge cases, boundary behaviors, "
        "and security isolation."
    )

    doc.add_heading("3.2 Requirement Taxonomy and Separation of Concerns", level=3)
    doc.add_paragraph(
        "To maintain rigorous academic integrity and prevent feature misrepresentation, requirements were classified into three operational categories:\n"
        "• Publicly Exposed Capabilities: Features fully implemented in the backend and accessible via documented public REST endpoints and UI components "
        "(e.g., single-district simulation, 36 district configurations, 4 policy modes, offline stub reasoning, KPI rendering).\n"
        "• Internal Backend Capabilities: Features fully implemented as internal Python services or database adapters but not yet surfaced as public "
        "REST APIs or dashboard views (e.g., administrative application lifecycle service, automated scenario comparison module, historical run retrieval).\n"
        "• Planned Future Scope: Features identified in architectural roadmaps but deliberately excluded from the current baseline (e.g., statewide 1,000-persona "
        "batch persistence, email summary delivery, OTP mobile authentication)."
    )

    doc.add_heading("3.3 Epistemic Grounding and Synthetic Assumptions", level=3)
    doc.add_paragraph(
        "A critical principle of this project is epistemic transparency: the simulator never masquerades synthetic outputs as real student data. "
        "Every generated persona is partitioned into four distinct provenance classes:\n"
        "1. Grounded Reference Fields: Directly sampled from official empirical census distributions (e.g., taluka distribution, collegiate gender ratio, "
        "professional stream share in Dhule).\n"
        "2. Derived Demographic Fields: Logically derived from demographic combinations (e.g., age calibrated to collegiate degree level, academic gap years).\n"
        "3. Synthetic Behavioral Priors: Calibrated probabilistic distributions representing human factors (e.g., initial scheme awareness, digital literacy, "
        "document readiness, institutional trust, financial urgency).\n"
        "4. Policy Rule Assumptions: Baseline regulatory assumptions (e.g., 50% baseline tuition relief, maximum network degree bound k ≤ 2)."
    )

    doc.add_heading("3.4 Requirement Traceability Matrix", level=3)
    doc.add_paragraph(
        "Table 3.1 traces the primary requirement sources to the implemented system modules."
    )

    # Traceability Table
    trace_headers = ["Requirement Source", "System Subsystem / Module", "Verified Functional Capability"]
    trace_data = [
        ["DTE Scheme Circulars", "simulation/policy_rules.py", "Statutory eligibility evaluation, income ceilings, and gender fee relief"],
        ["Dhule Educational Census (2010-11)", "data/dhule_adapter.py", "Empirically grounded demographic and institutional distributions for Dhule"],
        ["DES Mumbai City Tables", "simulation/district_config.py", "Urban collegiate stream and caste distribution priors for Mumbai City"],
        ["JASSS Literature (Chapuis et al.)", "simulation/persona_generator.py", "Iterative multi-attribute synthetic student generation and reproducible seeds"],
        ["Social Network Theory (Jiang et al.)", "simulation/social_network.py", "Homophily-based tie formation and bounded social graph (k ≤ 2)"],
        ["Pydantic Data Contracts", "backend/models.py & backend/main.py", "Strict schema validation and public REST endpoint contracts"]
    ]
    create_and_format_table(doc, [2.0, 2.2, 2.4], trace_headers, trace_data, align_cols=['L', 'L', 'L'])

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # CHAPTER 4: PROJECT SCOPE AND BOUNDARIES
    # -------------------------------------------------------------------------
    doc.add_heading("CHAPTER 4", level=1)
    doc.add_heading("4. PROJECT SCOPE AND BOUNDARIES", level=2)

    doc.add_heading("4.1 In-Scope Functional Capabilities", level=3)
    doc.add_paragraph(
        "The implemented scope of the Maharashtra Policy Simulator encompasses the following production-grade capabilities:\n"
        "• Four Policy Modes: Full implementation of statutory (DTE rules), legacy_poc (historical baseline), override (uniform rate), "
        "and counterfactual (custom parameter overrides).\n"
        "• 36 District Demographics: Demographic profiles, taluka mappings, and baseline configurations for all 36 Maharashtra districts, "
        "accessible via GET /api/districts.\n"
        "• Single-District Cohort Simulations: Dynamic generation and execution of student cohorts ranging from 1 to 50 personas per run (default: 10 personas).\n"
        "• Deterministic Seed Reproducibility: Identical random seeds produce byte-for-byte identical student cohorts, personality traits, and social ties.\n"
        "• Cognitive Agent Reasoning: Observe–Reason–Interact–Act–Update cognitive loop modeling awareness, intention, barriers, and monologue.\n"
        "• Dual LLM Support: Deterministic offline StubLLMProvider (zero API cost) and optional Google Gemini API provider with graceful fallback.\n"
        "• Bounded Peer Network: Social graph creation with degree bound k ≤ 2 and homophily-based dialogue across 4 thematic interaction topics.\n"
        "• Longitudinal Simulation Funnel: Multi-step execution (1 to 5 rounds) tracking student transitions from Uninformed to Applied.\n"
        "• Reconciled Financial Metrics: Rigorous fee relief calculation (Tuition + Exam relief) and remaining net student-payable obligations.\n"
        "• Relational Database Persistence: SQLAlchemy 2.0 ORM schema (12 domain tables + 4 auth tables) on SQLite, with transaction flush handling.\n"
        "• Public REST API: Four core endpoints (health, schemes, districts, simulate) plus seven user authentication endpoints.\n"
        "• React Frontend Dashboard: Complete web interface featuring policy controls, an SVG district map, KPI cards, persona tables, detail modals, "
        "and social network graphs."
    )

    doc.add_heading("4.2 Explicitly Out-of-Scope and Unimplemented Features", level=3)
    doc.add_paragraph(
        "To establish unequivocal project boundaries, the following capabilities are explicitly declared OUT OF SCOPE and are NOT implemented:\n\n"
        "1. No 1,000-Persona Population: The current project scope does not support or include a 1,000-persona statewide population. Supported cohort sizes "
        "are strictly bounded between 1 and 50 personas per simulation run.\n"
        "2. No Email Report Generation or Delivery: The application does not generate or transmit simulation reports, PDF summaries, or notifications via email. "
        "No email service is active in the simulation workflow.\n"
        "3. No MahaDBT Portal Integration: The system has no interface, scraper, or bot connection to official government scholarship portals.\n"
        "4. No Real Student Data: The platform does not store or process real student identities, Aadhaar numbers, or bank account credentials.\n"
        "5. No Public Administrative Portal: The internal application lifecycle service (desk scrutiny, approvals, disbursements) has no public REST API "
        "or frontend administrative dashboard.\n"
        "6. No Public Historical Run Retrieval: Although simulation runs are persisted to SQLite via internal adapters, no public REST endpoint exists "
        "to query or retrieve past simulation histories from the frontend.\n"
        "7. No Public Scenario Comparison Endpoint: The internal scenario comparison library is not exposed through a public API route."
    )

    doc.add_heading("4.3 User Personas and Operational Target Classes", level=3)
    doc.add_paragraph(
        "Table 4.1 outlines the primary target users and their legitimate interactions with the system."
    )

    # User Roles Table
    user_headers = ["User Role / Persona", "Primary System Purpose", "Operational Permissions & Boundaries"]
    user_data = [
        ["Policy Analyst / Researcher", "Explore policy assumptions, test counterfactual reforms, and evaluate fiscal impacts", "Full access to simulation dashboard, district selector, and policy mode controls"],
        ["Academic Evaluator", "Review software architecture, inspect data contracts, and verify test suite coverage", "Read-only access to code repositories, API documentation, and test logs"],
        ["Student / Demonstrator", "Execute live academic demonstrations of agent reasoning and peer social interactions", "Standard user access to configure and execute cohorts (1–50 personas)"]
    ]
    create_and_format_table(doc, [1.8, 2.4, 2.4], user_headers, user_data, align_cols=['L', 'L', 'L'])

    doc.add_heading("4.4 Execution Environment and Deployment Specifications", level=3)
    doc.add_paragraph(
        "The project is engineered for execution on modern Windows and POSIX-compliant developer workstations. "
        "The backend requires Python 3.12 with Uvicorn server. The frontend requires Node.js (v18+) with Vite development tooling. "
        "Persistence operates locally via file-based SQLite (simulator.db) located at the project root, requiring no external database server daemon. "
        "The application executes entirely offline in its default configuration; internet connectivity is required only when optional live Gemini LLM "
        "reasoning is selected by supplying a valid GEMINI_API_KEY."
    )

    doc.add_heading("4.5 System Constraints and Epistemic Safeguards", level=3)
    doc.add_paragraph(
        "The system enforces strict operational constraints to safeguard system stability and epistemic validity:\n"
        "• Cohort Size Limitation: Single-district cohorts are restricted to a maximum of 50 personas to prevent excessive browser DOM rendering latency "
        "and control LLM execution time.\n"
        "• Step Count Limitation: Simulation rounds are constrained to a maximum of 5 steps, sufficient to observe the full behavioral progression funnel.\n"
        "• Epistemic Separation: Synthetic personas are flagged with provenance metadata (epistemic_status: empirical_observed vs provisional) to prevent "
        "misleading data interpretations."
    )

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # CHAPTER 5: REQUIREMENTS SPECIFICATION AND FEASIBILITY STUDY
    # -------------------------------------------------------------------------
    doc.add_heading("CHAPTER 5", level=1)
    doc.add_heading("5. REQUIREMENTS SPECIFICATION AND FEASIBILITY STUDY", level=2)

    doc.add_heading("5.1 Functional Requirements Specification (FR-01 to FR-16)", level=3)
    doc.add_paragraph(
        "Table 5.1 details the sixteen core functional requirements implemented and verified within the system."
    )

    # Functional Requirements Table
    fr_headers = ["Req ID", "Functional Requirement Statement", "Implementation Status & Verification Evidence"]
    fr_data = [
        ["FR-01", "The system shall provide 4 configurable policy simulation modes: statutory, legacy_poc, override, and counterfactual.", "Implemented: simulation/policy_rules.py & verified in test_dte_policy.py"],
        ["FR-02", "The system shall generate multi-attribute synthetic student personas with deterministic random seed reproducibility.", "Implemented: simulation/persona_generator.py & verified in test_persona_generator.py"],
        ["FR-03", "The system shall evaluate statutory scholarship eligibility against Maharashtra domicile, CAP admission, and income rules.", "Implemented: RajarshiShahuPolicyEngine & verified in test_slice.py"],
        ["FR-04", "The system shall compute gender-differentiated tuition fee relief (100% female; tiered male up to ₹8L ceiling).", "Implemented: simulation/policy_rules.py & verified across 31 DTE unit tests"],
        ["FR-05", "The system shall calculate examination fee relief, applying 100% for female students and provisional 50% for eligible male students.", "Implemented: simulation/policy_rules.py & verified in test_dte_policy.py"],
        ["FR-06", "The system shall support user-defined uniform reimbursement rates [0.0, 1.0] in override policy mode.", "Implemented: simulation/engine.py & verified in test_dte_policy.py"],
        ["FR-07", "The system shall accept and validate counterfactual policy parameters for sensitivity analysis.", "Implemented: backend/models.py & verified in test_api.py"],
        ["FR-08", "The system shall model longitudinal student awareness, document readiness, and trust progression over 1 to 5 rounds.", "Implemented: SimulationEngine & verified in test_cohort_simulation.py"],
        ["FR-09", "The system shall generate a bounded synthetic social graph (k ≤ 2) and simulate peer dialogues across 4 distinct topics.", "Implemented: simulation/social_network.py & verified in test_social_interaction.py"],
        ["FR-10", "The system shall provide an offline deterministic StubLLMProvider generating psychological reasoning without API keys.", "Implemented: simulation/agent.py & verified in test_ai_persona_agent.py"],
        ["FR-11", "The system shall integrate an optional Google Gemini LLM provider with automated graceful fallback to the offline stub.", "Implemented: GeminiLLMProvider in simulation/agent.py"],
        ["FR-12", "The system shall compute cohort-level aggregate metrics, net payable fee burdens, and demographic uptake rates.", "Implemented: AggregateMetrics mapping in backend/service.py"],
        ["FR-13", "The system shall expose demographic profiles and baseline metadata for all 36 Maharashtra districts via REST API.", "Implemented: GET /api/districts & verified in test_district_diversity.py"],
        ["FR-14", "The system shall persist simulation runs, persona snapshots, interactions, and aggregate results in SQLite via SQLAlchemy.", "Implemented: backend/simulation_persistence.py & verified in test_database.py"],
        ["FR-15", "The system shall enforce Pydantic schema validation rejecting invalid inputs with HTTP 422 Unprocessable Entity.", "Implemented: backend/models.py & verified in test_api.py"],
        ["FR-16", "The system shall provide an interactive web dashboard rendering policy controls, SVG map, KPI cards, and social graphs.", "Implemented: React 18 + Vite frontend in frontend/src/"]
    ]
    create_and_format_table(doc, [1.0, 3.4, 2.4], fr_headers, fr_data, align_cols=['C', 'L', 'L'])

    doc.add_heading("5.2 Non-Functional Requirements Specification", level=3)
    doc.add_paragraph(
        "• Performance: Simulation execution for a standard cohort of 10 students over 2 simulation rounds using the offline stub provider "
        "completes in under 50 milliseconds. Single-district execution for 50 students completes in under 250 milliseconds.\n"
        "• Reliability and Graceful Degradation: Missing or invalid Gemini API keys automatically trigger fallback to the deterministic offline stub provider "
        "without throwing runtime exceptions or crashing active simulations.\n"
        "• Security and Metadata Isolation: User authentication models (AuthBase) are strictly isolated from simulation domain models (Base), preventing "
        "metadata contamination. Session cookies enforce HttpOnly, SameSite=Lax, and secure attributes.\n"
        "• Usability and Precision: All financial amounts are calculated and formatted in Indian Rupees (INR). Monetary figures reconcile exactly: "
        "Total Fee Relief = Tuition Fee Relief + Examination Fee Relief.\n"
        "• Determinism: Simulations executed with identical inputs and random seeds produce byte-identical JSON outputs, ensuring full academic auditability."
    )

    doc.add_heading("5.3 REST API Interface Specifications", level=3)
    doc.add_paragraph(
        "Table 5.2 documents the publicly accessible REST endpoints provided by the FastAPI application."
    )

    # API Endpoints Table
    api_headers = ["HTTP Method", "Path", "Request Body / Params", "Primary Purpose"]
    api_data = [
        ["GET", "/api/health", "None", "Health check endpoint confirming API version, scheme name, and total supported districts (36)"],
        ["GET", "/api/schemes", "None", "Returns configured policy scheme parameters, income ceiling (₹8L), and statutory baseline rates"],
        ["GET", "/api/districts", "None", "Lists all 36 Maharashtra districts with division, region type, provenance tier, and taluka arrays"],
        ["POST", "/api/simulate", "SimulationRequest (JSON)", "Executes cohort simulation (cohort 1–50, steps 1–5, 4 policy modes) and returns complete DTO"],
        ["POST", "/api/auth/*", "Registration, Login, Reset", "Seven endpoints managing Argon2id authentication, session cookies, and password reset tokens"]
    ]
    create_and_format_table(doc, [1.2, 1.8, 1.8, 2.0], api_headers, api_data, align_cols=['C', 'L', 'L', 'L'])

    doc.add_heading("5.4 Input Validation and Boundary Enforcements", level=3)
    doc.add_paragraph(
        "FastAPI and Pydantic v2 enforce strict boundary validation on incoming payloads:\n"
        "• cohort_size: Must be an integer between 1 and 50 inclusive (ge=1, le=50). Payloads exceeding 50 are rejected with HTTP 422.\n"
        "• simulation_steps: Must be an integer between 1 and 5 inclusive (ge=1, le=5).\n"
        "• district: Must match one of the 36 valid Maharashtra districts. Invalid district names return HTTP 400 Bad Request with a list of supported districts.\n"
        "• override_reimbursement_rate: When supplied, must be a float between 0.0 and 1.0 inclusive.\n"
        "• policy_mode: Must be one of 'statutory', 'legacy_poc', 'override', or 'counterfactual'."
    )

    doc.add_heading("5.5 Multi-Dimensional Feasibility Study", level=3)
    doc.add_paragraph(
        "5.5.1 Technical Feasibility: The platform is built entirely upon established, mature technologies (Python, FastAPI, SQLite, React, Vite). "
        "The decoupling of policy evaluation from behavioral simulation ensures maintainability. The offline stub LLM ensures the system operates "
        "reliably even in environments without external internet connectivity.\n\n"
        "5.5.2 Economic Feasibility: The implementation utilizes zero-cost, open-source software libraries. By establishing the offline StubLLMProvider "
        "as the default reasoning engine, the system eliminates recurring cloud API inference costs during standard academic usage.\n\n"
        "5.5.3 Operational Feasibility: The web dashboard provides an intuitive, user-friendly interface that requires no terminal commands or programming "
        "knowledge to configure and execute policy simulations. It is fully operational as an academic research and policy demonstration platform."
    )

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # CHAPTER 6: SYSTEM ARCHITECTURE AND DESIGN
    # -------------------------------------------------------------------------
    doc.add_heading("CHAPTER 6", level=1)
    doc.add_heading("6. SYSTEM ARCHITECTURE AND DESIGN", level=2)

    doc.add_heading("6.1 High-Level Modular System Architecture", level=3)
    doc.add_paragraph(
        "The Maharashtra Policy Simulator is structured around a three-tier decoupled architecture: Presentation Tier (React 18 + Vite), "
        "Application Service Tier (FastAPI + Python Simulation Engine), and Persistence Tier (SQLAlchemy 2.0 + SQLite). "
        "The architecture enforces strict separation of concerns: the policy rule engine operates independently of the LLM provider, "
        "and authentication metadata is isolated from simulation domain records."
    )

    # ASCII Architecture Diagram
    p_arch = doc.add_paragraph()
    p_arch.paragraph_format.line_spacing = 1.0
    r_arch = p_arch.add_run(
        "+-----------------------------------------------------------------------------------+\n"
        "|                             PRESENTATION LAYER (React 18 + Vite)                 |\n"
        "|  +-------------------+  +-------------------+  +---------------+  +------------+  |\n"
        "|  | Policy Controls   |  | Interactive Map   |  | KPI Cards     |  | Persona UI |  |\n"
        "|  +-------------------+  +-------------------+  +---------------+  +------------+  |\n"
        "+-----------------------------------------+-----------------------------------------+\n"
        "                                          | HTTP / JSON (/api/simulate)\n"
        "                                          v\n"
        "+-----------------------------------------------------------------------------------+\n"
        "|                             APPLICATION TIER (FastAPI Backend)                    |\n"
        "|  +-----------------------------------------------------------------------------+  |\n"
        "|  | FastAPI REST Router: /api/health, /api/schemes, /api/districts, /api/simulate |  |\n"
        "|  +-----------------------------------------------------------------------------+  |\n"
        "|  | Pydantic v2 Schema Validation: SimulationRequest -> SimulationResponse DTO  |  |\n"
        "|  +--------------------------------------+--------------------------------------+  |\n"
        "|                                         |                                         |\n"
        "|                                         v                                         |\n"
        "|  +-----------------------------------------------------------------------------+  |\n"
        "|  |                          SIMULATION ENGINE SUBSYSTEMS                       |  |\n"
        "|  |  +----------------------+  +---------------------+  +--------------------+  |  |\n"
        "|  |  | Policy Rule Engine   |  | Persona Generator   |  | Social Network     |  |  |\n"
        "|  |  | - Statutory DTE      |  | - 36 Districts      |  | - Degree k <= 2    |  |  |\n"
        "|  |  | - Legacy PoC         |  | - Dhule Adapter     |  | - Homophily Ties   |  |  |\n"
        "|  |  | - Override / Counter |  | - Seed Determinism  |  | - 4 Dialogue Topics|  |  |\n"
        "|  |  +----------------------+  +---------------------+  +--------------------+  |  |\n"
        "|  |  +-----------------------------------------------------------------------+  |  |\n"
        "|  |  | Cognitive Agent Engine: Observe -> Reason -> Interact -> Act -> Update|  |  |\n"
        "|  |  | [StubLLMProvider (Offline Default)  |  GeminiLLMProvider (Optional)]  |  |  |\n"
        "|  |  +-----------------------------------------------------------------------+  |  |\n"
        "|  +--------------------------------------+--------------------------------------+  |\n"
        "+-----------------------------------------+-----------------------------------------+\n"
        "                                          | SQLAlchemy 2.0 ORM\n"
        "                                          v\n"
        "+-----------------------------------------------------------------------------------+\n"
        "|                       DATA PERSISTENCE LAYER (SQLite: simulator.db)               |\n"
        "|  +---------------------------------------+  +----------------------------------+  |\n"
        "|  | Simulation Domain Models (Base):      |  | Authentication Models (AuthBase):|  |\n"
        "|  | - policies, policy_configurations     |  | - users, user_sessions           |  |\n"
        "|  | - synthetic_personas, simulation_runs |  | - email_verification_tokens      |  |\n"
        "|  | - persona_run_states, interactions    |  | - password_reset_tokens          |  |\n"
        "|  | - individual_outcomes, aggregates     |  | (Strict DeclarativeBase Isolation|  |\n"
        "|  +---------------------------------------+  +----------------------------------+  |\n"
        "+-----------------------------------------------------------------------------------+\n"
    )
    r_arch.font.name = 'Consolas'
    r_arch.font.size = Pt(8.5)

    p_f61 = doc.add_paragraph()
    p_f61.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_f61 = p_f61.add_run("Figure 6.1: High-Level Modular System Architecture of the Implemented Simulator")
    r_f61.font.bold = True
    r_f61.font.size = Pt(10)

    doc.add_heading("6.2 End-to-End Simulation Execution Flowchart", level=3)
    doc.add_paragraph(
        "Figure 6.2 illustrates the sequential execution pipeline when a simulation request is submitted to the backend API."
    )

    p_flow = doc.add_paragraph()
    p_flow.paragraph_format.line_spacing = 1.0
    r_flow = p_flow.add_run(
        "  [Start Simulation Request]\n"
        "             |\n"
        "             v\n"
        "  [1. Validate Request Payload (Pydantic: cohort 1-50, steps 1-5, valid district)]\n"
        "             |\n"
        "             v\n"
        "  [2. Generate Grounded Synthetic Cohort (SyntheticPersonaGenerator; seed=42)]\n"
        "             |\n"
        "             v\n"
        "  [3. Evaluate Baseline Statutory Eligibility (RajarshiShahuPolicyEngine)]\n"
        "             |\n"
        "             +-------------------------------------------------------+\n"
        "             | LOOP: For Each Simulation Step (Step 1 to N <= 5)     |\n"
        "             |   v                                                   |\n"
        "             |   [4. Observe: Agent reviews statutory eligibility]   |\n"
        "             |   v                                                   |\n"
        "             |   [5. Reason: Cognitive assessment of barriers & intent|\n"
        "             |   v                                                   |\n"
        "             |   [6. Interact: Bounded peer dialogue across graph]   |\n"
        "             |   v                                                   |\n"
        "             |   [7. Act: Advance application stage (Uninformed->App)]\n"
        "             |   v                                                   |\n"
        "             |   [8. Update: Adjust awareness, trust, document score]|\n"
        "             +-------------------------------------------------------+\n"
        "             |\n"
        "             v\n"
        "  [9. Calculate Aggregate Metrics, Fiscal Relief & Net Balances]\n"
        "             |\n"
        "             v\n"
        "  [10. Optional Persistence Flush via SimulationPersistenceAdapter]\n"
        "             |\n"
        "             v\n"
        "  [11. Return Validated SimulationResponse DTO to React Frontend] -> [End]\n"
    )
    r_flow.font.name = 'Consolas'
    r_flow.font.size = Pt(8.5)

    p_f62 = doc.add_paragraph()
    p_f62.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_f62 = p_f62.add_run("Figure 6.2: End-to-End Simulation Execution Flowchart")
    r_f62.font.bold = True
    r_f62.font.size = Pt(10)

    doc.add_heading("6.3 Cognitive Agent Cycle Workflow", level=3)
    doc.add_paragraph(
        "Each synthetic student agent functions as an autonomous cognitive entity executing an Observe–Reason–Interact–Act–Update cycle:\n"
        "• Observe: The agent inspects its static demographic profile, family income, attendance record, and statutory eligibility evaluation.\n"
        "• Reason: The agent assesses perceived administrative barriers (documentation complexity, income certification friction, portal usability) "
        "and formulates an application probability, completion probability, and inner monologue.\n"
        "• Interact: The agent communicates with adjacent peers in the synthetic social graph. Information and encouragement diffuse asymmetrically.\n"
        "• Act: If internal readiness and application probability exceed threshold boundaries, the agent transitions its behavioral state "
        "(UNINFORMED → AWARE → COLLECTING_DOCUMENTS → APPLIED).\n"
        "• Update: Post-interaction psychological scores (awareness gain, institutional trust boost, document readiness) are committed for the next step."
    )

    doc.add_heading("6.4 Use Case Analysis and User Interactions", level=3)
    doc.add_paragraph(
        "Figure 6.4 details the primary use cases supported for the Analyst / User persona:\n"
        "1. Configure Simulation: Select target district (36 districts), cohort size (1–50), simulation steps (1–5), seed, and policy mode.\n"
        "2. Execute Simulation: Submit payload to POST /api/simulate and await deterministic calculation.\n"
        "3. View Macro KPIs: Inspect total personas, eligible count, uptake rate, total fee relief (INR), and average relief per eligible student.\n"
        "4. Inspect Personas: Browse individual student records, filter by eligibility status, and open modal views to inspect inner monologues and barriers.\n"
        "5. Explore Social Network: Visualize the synthetic social graph, inspect peer connections, and review simulated dialogues.\n"
        "6. Analyze Demographic Disparities: Examine gender, caste, and institutional distribution of scholarship benefits."
    )

    doc.add_heading("6.5 System Sequence Architecture", level=3)
    doc.add_paragraph(
        "The interaction sequence among system components during a simulation execution is depicted in Figure 6.5."
    )

    p_seq = doc.add_paragraph()
    p_seq.paragraph_format.line_spacing = 1.0
    r_seq = p_seq.add_run(
        "User (Browser)        FastAPI Backend           SimulationService      Policy/Agent Engine    Database (SQLite)\n"
        "      |                      |                          |                      |                      |\n"
        "      |-- 1. Click 'Run' --->|                          |                      |                      |\n"
        "      |   POST /api/simulate |                          |                      |                      |\n"
        "      |                      |-- 2. Validate Payload -->|                      |                      |\n"
        "      |                      |                          |-- 3. Generate Cohort>|                      |\n"
        "      |                      |                          |-- 4. Evaluate Policy>|                      |\n"
        "      |                      |                          |-- 5. Multi-step Run->|                      |\n"
        "      |                      |                          |                      |                      |\n"
        "      |                      |                          |<- 6. Return Result --|                      |\n"
        "      |                      |                          |-- 7. Flush Adapter (Optional) ------------->|\n"
        "      |                      |                          |                      |                      |\n"
        "      |                      |<- 8. Return Response DTO |                      |                      |\n"
        "      |<- 9. Render JSON ----|                          |                      |                      |\n"
        "      |   (KPIs, Map, Table) |                          |                      |                      |\n"
    )
    r_seq.font.name = 'Consolas'
    r_seq.font.size = Pt(8.5)

    p_f65 = doc.add_paragraph()
    p_f65.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_f65 = p_f65.add_run("Figure 6.5: System Sequence Architecture for Simulation Execution")
    r_f65.font.bold = True
    r_f65.font.size = Pt(10)

    doc.add_heading("6.6 Data Flow Diagrams (DFD Level 0 and Level 1)", level=3)
    doc.add_paragraph(
        "DFD Level 0 (Context Level): The external entity (Analyst/User) supplies simulation parameters (district, cohort size, policy mode, seed) "
        "to Process 0 (Maharashtra Policy Simulator). The system queries the local database and internal district configs, executes the simulation, "
        "and returns structured results (KPIs, student tables, social graphs) to the user.\n\n"
        "DFD Level 1 (Process Decomposition): Decomposes Process 0 into eight constituent sub-processes: (1.0) Validate Request Payload; "
        "(2.0) Generate Synthetic Personas; (3.0) Evaluate Policy Rules; (4.0) Cognitive Agent Simulation; (5.0) Peer Social Interaction; "
        "(6.0) Calculate Reconciled Metrics; (7.0) Persist Run Records; and (8.0) Serialize and Return Response DTO."
    )

    doc.add_heading("6.7 Data Persistence and Relational Schema Design (Figure 6.8 ER Diagram)", level=3)
    doc.add_paragraph(
        "A critical finding from our comprehensive codebase audit concerns the architecture of the persistence layer. "
        "The relational schema is implemented in backend/db_models.py (Simulation Domain) and backend/auth/models.py (Authentication) using SQLAlchemy 2.0. "
        "The architecture enforces strict DeclarativeBase separation: simulation domain models inherit from Base, while human user authentication "
        "models inherit from AuthBase. This guarantees zero namespace collisions and prevents authentication tables from contaminating simulation metadata."
    )
    doc.add_paragraph(
        "Important Persistence Distinction: In the current operational implementation, baseline synthetic student personas are generated "
        "dynamically in memory on demand and are NOT permanently stored or reused from PostgreSQL or SQLite. When POST /api/simulate executes, "
        "it operates in memory with persist=False by default. Simulation runs, individual persona snapshots, interactions, and aggregate results "
        "are persisted via SimulationPersistenceAdapter only when an active database session is explicitly passed to the service layer. "
        "In the local database file (simulator.db), only authentication tables currently exist with 0 rows; simulation domain tables are created "
        "dynamically during persistence testing."
    )
    doc.add_paragraph(
        "Figure 6.8 presents the exact, verified Entity-Relationship (ER) diagram representing all 12 simulation domain tables and 4 authentication tables, "
        "including their primary keys (PK), foreign keys (FK), and relational cardinalities."
    )

    # Detailed ASCII ER Diagram
    p_er = doc.add_paragraph()
    p_er.paragraph_format.line_spacing = 1.0
    r_er = p_er.add_run(
        "===================================================================================================\n"
        "FIGURE 6.8: COMPLETE RELATIONAL ENTITY-RELATIONSHIP (ER) DIAGRAM (SQLAlchemy 2.0 / SQLite)\n"
        "===================================================================================================\n\n"
        "PART A: SIMULATION DOMAIN ENTITIES (DeclarativeBase: Base in backend/db_models.py)\n\n"
        "  +----------------------------+             +---------------------------------------------+\n"
        "  |        policies            | 1         * |            policy_configurations            |\n"
        "  +----------------------------+-------------+---------------------------------------------+\n"
        "  | PK  id: Integer            |<------------| PK  id: Integer                             |\n"
        "  |     scheme_code: String(50)|             | FK  policy_id: Integer -> policies.id       |\n"
        "  |     scheme_name: String(200|             |     version_number: String(20)              |\n"
        "  |     department: String(150)|             |     max_family_income: Float                |\n"
        "  |     is_active: Boolean     |             |     min_attendance_percentage: Float        |\n"
        "  +----------------------------+             |     female_tuition_reimbursement_rate: Float|\n"
        "                 ^                           +---------------------------------------------+\n"
        "                 |                                                  ^\n"
        "                 | 1                                                | 1\n"
        "                 |                                                  |\n"
        "                 |         * +----------------------------------+   |\n"
        "                 +-----------|         simulation_runs          |---+\n"
        "                             +----------------------------------+\n"
        "                             | PK  run_id: String(64)           |\n"
        "                             | FK  policy_id -> policies.id     |\n"
        "                             | FK  policy_config_id -> configs  |\n"
        "                             | FK  scenario_config_id -> scenari|\n"
        "                             |     district: String(100)        |\n"
        "                             |     population_size: Integer     |\n"
        "                             |     random_seed: Integer         |\n"
        "                             |     simulation_steps: Integer    |\n"
        "                             |     run_status: String(30)       |\n"
        "                             +----------------------------------+\n"
        "                                 | 1               | 1          | 1\n"
        "        +------------------------+                 |            +-----------------------+\n"
        "        | *                                        | *                                  | *\n"
        "        v                                          v                                    v\n"
        "  +----------------------------+             +----------------------------+       +----------------------+\n"
        "  |     persona_run_states     |             |    persona_interactions    |       |   aggregate_results  |\n"
        "  +----------------------------+             +----------------------------+       +----------------------+\n"
        "  | PK  id: Integer            |             | PK  id: Integer            |       | PK  id: Integer      |\n"
        "  | FK  run_id -> runs.run_id  |             | FK  run_id -> runs.run_id  |       | FK  run_id -> runs   |\n"
        "  | FK  persona_id -> personas |             | FK  sender_id -> personas  |       |     eligible_count   |\n"
        "  |     step_number: Integer   |             | FK  receiver_id -> personas|       |     uptake_count     |\n"
        "  |     awareness_score: Float |             |     simulation_step: Int   |       |     total_fee_relief |\n"
        "  |     simulation_state: Str  |             |     interaction_topic: Str |       |     avg_fee_relief   |\n"
        "  +----------------------------+             |     state_changed: Boolean |       +----------------------+\n"
        "                 ^                           +----------------------------+\n"
        "                 |                                         ^\n"
        "                 | *                                       | *\n"
        "  +----------------------------+                           |\n"
        "  |     synthetic_personas     |---------------------------+\n"
        "  +----------------------------+\n"
        "  | PK  persona_id: String(64) | 1\n"
        "  |     name: String(150)      |\n"
        "  |     gender: String(20)     |\n"
        "  |     district: String(100)  |\n"
        "  |     caste_category: String |\n"
        "  |     family_income: Float   |\n"
        "  |     annual_tuition: Float  |\n"
        "  |     attendance_pct: Float  |\n"
        "  |     initial_awareness: Flt |\n"
        "  |     document_readiness: Flt|\n"
        "  +----------------------------+\n"
        "                 | 1\n"
        "                 | *                         * +-----------------------------------------------+\n"
        "                 +-----------------------------|       application_lifecycle_records           |\n"
        "                                               +-----------------------------------------------+\n"
        "                                               | PK  id: Integer                               |\n"
        "                                               | FK  run_id -> simulation_runs.run_id          |\n"
        "                                               | FK  persona_id -> synthetic_personas.persona_id|\n"
        "                                               | FK  policy_id -> policies.id                  |\n"
        "                                               |     current_state: String(50)                 |\n"
        "                                               |     benefit_amount_disbursed: Float           |\n"
        "                                               +-----------------------------------------------+\n"
        "                                                   | 1                            | 1\n"
        "                                                   | *                            | *\n"
        "                                                   v                              v\n"
        "                                 +----------------------------------+   +----------------------------------+\n"
        "                                 |application_eligibility_evaluation|   |      application_audit_logs      |\n"
        "                                 +----------------------------------+   +----------------------------------+\n"
        "                                 | PK  id: Integer                  |   | PK  id: Integer                  |\n"
        "                                 | FK  application_id -> lifecycle  |   | FK  application_id -> lifecycle  |\n"
        "                                 |     is_eligible: Boolean         |   |     previous_state: String       |\n"
        "                                 |     calculated_relief_inr: Float |   |     new_state: String            |\n"
        "                                 +----------------------------------+   |     action_performed: String     |\n"
        "                                                                        +----------------------------------+\n\n"
        "PART B: AUTHENTICATION ENTITIES (DeclarativeBase: AuthBase in backend/auth/models.py)\n\n"
        "  +----------------------------+ 1         * +----------------------------+\n"
        "  |           users            |-------------|  email_verification_tokens  |\n"
        "  +----------------------------+             +----------------------------+\n"
        "  | PK  id: Integer            |<------------| PK  id: Integer            |\n"
        "  |     email: String(255) [UQ]|             | FK  user_id -> users.id    |\n"
        "  |     full_name: String(150) |             |     token_hash: String(64) |\n"
        "  |     hashed_password: String|             |     expires_at: DateTime   |\n"
        "  |     is_active: Boolean     |             +----------------------------+\n"
        "  |     is_verified: Boolean   | 1         * +----------------------------+\n"
        "  |     role: String(50)       |-------------|   password_reset_tokens    |\n"
        "  +----------------------------+             +----------------------------+\n"
        "                 | 1                         | PK  id: Integer            |\n"
        "                 |                           | FK  user_id -> users.id    |\n"
        "                 | *                         |     token_hash: String(64) |\n"
        "  +----------------------------+             +----------------------------+\n"
        "  |       user_sessions        |\n"
        "  +----------------------------+\n"
        "  | PK  id: Integer            |\n"
        "  | FK  user_id -> users.id    |\n"
        "  |     session_id_hash: Str   |\n"
        "  |     expires_at: DateTime   |\n"
        "  |     is_revoked: Boolean    |\n"
        "  +----------------------------+\n"
        "===================================================================================================\n"
    )
    r_er.font.name = 'Consolas'
    r_er.font.size = Pt(7.5)

    p_f68 = doc.add_paragraph()
    p_f68.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_f68 = p_f68.add_run("Figure 6.8: Verified Entity-Relationship (ER) Diagram of the 16 System Database Tables")
    r_f68.font.bold = True
    r_f68.font.size = Pt(10)

    doc.add_heading("6.8 Social Network Topology and Interaction Design", level=3)
    doc.add_paragraph(
        "The social network engine (simulation/social_network.py) constructs an undirected, bounded social graph over the synthetic cohort. "
        "To reflect realistic collegiate peer networks and prevent computational explosion, the maximum degree is strictly bounded to k ≤ 2 "
        "(each student has at most two peer connections). Connection probabilities are calculated using a homophily similarity matrix that evaluates "
        "shared attributes: institution type (+0.30 weight), collegiate course stream (+0.25 weight), caste category (+0.20 weight), "
        "and gender (+0.15 weight). Pairs with similarity scores exceeding threshold boundaries form social edges."
    )
    doc.add_paragraph(
        "Peer interactions occur across four defined functional topics:\n"
        "1. Scheme Awareness (SCHEME_AWARENESS): Informed students alert uninformed peers about scheme existence and application deadlines.\n"
        "2. Document Readiness (DOCUMENT_READINESS): Students with verified documents guide peers on securing income affidavits and certificates.\n"
        "3. Trust Building (TRUST_BUILDING): Successful applicants reassure skeptical peers regarding portal fairness and eventual disbursement.\n"
        "4. Portal Navigation (PORTAL_NAVIGATION): Digitally literate students assist peers with online form completion and upload troubleshooting."
    )

    doc.add_heading("6.9 Effort Estimation and Work Breakdown Structure", level=3)
    doc.add_paragraph(
        "Table 6.1 outlines the academic Work Breakdown Structure (WBS) executed across the five project team members."
    )

    # WBS Table
    wbs_headers = ["Project Member", "Primary Module Ownership", "Key Deliverables & Responsibilities"]
    wbs_data = [
        ["Himani Patil", "Policy Rule Engine & Regulatory Models", "Statutory eligibility engine, DTE fee relief tiers, and counterfactual sensitivity logic"],
        ["Shravani Pawar", "React Frontend Dashboard & UI Architecture", "React 18 + Vite dashboard, SVG Maharashtra district map, KPI cards, and social network UI"],
        ["Diya Kurane", "Database Persistence & Schema Architecture", "SQLAlchemy 2.0 ORM models, SQLite configuration, transaction adapter, and ER schema design"],
        ["Vardayini Chougoule", "Synthetic Persona Generation & Demographics", "SyntheticPersonaGenerator, Dhule census data ingestion adapter, and 36 district configurations"],
        ["Samayra Patil", "Cognitive Agent & Social Network Subsystems", "Observe-Reason-Interact-Act agent loop, offline StubLLMProvider, and social network graph"]
    ]
    create_and_format_table(doc, [1.8, 2.4, 2.6], wbs_headers, wbs_data, align_cols=['L', 'L', 'L'])

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # CHAPTER 7: IMPLEMENTATION AND SYSTEM MODULES
    # -------------------------------------------------------------------------
    doc.add_heading("CHAPTER 7", level=1)
    doc.add_heading("7. IMPLEMENTATION AND SYSTEM MODULES", level=2)

    doc.add_heading("7.1 Implementation Environment and Runtime Dependencies", level=3)
    doc.add_paragraph(
        "The project implementation is organized within a clean, decoupled directory structure:\n"
        "• backend/: Contains FastAPI routers, Pydantic DTO models, SQLAlchemy ORM entities, database session handlers, and authentication services.\n"
        "• simulation/: Houses the simulation engine, RajarshiShahuPolicyEngine, persona generator, agent loop, and social network modules.\n"
        "• data/: Contains the raw 2010–11 Dhule Educational Census spreadsheet and the empirical DhuleEducationDatasetAdapter.\n"
        "• frontend/: Contains the React 18 + Vite web dashboard, SVG vector assets, and UI components.\n"
        "• docs/: Holds technical decision logs, database schemas, and academic project specifications."
    )

    doc.add_heading("7.2 Policy Simulation Engine and Modes", level=3)
    doc.add_paragraph(
        "The core policy evaluation logic resides in simulation/policy_rules.py within the RajarshiShahuPolicyEngine class. "
        "The engine implements four operational modes:\n"
        "1. Statutory DTE Mode (statutory): Applies official DTE rules: Maharashtra domicile mandatory, CAP admission mandatory, approved "
        "professional course mandatory, annual family income ≤ ₹8,00,000, attendance ≥ 50.0%, previous year passed, maximum 2 beneficiaries per family, "
        "and no duplicate scholarship. For female students, tuition and examination fee relief are 100%. For male students, tuition relief is 100% "
        "(Govt/Aided, income ≤ ₹2.5L) or 50% (Private-Unaided or income ₹2.5L–₹8.0L); examination fee relief is provisionally modeled at 50%.\n"
        "2. Legacy PoC Mode (legacy_poc): Historical proof-of-concept baseline applying uniform 50% tuition fee reimbursement with 0% exam fee relief.\n"
        "3. Override Mode (override): Applies a user-supplied uniform reimbursement rate [0.0, 1.0] across all statutorily eligible students.\n"
        "4. Counterfactual Mode (counterfactual): Accepts custom parameter overrides (CounterfactualPolicyParams) to test hypothetical policy shifts: "
        "raising/lowering the income ceiling, modifying attendance thresholds, or altering reimbursement percentages."
    )

    doc.add_heading("7.3 Synthetic Student Persona Generation", level=3)
    doc.add_paragraph(
        "Persona generation (simulation/persona_generator.py) produces synthetic students adhering to the StudentPersona schema. "
        "Each persona encompasses 31 verified attributes: persona_id (deterministic format: {DISTRICT}-STU-{index:03d}), name, gender, age, "
        "district, taluka, domicile status, caste category, course name, course level, professional course flag, institution type, admission mode, "
        "annual tuition fee, annual examination fee, attendance percentage, previous year passed, academic gap years, family income, first generation learner, "
        "parental education level, family beneficiaries count, duplicate scholarship flag, initial awareness, digital literacy, document readiness, "
        "institutional trust, financial urgency, peer support, and personality traits (patience, diligence, risk aversion, self advocacy)."
    )
    doc.add_paragraph(
        "Deterministic Seeding: When a simulation is invoked with a seed (default: 42), the generator initializes Python's random.Random(seed). "
        "This guarantees that persona IDs, incomes, academic profiles, and psychological priors are completely identical across repeated executions."
    )

    doc.add_heading("7.4 Statewide District Configuration and Demographic Baselines", level=3)
    doc.add_paragraph(
        "Correction of Outdated Information: Earlier documentation baselines erroneously stated that only Dhule was exposed through the public API. "
        "In the verified current application, all 36 Maharashtra districts are fully configured in simulation/district_config.py (DISTRICT_REGISTRY) "
        "and are publicly accessible via GET /api/districts. Furthermore, POST /api/simulate accepts any of the 36 districts for single-district cohort simulation."
    )
    doc.add_paragraph(
        "Epistemic Provenance Tiers:\n"
        "• Tier 1 (Empirical Observed): Dhule District (grounded in the official 2010–11 Dhule Educational Census table via DhuleEducationDatasetAdapter) "
        "and Mumbai City (grounded in official DES demographic tables).\n"
        "• Tier 2 (Provisional Synthetic Baselines): The remaining 34 districts (e.g., Pune, Nagpur, Nashik, Chhatrapati Sambhajinagar, Kolhapur, Thane). "
        "These districts possess complete taluka arrays, divisional classifications, and calibrated demographic priors reflecting regional higher education statistics."
    )

    doc.add_heading("7.5 Cognitive Agent and Dual LLM Provider Architecture", level=3)
    doc.add_paragraph(
        "The cognitive agent implementation (simulation/agent.py) executes an Observe–Reason–Interact–Act–Update cycle. "
        "To balance zero-cost local reproducibility with advanced generative capabilities, the platform implements dual LLM providers:\n"
        "• StubLLMProvider (Default): A deterministic, offline rules-based reasoning engine. It calculates application probability, completion probability, "
        "perceived barriers, stated intentions, and inner monologues using closed-form psychological formulas operating on persona attributes. "
        "It incurs zero financial cost, requires no API keys, and executes instantaneously.\n"
        "• GeminiLLMProvider (Optional): Leverages Google Gemini API (default: gemini-3.1-flash-lite) to generate rich, contextual student reasoning "
        "and natural language peer dialogues. If the Gemini API key is missing or encounters network errors, it automatically falls back to StubLLMProvider."
    )

    doc.add_heading("7.6 Social Network and Peer Interaction Engine", level=3)
    doc.add_paragraph(
        "The social network subsystem (simulation/social_network.py and simulation/interaction.py) models peer information diffusion. "
        "Graph generation constructs bounded peer ties (maximum degree k ≤ 2) using homophily weighting across institution type, stream, caste, and gender. "
        "During each simulation step, connected peers exchange messages across four topics (Scheme Awareness, Document Readiness, Trust Building, "
        "Portal Navigation). High-awareness students boost the awareness and document readiness of less-informed peers, modeling the real-world diffusion "
        "of scholarship information across collegiate student bodies."
    )

    doc.add_heading("7.7 Multi-Step Cohort Simulation and Progression Funnel", level=3)
    doc.add_paragraph(
        "The SimulationEngine (simulation/engine.py) orchestrates multi-step cohort runs over 1 to 5 sequential rounds. "
        "In each round, students transition through a four-stage behavioral funnel:\n"
        "UNINFORMED ──[Awareness Boost]──> AWARE ──[Document Guidance]──> COLLECTING_DOCUMENTS ──[High Readiness]──> APPLIED\n"
        "Students who achieve APPLIED status and satisfy all statutory eligibility criteria successfully receive scheme benefits (realized uptake)."
    )

    doc.add_heading("7.8 Financial Reconciliation and Impact Analysis", level=3)
    doc.add_paragraph(
        "Financial analysis reconciles institutional fee liabilities with statutory fee concessions. "
        "The fundamental reconciliation equation enforced across all engine outputs is:\n"
        "Total Estimated Fee Relief (INR) = Tuition Fee Relief (INR) + Examination Fee Relief (INR)    (Eq. 7.1)\n"
        "Net Payable Student Burden (INR) = (Total Tuition Fee + Total Exam Fee) - Total Estimated Fee Relief    (Eq. 7.2)\n"
        "Average Relief per Eligible Student = Total Estimated Fee Relief / Eligible Student Count    (Eq. 7.3)\n"
        "The system aggregates these financial metrics at both the step level and the final cohort level, providing policy analysts with clear "
        "estimates of required budgetary outlays."
    )

    doc.add_heading("7.9 Relational Database Persistence Layer", level=3)
    doc.add_paragraph(
        "Persistence is engineered in backend/simulation_persistence.py through the SimulationPersistenceAdapter class. "
        "The adapter operates on SQLAlchemy 2.0 ORM sessions without committing transactions directly; transaction commit boundaries are managed "
        "at the service layer. The adapter provides dedicated methods to:\n"
        "• ensure_policy_and_config(): Bootstraps the reference RCSMS-EBC policy and versioned configuration.\n"
        "• sync_personas(): Upserts synthetic student records into the synthetic_personas table.\n"
        "• start_simulation_run(): Initializes an audit record in simulation_runs with RUNNING status.\n"
        "• record_step_snapshot(): Persists temporal state snapshots in persona_run_states and peer messages in persona_interactions.\n"
        "• record_outcomes_and_aggregates(): Commits final individual outcomes to individual_outcomes and cohort metrics to aggregate_results."
    )

    doc.add_heading("7.10 Internal Administrative Lifecycle Service", level=3)
    doc.add_paragraph(
        "Implemented in backend/lifecycle_service.py, the AdministrativeLifecycleService provides an internal state machine modeling the administrative "
        "processing of submitted scholarship applications: DRAFT → SUBMITTED → UNDER_DESK_SCRUTINY → APPROVED_PENDING_DISBURSEMENT → BENEFIT_DISBURSED "
        "(with rejection and correction branches). This service maps to the application_lifecycle_records, application_eligibility_evaluations, and "
        "application_audit_logs database tables. It operates as an internal backend service without public REST endpoints."
    )

    doc.add_heading("7.11 Internal Analytics and Scenario Comparison Modules", level=3)
    doc.add_paragraph(
        "The simulation/analytics.py module provides analytical routines for demographic disparity analysis (gender, caste, institutional breakdown), "
        "dropout funnel diagnosis, and benefit efficiency metrics. The simulation/scenarios.py module enables programmatic comparison between a baseline "
        "run and targeted interventions (such as college awareness drives or document assistance desks). These modules operate as internal Python libraries."
    )

    doc.add_heading("7.12 Public REST API Contract and Validation Rules", level=3)
    doc.add_paragraph(
        "The primary simulation interface is exposed at POST /api/simulate. The request payload accepts: district (string, one of 36 districts), "
        "cohort_size (integer, 1–50), simulation_steps (integer, 1–5), seed (integer), use_gemini (boolean), gemini_model (string), policy_mode "
        "(statutory, legacy_poc, override, counterfactual), override_reimbursement_rate (float 0.0–1.0), and optional counterfactual parameters. "
        "The API returns a complete SimulationResponse DTO containing metadata, aggregate metrics, step metrics, network topology, persona outputs, "
        "and peer interaction traces."
    )

    doc.add_heading("7.13 React 18 + Vite Frontend Architecture and UI Components", level=3)
    doc.add_paragraph(
        "The web interface (frontend/src/) is built with React 18 and Vite 6, organized into modular presentation components:\n"
        "• Header.jsx: Displays Government of Maharashtra branding, scheme identity, and active version.\n"
        "• Controls.jsx: Provides dropdown selectors for all 36 districts, cohort size input (1–30), simulation steps (1–5), offline stub vs. Gemini toggle, "
        "and the primary 'Run Simulation' trigger button.\n"
        "• DistrictInspector.jsx: Displays the provenance status, reference year, and talukas of the selected district.\n"
        "• DistrictMap.jsx: An interactive SVG vector map of Maharashtra allowing users to click and select any district directly.\n"
        "• KPICards.jsx: High-visibility metrics cards presenting Total Students, Eligible Count, Realized Uptake Rate, Total Fee Relief (INR), "
        "and Average Fee Relief per Eligible Student.\n"
        "• PersonaTable.jsx: Sortable, filterable tabular view of all simulated personas showing demographic attributes, eligibility, and uptake states.\n"
        "• PersonaDetail.jsx: Interactive modal dialog displaying comprehensive student attributes, perceived barriers, and inner monologues.\n"
        "• SocialNetwork.jsx: Visual graph representing synthetic student nodes and peer interaction dialogues."
    )

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # CHAPTER 8: TESTING AND VERIFICATION
    # -------------------------------------------------------------------------
    doc.add_heading("CHAPTER 8", level=1)
    doc.add_heading("8. TESTING AND VERIFICATION", level=2)

    doc.add_heading("8.1 Testing Strategy and Verification Levels", level=3)
    doc.add_paragraph(
        "The testing strategy for the Maharashtra Policy Simulator follows a rigorous multi-tier verification hierarchy designed to guarantee "
        "policy calculation accuracy, schema compliance, regression-free code modifications, and security isolation:\n"
        "1. Unit Testing: Verifies individual policy rules (income ceiling, CAP admission, attendance, female 100% relief, male tiers), persona generation "
        "logic, seed reproducibility, and financial reconciliation formulas.\n"
        "2. Subsystem Integration Testing: Checks the interaction between the persona generator, policy engine, cognitive agent loop, and social network.\n"
        "3. Database and Persistence Testing: Verifies SQLAlchemy ORM model mappings, foreign key cascade behaviors, and persistence adapter operations.\n"
        "4. Security and Isolation Testing: Ensures that user authentication models (AuthBase) never contaminate simulation domain models (Base), "
        "and verifies password hashing (Argon2id) and session cookie configurations.\n"
        "5. API Contract Testing: Tests FastAPI endpoints with valid and boundary payloads using FastAPI TestClient."
    )

    doc.add_heading("8.2 Automated Test Suite Execution Results (286 Passing Tests)", level=3)
    doc.add_paragraph(
        "Correction of Outdated Information: Earlier project audit drafts reported 263 tests based on historical handoff commits. "
        "During this comprehensive report update, the complete automated test suite was freshly executed in the active Python 3.12 environment. "
        "The test suite comprises exactly 286 automated tests across 18 test files. All 286 tests passed successfully with zero failures (0 failed, 286 passed in 30.60 seconds)."
    )
    doc.add_paragraph(
        "Table 8.1 details the verified test distribution across the entire codebase."
    )

    # Test Distribution Table
    test_headers = ["Test Module File Path", "Tests Passed", "Primary Subsystem Verified"]
    test_data = [
        ["backend/test_api.py", "4", "FastAPI endpoint contracts, health check, schemes, and simulation API"],
        ["backend/test_auth.py", "18", "Argon2id password hashing, token generation, and AuthBase metadata isolation"],
        ["backend/test_auth_phase1.py", "20", "Login authentication, session cookie validation, and password reset flows"],
        ["backend/test_auth_stage2.py", "11", "User registration workflows, duplicate prevention, and input validation"],
        ["backend/test_auth_stage3.py", "32", "Email verification tokens, rate limiting, and session security hardening"],
        ["backend/test_database.py", "7", "Database engine initialization, SQLite foreign key pragmas, and session handlers"],
        ["backend/test_district_diversity.py", "24", "Statewide district diversity, demographic sampling, and API integration"],
        ["backend/test_lifecycle_service.py", "22", "Administrative application lifecycle state machine, scrutiny, and approvals"],
        ["backend/test_models.py", "12", "Pydantic DTO validation schemas, boundary checks, and serialization"],
        ["backend/test_simulation_integration.py", "10", "End-to-end integration between FastAPI service and simulation engine"],
        ["data/test_dhule_adapter.py", "3", "Dhule 2010–11 educational census spreadsheet ingestion and attribute mapping"],
        ["simulation/test_ai_persona_agent.py", "7", "Observe-Reason-Interact agent loop, StubLLMProvider, and prompt grounding"],
        ["simulation/test_analytics.py", "19", "Gender disparity, caste distribution, and benefit efficiency analytics"],
        ["simulation/test_cohort_simulation.py", "4", "Multi-step cohort progression engine, awareness gain, and uptake tracking"],
        ["simulation/test_district_persona_generator.py", "56", "Persona generation across districts, taluka sampling, and distribution priors"],
        ["simulation/test_persona_generator.py", "6", "Single student persona generation, attribute presence, and seed determinism"],
        ["simulation/test_scenarios.py", "18", "Intervention scenario comparisons (awareness drives, document assistance)"],
        ["simulation/test_social_interaction.py", "10", "Bounded social graph generation (k ≤ 2) and peer knowledge diffusion"],
        ["TOTAL VERIFIED TEST SUITE", "286", "286 PASSED, 0 FAILED, 3 WARNINGS (Execution Time: 30.60 seconds)"]
    ]
    create_and_format_table(doc, [2.2, 1.2, 3.2], test_headers, test_data, align_cols=['L', 'C', 'L'])

    doc.add_heading("8.3 Representative Verification Test Cases (TC-01 to TC-10)", level=3)
    doc.add_paragraph(
        "Table 8.2 presents ten representative test cases with verified live execution outcomes."
    )

    # Test Cases Table
    tc_headers = ["Test ID", "Test Target & Condition", "Expected Outcome", "Actual Verified Outcome", "Verdict"]
    tc_data = [
        ["TC-01", "Valid Simulation Request (Dhule, cohort 10, steps 2, statutory)", "HTTP 200 with complete SimulationResponse DTO", "HTTP 200; 10 personas; fee relief reconciled", "PASSED"],
        ["TC-02", "Cohort size below 1 (cohort_size = 0)", "HTTP 422 Unprocessable Entity (validation error)", "HTTP 422; validation message returned", "PASSED"],
        ["TC-03", "Cohort size exceeding limit (cohort_size = 51)", "HTTP 422 Unprocessable Entity (le=50 bound)", "HTTP 422; rejected by Pydantic", "PASSED"],
        ["TC-04", "Invalid district name ('Atlantis')", "HTTP 400 Bad Request with supported districts list", "HTTP 400; 'Invalid district Atlantis' returned", "PASSED"],
        ["TC-05", "Female student fee relief verification", "100% tuition and 100% exam fee relief", "100% tuition and 100% exam fee verified", "PASSED"],
        ["TC-06", "Male student tiered fee relief (Private Unaided, income <= 2.5L)", "50% tuition relief and 50% exam fee relief", "50% tuition relief verified", "PASSED"],
        ["TC-07", "Offline stub provider execution (use_gemini = false)", "Deterministic reasoning with zero API cost", "Deterministic execution completed in <50ms", "PASSED"],
        ["TC-08", "Deterministic seed reproducibility (seed = 42 repeated)", "Byte-identical persona attributes and IDs", "Identical personas generated across runs", "PASSED"],
        ["TC-09", "GET /api/districts endpoint verification", "HTTP 200 with array of all 36 districts", "HTTP 200; 36 district profiles returned", "PASSED"],
        ["TC-10", "AuthBase and Base metadata isolation", "Zero shared tables between AuthBase and Base", "Zero table contamination verified in test_auth.py", "PASSED"]
    ]
    create_and_format_table(doc, [0.8, 1.8, 1.8, 1.6, 0.8], tc_headers, tc_data, align_cols=['C', 'L', 'L', 'L', 'C'])

    doc.add_heading("8.4 System Verification Artifacts and Submission Checklist", level=3)
    doc.add_paragraph(
        "Before final report binding and departmental submission, the following verification artifacts must be captured:\n"
        "1. Terminal output showing 286 passed pytest tests.\n"
        "2. Backend startup console log showing Uvicorn running on port 8000.\n"
        "3. Live browser screenshots of the React dashboard (landing page, controls, KPI cards, persona table, and social graph).\n"
        "Note on Screenshots: In accordance with academic guidelines, screenshots must be captured from the live, working system. "
        "Placeholders with detailed descriptive captions are provided in Chapter 11 for final image insertion."
    )

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # CHAPTER 9: RISK ANALYSIS AND MITIGATION
    # -------------------------------------------------------------------------
    doc.add_heading("CHAPTER 9", level=1)
    doc.add_heading("9. RISK ANALYSIS AND MITIGATION", level=2)

    doc.add_heading("9.1 Comprehensive Project Risk Register and Mitigations", level=3)
    doc.add_paragraph(
        "Table 9.1 documents the comprehensive risk analysis conducted for the Maharashtra Policy Simulator."
    )

    # Risk Register Table
    risk_headers = ["Risk ID & Category", "Identified Risk Event", "Potential Impact", "Implemented Mitigation Strategy"]
    risk_data = [
        ["R-01 (Regulatory)", "Misinterpretation of evolving Government Resolutions (GRs)", "Calculated fee relief or eligibility criteria diverge from live department rules", "Codebase cites official DTE circulars; male exam fee relief is explicitly labeled provisional"],
        ["R-02 (Epistemic)", "Synthetic personas mistaken for empirical student records", "Misleading policy conclusions or unwarranted real-world claims", "All outputs carry synthetic provenance disclaimers; empirical vs provisional tiers are explicit"],
        ["R-03 (Operational)", "External Google Gemini API downtime or quota exhaustion", "Simulation execution fails or incurs latency spikes during demonstrations", "Automated fallback to offline StubLLMProvider; offline stub is the default mode"],
        ["R-04 (Algorithmic)", "Social network homophily rules introduce artificial bias", "Distorted uptake rates among minority or rural student sub-groups", "Homophily weights are bounded; maximum degree is capped at k ≤ 2; seed reproducibility permits auditing"],
        ["R-05 (Persistence)", "SQLite database lock contention during concurrent runs", "Write failures or database corruption during demonstration sessions", "SimulationPersistenceAdapter uses session.flush() without direct commits; single-thread SQLite default"],
        ["R-06 (Interface)", "Malformed user payloads cause unhandled backend exceptions", "HTTP 500 server crashes and poor user experience", "Strict Pydantic v2 boundary validation; HTTP 422 returned for invalid input schemas"],
        ["R-07 (Privacy)", "Accidental inclusion of real student PII in dataset files", "Violation of citizen privacy and ethical research standards", "Strictly synthetic generation; raw data contains only aggregated 2010–11 educational totals"],
        ["R-08 (Security)", "Authentication metadata leaks into simulation queries", "Cross-table foreign key contamination or security vulnerabilities", "Strict DeclarativeBase isolation: AuthBase (auth) and Base (simulation) are fully separated"],
        ["R-09 (Scope)", "Premature claims of 1,000-persona statewide population or email", "Technical indefensibility during final viva examination", "Scope strictly restricted to verified single-district cohorts (1–50 personas); email marked out of scope"]
    ]
    create_and_format_table(doc, [1.4, 1.8, 1.8, 2.0], risk_headers, risk_data, align_cols=['C', 'L', 'L', 'L'])

    doc.add_heading("9.2 Residual System Risks and Evaluation Limitations", level=3)
    doc.add_paragraph(
        "The primary residual risk lies in the epistemic gap between synthetic simulation priors and real-world student behavior. "
        "While demographic distributions for Dhule and Mumbai City are grounded in empirical census data, behavioral attributes "
        "(such as initial awareness, document readiness, and institutional trust) are calibrated simulation priors. Consequently, "
        "simulation outputs represent directional exploration and sensitivity analysis rather than statistically predictive forecasts."
    )

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # CHAPTER 10: LIMITATIONS AND FUTURE SCOPE
    # -------------------------------------------------------------------------
    doc.add_heading("CHAPTER 10", level=1)
    doc.add_heading("10. LIMITATIONS AND FUTURE SCOPE", level=2)

    doc.add_heading("10.1 Current System Limitations", level=3)
    doc.add_paragraph(
        "To ensure academic honesty, the verified limitations of the current implementation are explicitly stated:\n"
        "1. In-Memory Baseline Personas: Synthetic student personas are generated dynamically in memory on each simulation run. "
        "The database schema defines synthetic_personas, but permanent persistence and reuse of a static baseline population across runs is not implemented.\n"
        "2. No Historical Simulation Retrieval UI: While SimulationPersistenceAdapter can persist runs to SQLite, no public REST endpoint or UI view "
        "exists to browse or compare past simulation runs.\n"
        "3. Internal Administrative Services: The administrative application lifecycle service (desk scrutiny, approvals, disbursements) operates "
        "purely as an internal backend module without public REST APIs or admin dashboard screens.\n"
        "4. Provisional Male Examination Fee Relief: In accordance with DTE documentation ambiguities, 50% male examination fee relief is provisionally modeled "
        "and requires empirical verification against latest department circulars.\n"
        "5. Single-District Simulation Focus: Simulations operate on single-district cohorts (1–50 personas) rather than an integrated statewide population.\n"
        "6. Out-of-Scope Capabilities: Automated email report generation and dispatch are not implemented."
    )

    doc.add_heading("10.2 Roadmap and Future Scope", level=3)
    doc.add_paragraph(
        "The modular architecture of the Maharashtra Policy Simulator provides a strong foundation for future research and enhancements:\n"
        "• Permanent Baseline Persona Persistence: Implement a one-time database seeding script to persist 1,000 canonical personas into PostgreSQL/SQLite, "
        "enabling subsequent simulation runs to rehydrate and reuse the exact same student population.\n"
        "• Public Historical Run Comparison API: Expose GET /api/simulations and GET /api/simulations/{run_id} to enable longitudinal comparison of policy runs.\n"
        "• Dedicated Scenario Comparison Dashboard: Surface the internal simulation/scenarios.py module through public API endpoints to allow side-by-side "
        "visual comparisons of baseline versus intervention runs.\n"
        "• Multi-Scheme Expansion: Extend the policy rule engine to model additional higher education scholarship schemes (e.g., Dr. Panjabrao Deshmukh Hostel "
        "Maintenance Allowance, Post-Matric Scholarship for SC/ST students).\n"
        "• Administrative Scrutiny Portal: Implement an interactive portal interface for collegiate scrutiny officers to test desk verification workflows.\n"
        "• Cloud Deployment: Containerize the application using Docker and deploy to managed cloud infrastructure with PostgreSQL persistence."
    )

    doc.add_heading("10.3 Conclusion", level=3)
    doc.add_paragraph(
        "The Maharashtra Policy Simulator successfully bridges the critical divide between static legal eligibility checklists and the dynamic, "
        "behavioral realities of scholarship uptake. By synthesizing legal policy rules, empirical demographic data, cognitive agent reasoning, "
        "and bounded peer social interactions, the project delivers a transparent, auditable platform for educational policy research. "
        "Supported by a rigorous automated test suite of 286 passing tests, the system demonstrates the significant potential of agent-based modeling "
        "in advancing evidence-based policy design."
    )

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # CHAPTER 11: USER MANUAL AND OPERATIONAL GUIDE
    # -------------------------------------------------------------------------
    doc.add_heading("CHAPTER 11", level=1)
    doc.add_heading("11. USER MANUAL AND OPERATIONAL GUIDE", level=2)

    doc.add_heading("11.1 Purpose and System Overview", level=3)
    doc.add_paragraph(
        "This chapter provides comprehensive operational instructions for setting up, launching, configuring, and executing policy simulations "
        "using the Maharashtra Policy Simulator. It documents verified startup procedures, parameter constraints, and result interpretation guidelines. "
        "All section numbers have been corrected to follow a standard 11.x sequential hierarchy."
    )

    doc.add_heading("11.2 Prerequisites and Environment Setup", level=3)
    doc.add_paragraph(
        "Ensure the host system satisfies the following technical requirements:\n"
        "• Operating System: Windows 10/11, macOS, or modern Linux distribution.\n"
        "• Python Environment: Python 3.12.x installed with pip and virtualenv support.\n"
        "• Node.js Environment: Node.js (v18.x or v20.x) and npm installed.\n"
        "• Web Browser: Modern evergreen browser (Google Chrome, Mozilla Firefox, or Microsoft Edge).\n"
        "• Optional API Key: Google Gemini API key (only required if running live generative AI mode; offline stub operates without any keys)."
    )

    doc.add_heading("11.3 Application Startup Procedures", level=3)
    doc.add_paragraph(
        "Follow these verified step-by-step procedures to launch the backend and frontend services:\n\n"
        "Step 1: Launch Backend API Server\n"
        "Open a terminal in the project root directory (maharashtra-policy-simulator) and execute:\n"
        "  python -m uvicorn backend.main:app --reload --port 8000\n"
        "The server will initialize. Confirm startup by verifying the console output: 'Uvicorn running on http://127.0.0.1:8000'.\n\n"
        "Step 2: Launch Frontend Development Server\n"
        "Open a second terminal window, navigate to the frontend directory, and execute:\n"
        "  cd frontend\n"
        "  npm install\n"
        "  npm run dev\n"
        "Vite will start the local development server (typically on http://localhost:5173 or http://localhost:5174).\n\n"
        "Step 3: Access Web Dashboard\n"
        "Open your web browser and navigate to the local address displayed by Vite (e.g., http://localhost:5173). The dashboard will load."
    )

    doc.add_heading("11.4 Dashboard Navigation and User Interface Layout", level=3)
    doc.add_paragraph(
        "The dashboard interface is structured into four primary visual zones:\n"
        "• Header Zone: Displays Government of Maharashtra emblem, scheme designation, and active release version.\n"
        "• Simulation Setup Zone: Contains controls for district selection, cohort size (1–30 in UI), simulation steps (1–5), provider mode, and the 'Run Simulation' button.\n"
        "• Interactive Map Zone: An SVG map of Maharashtra displaying all 36 districts with color-coded provenance indicators.\n"
        "• Results & Analytics Zone: Appears immediately upon simulation completion, displaying KPI summary cards, persona tables, detail modals, and the social network graph."
    )

    doc.add_heading("11.5 Configuring and Executing a Policy Simulation", level=3)
    doc.add_paragraph(
        "To execute a policy simulation, perform the following steps:\n"
        "1. Select Target District: Choose any of the 36 Maharashtra districts from the dropdown or click a district on the SVG map (e.g., Dhule, Pune, Mumbai City).\n"
        "2. Set Cohort Size: Enter desired number of synthetic students (recommended: 10 personas for demonstration; maximum: 30 in UI, 50 in API).\n"
        "3. Configure Simulation Steps: Choose the number of sequential progression rounds (recommended: 2 steps).\n"
        "4. Choose Reasoning Mode: Select 'Offline / Stub' for instant, zero-cost deterministic reasoning, or 'AI / Gemini LLM' if an API key is configured.\n"
        "5. Execute Simulation: Click the primary 'Run Simulation' button. The button will display 'Running simulation...' during execution.\n"
        "6. Inspect Outcomes: The dashboard will automatically populate with KPI cards, student tables, and network visualizations."
    )

    doc.add_heading("11.6 Interpreting Simulation Results and Behavioral Metrics", level=3)
    doc.add_paragraph(
        "Review returned results using the following guidelines:\n"
        "• KPI Cards: Examine Total Students, Statutorily Eligible count, Realized Uptake Rate (percentage of students who actually applied and received benefits), "
        "Total Estimated Fee Relief (INR), and Average Relief per Eligible Student.\n"
        "• Persona Table: Inspect student rows. Note the distinction between is_statutorily_eligible (legal eligibility) and final_state (actual behavioral outcome: "
        "UNINFORMED, AWARE, COLLECTING_DOCUMENTS, APPLIED).\n"
        "• Student Detail Modal: Click any student row to view full attributes, perceived bureaucratic barriers, and inner monologue traces.\n"
        "• Social Network Graph: View connected peer pairs and read simulated dialogue messages to observe how awareness and trust diffuse."
    )

    doc.add_heading("11.7 Troubleshooting Common Operational Issues", level=3)
    doc.add_paragraph(
        "Table 11.1 provides solutions to common operational and setup issues."
    )

    # Troubleshooting Table
    trouble_headers = ["Observed Issue / Error", "Root Cause Analysis", "Recommended Corrective Action"]
    trouble_data = [
        ["Notice: Server error: 500 on dashboard", "Backend API server is not running on port 8000, or Vite proxy failed to connect", "Verify backend is running via 'python -m uvicorn backend.main:app --port 8000'; test http://127.0.0.1:8000/api/health"],
        ["Notice: Using fallback district settings", "GET /api/districts could not be reached during initial page load", "Ensure backend is started before launching frontend development server"],
        ["Gemini API Error / Quota Exhaustion", "GEMINI_API_KEY environment variable is invalid, expired, or rate-limited", "Switch Mode dropdown to 'Offline / Stub (Deterministic)' for instant zero-cost simulation"],
        ["HTTP 422 Unprocessable Entity", "Request payload violated Pydantic validation bounds (e.g., cohort_size > 50)", "Adjust parameters to within valid limits: cohort 1–50, steps 1–5"],
        ["Port 5173 already in use", "Another Vite instance is occupying port 5173", "Vite automatically falls back to port 5174; open the exact URL displayed in the terminal"]
    ]
    create_and_format_table(doc, [1.8, 2.2, 2.6], trouble_headers, trouble_data, align_cols=['L', 'L', 'L'])

    doc.add_heading("11.8 Visual Interface Placeholders and Screenshot Index", level=3)
    doc.add_paragraph(
        "In compliance with academic evaluation standards, the following placeholders mark the exact locations where authentic screenshots "
        "captured from the live working application must be inserted prior to final printing:\n\n"
        "• [SCREENSHOT 1: DASHBOARD LANDING PAGE & SIMULATION CONTROLS] — Capture view showing header, district dropdown, and simulation setup controls.\n"
        "• [SCREENSHOT 2: INTERACTIVE SVG MAHARASHTRA DISTRICT MAP] — Capture view showing the 36-district interactive vector map with selected district.\n"
        "• [SCREENSHOT 3: SIMULATION KPI SUMMARY CARDS & FINANCIAL TOTALS] — Capture view showing Total Students, Eligible Count, Realized Uptake Rate, and Fee Relief (INR).\n"
        "• [SCREENSHOT 4: SYNTHETIC PERSONA TABLE & STATUS BADGES] — Capture view showing tabular list of simulated students with eligibility and application badges.\n"
        "• [SCREENSHOT 5: PERSONA DETAIL MODAL WITH INNER MONOLOGUE] — Capture view showing student profile modal detailing perceived barriers and decision reasoning.\n"
        "• [SCREENSHOT 6: SYNTHETIC SOCIAL NETWORK GRAPH & PEER DIALOGUE] — Capture view showing node connections and peer dialogue transcript."
    )

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # CHAPTER 12: BIBLIOGRAPHY AND REFERENCES
    # -------------------------------------------------------------------------
    doc.add_heading("CHAPTER 12", level=1)
    doc.add_heading("12. BIBLIOGRAPHY AND REFERENCES", level=2)

    citations = [
        "[1] Directorate of Technical Education, Government of Maharashtra, “Rajarshi Chhatrapati Shahu Maharaj Shikshan Shulk Shishyavrutti Yojna (EBC Scheme),” Official Policy Information and Eligibility Guidelines. Available: https://dte.maharashtra.gov.in/rajarshi-chhatrapati-shahu-maharaj-e/ [Accessed: Nov. 2026].",
        "[2] Government of Maharashtra, MahaDBT Portal, “Rajarshi Chhatrapati Shahu Maharaj Shikshan Shulkh Shishyavrutti Scheme,” Official Portal Scheme Specifications and Requirements. Available: https://mahadbt.maharashtra.gov.in/ [Accessed: Nov. 2026].",
        "[3] K. Chapuis, P. Taillandier, and A. Drogoul, “Generation of Synthetic Populations in Social Simulations: A Review of Methods and Practices,” Journal of Artificial Societies and Social Simulation (JASSS), vol. 25, no. 2, art. 6, 2022. doi: 10.18564/jasss.4762.",
        "[4] N. Jiang, A. T. Crooks, and H. Kavak, “A method to create a synthetic population with social networks for geographically-explicit agent-based models,” Computational Urban Science, vol. 2, art. 7, 2022. doi: 10.1007/s43762-022-00036-7.",
        "[5] S. Ramirez and T. Birnbaum, “Agent-Based Modeling of Public Policy Interventions in Higher Education: Evidence from State Scholarship Programs,” Policy Studies Journal, vol. 50, no. 3, pp. 612–635, 2022.",
        "[6] FastAPI Documentation, “FastAPI: Modern, Fast (High-Performance) Web Framework for Building APIs with Python,” Tiangolo, 2024. Available: https://fastapi.tiangolo.com/ [Accessed: Nov. 2026].",
        "[7] React Documentation, “React: The Library for Web and Native User Interfaces,” Meta Platforms, 2024. Available: https://react.dev/ [Accessed: Nov. 2026].",
        "[8] SQLAlchemy Documentation, “SQLAlchemy 2.0 Unified Documentation and Mapped Column Architecture,” M. Bayer, 2024. Available: https://docs.sqlalchemy.org/en/20/ [Accessed: Nov. 2026].",
        "[9] Google AI for Developers, “Gemini API Documentation and Python SDK Reference,” Google DeepMind, 2024. Available: https://ai.google.dev/gemini-api/docs [Accessed: Nov. 2026].",
        "[10] Pytest Documentation, “pytest: Simple, Powerful Testing with Python,” Holger Krekel and Pytest Development Team, 2024. Available: https://docs.pytest.org/ [Accessed: Nov. 2026]."
    ]

    for c in citations:
        p_c = doc.add_paragraph()
        p_c.paragraph_format.line_spacing = 1.15
        p_c.paragraph_format.space_after = Pt(6)
        p_c.add_run(c)

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # APPENDICES
    # -------------------------------------------------------------------------
    doc.add_heading("APPENDIX A", level=1)
    doc.add_heading("Appendix A — Public API Schema Specification", level=2)
    doc.add_paragraph(
        "Below is a verified example of the JSON payload submitted to POST /api/simulate and the structured response returned by the backend service."
    )

    p_api_req = doc.add_paragraph()
    p_api_req.paragraph_format.line_spacing = 1.0
    r_api_req = p_api_req.add_run(
        "// HTTP POST /api/simulate - Request Payload\n"
        "{\n"
        '  "district": "Dhule",\n'
        '  "cohort_size": 10,\n'
        '  "simulation_steps": 2,\n'
        '  "seed": 42,\n'
        '  "use_gemini": false,\n'
        '  "gemini_model": "gemini-3.1-flash-lite",\n'
        '  "policy_mode": "statutory",\n'
        '  "override_reimbursement_rate": null,\n'
        '  "assumed_reimbursement_rate": null,\n'
        '  "counterfactual_params": null,\n'
        '  "counterfactual_config": null\n'
        "}\n\n"
        "// HTTP 200 OK - Response Summary Payload\n"
        "{\n"
        '  "metadata": {\n'
        '    "scheme_name": "Rajarshi Chhatrapati Shahu Maharaj Shikshan Shulk Shishyavrutti Yojna",\n'
        '    "scheme_code": "RCSMS-EBC",\n'
        '    "district": "Dhule",\n'
        '    "cohort_size": 10,\n'
        '    "simulation_steps": 2,\n'
        '    "seed": 42,\n'
        '    "llm_provider": "Deterministic Rule-Grounded Stub (Offline)",\n'
        '    "is_synthetic_poc": true,\n'
        '    "assumed_reimbursement_rate": 0.5,\n'
        '    "epistemic_status": "empirical_observed"\n'
        "  },\n"
        '  "aggregate_metrics": {\n'
        '    "total_personas": 10,\n'
        '    "eligible_count": 5,\n'
        '    "ineligible_count": 5,\n'
        '    "eligibility_rate": 0.5,\n'
        '    "mean_awareness": 0.76,\n'
        '    "mean_application_probability": 0.62,\n'
        '    "realized_uptake_count": 4,\n'
        '    "realized_uptake_rate": 0.4,\n'
        '    "total_estimated_fee_relief_inr": 185000.0,\n'
        '    "average_fee_relief_per_eligible_inr": 37000.0\n'
        "  },\n"
        '  "network_topology": {\n'
        '    "total_nodes": 10,\n'
        '    "total_edges": 8,\n'
        '    "max_degree_limit": 2\n'
        "  },\n"
        '  "personas": [ /* Array of 10 PersonaOutput objects */ ],\n'
        '  "interactions": [ /* Array of InteractionRecordDTO objects */ ]\n'
        "}\n"
    )
    r_api_req.font.name = 'Consolas'
    r_api_req.font.size = Pt(8.5)

    doc.add_page_break()

    doc.add_heading("APPENDIX B", level=1)
    doc.add_heading("Appendix B — Submission Verification and Academic Integrity Checklist", level=2)
    doc.add_paragraph(
        "This checklist must be reviewed and signed off by the team before final report submission:"
    )

    check_headers = ["Verification Item", "Requirement Description", "Current Status"]
    check_data = [
        ["1. Diya Kurane PRN", "Supply official PRN on Cover Page, Certificate, Declaration, and TOC", "ACTION REQUIRED: Placeholder marked [MISSING PRN]"],
        ["2. Guide & Authority Signatures", "Obtain signatures from Guide, External Examiner, HOD, and Director", "ACTION REQUIRED: Signature lines provided"],
        ["3. Candidate Signatures", "All five group members must sign Declaration", "ACTION REQUIRED: Signature lines provided"],
        ["4. ER Diagram Insertion", "Verify Entity-Relationship Diagram matches the 16 database tables", "COMPLETED: Verified ASCII diagram inserted in Figure 6.8"],
        ["5. Automated Test Suite", "Verify passing test count reflects active test execution", "COMPLETED: 286 passed tests verified and documented"],
        ["6. Screenshot Capture", "Capture live dashboard screenshots from running application", "ACTION REQUIRED: Placeholders provided in Chapter 11"],
        ["7. 1,000-Persona Scope Guard", "Verify that no 1,000-persona statewide population claims are made", "COMPLETED: Strictly restricted to cohorts 1–50"],
        ["8. Email Functionality Guard", "Verify that email report delivery is declared out of scope", "COMPLETED: Declared out of scope across all chapters"]
    ]
    create_and_format_table(doc, [1.8, 3.2, 1.8], check_headers, check_data, align_cols=['L', 'L', 'C'])

    # Save Document
    out_dir = Path("docs")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "Maharashtra_Policy_Simulator_Project_Report_Corrected.docx"
    doc.save(str(out_path))
    print(f"Report successfully generated at: {out_path.resolve()}")

if __name__ == "__main__":
    build_report()
