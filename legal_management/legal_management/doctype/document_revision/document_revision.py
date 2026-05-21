# Copyright (c) 2024, Clover Infotech and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import formatdate, money_in_words
from frappe import _
from frappe.utils import nowdate, add_days, cint
from document_compare.validator import validate_document_checklist
import frappe.utils


class DocumentRevision(Document):    
    def before_save(self):
        print(">>>>>>>>>>> before save", self.nda_document)
        old_doc = self.get_doc_before_save()
        print(">>> old doc",old_doc)
        if not self.is_new() and old_doc and not old_doc.workflow_state == "Draft" and not old_doc.workflow_state == self.workflow_state:
            print(">>>>>>>>>>> state changed")
            roles = frappe.get_roles(frappe.session.user)
            print(">>> roles", roles)
            if not self.revised_nda and 'LEGAL' in roles:
                print(">>>>>>>>>>> revised nda missing")
                return
            if self.revised_nda:
                print(">>>>>>>>>>> Document Changed")
                row = self.append('nda_revisions', {})
                row.original_nda = self.nda_document
                row.nda_archive = self.revised_nda
                row.created_by = self.custom_department_email
                row.change_status = "Document Changed"
                row.department = self.custom_department
                # self.nda_document = self.revised_nda
                self.revised_nda = None
            else:
                print(">>>>>>>>>>> No Change in Document")
                row = self.append('nda_revisions', {})
                row.nda_archive = self.nda_document
                row.created_by = self.custom_department_email
                row.change_status = "No Change"
        else:
            print(">>> no changes <<<<")

    #     print(">>>>>>>>>>> before save", self.nda_document)
    #     import os
    #     if os.path.exists(self.nda_document):
    #         print("✅ File exists.")
    #     else:
    #         print("❌ File does not exist.")
    #     # check_points_response = validate_document_checklist(self.nda_document, True)
    #     # print(">>>>>>>>>> check_points_response", check_points_response)

    # def after_save(self):
    #     print(">>>>>>>>>>>> after save",self.nda_document)




    def on_update(self):
        roles = frappe.get_roles(frappe.session.user)
        if 'LEGAL' in roles and self.workflow_state in [
                                    "Pending to Sales", 
                                    "Pending to HR", 
                                    "Pending to Delivery", 
                                    "Pending to Finance", 
                                    "Pending to COE",
                                    "Pending to Admin"
                                    ]:
            subject = f"Review Request: {self.custom_agreement_type} for {self.customer}"
            message = f"""
                <p>Hello,</p>
                <p>A document has been sent to you for review. Below are the details:</p>
                <ul>
                    <li><strong>Posting Date:</strong> {formatdate(self.custom_posting_date)}</li>
                    <li><strong>Agreement Type:</strong> {self.custom_agreement_type}</li>
                    <li><strong>Modification Type:</strong> {self.custom_modification_type}</li>
                    <li><strong>Client Name:</strong> {self.customer}</li>
                    <li><strong>Start Date:</strong> {formatdate(self.custom_start_date)}</li>
                    <li><strong>End Date:</strong> {formatdate(self.custom_end_date)}</li>
                    <li><strong>Amount:</strong> {money_in_words(self.custom_amount)} ({self.custom_amount})</li>
                </ul>
                <p>Please <a href="http://192.168.22.220:8001/app/document-revision/{self.name}">click here</a> to review the document.</p>
                <p>Regards,<br>Legal Team</p>
            """

            frappe.sendmail(
                recipients=[self.custom_department_email],
                subject=subject,
                message=message
            )

            # frappe.msgprint(f"✅ Email sent to {self.custom_department_email}")
            frappe.msgprint(
                _(f"Email sent to {self.custom_department_email}"),
                title=_("Notification"),
                indicator="green"
            )


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def role_wise_users(doctype, txt, searchfield, start, page_len, filters, as_dict=False):
    from frappe.desk.reportview import get_match_cond

    doctype = "User"
    role = filters.get("role")  # Get the role from the filters

    if (
        not frappe.get_meta(doctype).get_field(searchfield)
        and searchfield not in frappe.db.DEFAULT_COLUMNS
    ):
        return []

    return frappe.db.sql(
        """SELECT
                DISTINCT `tabUser`.name,
                `tabUser`.full_name
            FROM
                `tabUser`
            INNER JOIN
                `tabHas Role` On `tabUser`.name = `tabHas Role`.parent
            WHERE
                `tabHas Role`.role = %(role)s and
                `tabHas Role`.parenttype = 'User' and
                `tabUser`.name != 'Administrator' and
                `tabUser`.`{key}` like %(txt)s
            {mcond}
        ORDER BY
            if(locate(%(_txt)s, `tabUser`.first_name), locate(%(_txt)s, `tabUser`.first_name), 99999),
            `tabUser`.idx desc, `tabUser`.first_name
        LIMIT
            %(start)s, %(page_len)s """.format(mcond=get_match_cond(doctype), key=searchfield),
        {
            "txt": "%" + txt + "%",
            "_txt": txt.replace("%", ""),
            "start": start,
            "page_len": page_len,
            "role": role  # Pass the dynamic role here
        },
    )


# ============ Working code... ================
import frappe
from frappe.utils import nowdate, add_days

# ------------- configuration ------------------
STAGES = (
    (60, "custom_reminder_sent__60_days", "Two months left – please review."),
    (30, "custom_reminder_sent__30_days", "One month left – please review."),
    ( 7, "custom_reminder_sent__7_days",  "One week left – action needed."),
    ( 1, "custom_reminder_sent__1_day",  "Expires tomorrow – urgent.")
)

