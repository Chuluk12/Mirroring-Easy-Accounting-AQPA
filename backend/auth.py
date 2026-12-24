import app_db as sqlite3
import bcrypt
import os
import json
from datetime import datetime

DB_PATH = sqlite3.DB_PATH

MARKETING_MODULES = [
    "dashboard",
    "stock",
    "penjualan",
    "penjualan_so",
    "penjualan_do",
    "customer",
    "customer_registration_documents",
    "salesman",
    "kolaborasi",
    "quotation",
]

FEE_MARKETING_ROLE = "marketing_fee"
FEE_MARKETING_MODULES = ["fee_submission", "quotation"]

ACCOUNTING_ROLE_MODULES = [
    "dashboard",
    "stock",
    "barang-baru",
    "riwayat",
    "pembelian",
    "permintaan",
    "penerimaan",
    "fpb",
    "penjualan",
    "penjualan_so",
    "penjualan_do",
    "invoice",
    "customer",
    "customer_registration_documents",
    "salesman",
    "kolaborasi",
    "project",
    "akuntansi",
    "fee_submission",
]


def ensure_fee_submission_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS fee_submission_batches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_no TEXT NOT NULL UNIQUE,
            fee_type TEXT NOT NULL,
            salesman_id INTEGER NOT NULL,
            salesman_name TEXT NOT NULL,
            submitted_by TEXT NOT NULL,
            submitted_name TEXT NOT NULL,
            submitted_at TEXT NOT NULL,
            note TEXT NOT NULL DEFAULT '',
            transaction_date TEXT NOT NULL DEFAULT '',
            tax_treatment TEXT NOT NULL DEFAULT 'standard',
            tax_rate REAL NOT NULL DEFAULT 3,
            tax_amount REAL NOT NULL DEFAULT 0,
            gross_amount REAL NOT NULL DEFAULT 0,
            net_amount REAL NOT NULL DEFAULT 0,
            tax_reason TEXT NOT NULL DEFAULT ''
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS fee_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            so_no TEXT NOT NULL,
            fee_type TEXT NOT NULL,
            salesman_id INTEGER NOT NULL,
            salesman_name TEXT NOT NULL,
            dpp REAL NOT NULL DEFAULT 0,
            rate_pct REAL NOT NULL DEFAULT 0,
            amount REAL NOT NULL DEFAULT 0,
            calculation_mode TEXT NOT NULL DEFAULT 'percentage',
            status TEXT NOT NULL DEFAULT 'submitted',
            submitted_by TEXT NOT NULL,
            submitted_name TEXT NOT NULL,
            submitted_at TEXT NOT NULL,
            reviewed_by TEXT,
            reviewed_at TEXT,
            review_note TEXT NOT NULL DEFAULT '',
            executed_by TEXT,
            executed_at TEXT,
            execution_note TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL,
            batch_id INTEGER,
            batch_no TEXT NOT NULL DEFAULT '',
            customer_no TEXT NOT NULL DEFAULT '',
            customer_name TEXT NOT NULL DEFAULT '',
            customer_po TEXT NOT NULL DEFAULT '',
            UNIQUE(so_no, fee_type)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS fee_submission_recipients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_id INTEGER NOT NULL,
            recipient_name TEXT NOT NULL,
            payment_method TEXT NOT NULL,
            bank_name TEXT NOT NULL DEFAULT '',
            account_number TEXT NOT NULL DEFAULT '',
            amount REAL NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )
    """)
    cur.execute("PRAGMA table_info(fee_submissions)")
    columns = {row[1] for row in cur.fetchall()}
    migrations = {
        "batch_id": "ALTER TABLE fee_submissions ADD COLUMN batch_id INTEGER",
        "batch_no": "ALTER TABLE fee_submissions ADD COLUMN batch_no TEXT NOT NULL DEFAULT ''",
        "customer_no": "ALTER TABLE fee_submissions ADD COLUMN customer_no TEXT NOT NULL DEFAULT ''",
        "customer_name": "ALTER TABLE fee_submissions ADD COLUMN customer_name TEXT NOT NULL DEFAULT ''",
        "customer_po": "ALTER TABLE fee_submissions ADD COLUMN customer_po TEXT NOT NULL DEFAULT ''",
        "transaction_date": "ALTER TABLE fee_submissions ADD COLUMN transaction_date TEXT NOT NULL DEFAULT ''",
        "executed_by": "ALTER TABLE fee_submissions ADD COLUMN executed_by TEXT",
        "executed_at": "ALTER TABLE fee_submissions ADD COLUMN executed_at TEXT",
        "execution_note": "ALTER TABLE fee_submissions ADD COLUMN execution_note TEXT NOT NULL DEFAULT ''",
        "calculation_mode": "ALTER TABLE fee_submissions ADD COLUMN calculation_mode TEXT NOT NULL DEFAULT 'percentage'",
    }
    for column, statement in migrations.items():
        if column not in columns:
            cur.execute(statement)
    cur.execute("UPDATE fee_submissions SET status = 'management_approved' WHERE status = 'approved'")
    cur.execute("PRAGMA table_info(fee_submission_batches)")
    batch_columns = {row[1] for row in cur.fetchall()}
    if "transaction_date" not in batch_columns:
        cur.execute("ALTER TABLE fee_submission_batches ADD COLUMN transaction_date TEXT NOT NULL DEFAULT ''")
    batch_migrations = {
        "tax_treatment": "ALTER TABLE fee_submission_batches ADD COLUMN tax_treatment TEXT NOT NULL DEFAULT 'standard'",
        "tax_rate": "ALTER TABLE fee_submission_batches ADD COLUMN tax_rate REAL NOT NULL DEFAULT 3",
        "tax_amount": "ALTER TABLE fee_submission_batches ADD COLUMN tax_amount REAL NOT NULL DEFAULT 0",
        "gross_amount": "ALTER TABLE fee_submission_batches ADD COLUMN gross_amount REAL NOT NULL DEFAULT 0",
        "net_amount": "ALTER TABLE fee_submission_batches ADD COLUMN net_amount REAL NOT NULL DEFAULT 0",
        "tax_reason": "ALTER TABLE fee_submission_batches ADD COLUMN tax_reason TEXT NOT NULL DEFAULT ''",
    }
    for column, statement in batch_migrations.items():
        if column not in batch_columns:
            cur.execute(statement)


def create_fee_submission_batch(fee_type, salesman_id, salesman_name, submitted_by, submitted_name,
                                note="", transaction_date="", tax_treatment="standard",
                                tax_rate=3, tax_amount=0, gross_amount=0, net_amount=0,
                                tax_reason=""):
    now = datetime.now().isoformat(timespec="seconds")
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_fee_submission_table(cur)
    temporary_no = f"TMP-{fee_type}-{submitted_by}-{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
    cur.execute("""
        INSERT INTO fee_submission_batches
        (batch_no, fee_type, salesman_id, salesman_name, submitted_by, submitted_name,
         submitted_at, note, transaction_date, tax_treatment, tax_rate, tax_amount,
         gross_amount, net_amount, tax_reason)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (temporary_no, fee_type, salesman_id, salesman_name, submitted_by,
          submitted_name, now, note or "", transaction_date or "", tax_treatment,
          float(tax_rate or 0), float(tax_amount or 0), float(gross_amount or 0),
          float(net_amount or 0), tax_reason or ""))
    cur.execute("SELECT id FROM fee_submission_batches WHERE batch_no = ?", (temporary_no,))
    batch_id = int(cur.fetchone()[0])
    batch_no = f"REQ-{fee_type}-{datetime.now().strftime('%y%m%d')}-{batch_id:04d}"
    cur.execute("UPDATE fee_submission_batches SET batch_no = ? WHERE id = ?", (batch_no, batch_id))
    con.commit()
    con.close()
    return {"id": batch_id, "batch_no": batch_no, "submitted_at": now, "transaction_date": transaction_date or ""}


def get_fee_submissions(so_nos=None):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_fee_submission_table(cur)
    params = []
    where = ""
    clean_so_nos = sorted({str(value or "").strip().upper() for value in (so_nos or []) if str(value or "").strip()})
    if clean_so_nos:
        where = f"WHERE UPPER(so_no) IN ({','.join(['?'] * len(clean_so_nos))})"
        params = clean_so_nos
    cur.execute(f"""
        SELECT id, so_no, fee_type, salesman_id, salesman_name, dpp, rate_pct,
               amount, calculation_mode, status, submitted_by, submitted_name, submitted_at,
               reviewed_by, reviewed_at, review_note, executed_by, executed_at,
               execution_note, updated_at, batch_id, batch_no, customer_no,
               customer_name, customer_po, transaction_date
        FROM fee_submissions
        {where}
        ORDER BY submitted_at DESC, id DESC
    """, params)
    keys = ["id", "so_no", "fee_type", "salesman_id", "salesman_name", "dpp", "rate_pct",
            "amount", "calculation_mode", "status", "submitted_by", "submitted_name", "submitted_at",
            "reviewed_by", "reviewed_at", "review_note", "executed_by", "executed_at",
            "execution_note", "updated_at", "batch_id", "batch_no", "customer_no",
            "customer_name", "customer_po", "transaction_date"]
    data = [dict(zip(keys, row)) for row in cur.fetchall()]
    batch_ids = sorted({int(row["batch_id"]) for row in data if row.get("batch_id") is not None})
    recipients_by_batch = {}
    batch_meta = {}
    if batch_ids:
        placeholders = ",".join(["?"] * len(batch_ids))
        cur.execute(f"""
            SELECT id, batch_id, recipient_name, payment_method, bank_name,
                   account_number, amount
            FROM fee_submission_recipients
            WHERE batch_id IN ({placeholders})
            ORDER BY id
        """, batch_ids)
        for recipient in cur.fetchall():
            recipients_by_batch.setdefault(int(recipient[1]), []).append({
                "id": recipient[0],
                "batch_id": recipient[1],
                "recipient_name": recipient[2],
                "payment_method": recipient[3],
                "bank_name": recipient[4],
                "account_number": recipient[5],
                "amount": float(recipient[6] or 0),
            })
        cur.execute(f"""
            SELECT id, tax_treatment, tax_rate, tax_amount, gross_amount,
                   net_amount, tax_reason
            FROM fee_submission_batches
            WHERE id IN ({placeholders})
        """, batch_ids)
        for batch in cur.fetchall():
            batch_meta[int(batch[0])] = {
                "tax_treatment": batch[1] or "standard",
                "tax_rate": float(batch[2] or 0),
                "tax_amount": float(batch[3] or 0),
                "gross_amount": float(batch[4] or 0),
                "net_amount": float(batch[5] or 0),
                "tax_reason": batch[6] or "",
            }
    for row in data:
        row["recipients"] = recipients_by_batch.get(int(row["batch_id"]), []) if row.get("batch_id") is not None else []
        row.update(batch_meta.get(int(row["batch_id"]), {}) if row.get("batch_id") is not None else {})
    con.close()
    return data


