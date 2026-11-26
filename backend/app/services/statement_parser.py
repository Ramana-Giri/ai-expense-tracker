import csv, io, re, hashlib, shutil
from datetime import datetime
from pathlib import Path
from typing import Any

DATE_FORMATS = ["%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d", "%d-%b-%Y", "%d %b %Y", "%d-%b-%y", "%d/%m/%y"]

def parse_date(value):
    if isinstance(value, datetime): return value
    s = str(value or "").strip()
    for fmt in DATE_FORMATS:
        try: return datetime.strptime(s[:11], fmt)
        except ValueError: pass
    try: return datetime.fromisoformat(s.replace("Z", "+00:00")).replace(tzinfo=None)
    except Exception: return None

def money(value):
    if value is None: return 0
    s = str(value).strip().replace(",", "").replace("₹", "").replace("INR", "").replace("Rs.", "").replace("Rs", "")
    if not s or s in ("-", "--"): return 0
    negative = s.startswith("(") and s.endswith(")")
    s = re.sub(r"[^0-9.\-]", "", s.strip("() "))
    try:
        amount = round(abs(float(s)) * 100)
        return -amount if negative or s.startswith("-") else amount
    except Exception: return 0

def norm_header(h):
    return re.sub(r"[^a-z]", "", str(h or "").lower())

def field(row, aliases):
    for k, v in row.items():
        if norm_header(k) in aliases and v not in (None, ""):
            return v
    return None

def classify(description, direction):
    d = (description or "").lower()
    if direction == "income":
        if any(x in d for x in ["salary", "payroll"]): return "Salary"
        if any(x in d for x in ["refund", "reversal"]): return "Refunds"
        return "Other Income"
    rules = {
        "Food": ["swiggy", "zomato", "restaurant", "cafe", "food", "dominos", "pizza"],
        "Groceries": ["grocery", "supermarket", "bigbasket", "zepto", "blinkit", "dmart"],
        "Travel": ["uber", "ola", "rapido", "metro", "petrol", "fuel", "irctc"],
        "Shopping": ["amazon", "flipkart", "myntra", "shopping"],
        "Bills": ["electricity", "water", "mobile", "recharge", "broadband"],
        "Rent": ["rent"], "Healthcare": ["pharmacy", "hospital", "medical"]
    }
    for category, words in rules.items():
        if any(w in d for w in words): return category
    return "Other"

