# import frappe
# @frappe.whitelist()
# def deep_delete_doctype_records(target_doctype, names):
#     """
#     Deep delete a doctype's records by their specific names,
#     including child tables and references.
    
#     Called from client script.
#     """
    
#     # 🚨 CRITICAL: Check if the user has delete permission for the doctype
#     if not frappe.has_permission(target_doctype, "delete"):
#         frappe.throw(f"You do not have permission to delete {target_doctype}", frappe.PermissionError)

#     # 1. --- Validate and Format Input Names ---
#     if not names:
#         frappe.msgprint("No documents selected for deletion.")
#         return

#     # Ensure 'names' is a list (frappe.call passes it as JSON list)
#     if isinstance(names, str):
#         import json
#         try:
#             names = json.loads(names)
#         except Exception:
#             # Fallback if it's a single string name
#             names = [names]
            
#     if not isinstance(names, (list, tuple)):
#         names = [names]

#     escaped_names = [frappe.db.escape(n) for n in names if n]
    
#     if not escaped_names:
#         frappe.msgprint("No valid document names found.")
#         return

#     name_list_str = ", ".join(escaped_names)
#     frappe.msgprint(f"Preparing to deep delete {len(escaped_names)} {target_doctype} document(s).")
#     where_name_clause = f"IN ({name_list_str})"
#     frappe.msgprint(f"Where clause for names: {where_name_clause}")
#     where_clause = f"WHERE name {where_name_clause}"
#     frappe.msgprint(f"Full where clause: {where_clause}")

#     # 2. --- Find Child and Referencing Tables ---
#     try:
#         child_tables = frappe.db.sql(f"""
#             SELECT options FROM `tabDocField`
#             WHERE parent = {frappe.db.escape(target_doctype)} AND fieldtype = 'Table'
#         """, as_dict=True)

#         referencing_links = frappe.db.sql(f"""
#             SELECT parent, fieldname FROM `tabDocField`
#             WHERE fieldtype = 'Link' AND options = {frappe.db.escape(target_doctype)}
#         """, as_dict=True)
#         frappe.msgprint("Refrencing Links"+str(referencing_links))
#         # 3. --- Perform Deletions ---
#         for child in child_tables:
#             child_table = child.options
#             frappe.msgprint(f"Found child table: {child_table}")
#             if frappe.db.table_exists(f"tab{child_table}"):
#                 frappe.msgprint(f"Deleting from child table: {child_table}")
#                 frappe.db.sql(f"DELETE FROM `tab{child_table}` WHERE parent {where_name_clause}")

#         for ref in referencing_links:
#             ref_doctype = ref.parent
#             fieldname = ref.fieldname
#             if ref_doctype == target_doctype:
#                 continue
#             if frappe.db.table_exists(f"tab{ref_doctype}"):
#                 frappe.db.sql(f"DELETE FROM `tab{ref_doctype}` WHERE {fieldname} {where_name_clause}")
#         # for ref in referencing_links:
#         #     ref_doctype = ref.parent
#         #     fieldname = ref.fieldname

#         #     # Skip if deleting the same doctype
#         #     if ref_doctype == target_doctype:
#         #         continue

#         #     table_name = f"tab{ref_doctype}"

#         #     if frappe.db.table_exists(table_name):
#         #         frappe.db.sql(
#         #             f"DELETE FROM `{table_name}` WHERE `{fieldname}` {where_name_clause}"
#         #         )

#         frappe.db.sql(f"DELETE FROM `tab{target_doctype}` {where_clause}")

#         frappe.db.commit()
        
#         # Send a success message back to the client
#         return f"Successfully deep deleted {len(escaped_names)} {target_doctype} document(s)."

#     except Exception as e:
#         frappe.db.rollback()
#         frappe.log_error(f"Error during deep delete: {e}", "Deep Delete Error")
#         # Raise an exception to send a failure message to the client
#         frappe.throw(f"An error occurred during deletion: {e}")


import frappe

@frappe.whitelist()
def deep_delete_doctype_records(target_doctype, names):
    """
    Deep delete a doctype's records by their specific names,
    including child tables and references.
    """

    # --- Permission Check ---
    if not frappe.has_permission(target_doctype, "delete"):
        frappe.throw(f"You do not have permission to delete {target_doctype}", frappe.PermissionError)

    # --- Validate and Normalize Names ---
    if not names:
        frappe.msgprint("No documents selected for deletion.")
        return

    if isinstance(names, str):
        import json
        try:
            names = json.loads(names)
        except Exception:
            names = [names]

    if not isinstance(names, (list, tuple)):
        names = [names]

    escaped_names = [frappe.db.escape(n) for n in names if n]
    if not escaped_names:
        frappe.msgprint("No valid document names found.")
        return

    name_list_str = ", ".join(escaped_names)
    where_name_clause = f"IN ({name_list_str})"
    where_clause = f"WHERE name {where_name_clause}"

    frappe.msgprint(f"Preparing to deep delete {len(escaped_names)} {target_doctype} document(s).")
    frappe.msgprint(f"Where clause: {where_name_clause}")

    try:
        # --- 1. Get Child Tables ---
        child_tables = frappe.db.sql(f"""
            SELECT options FROM `tabDocField`
            WHERE parent = {frappe.db.escape(target_doctype)} AND fieldtype = 'Table'
        """, as_dict=True)

        # --- 2. Get Referencing Link Fields ---
        referencing_links = frappe.db.sql(f"""
            SELECT parent, fieldname FROM `tabDocField`
            WHERE fieldtype = 'Link' AND options = {frappe.db.escape(target_doctype)}
        """, as_dict=True)

        frappe.msgprint(f"Found {len(child_tables)} child tables and {len(referencing_links)} referencing doctypes.")

        # --- 3. Delete from Child Tables ---
        for child in child_tables:
            child_table = child.options
            table_name = f"tab{child_table}"

            exists = frappe.db.sql(f"SHOW TABLES LIKE {frappe.db.escape(table_name)}")
            if exists:
                frappe.msgprint(f"Deleting child records from {child_table}")
                frappe.db.sql(f"DELETE FROM `{table_name}` WHERE parent {where_name_clause}")

        # --- 4. Delete from Referencing Doctypes ---
        for ref in referencing_links:
            ref_doctype = ref.parent
            fieldname = ref.fieldname

            if ref_doctype == target_doctype:
                continue

            table_name = f"tab{ref_doctype}"
            exists = frappe.db.sql(f"SHOW TABLES LIKE {frappe.db.escape(table_name)}")

            if exists:
                frappe.msgprint(f"Deleting linked records from {ref_doctype}")
                frappe.db.sql(f"DELETE FROM `{table_name}` WHERE `{fieldname}` {where_name_clause}")

        # --- 5. Delete from Main Doctype ---
        frappe.db.sql(f"DELETE FROM `tab{target_doctype}` {where_clause}")

        frappe.db.commit()

        return f"✅ Successfully deep deleted {len(escaped_names)} {target_doctype} document(s)."

    except Exception as e:
        frappe.db.rollback()
        frappe.log_error(f"Error during deep delete: {e}", "Deep Delete Error")
        frappe.throw(f"An error occurred during deletion: {e}")