def save_fee_submission(so_no, fee_type, salesman_id, salesman_name, dpp, rate_pct,
                        amount, submitted_by, submitted_name, batch_id=None, batch_no="",
                        customer_no="", customer_name="", customer_po="", transaction_date="",
                        calculation_mode="percentage"):
    now = datetime.now().isoformat(timespec="seconds")
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_fee_submission_table(cur)
    cur.execute("SELECT id, status FROM fee_submissions WHERE so_no = ? AND fee_type = ?", (so_no, fee_type))
    existing = cur.fetchone()
    if existing and existing[1] not in ("rejected", "draft"):
        con.close()
        return False, "Pengajuan sudah pernah dikirim untuk transaksi ini", None
    if existing:
        cur.execute("""
            UPDATE fee_submissions
            SET salesman_id=?, salesman_name=?, dpp=?, rate_pct=?, amount=?, calculation_mode=?,
                status='submitted', submitted_by=?, submitted_name=?, submitted_at=?,
                reviewed_by=NULL, reviewed_at=NULL, review_note='', updated_at=?,
                executed_by=NULL, executed_at=NULL, execution_note='',
                batch_id=?, batch_no=?, customer_no=?, customer_name=?, customer_po=?, transaction_date=?
            WHERE id=?
        """, (salesman_id, salesman_name, dpp, rate_pct, amount, calculation_mode, submitted_by,
              submitted_name, now, now, batch_id, batch_no, customer_no,
              customer_name, customer_po, transaction_date, existing[0]))
        submission_id = existing[0]
    else:
        cur.execute("""
            INSERT INTO fee_submissions
            (so_no, fee_type, salesman_id, salesman_name, dpp, rate_pct, amount, calculation_mode,
             status, submitted_by, submitted_name, submitted_at, updated_at,
             batch_id, batch_no, customer_no, customer_name, customer_po, transaction_date)
             VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'submitted', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (so_no, fee_type, salesman_id, salesman_name, dpp, rate_pct, amount, calculation_mode,
              submitted_by, submitted_name, now, now, batch_id, batch_no,
              customer_no, customer_name, customer_po, transaction_date))
        cur.execute("SELECT id FROM fee_submissions WHERE so_no = ? AND fee_type = ?", (so_no, fee_type))
        submission_id = cur.fetchone()[0]
    con.commit()
    con.close()
    return True, "Pengajuan berhasil dikirim", submission_id


def review_fee_submission(submission_id, action, reviewed_by, note=""):
    status = "management_approved" if action == "approve" else "rejected"
    now = datetime.now().isoformat(timespec="seconds")
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_fee_submission_table(cur)
    cur.execute("SELECT batch_id FROM fee_submissions WHERE id=? AND status='submitted'", (submission_id,))
    source = cur.fetchone()
    if not source:
        con.close()
        return False
    batch_id = source[0]
    target_where = "batch_id=? AND status='submitted'" if batch_id is not None else "id=? AND status='submitted'"
    target_value = batch_id if batch_id is not None else submission_id
    cur.execute("""
        UPDATE fee_submissions
        SET status=?, reviewed_by=?, reviewed_at=?, review_note=?, updated_at=?
        WHERE """ + target_where, (status, reviewed_by, now, note, now, target_value))
    updated = cur.rowcount
    con.commit()
    con.close()
    return updated > 0


def execute_fee_submission(submission_id, executed_by, note=""):
    now = datetime.now().isoformat(timespec="seconds")
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_fee_submission_table(cur)
    cur.execute("SELECT batch_id FROM fee_submissions WHERE id=? AND status='management_approved'", (submission_id,))
    source = cur.fetchone()
    if not source:
        con.close()
        return False
    batch_id = source[0]
    target_where = "batch_id=? AND status='management_approved'" if batch_id is not None else "id=? AND status='management_approved'"
    target_value = batch_id if batch_id is not None else submission_id
    cur.execute("""
        UPDATE fee_submissions
        SET status='executed', executed_by=?, executed_at=?, execution_note=?, updated_at=?
        WHERE """ + target_where, (executed_by, now, note, now, target_value))
    updated = cur.rowcount
    con.commit()
    con.close()
    return updated > 0


def save_fee_submission_recipients(batch_id, recipients):
    now = datetime.now().isoformat(timespec="seconds")
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_fee_submission_table(cur)
    cur.execute("DELETE FROM fee_submission_recipients WHERE batch_id = ?", (batch_id,))
    cur.executemany("""
        INSERT INTO fee_submission_recipients
        (batch_id, recipient_name, payment_method, bank_name, account_number, amount, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, [
        (
            batch_id,
            row["recipient_name"],
            row["payment_method"],
            row.get("bank_name", ""),
            row.get("account_number", ""),
            float(row["amount"]),
            now,
        )
        for row in recipients
    ])
    con.commit()
    con.close()


def delete_fee_submission(submission_id):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_fee_submission_table(cur)
    deletable_statuses = ("submitted", "management_approved", "rejected")
    status_placeholders = ",".join(["?"] * len(deletable_statuses))
    cur.execute("""
        SELECT id, so_no, fee_type, status, batch_id, batch_no
        FROM fee_submissions
        WHERE id = ? AND status IN (""" + status_placeholders + ")",
        (submission_id, *deletable_statuses),
    )
    row = cur.fetchone()
    if not row:
        con.close()
        return None
    deleted = {
        "id": row[0], "so_no": row[1], "fee_type": row[2],
        "status": row[3], "batch_id": row[4], "batch_no": row[5],
    }
    if row[4] is not None:
        cur.execute(
            "SELECT COUNT(*) FROM fee_submissions WHERE batch_id = ? AND status IN (" + status_placeholders + ")",
            (row[4], *deletable_statuses),
        )
        deleted["count"] = int(cur.fetchone()[0] or 0)
        cur.execute(
            "DELETE FROM fee_submissions WHERE batch_id = ? AND status IN (" + status_placeholders + ")",
            (row[4], *deletable_statuses),
        )
        cur.execute("SELECT COUNT(*) FROM fee_submissions WHERE batch_id = ?", (row[4],))
        if int(cur.fetchone()[0] or 0) == 0:
            cur.execute("DELETE FROM fee_submission_recipients WHERE batch_id = ?", (row[4],))
    else:
        deleted["count"] = 1
        cur.execute(
            "DELETE FROM fee_submissions WHERE id = ? AND status IN (" + status_placeholders + ")",
            (submission_id, *deletable_statuses),
        )
    if row[4] is not None:
        cur.execute("SELECT COUNT(*) FROM fee_submissions WHERE batch_id = ?", (row[4],))
        if int(cur.fetchone()[0] or 0) == 0:
            cur.execute("DELETE FROM fee_submission_batches WHERE id = ?", (row[4],))
    con.commit()
    con.close()
    return deleted

AKUTANSI_STAFF_MODULES = [
    "akuntansi",
    "project",
    "fee_submission",
]

BARANG_BARU_EXCLUDED_PREFIXES = (
    "CF-AI-PP",
    "MF-AI-PP",
)

MARKETING_PEMBELIAN_COLUMNS = [
    "no_pembelian",
    "tgl_pembelian",
    "tgl_ekspetasi",
    "no_permintaan",
    "tgl_permintaan",
    "tgl_target_permintaan",
    "so_no",
    "tgl_so",
    "est_kirim_so",
    "nama_pelanggan_so",
    "no_po_customer_so",
    "salesman_so",
    "no_barang_so",
    "deskripsi_barang_so",
    "qty_so",
    "qty_order_so",
    "qty_shipped_so",
    "sisa_kirim_so",
    "stok_tersedia_so",
    "uom_so",
    "no_pengiriman_so",
    "tgl_kirim_so",
    "note_pengiriman",
    "harga_satuan_penjualan",
    "no_pemasok",
    "nama_pemasok",
    "purchaser",
    "deskripsi",
    "no_barang",
    "deskripsi_barang",
    "qty",
    "uom",
    "note_pesanan",
    "no_penerimaan_barang",
    "tgl_penerimaan_barang",
    "disc_pct",
    "diskon",
    "pph",
    "add_cost",
]


def sync_marketing_permissions(cur):
    placeholders = ", ".join(["?"] * len(MARKETING_MODULES))
    cur.execute(
        f"""
        DELETE FROM roles
        WHERE role = 'marketing'
          AND module NOT IN ({placeholders})
        """,
        MARKETING_MODULES,
    )
    cur.executemany(
        "INSERT OR IGNORE INTO roles (role, module) VALUES (?, ?)",
        [("marketing", module) for module in MARKETING_MODULES],
    )
    cur.execute("DELETE FROM role_column_permissions WHERE role = 'marketing' AND module = 'pembelian'")
    cur.executemany(
        "INSERT OR IGNORE INTO role_column_permissions (role, module, column_key) VALUES (?, ?, ?)",
        [("marketing", "pembelian", column_key) for column_key in MARKETING_PEMBELIAN_COLUMNS],
    )


def sync_fee_marketing_permissions(cur):
    placeholders = ", ".join(["?"] * len(FEE_MARKETING_MODULES))
    cur.execute(
        f"DELETE FROM roles WHERE role = ? AND module NOT IN ({placeholders})",
        [FEE_MARKETING_ROLE, *FEE_MARKETING_MODULES],
    )
    cur.executemany(
        "INSERT OR IGNORE INTO roles (role, module) VALUES (?, ?)",
        [(FEE_MARKETING_ROLE, module) for module in FEE_MARKETING_MODULES],
    )
    cur.execute("DELETE FROM role_column_permissions WHERE role = ?", (FEE_MARKETING_ROLE,))


def sync_akutansi_staff_permissions(cur):
    cur.execute("DELETE FROM roles WHERE role = 'akutansi_staff'")
    cur.executemany(
        "INSERT OR IGNORE INTO roles (role, module) VALUES (?, ?)",
        [("akutansi_staff", module) for module in AKUTANSI_STAFF_MODULES],
    )
    cur.execute("DELETE FROM role_column_permissions WHERE role = 'akutansi_staff'")

def ensure_audit_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            name TEXT,
            role TEXT,
            action TEXT NOT NULL,
            module TEXT,
            description TEXT,
            metadata TEXT,
            ip_address TEXT,
            user_agent TEXT,
            created_at TEXT NOT NULL
        )
    """)

def ensure_salesman_targets_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS salesman_monthly_targets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            salesman_id INTEGER NOT NULL,
            salesman_name TEXT NOT NULL,
            month INTEGER NOT NULL,
            amount REAL NOT NULL DEFAULT 0,
            updated_by TEXT,
            updated_at TEXT NOT NULL,
            UNIQUE(year, salesman_id, month)
        )
    """)

