from purchase_order_publisher import create_purchase_order_publisher


def create_sales_order_publisher(enabled, list_subject, detail_subject):
    return create_purchase_order_publisher(enabled, list_subject, detail_subject)


def get_sales_order_invoices(connect, so_numbers):
    numbers = sorted({str(number).strip() for number in so_numbers if number and str(number).strip()})
    if not numbers:
        return {}
    result = {}
    con = connect()
    try:
        cur = con.cursor()
        for start in range(0, len(numbers), 500):
            chunk = numbers[start:start + 500]
            placeholders = ",".join("?" for _ in chunk)
            cur.execute(f"""
                SELECT DISTINCT so.SONO, inv.INVOICENO, inv.INVOICEDATE
                FROM SO so
                JOIN ARINVDET det ON det.SOID = so.SOID
                JOIN ARINV inv ON det.ARINVOICEID = inv.ARINVOICEID
                WHERE TRIM(so.SONO) IN ({placeholders})
                  AND inv.INVOICETYPE = 1
                  AND (inv.ISDP IS NULL OR inv.ISDP = 0)
                  AND (inv.DELIVERYORDER IS NULL OR TRIM(CAST(inv.DELIVERYORDER AS VARCHAR(32))) IN ('', '0'))
                ORDER BY so.SONO, inv.INVOICEDATE, inv.INVOICENO
            """, chunk)
            for no_so, no_faktur, tgl_faktur in cur.fetchall():
                result.setdefault(str(no_so or "").strip(), []).append({
                    "no_faktur": str(no_faktur or "").strip(),
                    "tgl_faktur": str(tgl_faktur) if tgl_faktur else None,
                })
        return result
    finally:
        con.close()
