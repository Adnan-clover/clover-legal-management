// Copyright (c) 2024, Clover Infotech and contributors
// For license information, please see license.txt

frappe.ui.form.on('Document Revision', {
    // before_workflow_action: async function(frm) {
    // 	if (frm.selected_workflow_action === "Reject") {

    //         // Reject Email Condition
    //         if (frm.doc.workflow_state == "Legal Review Pending"){
    //             frm.set_value("is_reject", 1)
    //             await frm.save()
    //         }
    //         // let child = frm.add_child('archives');
    //         // child.nda_archive = frm.doc.nda_document
    //         // await frm.save()
    // 	}
    // },
    before_workflow_action: async function (frm) {
        if (frm.selected_workflow_action === "Reject") {

            // Create a dialog
            let dialog = new frappe.ui.Dialog({
                title: 'Provide Reason for Rejection',
                fields: [
                    {
                        label: 'Reject Reason',
                        fieldname: 'reason',
                        fieldtype: 'Small Text',
                        reqd: 1
                    }
                ],
                primary_action_label: 'Submit',
                primary_action: function (data) {
                    // Handle the input from the dialog
                    // frappe.msgprint('Reason provided: ' + data.reason);
                    frappe.call({
                        method: "frappe.desk.form.utils.add_comment",
                        args: {
                            reference_doctype: "Document Revision",
                            reference_name: frm.doc.name,
                            content: data.reason,
                            comment_email: frappe.session.user,
                            comment_by: frappe.session.user_fullname,
                        },
                        callback: function (response) {
                            // Refresh the form after adding the comment
                            frm.reload_doc();
                        }
                    });
                    // frm.set_value('customer_name', data.next_workflow)

                    // Close the dialog
                    dialog.hide();
                }
            });

            // Show the dialog
            dialog.show();
        }
    },
    // nda_document:function(frm) {
    //     // Define your custom clear_attachment method
    //     apply_custom_clear_attachment();

    //     if (!frm.ndaAttached) {
    //         attachmentClearingListener(frm, 'nda_document');
    //         frm.ndaAttached = true;
    //     }
    // },
    // refresh: function(frm){
    //     frm.trigger('nda_document');

    //     const fieldRoleMapping = {
    //         'sales_user': 'Sales User',
    //         'delivery_user': 'Delivery User',
    //         'dep_user': 'DEP User',
    //         'finance_user': 'Accounts User',
    //         'legal_user': 'Legal User',
    //         'management_user': 'Management'
    //     };

    //     Object.entries(fieldRoleMapping).forEach(([fieldName, role]) => {
    //         frm.set_query(fieldName, () => {
    //             return {
    //                 query: "revision_management.revision_management.doctype.document_revision.document_revision.role_wise_users",
    //                 filters: {
    //                     'role': role
    //                 }
    //             };
    //         });
    //     });

    //     if (!frm.is_new() && frm.doc.workflow_state !== "Draft" && frm.doc.status == "Under Review"){
    //         frm.set_df_property('sales_user', 'read_only', 1);
    //         frm.set_df_property('delivery_user', 'read_only', 1);
    //         frm.set_df_property('dep_user', 'read_only', 1);
    //         frm.set_df_property('finance_user', 'read_only', 1);
    //         frm.set_df_property('legal_user', 'read_only', 1);
    //         frm.set_df_property('management_user', 'read_only', 1);
    //     }

    //     updateDocumentBasedOnUser(frm);

    // }
})

// Define the custom method
function custom_clear_attachment() {
    console.log("Custom clear_attachment method is loaded and executed");

    if (this.frm) {
        this.parse_validate_and_set_in_model(null);
        this.refresh();
        this.frm.doc.docstatus === 1 ? this.frm.save("Update") : this.frm.save();
    } else {
        this.dataurl = null;
        this.fileobj = null;
        this.set_input(null);
        this.parse_validate_and_set_in_model(null);
        this.refresh();
    }

    // Optionally restore the original method here if needed
    restore_default_clear_attachment();
}

// Backup the original method
let original_clear_attachment = frappe.ui.form.ControlAttach.prototype.clear_attachment;

// Apply the custom method
function apply_custom_clear_attachment() {
    frappe.ui.form.ControlAttach.prototype.clear_attachment = custom_clear_attachment;
}

// Restore the original method
function restore_default_clear_attachment() {
    frappe.ui.form.ControlAttach.prototype.clear_attachment = original_clear_attachment;
}

function attachmentClearingListener(frm, field) {
    frm.fields_dict[field].$wrapper.on('mousedown', '[data-action="clear_attachment"]', function () {
        function clearAttachmentOnce() {
            let oldAttachment = frm.doc[field];
            if (oldAttachment) {
                let child = frm.add_child('archives');
                child.nda_archive = oldAttachment;
            }
            $(this).off('click', clearAttachmentOnce);
        }

        $(this).one('click', clearAttachmentOnce);
    });
}