DOCTYPE        = "Document Revision"
DATE_FIELD     = "custom_end_date"
RECIPIENT_FIELD= "legal_user"               # linked User
FALLBACK_EMAIL = "adnan.shaikh@cloverinfotech.com"
# ----------------------------------------------

def send_expiry_reminders():
    today = nowdate()

    for gap, flag_field, friendly_text in STAGES:
        target = add_days(today, gap)

        # fetch only docs whose end-date matches AND flag is still 0
        docs = frappe.get_all(
            DOCTYPE,
            filters={
                DATE_FIELD: target,
                flag_field: 0
            },
            pluck="name"
        )

        for name in docs:
            doc = frappe.get_doc(DOCTYPE, name)
            # recipient = doc.get(RECIPIENT_FIELD) or FALLBACK_EMAIL
            recipient = FALLBACK_EMAIL

            # optional: skip disabled users
            # if recipient and "@" in recipient:
            subject = f"Reminder ({gap} days left): Document {doc.name}"
            message = f"""
                <p>{friendly_text}</p>
                <p><b>Document:</b> {doc.name}<br>
                    <b>Client:</b> {doc.customer or ''}<br>
                    <b>Expires on:</b> {doc.get(DATE_FIELD)}</p>
                <p><a href="{frappe.utils.get_url()}/app/document-revision/{doc.name}">
                    View Record</a></p>
            """

            frappe.sendmail(recipients=[recipient],
                            subject=subject,
                            message=message)

            # mark flag so this stage won’t fire again
            doc.set(flag_field, 1)
            doc.save(ignore_permissions=True)

        # commit once per stage so Email Queue entries are stored
        if docs:
            frappe.db.commit()



# # ============= custom report =================
# import io
# import openpyxl
# from openpyxl.styles import Font, Alignment, Border, Side
# import frappe


# @frappe.whitelist()
# def download_document_revision_report():
#     """Return a binary XLSX attachment that matches the custom format."""
#     # ------------------------------------------------------------------ #
#     # 1. Pull the data you need
#     # ------------------------------------------------------------------ #
#     docs = frappe.get_all(
#         "Document Revision",
#         fields=[
#             "name",
#             "customer_name",
#             "custom_modification_type",
#             "custom_posting_date",
#             "custom_start_date",
#             "custom_end_date",
#             "custom_remarks",
#             "custom_signed_by_clover_infotech",
#             "custom_signed_by_client",
#             # "two_days_leave",
#             # "ipr_clause",
#             # "anti_corruption_clause",
#             # "actual_close_date",
#         ],
#         order_by="custom_posting_date desc",
#     )

#     print(">>>>>>>> docs", docs)

#     # ------------------------------------------------------------------ #
#     # 2. Build the workbook
#     # ------------------------------------------------------------------ #
#     wb = openpyxl.Workbook()
#     ws = wb.active
#     ws.title = "Document Revision Report"

#     # a) Header row
#     header = [
#         "Sr. No.",
#         "Name of the client",
#         "SLA / NDA",
#         "Initiation Date",
#         "Previous Update",
#         "Sales Person",
#         "Closed on Date",
#         "Stat Date",
#         "End Date",
#         "Remarks",
#         "Status of Signed Copy",
#         "Provision of 2 days leave",
#         "IPR Clause Y/N",
#         "Anti-Corruption Clause Y/N",
#     ]
#     ws.append(header)

#     # Optional: bold & centre headers
#     bold = Font(b=True)
#     center = Alignment(horizontal="center", vertical="center", wrap_text=True)
#     thin = Border(
#         left=Side(style="thin"),
#         right=Side(style="thin"),
#         top=Side(style="thin"),
#         bottom=Side(style="thin"),
#     )
#     for col in range(1, len(header) + 1):
#         cell = ws.cell(row=1, column=col)
#         cell.font = bold
#         cell.alignment = center
#         cell.border = thin
#         ws.column_dimensions[cell.column_letter].width = 22  # feel free to tweak

#     # b) Data rows
#     for idx, d in enumerate(docs, start=1):
#         status = []
#         if d.custom_signed_by_clover_infotech:
#             status.append("Clover")
#         if d.custom_signed_by_client:
#             status.append("Client")
#         signed_status = ", ".join(status) if status else "Pending"

#         ws.append(
#             [
#                 idx,
#                 d.customer_name,
#                 d.custom_modification_type,
#                 d.custom_posting_date,
#                 d.modified,
#                 frappe.db.get_value("User", d.owner, "full_name"),
#                 d.actual_close_date or "",
#                 d.custom_start_date,
#                 d.custom_end_date,
#                 d.custom_remarks,
#                 signed_status,
#                 "Yes" if d.two_days_leave else "No",
#                 "Yes" if d.ipr_clause else "No",
#                 "Yes" if d.anti_corruption_clause else "No",
#             ]
#         )

#     # style borders for every data cell
#     for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=len(header)):
#         for cell in row:
#             cell.alignment = Alignment(wrap_text=True, vertical="top")
#             cell.border = thin

#     # ------------------------------------------------------------------ #
#     # 3. Return file as Frappe response
#     # ------------------------------------------------------------------ #
#     bio = io.BytesIO()
#     wb.save(bio)
#     frappe.response.filename = "Document_Revision_Report.xlsx"
#     frappe.response.filecontent = bio.getvalue()
#     frappe.response.type = "binary"


# @frappe.whitelist()
# def get_current_user_department():
#     """Return the logged-in user's department."""
#     user = frappe.session.user
#     dept = frappe.db.get_value("User", user, "Username")
#     print(">>> department", dept)
#     return dept or ""