def extract_pdf_text(data: bytes):
    text, tables = [], []
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for page in pdf.pages:
                text.append(page.extract_text() or "")
                tables.extend(page.extract_tables() or [])
    except Exception:
        pass
    full = "\n".join(text).strip()
    method = "pdf_text"
    if len(full) < 80:
        try:
            import fitz
            from PIL import Image
            import pytesseract
            from app.config import get_settings
            cfg = get_settings()
            if cfg.tesseract_cmd and Path(cfg.tesseract_cmd).exists(): pytesseract.pytesseract.tesseract_cmd = cfg.tesseract_cmd
            elif shutil.which("tesseract"): pytesseract.pytesseract.tesseract_cmd = shutil.which("tesseract")
            else:
                candidates = [Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"), Path.home()/"AppData/Local/Tesseract-OCR/tesseract.exe"]
                hit = next((p for p in candidates if p.exists()), None)
                if hit: pytesseract.pytesseract.tesseract_cmd = str(hit)
            doc = fitz.open(stream=data, filetype="pdf")
            ocr = []
            if doc.page_count > 150:
                raise ValueError("PDF contains more than 150 pages. Split it into smaller statements.")
            for page in doc:
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
                ocr.append(pytesseract.image_to_string(img, config="--oem 3 --psm 6"))
            full = "\n".join(ocr).strip()
            method = "tesseract_ocr"
        except Exception as exc:
            if not full: raise ValueError(f"Scanned PDF needs Tesseract OCR. OCR error: {exc}")
    return full, tables, method

def rows_from_csv(data):
    sample = data.decode("utf-8-sig", errors="replace")
    if "\ufffd" in sample:
        sample = data.decode("cp1252", errors="replace")
    try: dialect = csv.Sniffer().sniff(sample[:4096], delimiters=",;\t|")
    except Exception: dialect = csv.excel
    return list(csv.DictReader(io.StringIO(sample), dialect=dialect))

def rows_from_xlsx(data):
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    ws = wb.active
    values = list(ws.iter_rows(values_only=True))
    if not values: return []
    header_idx = 0
    for i, row in enumerate(values[:8]):
        joined = " ".join(norm_header(x) for x in row if x is not None)
        if any(x in joined for x in ["date", "debit", "credit", "description", "narration"]):
            header_idx = i; break
    headers = [str(x or f"column_{j}") for j, x in enumerate(values[header_idx])]
    return [dict(zip(headers, row)) for row in values[header_idx+1:] if any(x is not None for x in row)]

def rows_from_pdf_tables(tables):
    for table in tables:
        if not table or len(table) < 2: continue
        headers = [str(x or f"column_{i}").replace("\n", " ") for i, x in enumerate(table[0])]
        for row in table[1:]:
            if row and any(x not in (None, "") for x in row): yield dict(zip(headers, row))

def rows_from_pdf_text(text):
    # Best-effort parser for common Indian statement lines. Ambiguous rows are not guessed.
    output = []
    date_pattern = r"(\d{1,2}[/-][A-Za-z0-9]{2,3}[/-]\d{2,4}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{1,2}\s+[A-Za-z]{3}\s+\d{2,4})"
    for line in text.splitlines():
        line = re.sub(r"\s+", " ", line).strip()
        m = re.match(r"^" + date_pattern + r"\s+(.+?)\s+([\d,]+\.\d{2})(?:\s+([\d,]+\.\d{2}))?(?:\s+([\d,]+\.\d{2}))?$", line)
        if not m: continue
        date, desc, a1, a2, a3 = m.groups()
        if a2 and a3:
            output.append({"Date": date, "Description": desc, "Debit": a1, "Credit": a2, "Balance": a3})
        elif a2:
            # In common statement exports the second value is balance. Direction must be indicated in narration.
            if re.search(r"\b(CR|CREDIT)\b", desc, re.I):
                output.append({"Date": date, "Description": desc, "Credit": a1, "Balance": a2})
            elif re.search(r"\b(DR|DEBIT)\b", desc, re.I):
                output.append({"Date": date, "Description": desc, "Debit": a1, "Balance": a2})
        else:
            typ = "Credit" if re.search(r"\b(CR|CREDIT)\b", desc, re.I) else "Debit"
            output.append({"Date": date, "Description": desc, typ: a1})
    return output

def normalise_rows(rows):
    result = []
    for row in rows:
        date = parse_date(field(row, {"date", "transactiondate", "valuedate", "valuedt", "txndate", "transactiondt", "postdate"}))
        desc = field(row, {"description", "narration", "particulars", "transactiondetails", "transactionparticulars", "transactionremarks", "txnremarks", "remarks", "details", "transactiondescription", "transactionnarration", "merchantdetails"})
        if not date or not desc: continue
        debit = money(field(row, {"debit", "withdrawal", "withdrawals", "dr", "debitamount", "debitamountinr", "debitinr", "withdrawalamount", "withdrawalamt", "withdrawaldr"}))
        credit = money(field(row, {"credit", "deposit", "deposits", "cr", "creditamount", "creditamountinr", "creditinr", "depositamount", "depositamt", "depositcr"}))
        amount_value = field(row, {"amount", "transactionamount", "txnamount", "amountinr"})
        if debit or credit:
            if debit > 0: amount, direction = debit, "expense"
            else: amount, direction = credit, "income"
        elif amount_value is not None:
            amount = abs(money(amount_value))
            typ = str(field(row, {"type", "transactiontype", "drcr", "mode"}) or "").lower()
            direction = "income" if any(x in typ for x in ["credit", "cr", "deposit", "received"]) or money(amount_value) < 0 else "expense"
        else: continue
        if amount <= 0: continue
        reference = str(field(row, {"referenceno", "refno", "utr", "rrn", "transactionid", "txnid", "chequeno", "chqno"}) or "").strip()
        merchant = str(desc).strip()
        result.append({"transaction_date": date, "description": merchant[:500], "merchant": merchant[:160], "amount_paise": int(amount), "transaction_type": direction, "payment_method": "Bank statement", "notes": reference and f"Reference: {reference}" or "Imported from statement", "reference": reference, "category_name": classify(merchant, direction)})
    return result

def parse_statement(filename: str, data: bytes):
    ext = Path(filename).suffix.lower(); method = ""
    if ext == ".csv": rows = rows_from_csv(data); method = "csv"
    elif ext in (".xlsx", ".xlsm"): rows = rows_from_xlsx(data); method = "excel"
    elif ext == ".pdf":
        text, tables, method = extract_pdf_text(data)
        rows = list(rows_from_pdf_tables(tables))
        if not rows: rows = rows_from_pdf_text(text)
        if not rows: raise ValueError("PDF text was extracted, but no reliable transaction rows were recognised. Try the bank's CSV/Excel statement for better accuracy.")
    else: raise ValueError("Supported formats: PDF, CSV, XLSX and XLSM")
    transactions = normalise_rows(rows)
    if not transactions: raise ValueError("No transaction rows were recognised. Ensure the statement has Date, Description/Narration and Debit/Credit or Amount columns.")
    return transactions, method

def fingerprint(user_id, txn):
    raw = "|".join([str(user_id), txn["transaction_date"].strftime("%Y-%m-%d"), str(txn["amount_paise"]), txn["transaction_type"], txn["description"].lower().strip(), txn.get("reference", "")])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