function check_write_permissions(frm) {
    const fieldRoleMapping = {
        'sales_user': 'Sales User',
        'delivery_user': 'Delivery User',
        'dep_user': 'DEP User',
        'finance_user': 'Accounts User',
        'legal_user': 'Legal User',
        'management_user': 'Management'
    };

    frappe.call('revision_management.revision_management.doctype.document_revision.document_revision.check_document_write_permissions', {
        document_revision: frm.doc.name,
        user_id: frappe.session.user
    }).then(r => {
        console.log(r)
    })
}

function updateDocumentBasedOnUser(frm) {
    // Define the list of user field names
    const userList = ['sales_user', 'delivery_user', 'dep_user', 'finance_user', 'legal_user', 'management_user'];

    // Initialize an empty array to store the user values
    let userValues = [];

    // Loop through the list of user fields and populate the userValues array
    userList.forEach(field => {
        let fieldValue = frm.doc[field];
        if (fieldValue) {
            userValues.push(fieldValue);
        }
    });

    // Check if the current session user is in the userValues array
    if (frm.doc.sales_user == frappe.session.user && frm.doc.workflow_state == "Sales Review Pending") {
        frm.set_df_property('nda_document', 'read_only', 0);
    }
    else if (frm.doc.delivery_user == frappe.session.user && frm.doc.workflow_state == "Delivery Review Pending") {
        frm.set_df_property('nda_document', 'read_only', 0);
    }
    else if (frm.doc.dep_user == frappe.session.user && frm.doc.workflow_state == "DEP Review Pending") {
        frm.set_df_property('nda_document', 'read_only', 0);
    }
    else if (frm.doc.finance_user == frappe.session.user && frm.doc.workflow_state == "Finance Review Pending") {
        frm.set_df_property('nda_document', 'read_only', 0);
    }
    else if (frm.doc.legal_user == frappe.session.user && frm.doc.workflow_state == "Legal Review Pending") {
        frm.set_df_property('nda_document', 'read_only', 0);
    }
    else if (frm.doc.management_user == frappe.session.user && frm.doc.workflow_state == "Management Review Pending") {
        frm.set_df_property('nda_document', 'read_only', 0);
    }
    else {
        if (!frm.is_new() && frm.doc.workflow_state !== "Draft") {
            frm.set_df_property('nda_document', 'read_only', 1);
        }
    }
}

frappe.ui.form.on("Document Revision Archives", {
    compare_legal_doc: async function (frm, cdt, cdn) {
        const row = locals[cdt][cdn];

        if (!row.nda_archive) {
            frappe.msgprint("No NDA archive file attached in this row.");
            return;
        }

        // Step 1: Get file paths
        const file_url1 = row.nda_archive;
        const file_url2 = row.original_nda;

        // Check if both files are uploaded
        if (!file_url1 || !file_url2) {
            frappe.msgprint("Please upload both NDA Archive and Original NDA files before comparing.");
            return; // Stop further execution
        }


        try {
            // Step 2: Fetch actual file blobs from Frappe (if stored as File Doctype)
            const [file1Blob, file2Blob] = await Promise.all([
                fetch(file_url1).then(res => res.blob()),
                fetch(file_url2).then(res => res.blob()) // Assuming comparing same file for now
            ]);

            // Step 3: Prepare FormData
            const formData = new FormData();
            formData.append("file1", file1Blob, "file1.docx");
            formData.append("file2", file2Blob, "file2.docx");

            // Step 4: Send files via fetch
            frappe.show_progress("Comparing...", 50, 100, "Comparing NDA documents...");

            const xhr = new XMLHttpRequest();
            xhr.open("POST", "/api/method/document_compare.api.upload_files", true);
            xhr.setRequestHeader("Accept", "application/json");
            xhr.setRequestHeader("X-Frappe-CSRF-Token", frappe.csrf_token);

            xhr.onload = async function () {
                if (xhr.status === 200) {
                    const response = JSON.parse(xhr.responseText);
                    if (response.message && response.message.success) {
                        frappe.msgprint("Files uploaded and compared successfully!");

                        localStorage.removeItem("uploadedData");
                        localStorage.removeItem("comparedData");
                        localStorage.setItem("uploadedData", JSON.stringify(response.message));

                        // ✅ Call load_sections API here
                        try {
                            const loadResponse = await fetch("/api/method/document_compare.api.load_sections", {
                                method: "POST",
                                headers: {
                                    "Content-Type": "application/json",
                                    "X-Frappe-CSRF-Token": frappe.csrf_token
                                },
                                body: JSON.stringify({
                                    filename1: response.message.original_doc || "file1.docx",
                                    filename2: response.message.modified_doc || "file2.docx",
                                    html1: response.message.file1,
                                    html2: response.message.file2
                                })
                            });

                            const loadData = await loadResponse.json();

                            if (loadData.message && loadData.message.success) {
                                localStorage.setItem("comparedData", JSON.stringify(loadData.message));
                                frappe.msgprint("Section comparison successful.");

                                setTimeout(() => {
                                    window.location.href = "/compare";
                                }, 1000);
                            } else {
                                frappe.msgprint("Section comparison failed.");
                            }
                        } catch (err) {
                            console.error("load_sections error:", err);
                            frappe.msgprint("Error during section comparison.");
                        }
                    } else {
                        frappe.msgprint(response.message.message || "Failed to compare documents.");
                        progressContainer.style.display = "none";
                    }
                } else {
                    frappe.msgprint("Server error. Please try again.");
                    progressContainer.style.display = "none";
                }
            };

            xhr.onerror = function () {
                frappe.msgprint("Upload failed. Please check your internet connection.");
                progressContainer.style.display = "none";
            };

            xhr.send(formData);

        } catch (err) {
            console.error("Comparison error:", err);
            frappe.msgprint("Error during file comparison.");
        }
    }
});