def ensure_itemhist_detected_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS itemhist_detected_log (
            itemhistid INTEGER PRIMARY KEY,
            detected_at TEXT NOT NULL
        )
    """)

def ensure_liw_purchase_notes_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS liw_purchase_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            no_permintaan TEXT NOT NULL DEFAULT '',
            so_no TEXT NOT NULL DEFAULT '',
            no_pembelian TEXT NOT NULL DEFAULT '',
            no_barang TEXT NOT NULL DEFAULT '',
            note TEXT NOT NULL DEFAULT '',
            note_pengiriman TEXT NOT NULL DEFAULT '',
            updated_by TEXT,
            updated_at TEXT NOT NULL,
            UNIQUE(no_permintaan, so_no, no_pembelian, no_barang)
        )
    """)
    cur.execute("PRAGMA table_info(liw_purchase_notes)")
    columns = {row[1] for row in cur.fetchall()}
    if "note_pengiriman" not in columns:
        cur.execute("ALTER TABLE liw_purchase_notes ADD COLUMN note_pengiriman TEXT NOT NULL DEFAULT ''")


def ensure_project_manual_realization_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS project_manual_realization (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_no TEXT NOT NULL,
            account_no TEXT NOT NULL,
            amount REAL NOT NULL DEFAULT 0,
            note TEXT NOT NULL DEFAULT '',
            updated_by TEXT,
            updated_at TEXT NOT NULL,
            UNIQUE(project_no, account_no)
        )
    """)


def ensure_project_report_notes_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS project_report_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_no TEXT NOT NULL UNIQUE,
            note TEXT NOT NULL DEFAULT '',
            updated_by TEXT,
            updated_at TEXT NOT NULL
        )
    """)


def ensure_project_remarks_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS project_remarks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_no TEXT NOT NULL UNIQUE,
            remarks TEXT NOT NULL DEFAULT '',
            updated_by TEXT,
            updated_at TEXT NOT NULL
        )
    """)


def ensure_profit_loss_manual_cost_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS profit_loss_manual_cost (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            row_key TEXT NOT NULL UNIQUE,
            cf REAL NOT NULL DEFAULT 0,
            mf REAL NOT NULL DEFAULT 0,
            project_cost REAL NOT NULL DEFAULT 0,
            updated_by TEXT,
            updated_at TEXT NOT NULL
        )
    """)


def ensure_sales_document_checklist_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sales_document_checklist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            so_no TEXT NOT NULL,
            document_key TEXT NOT NULL,
            is_required INTEGER NOT NULL DEFAULT 0,
            is_completed INTEGER NOT NULL DEFAULT 0,
            updated_by TEXT,
            updated_at TEXT NOT NULL,
            validated_by TEXT,
            validated_at TEXT,
            document_label TEXT NOT NULL DEFAULT '',
            department TEXT NOT NULL DEFAULT '',
            is_custom INTEGER NOT NULL DEFAULT 0,
            UNIQUE(so_no, document_key)
        )
    """)
    cur.execute("PRAGMA table_info(sales_document_checklist)")
    columns = {row[1] for row in cur.fetchall()}
    if "document_label" not in columns:
        cur.execute("ALTER TABLE sales_document_checklist ADD COLUMN document_label TEXT NOT NULL DEFAULT ''")
    if "department" not in columns:
        cur.execute("ALTER TABLE sales_document_checklist ADD COLUMN department TEXT NOT NULL DEFAULT ''")
    if "is_custom" not in columns:
        cur.execute("ALTER TABLE sales_document_checklist ADD COLUMN is_custom INTEGER NOT NULL DEFAULT 0")


def ensure_customer_registration_document_checklist_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS customer_registration_document_checklist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_no TEXT NOT NULL,
            document_key TEXT NOT NULL,
            is_required INTEGER NOT NULL DEFAULT 0,
            is_completed INTEGER NOT NULL DEFAULT 0,
            updated_by TEXT,
            updated_at TEXT NOT NULL,
            validated_by TEXT,
            validated_at TEXT,
            document_label TEXT NOT NULL DEFAULT '',
            department TEXT NOT NULL DEFAULT '',
            is_custom INTEGER NOT NULL DEFAULT 0,
            UNIQUE(customer_no, document_key)
        )
    """)
    cur.execute("PRAGMA table_info(customer_registration_document_checklist)")
    columns = {row[1] for row in cur.fetchall()}
    if "document_label" not in columns:
        cur.execute("ALTER TABLE customer_registration_document_checklist ADD COLUMN document_label TEXT NOT NULL DEFAULT ''")
    if "department" not in columns:
        cur.execute("ALTER TABLE customer_registration_document_checklist ADD COLUMN department TEXT NOT NULL DEFAULT ''")
    if "is_custom" not in columns:
        cur.execute("ALTER TABLE customer_registration_document_checklist ADD COLUMN is_custom INTEGER NOT NULL DEFAULT 0")


def ensure_part_number_history_tables(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS customer_part_number (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_no TEXT NOT NULL,
            customer_no TEXT NOT NULL,
            part_number TEXT NOT NULL DEFAULT '',
            updated_by TEXT,
            updated_at TEXT NOT NULL,
            UNIQUE(item_no, customer_no)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS vendor_part_number (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_no TEXT NOT NULL,
            vendor_no TEXT NOT NULL,
            part_number TEXT NOT NULL DEFAULT '',
            updated_by TEXT,
            updated_at TEXT NOT NULL,
            UNIQUE(item_no, vendor_no)
        )
    """)


def ensure_purchase_request_remarks_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS purchase_request_remarks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            row_key TEXT NOT NULL UNIQUE,
            remark TEXT NOT NULL DEFAULT '',
            updated_by TEXT,
            updated_at TEXT NOT NULL
        )
    """)


def ensure_sales_delivery_remarks_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sales_delivery_remarks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            row_key TEXT NOT NULL UNIQUE,
            remark TEXT NOT NULL DEFAULT '',
            updated_by TEXT,
            updated_at TEXT NOT NULL
        )
    """)


def ensure_delivery_time_tracking_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS delivery_time_tracking (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            arinvoice_id INTEGER NOT NULL UNIQUE,
            document_type TEXT NOT NULL DEFAULT '',
            do_remarks TEXT NOT NULL DEFAULT '',
            expedition TEXT NOT NULL DEFAULT '',
            delivery_note TEXT NOT NULL DEFAULT '',
            tracking_number TEXT NOT NULL DEFAULT '',
            etd TEXT NOT NULL DEFAULT '',
            customer_eta TEXT NOT NULL DEFAULT '',
            receive_date TEXT NOT NULL DEFAULT '',
            target_do_return TEXT NOT NULL DEFAULT '',
            do_return_date TEXT NOT NULL DEFAULT '',
            delivery_issue TEXT NOT NULL DEFAULT '',
            updated_by TEXT,
            updated_at TEXT NOT NULL
        )
    """)
    cur.execute("PRAGMA table_info(delivery_time_tracking)")
    columns = {row[1] for row in cur.fetchall()}
    if "target_do_return" not in columns:
        cur.execute(
            "ALTER TABLE delivery_time_tracking "
            "ADD COLUMN target_do_return TEXT NOT NULL DEFAULT ''"
        )
    if "do_return_date" not in columns:
        cur.execute(
            "ALTER TABLE delivery_time_tracking "
            "ADD COLUMN do_return_date TEXT NOT NULL DEFAULT ''"
        )


def ensure_customer_invoice_flow_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS customer_invoice_flow (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            arinvoice_id INTEGER NOT NULL UNIQUE,
            do_approved_date TEXT NOT NULL DEFAULT '',
            invoice_received_date TEXT NOT NULL DEFAULT '',
            updated_by TEXT,
            updated_at TEXT NOT NULL
        )
    """)


def ensure_sales_order_holds_table(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sales_order_holds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            so_no TEXT NOT NULL UNIQUE,
            is_held INTEGER NOT NULL DEFAULT 1,
            hold_note TEXT NOT NULL DEFAULT '',
            updated_by TEXT,
            updated_at TEXT NOT NULL
        )
    """)


