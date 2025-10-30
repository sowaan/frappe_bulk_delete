console.log("Custom Sales Invoice list view script loaded");

frappe.listview_settings['Sales Invoice'] = {
    onload: function(listview) {
        console.log("Sales Invoice listview onload triggered");

        // --- Check user permissions ---
        if (!frappe.model.can_delete("Sales Invoice")) {
            console.log("User cannot delete Sales Invoice");
            return;
        }

        // --- Add Bulk Delete action ---
        listview.page.add_action_item('Bulk Delete', async function() {
            const selected_names = listview.get_checked_items(true);
            if (!selected_names.length) {
                frappe.msgprint("Please select at least one Sales Invoice to delete.");
                return;
            }

            // --- Fetch selected Sales Invoices' statuses ---
            const invoices = await frappe.db.get_list('Sales Invoice', {
                fields: ['name', 'docstatus'],
                filters: [['name', 'in', selected_names]]
            });

            // --- Separate draft vs non-draft ---
            const draft_only = invoices.filter(inv => inv.docstatus === 0);
            const non_draft = invoices.filter(inv => inv.docstatus !== 0);

            if (!draft_only.length) {
                frappe.msgprint("⚠️ None of the selected Sales Invoices are in Draft status.");
                return;
            }

            // --- Build confirmation message ---
            let message = '';

            if (non_draft.length) {
                message += `⚠️ <b>${non_draft.length}</b> record(s) are not Draft and will be <b>skipped</b>.<br><br>`;
            }

            message += __('Are you sure you want to <b>PERMANENTLY DELETE</b> {0} Draft Sales Invoice(s)?', [draft_only.length]);

            // --- Confirm and delete ---
            frappe.confirm(
                message,
                function() {
                    frappe.call({
                        method: 'frappe_bulk_delete.frappe_bulk_delete.api.api.deep_delete_doctype_records',
                        args: { 
                            target_doctype: 'Sales Invoice', 
                            names: draft_only.map(d => d.name)
                        },
                        freeze: true,
                        freeze_message: __("Deleting draft records..."),
                        callback: function(r) {
                            if (r.message) {
                                frappe.msgprint({ 
                                    title: 'Deletion Complete', 
                                    message: r.message, 
                                    indicator: 'green' 
                                });
                                listview.refresh();
                            }
                        }
                    });
                }
            );
        });
    }
};