frappe.ui.form.on("Document Revision", {
    check_valid_point: async function (frm, cdt, cdn) {
        const file = frm.doc.nda_document; // Assuming 'nda_document' is the field name

        if (!file) {
            frappe.msgprint(__("Please attach the NDA document first."), "warning");
            return;
        }

        // const file_path = file;
        const file_path = "/home/rishabh-ubuntu/frappe-bench/sites/legal-doc-compare" + file;

        frappe.show_progress("Validating...", 50, 100, "Validating NDA documents...")

        // if (localStorage.getItem('checklistData')) {
        //     // Redirect only if everything went fine
        //     window.location.href = "/check_point";
        // }

        try {
            await frappe.call({
                method: "document_compare.validator.validate_document_checklist",
                args: {
                    file1_path: file_path
                },
                freeze: true,
                callback: function (r) {

                    if (r.message && r.message.updated_checklist) {
                        console.log("Checklist Validation Result:", r.message);

                        // Remove existing 'checklistData' if present
                        if (localStorage.getItem('checklistData')) {
                        localStorage.removeItem('checklistData');
                        }

                        // Store the entire response in localStorage as a JSON string
                        localStorage.setItem('checklistData', JSON.stringify(r));


                        // Redirect only if everything went fine
                        window.location.href = "/check_point";
                    } else {
                        frappe.msgprint(__("Validation failed. Please check the document and try again."), "warning");
                        console.warn("Checklist validation failed or no HTML returned.");
                    }
                },
                error: function (error) {
                    frappe.msgprint(__("Error during checklist validation."), "error");
                    console.error("Checklist Validation Error:", error);
                }
            });
        } catch (e) {
            frappe.msgprint(__("An unexpected error occurred."), "error");
            console.error("Unexpected Error:", e);
        }
    }
});


// frappe.listview_settings['Document Revision'] = {  
//     onload(listview) {
//         console.log(">>>> download button")
//         frappe.msgprint("Script loaded");
//         listview.page.add_inner_button(__('Download Excel Report'), () => {
//             window.location.href = 
//                 "/api/method/legal_management.legal_management.doctype.document_revision.document_revision.download_document_revision_report";
//         });
//     }
// };


// frappe.ui.form.on('Document Revision', {
//     refresh(frm) {
//         if (!frm.is_new()) {
//             // First time
//             if (frm.doc.workflow_state === "Draft") {
//                 frm.add_custom_button("Send for Review", () => {
//                     frappe.call({
//                         method: "legal_management.legal_management.doctype.document_revision.document_revision.send_review_email",
//                         args: {
//                             docname: frm.doc.name
//                         },
//                         callback: function(r) {
//                             if (r.message) {
//                                 frappe.msgprint(r.message);
//                             }
//                         }
//                     });
//                 }, "Actions");
//             }

//             // After first review (e.g. if reviewed by sales, then legal wants to send to delivery)
//             else {
//                 frm.add_custom_button("Send to Another Dept", () => {
//                     frappe.call({
//                         method: "legal_management.legal_management.doctype.document_revision.document_revision.send_review_email",
//                         args: {
//                             docname: frm.doc.name
//                         },
//                         callback: function(r) {
//                             if (r.message) {
//                                 frappe.msgprint(r.message);
//                             }
//                         }
//                     });
//                 }, "Actions");
//             }
//         }
//     }
// });
