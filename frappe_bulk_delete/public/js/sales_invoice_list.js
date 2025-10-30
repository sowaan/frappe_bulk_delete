console.log("Custom Sales Invoice list view script loaded");

frappe.listview_settings['Sales Invoice'] = {
    onload: function(listview) {
        console.log("Sales Invoice listview onload triggered");

        if (!frappe.model.can_delete("Sales Invoice")) {
            console.log("User cannot delete Sales Invoice");
            return;
        }

        listview.page.add_action_item('Bulk Delete', function() {
            const selected_names = listview.get_checked_items(true);
            if (!selected_names.length) {
                frappe.msgprint("Please select at least one Sales Invoice to delete.");
                return;
            }

            frappe.confirm(
                __('Are you sure you want to <b>PERMANENTLY DELETE</b> {0} Sales Invoice(s)?', [selected_names.length]),
                function() {
                    frappe.call({
                        method: 'frappe_bulk_delete.frappe_bulk_delete.api.api.deep_delete_doctype_records',
                        args: { target_doctype: 'Sales Invoice', names: selected_names },
                        freeze: true,
                        freeze_message: __("Deleting records..."),
                        callback: function(r) {
                            if (r.message) {
                                frappe.msgprint({ title:'Deletion Complete', message: r.message, indicator:'green' });
                                listview.refresh();
                            }
                        }
                    });
                }
            );
        });
    }
};