def init_db():
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            name TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'viewer'
        )
    """)
    cur.execute("PRAGMA table_info(users)")
    user_columns = {row[1] for row in cur.fetchall()}
    if "salesman_id" not in user_columns:
        cur.execute("ALTER TABLE users ADD COLUMN salesman_id INTEGER")
    if "salesman_name" not in user_columns:
        cur.execute("ALTER TABLE users ADD COLUMN salesman_name TEXT NOT NULL DEFAULT ''")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS roles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL,
            module TEXT NOT NULL,
            UNIQUE(role, module)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS role_column_permissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL,
            module TEXT NOT NULL,
            column_key TEXT NOT NULL,
            UNIQUE(role, module, column_key)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS barang_baru_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_key TEXT NOT NULL DEFAULT 'legacy',
            itemid INTEGER NOT NULL,
            itemno TEXT NOT NULL,
            description TEXT,
            description2 TEXT,
            unit TEXT,
            type TEXT,
            created_by TEXT,
            created_at TEXT NOT NULL,
            UNIQUE(source_key, itemid)
        )
    """)
    cur.execute("PRAGMA table_info(barang_baru_log)")
    barang_baru_columns = {row[1] for row in cur.fetchall()}
    if "source_key" not in barang_baru_columns:
        cur.execute("ALTER TABLE barang_baru_log RENAME TO barang_baru_log_legacy")
        cur.execute("""
            CREATE TABLE barang_baru_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_key TEXT NOT NULL DEFAULT 'legacy',
                itemid INTEGER NOT NULL,
                itemno TEXT NOT NULL,
                description TEXT,
                description2 TEXT,
                unit TEXT,
                type TEXT,
                created_by TEXT,
                created_at TEXT NOT NULL,
                UNIQUE(source_key, itemid)
            )
        """)
        cur.execute("""
            INSERT INTO barang_baru_log
                (id, source_key, itemid, itemno, description, description2,
                 unit, type, created_by, created_at)
            SELECT id, 'legacy', itemid, itemno, description, description2,
                   unit, type, created_by, created_at
            FROM barang_baru_log_legacy
        """)
        cur.execute("DROP TABLE barang_baru_log_legacy")
        barang_baru_columns.add("source_key")
    if "created_by" not in barang_baru_columns:
        cur.execute("ALTER TABLE barang_baru_log ADD COLUMN created_by TEXT")

    ensure_audit_table(cur)
    ensure_salesman_targets_table(cur)
    ensure_itemhist_detected_table(cur)
    ensure_liw_purchase_notes_table(cur)
    ensure_project_manual_realization_table(cur)
    ensure_project_report_notes_table(cur)
    ensure_project_remarks_table(cur)
    ensure_profit_loss_manual_cost_table(cur)
    ensure_sales_document_checklist_table(cur)
    ensure_customer_registration_document_checklist_table(cur)
    ensure_part_number_history_tables(cur)
    ensure_purchase_request_remarks_table(cur)
    ensure_sales_delivery_remarks_table(cur)
    ensure_delivery_time_tracking_table(cur)
    ensure_customer_invoice_flow_table(cur)
    ensure_sales_order_holds_table(cur)
    ensure_fee_submission_table(cur)

    # ── Permission Matrix ──────────────────────────────────────────────────
    # admin     → semua modul
    # inventory → dashboard, persediaan, permintaan, penerimaan, pengiriman, kolaborasi
    # purchasing→ dashboard, pembelian, kolaborasi
    # marketing → dashboard, stock, penjualan tertentu, daftar pembelian terbatas
    # produksi  → dashboard, stock, spk
    # ppc       → dashboard, stock, spk
    roles = [
        ("admin",      "dashboard"), ("admin",      "stock"),
        ("admin",      "barang-baru"), ("admin",    "riwayat"),
        ("admin",      "pembelian"), ("admin",      "penjualan"),
        ("admin",      "users"),     ("admin",      "spk"),
        ("admin",      "akuntansi"), ("admin",      "audit"),
        ("admin",      "project"),   ("admin",      "fee_submission"),

        ("inventory",  "dashboard"), ("inventory",  "stock"),
        ("inventory",  "barang-baru"), ("inventory","riwayat"),
        ("inventory",  "permintaan"), ("inventory",  "penerimaan"),
        ("inventory",  "penjualan_do"), ("inventory", "waktu_pengiriman"),
        ("inventory",  "kolaborasi"),

        ("purchasing", "dashboard"), ("purchasing", "pembelian"),
        ("purchasing", "kolaborasi"),

        ("marketing",  "dashboard"), ("marketing",  "stock"),
        ("marketing",  "penjualan"), ("marketing",  "pembelian"),
        ("marketing",  "penjualan_so"), ("marketing",  "penjualan_do"),
        ("marketing",  "customer"), ("marketing", "customer_registration_documents"),
        ("marketing",  "salesman"),

        ("produksi",   "dashboard"), ("produksi",   "stock"),
        ("produksi",   "spk"),

        ("ppc",        "dashboard"), ("ppc",        "stock"),
        ("ppc",        "spk"),

        *[("akuntansi", module) for module in ACCOUNTING_ROLE_MODULES],
    ]

    # INSERT OR IGNORE = idempotent, aman dijalankan berulang kali
    cur.executemany("INSERT OR IGNORE INTO roles (role, module) VALUES (?, ?)", roles)
    sync_marketing_permissions(cur)
    sync_fee_marketing_permissions(cur)
    sync_akutansi_staff_permissions(cur)

    cur.execute("SELECT COUNT(*) FROM users WHERE username = 'admin'")
    if cur.fetchone()[0] == 0:
        hashed = bcrypt.hashpw("admin123".encode(), bcrypt.gensalt()).decode()
        cur.execute(
            "INSERT INTO users (username, password, name, role) VALUES (?, ?, ?, ?)",
            ("admin", hashed, "Administrator", "admin")
        )

    con.commit()
    con.close()
    print("Database user siap!")


def get_user(username):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT id, username, password, name, role, salesman_id, salesman_name FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    con.close()
    if row:
        return {"id": row[0], "username": row[1], "password": row[2], "name": row[3], "role": row[4], "salesman_id": row[5], "salesman_name": row[6] or ""}
    return None

def get_user_permissions(role):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    if role == "marketing":
        sync_marketing_permissions(cur)
        con.commit()
    elif role == FEE_MARKETING_ROLE:
        sync_fee_marketing_permissions(cur)
        con.commit()
    elif role == "akutansi_staff":
        sync_akutansi_staff_permissions(cur)
        con.commit()
    cur.execute("SELECT module FROM roles WHERE role = ?", (role,))
    rows = cur.fetchall()
    con.close()
    return [r[0] for r in rows]

def get_all_users():
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT id, username, name, role, salesman_id, salesman_name FROM users ORDER BY id")
    rows = cur.fetchall()
    con.close()
    return [{"id": r[0], "username": r[1], "name": r[2], "role": r[3], "salesman_id": r[4], "salesman_name": r[5] or ""} for r in rows]

def get_user_by_id(user_id):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT id, username, name, role, salesman_id, salesman_name FROM users WHERE id = ?", (user_id,))
    row = cur.fetchone()
    con.close()
    if row:
        return {"id": row[0], "username": row[1], "name": row[2], "role": row[3], "salesman_id": row[4], "salesman_name": row[5] or ""}
    return None

def get_all_roles():
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT DISTINCT role FROM roles ORDER BY role")
    all_roles = [r[0] for r in cur.fetchall()]
    result = {}
    for role in all_roles:
        cur.execute("SELECT module FROM roles WHERE role = ? ORDER BY module", (role,))
        result[role] = [r[0] for r in cur.fetchall()]
    con.close()
    return result

def get_all_column_permissions():
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("""
        SELECT role, module, column_key
        FROM role_column_permissions
        ORDER BY role, module, column_key
    """)
    result = {}
    for role, module, column_key in cur.fetchall():
        result.setdefault(role, {}).setdefault(module, []).append(column_key)
    con.close()
    return result

def get_user_column_permissions(role):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("""
        SELECT module, column_key
        FROM role_column_permissions
        WHERE role = ?
        ORDER BY module, column_key
    """, (role,))
    result = {}
    for module, column_key in cur.fetchall():
        result.setdefault(module, []).append(column_key)
    con.close()
    return result

def upsert_role(role, modules, column_permissions=None):
    role = (role or "").strip().lower()
    clean_modules = sorted({(m or "").strip() for m in modules or [] if (m or "").strip()})
    if not role:
        return False, "Nama role wajib diisi"
    if role == "akutansi_staff":
        clean_modules = sorted(AKUTANSI_STAFF_MODULES)
        column_permissions = {}

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    try:
        cur.execute("DELETE FROM roles WHERE role = ?", (role,))
        cur.executemany(
            "INSERT OR IGNORE INTO roles (role, module) VALUES (?, ?)",
            [(role, module) for module in clean_modules]
        )
        if column_permissions is not None:
            cur.execute("DELETE FROM role_column_permissions WHERE role = ?", (role,))
            rows = []
            for module, columns in (column_permissions or {}).items():
                if module not in clean_modules:
                    continue
                for column_key in columns or []:
                    column_key = (column_key or "").strip()
                    if column_key:
                        rows.append((role, module, column_key))
            cur.executemany(
                "INSERT OR IGNORE INTO role_column_permissions (role, module, column_key) VALUES (?, ?, ?)",
                rows
            )
        con.commit()
        return True, "Role berhasil disimpan"
    finally:
        con.close()

def delete_role(role):
    role = (role or "").strip().lower()
    if role == "admin":
        return False, "Role admin tidak dapat dihapus"

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    try:
        cur.execute("SELECT COUNT(*) FROM users WHERE role = ?", (role,))
        if int(cur.fetchone()[0] or 0) > 0:
            return False, "Role masih dipakai user"

        cur.execute("DELETE FROM roles WHERE role = ?", (role,))
        cur.execute("DELETE FROM role_column_permissions WHERE role = ?", (role,))
        deleted = cur.rowcount
        con.commit()
        return deleted > 0, "Role berhasil dihapus" if deleted else "Role tidak ditemukan"
    finally:
        con.close()

def create_user(username, password, name, role, salesman_id=None, salesman_name=""):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    try:
        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        cur.execute(
            "INSERT INTO users (username, password, name, role, salesman_id, salesman_name) VALUES (?, ?, ?, ?, ?, ?)",
            (username, hashed, name, role, salesman_id, salesman_name or "")
        )
        con.commit()
        return True, "User berhasil dibuat"
    except sqlite3.IntegrityError:
        return False, "Username sudah dipakai"
    finally:
        con.close()


