# Copyright (c) 2025, Clover Infotech and contributors
# For license information, please see license.txt

import frappe
from frappe.utils import getdate


def execute(filters=None):
    """Return columns and data for 'Document Revision – Client View'."""
    cols = [
        {"label": "Sr. No.",             "fieldtype": "Int",   "width": 50},
        {"label": "Name of the client",  "fieldname": "client","fieldtype": "Data", "width": 200},
        {"label": "SLA / NDA",           "fieldname": "sla",   "fieldtype": "Data", "width": 160},
        {"label": "Initiation Date",     "fieldname": "init",  "fieldtype": "Date", "width": 95},
        {"label": "Previous Update",     "fieldname": "prev",  "fieldtype": "Data", "width": 95},
        {"label": "Sales Person",        "fieldname": "sales", "fieldtype": "Data", "width": 110},
        {"label": "Closed on Date",      "fieldname": "close", "fieldtype": "Date", "width": 95},
        {"label": "Stat Date",           "fieldname": "stat",  "fieldtype": "Date", "width": 95},
        {"label": "End Date",            "fieldname": "end",   "fieldtype": "Date", "width": 95},
        {"label": "Remarks",             "fieldname": "remarks","fieldtype": "Data","width": 160},
        {"label": "Status of Signed Copy", "fieldname": "signed","fieldtype": "Data","width": 110},
        {"label": "Provision of 2 days leave","fieldname":"leave","fieldtype":"Data","width":110},
        {"label": "IPR Clause Y/N",      "fieldname": "ipr",   "fieldtype": "Data", "width": 80},
        {"label": "Anti‑Corruption Clause Y/N","fieldname":"anti","fieldtype":"Data","width":110},
    ]

    # Pull all documents (adjust filters if needed)
    docs = frappe.get_all(
        "Document Revision",
        fields=[
            "customer_name",
            "custom_modification_type",
            "custom_posting_date",
            "custom_start_date",
            "custom_end_date",
            "custom_remarks",
            "custom_signed_by_clover_infotech",
            "custom_signed_by_client",
            # Add your own custom fields for previous update / sales person / closed date if any
            "custom_insurance",                         # ✅ Required
            "custom_intellectual_property_rights",      # ✅ Required
            "custom_anticorruption_clause", 
        ],
        order_by="custom_posting_date desc",
    )

    data = []
    for idx, d in enumerate(docs, start=1):
        # Signed‑copy status text
        signed_status = []
        if d.custom_signed_by_clover_infotech:
            signed_status.append("Clover")
        if d.custom_signed_by_client:
            signed_status.append("Client")
        signed_status = ", ".join(signed_status) if signed_status else "Pending"

        data.append({
            "sr_no":  idx,
            "client": d.customer_name,
            "sla":    d.custom_modification_type,
            "init":   getdate(d.custom_posting_date),
            "prev":   "",                # fill later if you have a field
            "sales":  "",                # fill later if you have a field
            "close":  "",                # fill later if you have a field
            "stat":   getdate(d.custom_start_date),
            "end":    getdate(d.custom_end_date),
            "remarks":d.custom_remarks or "",
            "signed": signed_status,
            "leave":  "Yes" if d.custom_insurance else "No",              # update if you add this flag
            "ipr":    "Yes" if d.custom_intellectual_property_rights else "No",
            "anti":   "Yes" if d.custom_anticorruption_clause else "No",
        })

    return cols, data