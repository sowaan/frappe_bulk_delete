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
    # --- Validate only Draft (docstatus = 0) records can be deleted ---
    if frappe.db.has_column(target_doctype, "docstatus"):
        invalid_docs = frappe.db.sql(
            """
            SELECT name 
            FROM `tab{doctype}`
            WHERE name IN ({names})
            AND docstatus != 0
            """.format(
                doctype=target_doctype.replace("`", ""),  # sanitize table name
                names=", ".join([frappe.db.escape(n) for n in names])
            ),
            as_dict=True
        )

        if invalid_docs:
            invalid_names = ", ".join(d.name for d in invalid_docs)
            frappe.throw(
                f"Cannot delete the following {target_doctype}(s) because they are not in Draft status: {invalid_names}",
                frappe.ValidationError
            )

    name_list_str = ", ".join(escaped_names)
    where_name_clause = f"IN ({name_list_str})"
    where_clause = f"WHERE name {where_name_clause}"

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

        # --- 3. Delete from Child Tables ---
        for child in child_tables:
            child_table = child.options
            table_name = f"tab{child_table}"

            exists = frappe.db.sql(f"SHOW TABLES LIKE {frappe.db.escape(table_name)}")
            if exists:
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
                frappe.db.sql(f"DELETE FROM `{table_name}` WHERE `{fieldname}` {where_name_clause}")

        # --- 5. Delete from Main Doctype ---
        frappe.db.sql(f"DELETE FROM `tab{target_doctype}` {where_clause}")
        
        frappe.db.commit()

        return f"Successfully deep deleted {len(escaped_names)} {target_doctype} document(s)."

    except Exception as e:
        frappe.db.rollback()
        frappe.log_error(f"Error during deep delete: {e}", "Deep Delete Error")
        frappe.throw(f"An error occurred during deletion: {e}")