def update_user_salesman(user_id, salesman_id=None, salesman_name=""):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute(
        "UPDATE users SET salesman_id = ?, salesman_name = ? WHERE id = ?",
        (salesman_id, salesman_name or "", user_id),
    )
    updated = cur.rowcount
    con.commit()
    con.close()
    return updated > 0

def update_user_password(user_id, password):
    if not password or len(password) < 6:
        return False, "Password minimal 6 karakter"

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    try:
        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        cur.execute("UPDATE users SET password = ? WHERE id = ?", (hashed, user_id))
        updated = cur.rowcount
        con.commit()
        return updated > 0, "Password berhasil diganti" if updated else "User tidak ditemukan"
    finally:
        con.close()

def delete_user(user_id):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("DELETE FROM users WHERE id = ? AND username != 'admin'", (user_id,))
    deleted = cur.rowcount
    con.commit()
    con.close()
    return deleted > 0

def log_activity(username=None, name=None, role=None, action="", module=None,
                 description=None, metadata=None, ip_address=None, user_agent=None):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    try:
      ensure_audit_table(cur)
      cur.execute("""
          INSERT INTO audit_logs
          (username, name, role, action, module, description, metadata, ip_address, user_agent, created_at)
          VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
      """, (
          username, name, role, action, module, description,
          json.dumps(metadata or {}, ensure_ascii=False),
          ip_address, user_agent, datetime.now().strftime("%Y-%m-%d %H:%M:%S")
      ))
      con.commit()
    except Exception as e:
      print(f"Error log_activity: {e}")
    finally:
      con.close()

def get_audit_logs(search="", action="", module="", date_from=None, date_to=None, limit=100, offset=0):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_audit_table(cur)
    conditions = ["1=1"]
    params = []

    if search:
        conditions.append("""(
            LOWER(username) LIKE LOWER(?)
            OR LOWER(name) LIKE LOWER(?)
            OR LOWER(description) LIKE LOWER(?)
        )""")
        term = f"%{search}%"
        params += [term, term, term]
    if action:
        conditions.append("action = ?")
        params.append(action)
    if module:
        conditions.append("module = ?")
        params.append(module)
    if date_from:
        conditions.append("created_at >= ?")
        params.append(date_from)
    if date_to:
        conditions.append("created_at <= ?")
        params.append(date_to + " 23:59:59")

    where = " AND ".join(conditions)
    cur.execute(f"SELECT COUNT(*) FROM audit_logs WHERE {where}", params)
    total = int(cur.fetchone()[0] or 0)
    cur.execute(f"""
        SELECT id, username, name, role, action, module, description, metadata,
               ip_address, user_agent, created_at
        FROM audit_logs
        WHERE {where}
        ORDER BY created_at DESC, id DESC
        LIMIT ? OFFSET ?
    """, params + [limit, offset])
    rows = cur.fetchall()
    con.close()
    return {
        "total": total,
        "data": [{
            "id": r[0],
            "username": r[1],
            "name": r[2],
            "role": r[3],
            "action": r[4],
            "module": r[5],
            "description": r[6],
            "metadata": json.loads(r[7] or "{}"),
            "ip_address": r[8],
            "user_agent": r[9],
            "created_at": r[10],
        } for r in rows]
    }

def get_liw_purchase_notes(keys):
    if not keys:
        return {}
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_liw_purchase_notes_table(cur)
    result = {}
    try:
        for key in keys:
            no_permintaan, so_no, no_pembelian, no_barang = key
            cur.execute("""
                SELECT note, note_pengiriman
                FROM liw_purchase_notes
                WHERE no_permintaan = ?
                  AND so_no = ?
                  AND no_pembelian = ?
                  AND no_barang = ?
            """, (no_permintaan, so_no, no_pembelian, no_barang))
            row = cur.fetchone()
            if row:
                result[key] = {"note_pesanan": row[0] or "", "note_pengiriman": row[1] or ""}
        return result
    finally:
        con.close()

def save_liw_purchase_note(no_permintaan, so_no, no_pembelian, no_barang, note, updated_by=None):
    values = (
        (no_permintaan or "").strip(),
        (so_no or "").strip(),
        (no_pembelian or "").strip(),
        (no_barang or "").strip(),
        (note or "").strip(),
        updated_by,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_liw_purchase_notes_table(cur)
    try:
        cur.execute("""
            INSERT INTO liw_purchase_notes
            (no_permintaan, so_no, no_pembelian, no_barang, note, updated_by, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(no_permintaan, so_no, no_pembelian, no_barang)
            DO UPDATE SET
              note = excluded.note,
              updated_by = excluded.updated_by,
              updated_at = excluded.updated_at
        """, values)
        con.commit()
        return True
    finally:
        con.close()

def save_liw_delivery_note(no_permintaan, so_no, no_pembelian, no_barang, note_pengiriman, updated_by=None):
    values = (
        (no_permintaan or "").strip(),
        (so_no or "").strip(),
        (no_pembelian or "").strip(),
        (no_barang or "").strip(),
        (note_pengiriman or "").strip(),
        updated_by,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_liw_purchase_notes_table(cur)
    try:
        cur.execute("""
            INSERT INTO liw_purchase_notes
            (no_permintaan, so_no, no_pembelian, no_barang, note_pengiriman, updated_by, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(no_permintaan, so_no, no_pembelian, no_barang)
            DO UPDATE SET
              note_pengiriman = excluded.note_pengiriman,
              updated_by = excluded.updated_by,
              updated_at = excluded.updated_at
        """, values)
        con.commit()
        return True
    finally:
        con.close()

def verify_password(plain, hashed):
    return bcrypt.checkpw(plain.encode(), hashed.encode())


# ─── BARANG BARU LOG ─────────────────────────────────────────────────────────

def get_salesman_targets(year):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_salesman_targets_table(cur)
    cur.execute("""
        SELECT salesman_id, salesman_name, month, amount
        FROM salesman_monthly_targets
        WHERE year = ?
        ORDER BY salesman_name, month
    """, (int(year),))
    result = {}
    for salesman_id, salesman_name, month, amount in cur.fetchall():
        item = result.setdefault(int(salesman_id), {
            "salesman_id": int(salesman_id),
            "salesman_name": salesman_name,
            "targets": {},
        })
        item["targets"][int(month)] = float(amount or 0)
    con.close()
    return result

def save_salesman_targets(year, rows, updated_by=None):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_salesman_targets_table(cur)
    now = datetime.now().isoformat(timespec="seconds")
    payload = []
    for row in rows or []:
        salesman_id = int(row.get("salesman_id") or 0)
        salesman_name = (row.get("salesman_name") or "").strip()
        targets = row.get("targets") or {}
        if not salesman_id or not salesman_name:
            continue
        for month in range(1, 13):
            amount = float(targets.get(str(month), targets.get(month, 0)) or 0)
            payload.append((int(year), salesman_id, salesman_name, month, amount, updated_by, now))

    cur.executemany("""
        INSERT INTO salesman_monthly_targets
            (year, salesman_id, salesman_name, month, amount, updated_by, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(year, salesman_id, month) DO UPDATE SET
            salesman_name = excluded.salesman_name,
            amount = excluded.amount,
            updated_by = excluded.updated_by,
            updated_at = excluded.updated_at
    """, payload)
    con.commit()
    con.close()
    return len(payload)

def is_excluded_barang_baru(itemno):
    normalized = str(itemno or "").strip().upper()
    return normalized.startswith(BARANG_BARU_EXCLUDED_PREFIXES)


def save_barang_baru(item):
    if is_excluded_barang_baru(item.get("itemno")):
        return False
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    try:
        cur.execute("""
            INSERT OR IGNORE INTO barang_baru_log
            (source_key, itemid, itemno, description, description2, unit, type, created_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            item.get("source_key", "legacy"), item["itemid"], item["itemno"], item["description"],
            item["description2"], item["unit"], item.get("type", ""),
            item.get("created_by", ""), item["created_at"]
        ))
        if item.get("created_by"):
            cur.execute("""
                UPDATE barang_baru_log
                SET created_by = ?
                WHERE source_key = ? AND itemid = ?
                  AND (created_by IS NULL OR TRIM(created_by) = '')
            """, (item.get("created_by", ""), item.get("source_key", "legacy"), item["itemid"]))
        con.commit()
        return True
    except Exception as e:
        print(f"Error save_barang_baru: {e}")
    finally:
        con.close()

def get_barang_baru_log(date_from=None, date_to=None):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    conditions = ["UPPER(TRIM(itemno)) NOT LIKE ?" for _ in BARANG_BARU_EXCLUDED_PREFIXES]
    params = [f"{prefix}%" for prefix in BARANG_BARU_EXCLUDED_PREFIXES]
    if date_from:
        conditions.append("created_at >= ?")
        params.append(date_from)
    if date_to:
        conditions.append("created_at <= ?")
        params.append(date_to + " 23:59:59")
    where = " AND ".join(conditions)
    cur.execute(f"""
        SELECT id, source_key, itemid, itemno, description, description2, unit, type, created_by, created_at
        FROM barang_baru_log WHERE {where} ORDER BY created_at DESC
    """, params)
    rows = cur.fetchall()
    con.close()
    return [{
        "log_id": r[0], "source_key": r[1], "itemid": r[2], "itemno": r[3], "description": r[4],
        "description2": r[5], "unit": r[6], "type": r[7],
        "created_by": r[8], "created_at": r[9]
    } for r in rows]

def get_max_logged_itemid(source_key=None):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    if source_key:
        cur.execute("SELECT MAX(itemid) FROM barang_baru_log WHERE source_key = ?", (source_key,))
    else:
        cur.execute("SELECT MAX(itemid) FROM barang_baru_log")
    row = cur.fetchone()
    con.close()
    return int(row[0] or 0)


def get_logged_itemnos():
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("SELECT DISTINCT itemno FROM barang_baru_log WHERE TRIM(itemno) <> ''")
    result = [str(row[0]).strip() for row in cur.fetchall()]
    con.close()
    return result


def get_max_logged_itemhistid():
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_itemhist_detected_table(cur)
    cur.execute("SELECT MAX(itemhistid) FROM itemhist_detected_log")
    row = cur.fetchone()
    con.close()
    return int(row[0] or 0)


def save_itemhist_detected_ids(itemhistids, detected_at=None, force_update=False):
    ids = [int(itemhistid or 0) for itemhistid in (itemhistids or []) if int(itemhistid or 0) > 0]
    if not ids:
        return 0
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_itemhist_detected_table(cur)
    now = detected_at or datetime.now().isoformat(timespec="seconds")
    if force_update:
        cur.executemany("""
            INSERT INTO itemhist_detected_log (itemhistid, detected_at)
            VALUES (?, ?)
            ON CONFLICT(itemhistid) DO UPDATE SET detected_at = excluded.detected_at
        """, [(itemhistid, now) for itemhistid in ids])
    else:
        cur.executemany(
            "INSERT OR IGNORE INTO itemhist_detected_log (itemhistid, detected_at) VALUES (?, ?)",
            [(itemhistid, now) for itemhistid in ids],
        )
    saved = cur.rowcount
    con.commit()
    con.close()
    return saved


def get_itemhist_detected_ids(date_from=None, date_to=None):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_itemhist_detected_table(cur)
    conditions = ["1=1"]
    params = []
    if date_from:
        conditions.append("SUBSTR(detected_at, 1, 10) >= ?")
        params.append(date_from)
    if date_to:
        conditions.append("SUBSTR(detected_at, 1, 10) <= ?")
        params.append(date_to)
    cur.execute(f"""
        SELECT itemhistid
        FROM itemhist_detected_log
        WHERE {" AND ".join(conditions)}
        ORDER BY itemhistid DESC
    """, params)
    ids = [int(row[0]) for row in cur.fetchall()]
    con.close()
    return ids


def get_project_manual_realizations(project_no):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_project_manual_realization_table(cur)
    cur.execute("""
        SELECT project_no, account_no, amount, note, updated_by, updated_at
        FROM project_manual_realization
        WHERE UPPER(TRIM(project_no)) = UPPER(TRIM(?))
        ORDER BY account_no
    """, (project_no or "",))
    rows = cur.fetchall()
    con.close()
    return {
        str(row[1] or "").strip(): {
            "project_no": row[0],
            "account_no": row[1],
            "amount": float(row[2] or 0),
            "note": row[3] or "",
            "updated_by": row[4] or "",
            "updated_at": row[5] or "",
        }
        for row in rows
    }


def get_project_manual_realizations_for_projects(project_nos):
    normalized_project_nos = sorted({
        str(project_no or "").strip().upper()
        for project_no in project_nos
        if str(project_no or "").strip()
    })
    if not normalized_project_nos:
        return {}

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_project_manual_realization_table(cur)
    results = {}
    for index in range(0, len(normalized_project_nos), 900):
        chunk = normalized_project_nos[index:index + 900]
        placeholders = ", ".join(["?"] * len(chunk))
        cur.execute(f"""
            SELECT project_no, account_no, amount, note, updated_by, updated_at
            FROM project_manual_realization
            WHERE UPPER(TRIM(project_no)) IN ({placeholders})
            ORDER BY project_no, account_no
        """, chunk)
        for row in cur.fetchall():
            project_key = str(row[0] or "").strip().upper()
            account_key = str(row[1] or "").strip()
            results.setdefault(project_key, {})[account_key] = {
                "project_no": row[0],
                "account_no": row[1],
                "amount": float(row[2] or 0),
                "note": row[3] or "",
                "updated_by": row[4] or "",
                "updated_at": row[5] or "",
            }
    con.close()
    return results


def save_project_manual_realization(project_no, account_no, amount, note="", updated_by=None):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_project_manual_realization_table(cur)
    now = datetime.now().isoformat(timespec="seconds")
    cur.execute("""
        INSERT INTO project_manual_realization
            (project_no, account_no, amount, note, updated_by, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(project_no, account_no) DO UPDATE SET
            amount = excluded.amount,
            note = excluded.note,
            updated_by = excluded.updated_by,
            updated_at = excluded.updated_at
    """, (
        (project_no or "").strip(),
        (account_no or "").strip(),
        float(amount or 0),
        note or "",
        updated_by,
        now,
    ))
    con.commit()
    con.close()
    return {
        "project_no": (project_no or "").strip(),
        "account_no": (account_no or "").strip(),
        "amount": float(amount or 0),
        "note": note or "",
        "updated_by": updated_by or "",
        "updated_at": now,
    }


def get_project_remarks_for_projects(project_nos):
    normalized_project_nos = sorted({
        str(project_no or "").strip().upper()
        for project_no in project_nos
        if str(project_no or "").strip()
    })
    if not normalized_project_nos:
        return {}

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_project_remarks_table(cur)
    result = {}
    for index in range(0, len(normalized_project_nos), 900):
        chunk = normalized_project_nos[index:index + 900]
        placeholders = ", ".join(["?"] * len(chunk))
        cur.execute(f"""
            SELECT project_no, remarks, updated_by, updated_at
            FROM project_remarks
            WHERE UPPER(TRIM(project_no)) IN ({placeholders})
        """, chunk)
        for row in cur.fetchall():
            key = str(row[0] or "").strip().upper()
            result[key] = {
                "project_no": row[0] or "",
                "remarks": row[1] or "",
                "updated_by": row[2] or "",
                "updated_at": row[3] or "",
            }
    con.close()
    return result


def save_project_remark(project_no, remarks="", updated_by=None):
    normalized_project_no = str(project_no or "").strip()
    normalized_remarks = str(remarks or "").strip()
    now = datetime.now().isoformat(timespec="seconds")
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_project_remarks_table(cur)
    cur.execute("""
        INSERT INTO project_remarks (project_no, remarks, updated_by, updated_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(project_no) DO UPDATE SET
            remarks = excluded.remarks,
            updated_by = excluded.updated_by,
            updated_at = excluded.updated_at
    """, (normalized_project_no, normalized_remarks, updated_by, now))
    con.commit()
    con.close()
    return {
        "project_no": normalized_project_no,
        "remarks": normalized_remarks,
        "updated_by": updated_by or "",
        "updated_at": now,
    }


def get_profit_loss_manual_costs(row_keys):
    normalized_keys = sorted({
        str(row_key or "").strip()
        for row_key in row_keys
        if str(row_key or "").strip()
    })
    if not normalized_keys:
        return {}

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_profit_loss_manual_cost_table(cur)
    result = {}
    for index in range(0, len(normalized_keys), 900):
        chunk = normalized_keys[index:index + 900]
        placeholders = ", ".join(["?"] * len(chunk))
        cur.execute(f"""
            SELECT row_key, cf, mf, project_cost, updated_by, updated_at
            FROM profit_loss_manual_cost
            WHERE row_key IN ({placeholders})
        """, chunk)
        for row in cur.fetchall():
            result[row[0]] = {
                "cf": float(row[1] or 0),
                "mf": float(row[2] or 0),
                "biaya_project": float(row[3] or 0),
                "updated_by": row[4] or "",
                "updated_at": row[5] or "",
            }
    con.close()
    return result


def save_profit_loss_manual_cost(row_key, cf=0, mf=0, project_cost=0, updated_by=None):
    normalized_key = str(row_key or "").strip()
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_profit_loss_manual_cost_table(cur)
    now = datetime.now().isoformat(timespec="seconds")
    cur.execute("""
        INSERT INTO profit_loss_manual_cost
            (row_key, cf, mf, project_cost, updated_by, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(row_key) DO UPDATE SET
            cf = excluded.cf,
            mf = excluded.mf,
            project_cost = excluded.project_cost,
            updated_by = excluded.updated_by,
            updated_at = excluded.updated_at
    """, (
        normalized_key,
        float(cf or 0),
        float(mf or 0),
        float(project_cost or 0),
        updated_by,
        now,
    ))
    con.commit()
    con.close()
    return {
        "row_key": normalized_key,
        "cf": float(cf or 0),
        "mf": float(mf or 0),
        "biaya_project": float(project_cost or 0),
        "updated_by": updated_by or "",
        "updated_at": now,
    }


def get_sales_document_checklists(so_numbers):
    normalized = sorted({
        str(so_no or "").strip()
        for so_no in so_numbers
        if str(so_no or "").strip()
    })
    if not normalized:
        return {}

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_sales_document_checklist_table(cur)
    result = {}
    for index in range(0, len(normalized), 900):
        chunk = normalized[index:index + 900]
        placeholders = ", ".join(["?"] * len(chunk))
        cur.execute(f"""
            SELECT so_no, document_key, is_required, is_completed,
                   updated_by, updated_at, validated_by, validated_at,
                   document_label, department, is_custom
            FROM sales_document_checklist
            WHERE so_no IN ({placeholders})
        """, chunk)
        for row in cur.fetchall():
            result.setdefault(row[0], {})[row[1]] = {
                "required": bool(row[2]),
                "completed": bool(row[3]),
                "updated_by": row[4] or "",
                "updated_at": row[5] or "",
                "validated_by": row[6] or "",
                "validated_at": row[7] or "",
                "label": row[8] or "",
                "department": row[9] or "",
                "is_custom": bool(row[10]),
            }
    con.close()
    return result


def save_sales_document_checklist(
    so_no,
    document_key,
    is_required,
    is_completed,
    updated_by=None,
    document_label="",
    department="",
    is_custom=False,
):
    normalized_so = str(so_no or "").strip()
    normalized_key = str(document_key or "").strip().lower()
    required = bool(is_required)
    completed = bool(is_completed)
    now = datetime.now().isoformat(timespec="seconds")

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_sales_document_checklist_table(cur)
    cur.execute("""
        INSERT INTO sales_document_checklist (
            so_no, document_key, is_required, is_completed,
            updated_by, updated_at, validated_by, validated_at,
            document_label, department, is_custom
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(so_no, document_key) DO UPDATE SET
            is_required = excluded.is_required,
            is_completed = excluded.is_completed,
            updated_by = excluded.updated_by,
            updated_at = excluded.updated_at,
            validated_by = excluded.validated_by,
            validated_at = excluded.validated_at,
            document_label = CASE
                WHEN excluded.document_label <> '' THEN excluded.document_label
                ELSE sales_document_checklist.document_label
            END,
            department = CASE
                WHEN excluded.department <> '' THEN excluded.department
                ELSE sales_document_checklist.department
            END,
            is_custom = CASE
                WHEN excluded.is_custom = 1 THEN 1
                ELSE sales_document_checklist.is_custom
            END
    """, (
        normalized_so,
        normalized_key,
        int(required),
        int(completed),
        updated_by,
        now,
        updated_by if completed else None,
        now if completed else None,
        str(document_label or "").strip(),
        str(department or "").strip().upper(),
        int(bool(is_custom)),
    ))
    con.commit()
    con.close()
    return {
        "so_no": normalized_so,
        "document_key": normalized_key,
        "required": required,
        "completed": completed,
        "updated_by": updated_by or "",
        "updated_at": now,
        "validated_by": updated_by or "" if completed else "",
        "validated_at": now if completed else "",
        "label": str(document_label or "").strip(),
        "department": str(department or "").strip().upper(),
        "is_custom": bool(is_custom),
    }


def delete_sales_custom_document(so_no, document_key):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_sales_document_checklist_table(cur)
    cur.execute("""
        DELETE FROM sales_document_checklist
        WHERE so_no = ? AND document_key = ? AND is_custom = 1
    """, (
        str(so_no or "").strip(),
        str(document_key or "").strip().lower(),
    ))
    deleted = cur.rowcount > 0
    con.commit()
    con.close()
    return deleted


def get_customer_registration_document_checklists(customer_numbers):
    normalized = sorted({
        str(customer_no or "").strip()
        for customer_no in customer_numbers
        if str(customer_no or "").strip()
    })
    if not normalized:
        return {}

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_customer_registration_document_checklist_table(cur)
    result = {}
    for index in range(0, len(normalized), 900):
        chunk = normalized[index:index + 900]
        placeholders = ", ".join(["?"] * len(chunk))
        cur.execute(f"""
            SELECT customer_no, document_key, is_required, is_completed,
                   updated_by, updated_at, validated_by, validated_at,
                   document_label, department, is_custom
            FROM customer_registration_document_checklist
            WHERE customer_no IN ({placeholders})
        """, chunk)
        for row in cur.fetchall():
            result.setdefault(row[0], {})[row[1]] = {
                "required": bool(row[2]),
                "completed": bool(row[3]),
                "updated_by": row[4] or "",
                "updated_at": row[5] or "",
                "validated_by": row[6] or "",
                "validated_at": row[7] or "",
                "label": row[8] or "",
                "department": row[9] or "",
                "is_custom": bool(row[10]),
            }
    con.close()
    return result


def get_sales_order_holds(so_numbers=None, held_only=False):
    normalized = sorted({str(value or "").strip() for value in (so_numbers or []) if str(value or "").strip()})
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_sales_order_holds_table(cur)
    con.commit()
    conditions, params = [], []
    if held_only:
        conditions.append("is_held = 1")
    if so_numbers is not None:
        if not normalized:
            con.close()
            return {}
        placeholders = ", ".join(["?"] * len(normalized))
        conditions.append(f"so_no IN ({placeholders})")
        params.extend(normalized)
    where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    cur.execute(f"SELECT so_no, is_held, hold_note, updated_by, updated_at FROM sales_order_holds {where_sql}", params)
    result = {str(row[0] or "").strip(): {
        "is_held": bool(row[1]), "hold_note": row[2] or "",
        "hold_updated_by": row[3] or "", "hold_updated_at": row[4] or "",
    } for row in cur.fetchall()}
    con.close()
    return result


def save_sales_order_hold(so_no, is_held, hold_note="", updated_by=None):
    normalized_so = str(so_no or "").strip()
    note = str(hold_note or "").strip()
    if not normalized_so:
        raise ValueError("Nomor SO wajib diisi")
    if is_held and not note:
        raise ValueError("Catatan alasan hold wajib diisi")
    now = datetime.now().isoformat(timespec="seconds")
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_sales_order_holds_table(cur)
    cur.execute("""
        INSERT INTO sales_order_holds (so_no, is_held, hold_note, updated_by, updated_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(so_no) DO UPDATE SET
            is_held = excluded.is_held, hold_note = excluded.hold_note,
            updated_by = excluded.updated_by, updated_at = excluded.updated_at
    """, [normalized_so, 1 if is_held else 0, note, updated_by, now])
    con.commit()
    con.close()
    return {"so_no": normalized_so, "is_held": bool(is_held), "hold_note": note,
            "hold_updated_by": updated_by or "", "hold_updated_at": now}


def save_customer_registration_document_checklist(
    customer_no,
    document_key,
    is_required,
    is_completed,
    updated_by=None,
    document_label="",
    department="",
    is_custom=False,
):
    normalized_customer = str(customer_no or "").strip()
    normalized_key = str(document_key or "").strip().lower()
    required = bool(is_required)
    completed = bool(is_completed)
    now = datetime.now().isoformat(timespec="seconds")

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_customer_registration_document_checklist_table(cur)
    cur.execute("""
        INSERT INTO customer_registration_document_checklist (
            customer_no, document_key, is_required, is_completed,
            updated_by, updated_at, validated_by, validated_at,
            document_label, department, is_custom
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(customer_no, document_key) DO UPDATE SET
            is_required = excluded.is_required,
            is_completed = excluded.is_completed,
            updated_by = excluded.updated_by,
            updated_at = excluded.updated_at,
            validated_by = excluded.validated_by,
            validated_at = excluded.validated_at,
            document_label = CASE
                WHEN excluded.document_label <> '' THEN excluded.document_label
                ELSE customer_registration_document_checklist.document_label
            END,
            department = CASE
                WHEN excluded.department <> '' THEN excluded.department
                ELSE customer_registration_document_checklist.department
            END,
            is_custom = CASE
                WHEN excluded.is_custom = 1 THEN 1
                ELSE customer_registration_document_checklist.is_custom
            END
    """, (
        normalized_customer,
        normalized_key,
        int(required),
        int(completed),
        updated_by,
        now,
        updated_by if completed else None,
        now if completed else None,
        str(document_label or "").strip(),
        str(department or "").strip().upper(),
        int(bool(is_custom)),
    ))
    con.commit()
    con.close()
    return {
        "customer_no": normalized_customer,
        "document_key": normalized_key,
        "required": required,
        "completed": completed,
        "updated_by": updated_by or "",
        "updated_at": now,
        "validated_by": updated_by or "" if completed else "",
        "validated_at": now if completed else "",
        "label": str(document_label or "").strip(),
        "department": str(department or "").strip().upper(),
        "is_custom": bool(is_custom),
    }


def delete_customer_registration_custom_document(customer_no, document_key):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_customer_registration_document_checklist_table(cur)
    cur.execute("""
        DELETE FROM customer_registration_document_checklist
        WHERE customer_no = ? AND document_key = ? AND is_custom = 1
    """, (
        str(customer_no or "").strip(),
        str(document_key or "").strip().lower(),
    ))
    deleted = cur.rowcount > 0
    con.commit()
    con.close()
    return deleted


def get_customer_part_numbers(keys):
    normalized = sorted({
        (str(item_no or "").strip(), str(customer_no or "").strip())
        for item_no, customer_no in keys
        if str(item_no or "").strip() and str(customer_no or "").strip()
    })
    if not normalized:
        return {}
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_part_number_history_tables(cur)
    result = {}
    for item_no, customer_no in normalized:
        cur.execute("""
            SELECT part_number, updated_by, updated_at
            FROM customer_part_number
            WHERE item_no = ? AND customer_no = ?
        """, (item_no, customer_no))
        row = cur.fetchone()
        if row:
            result[(item_no, customer_no)] = {
                "part_number": row[0] or "",
                "updated_by": row[1] or "",
                "updated_at": row[2] or "",
            }
    con.close()
    return result


def get_vendor_part_numbers(keys):
    normalized = sorted({
        (str(item_no or "").strip(), str(vendor_no or "").strip())
        for item_no, vendor_no in keys
        if str(item_no or "").strip() and str(vendor_no or "").strip()
    })
    if not normalized:
        return {}
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_part_number_history_tables(cur)
    result = {}
    for item_no, vendor_no in normalized:
        cur.execute("""
            SELECT part_number, updated_by, updated_at
            FROM vendor_part_number
            WHERE item_no = ? AND vendor_no = ?
        """, (item_no, vendor_no))
        row = cur.fetchone()
        if row:
            result[(item_no, vendor_no)] = {
                "part_number": row[0] or "",
                "updated_by": row[1] or "",
                "updated_at": row[2] or "",
            }
    con.close()
    return result


def save_part_number(kind, item_no, party_no, part_number, updated_by=None):
    if kind not in ("customer", "vendor"):
        raise ValueError("Jenis part number tidak valid")
    table = "customer_part_number" if kind == "customer" else "vendor_part_number"
    party_column = "customer_no" if kind == "customer" else "vendor_no"
    normalized_item = str(item_no or "").strip()
    normalized_party = str(party_no or "").strip()
    normalized_part = str(part_number or "").strip()
    now = datetime.now().isoformat(timespec="seconds")
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_part_number_history_tables(cur)
    cur.execute(f"""
        INSERT INTO {table} (item_no, {party_column}, part_number, updated_by, updated_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(item_no, {party_column}) DO UPDATE SET
            part_number = excluded.part_number,
            updated_by = excluded.updated_by,
            updated_at = excluded.updated_at
    """, (normalized_item, normalized_party, normalized_part, updated_by, now))
    con.commit()
    con.close()
    return {
        "kind": kind,
        "item_no": normalized_item,
        "party_no": normalized_party,
        "part_number": normalized_part,
        "updated_by": updated_by or "",
        "updated_at": now,
    }


def get_purchase_request_remarks(row_keys):
    normalized = sorted({
        str(row_key or "").strip()
        for row_key in row_keys
        if str(row_key or "").strip()
    })
    if not normalized:
        return {}
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_purchase_request_remarks_table(cur)
    result = {}
    for index in range(0, len(normalized), 900):
        chunk = normalized[index:index + 900]
        placeholders = ", ".join(["?"] * len(chunk))
        cur.execute(f"""
            SELECT row_key, remark, updated_by, updated_at
            FROM purchase_request_remarks
            WHERE row_key IN ({placeholders})
        """, chunk)
        for row in cur.fetchall():
            result[row[0]] = {
                "remark": row[1] or "",
                "updated_by": row[2] or "",
                "updated_at": row[3] or "",
            }
    con.close()
    return result


def save_purchase_request_remark(row_key, remark="", updated_by=None):
    normalized_key = str(row_key or "").strip()
    normalized_remark = str(remark or "").strip()
    now = datetime.now().isoformat(timespec="seconds")
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_purchase_request_remarks_table(cur)
    cur.execute("""
        INSERT INTO purchase_request_remarks (row_key, remark, updated_by, updated_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(row_key) DO UPDATE SET
            remark = excluded.remark,
            updated_by = excluded.updated_by,
            updated_at = excluded.updated_at
    """, (normalized_key, normalized_remark, updated_by, now))
    con.commit()
    con.close()
    return {
        "row_key": normalized_key,
        "remark": normalized_remark,
        "updated_by": updated_by or "",
        "updated_at": now,
    }


def get_sales_delivery_remarks(row_keys):
    normalized = sorted({
        str(row_key or "").strip()
        for row_key in row_keys
        if str(row_key or "").strip()
    })
    if not normalized:
        return {}
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_sales_delivery_remarks_table(cur)
    result = {}
    for index in range(0, len(normalized), 900):
        chunk = normalized[index:index + 900]
        placeholders = ", ".join(["?"] * len(chunk))
        cur.execute(f"""
            SELECT row_key, remark, updated_by, updated_at
            FROM sales_delivery_remarks
            WHERE row_key IN ({placeholders})
        """, chunk)
        for row in cur.fetchall():
            result[row[0]] = {
                "remark": row[1] or "",
                "updated_by": row[2] or "",
                "updated_at": row[3] or "",
            }
    con.close()
    return result


def save_sales_delivery_remark(row_key, remark="", updated_by=None):
    normalized_key = str(row_key or "").strip()
    normalized_remark = str(remark or "").strip()
    now = datetime.now().isoformat(timespec="seconds")
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_sales_delivery_remarks_table(cur)
    cur.execute("""
        INSERT INTO sales_delivery_remarks (row_key, remark, updated_by, updated_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(row_key) DO UPDATE SET
            remark = excluded.remark,
            updated_by = excluded.updated_by,
            updated_at = excluded.updated_at
    """, (normalized_key, normalized_remark, updated_by, now))
    con.commit()
    con.close()
    return {
        "row_key": normalized_key,
        "remark": normalized_remark,
        "updated_by": updated_by or "",
        "updated_at": now,
    }


def get_delivery_time_tracking(arinvoice_ids):
    normalized = sorted({
        int(value)
        for value in arinvoice_ids
        if str(value or "").strip().isdigit()
    })
    if not normalized:
        return {}

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_delivery_time_tracking_table(cur)
    result = {}
    for index in range(0, len(normalized), 900):
        chunk = normalized[index:index + 900]
        placeholders = ", ".join(["?"] * len(chunk))
        cur.execute(f"""
            SELECT
                arinvoice_id, document_type, do_remarks, expedition,
                delivery_note, tracking_number, etd, customer_eta,
                receive_date, target_do_return, do_return_date,
                delivery_issue, updated_by, updated_at
            FROM delivery_time_tracking
            WHERE arinvoice_id IN ({placeholders})
        """, chunk)
        for row in cur.fetchall():
            result[int(row[0])] = {
                "jenis_dokumen": row[1] or "",
                "remarks_do": row[2] or "",
                "expedition": row[3] or "",
                "ket_pengiriman": row[4] or "",
                "resi": row[5] or "",
                "etd": row[6] or "",
                "eta_cust": row[7] or "",
                "receive_date": row[8] or "",
                "target_do_kembali": row[9] or "",
                "do_kembali": row[10] or "",
                "isue_pengiriman": row[11] or "",
                "updated_by": row[12] or "",
                "updated_at": row[13] or "",
            }
    con.close()
    return result


def save_delivery_time_tracking(arinvoice_id, values, updated_by=None):
    normalized_id = int(arinvoice_id)
    normalized = {
        "jenis_dokumen": str(values.get("jenis_dokumen") or "").strip(),
        "remarks_do": str(values.get("remarks_do") or "").strip(),
        "expedition": str(values.get("expedition") or "").strip(),
        "ket_pengiriman": str(values.get("ket_pengiriman") or "").strip(),
        "resi": str(values.get("resi") or "").strip(),
        "etd": str(values.get("etd") or "").strip(),
        "eta_cust": str(values.get("eta_cust") or "").strip(),
        "receive_date": str(values.get("receive_date") or "").strip(),
        "target_do_kembali": str(values.get("target_do_kembali") or "").strip(),
        "do_kembali": str(values.get("do_kembali") or "").strip(),
        "isue_pengiriman": str(values.get("isue_pengiriman") or "").strip(),
    }
    now = datetime.now().isoformat(timespec="seconds")
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_delivery_time_tracking_table(cur)
    cur.execute("""
        INSERT INTO delivery_time_tracking (
            arinvoice_id, document_type, do_remarks, expedition,
            delivery_note, tracking_number, etd, customer_eta,
            receive_date, target_do_return, do_return_date,
            delivery_issue, updated_by, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(arinvoice_id) DO UPDATE SET
            document_type = excluded.document_type,
            do_remarks = excluded.do_remarks,
            expedition = excluded.expedition,
            delivery_note = excluded.delivery_note,
            tracking_number = excluded.tracking_number,
            etd = excluded.etd,
            customer_eta = excluded.customer_eta,
            receive_date = excluded.receive_date,
            target_do_return = excluded.target_do_return,
            do_return_date = excluded.do_return_date,
            delivery_issue = excluded.delivery_issue,
            updated_by = excluded.updated_by,
            updated_at = excluded.updated_at
    """, (
        normalized_id,
        normalized["jenis_dokumen"],
        normalized["remarks_do"],
        normalized["expedition"],
        normalized["ket_pengiriman"],
        normalized["resi"],
        normalized["etd"],
        normalized["eta_cust"],
        normalized["receive_date"],
        normalized["target_do_kembali"],
        normalized["do_kembali"],
        normalized["isue_pengiriman"],
        updated_by,
        now,
    ))
    con.commit()
    con.close()
    return {
        "arinvoice_id": normalized_id,
        **normalized,
        "updated_by": updated_by or "",
        "updated_at": now,
    }


def get_customer_invoice_flow(arinvoice_ids):
    normalized = sorted({
        int(value)
        for value in arinvoice_ids
        if str(value or "").strip().isdigit()
    })
    if not normalized:
        return {}

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_customer_invoice_flow_table(cur)
    result = {}
    for index in range(0, len(normalized), 900):
        chunk = normalized[index:index + 900]
        placeholders = ", ".join(["?"] * len(chunk))
        cur.execute(f"""
            SELECT arinvoice_id, do_approved_date, invoice_received_date, updated_by, updated_at
            FROM customer_invoice_flow
            WHERE arinvoice_id IN ({placeholders})
        """, chunk)
        for row in cur.fetchall():
            result[int(row[0])] = {
                "do_approved_date": row[1] or "",
                "invoice_received_date": row[2] or "",
                "updated_by": row[3] or "",
                "updated_at": row[4] or "",
            }
    con.close()
    return result


def save_customer_invoice_flow(arinvoice_id, values, updated_by=None):
    normalized_id = int(arinvoice_id)
    do_approved_date = str(values.get("do_approved_date") or "").strip()
    invoice_received_date = str(values.get("invoice_received_date") or "").strip()
    now = datetime.now().isoformat(timespec="seconds")
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_customer_invoice_flow_table(cur)
    cur.execute("""
        INSERT INTO customer_invoice_flow (
            arinvoice_id, do_approved_date, invoice_received_date, updated_by, updated_at
        ) VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(arinvoice_id) DO UPDATE SET
            do_approved_date = excluded.do_approved_date,
            invoice_received_date = excluded.invoice_received_date,
            updated_by = excluded.updated_by,
            updated_at = excluded.updated_at
    """, (normalized_id, do_approved_date, invoice_received_date, updated_by, now))
    con.commit()
    con.close()
    return {
        "arinvoice_id": normalized_id,
        "do_approved_date": do_approved_date,
        "invoice_received_date": invoice_received_date,
        "updated_by": updated_by or "",
        "updated_at": now,
    }


def get_project_report_note(project_no):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_project_report_notes_table(cur)
    cur.execute("""
        SELECT project_no, note, updated_by, updated_at
        FROM project_report_notes
        WHERE UPPER(TRIM(project_no)) = UPPER(TRIM(?))
    """, ((project_no or "").strip(),))
    row = cur.fetchone()
    con.close()
    if not row:
        return {"project_no": (project_no or "").strip(), "note": "", "updated_by": "", "updated_at": ""}
    return {
        "project_no": row[0] or "",
        "note": row[1] or "",
        "updated_by": row[2] or "",
        "updated_at": row[3] or "",
    }


def save_project_report_note(project_no, note="", updated_by=None):
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    ensure_project_report_notes_table(cur)
    now = datetime.now().isoformat(timespec="seconds")
    cur.execute("""
        INSERT INTO project_report_notes
            (project_no, note, updated_by, updated_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(project_no) DO UPDATE SET
            note = excluded.note,
            updated_by = excluded.updated_by,
            updated_at = excluded.updated_at
    """, (
        (project_no or "").strip(),
        note or "",
        updated_by,
        now,
    ))
    con.commit()
    con.close()
    return {
        "project_no": (project_no or "").strip(),
        "note": note or "",
        "updated_by": updated_by or "",
        "updated_at": now,
    }
