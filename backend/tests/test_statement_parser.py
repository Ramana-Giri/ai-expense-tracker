import pytest

from app.services.statement_parser import (
    fingerprint,
    parse_statement,
    rows_from_pdf_tables,
)


def test_csv_debit_credit_and_category():
    payload = (
        b"Date,Narration,Withdrawal Amt.,Deposit Amt.,Closing Balance,Ref No\n"
        b"01-11-2026,UPI/SWIGGY/DR,450.00,,12500.00,123456\n"
        b"02-11-2026,NEFT/SALARY/CR,,35000.00,47500.00,999999\n"
    )
    rows, parser = parse_statement("statement.csv", payload)
    assert parser == "csv"
    assert len(rows) == 2
    assert rows[0]["amount_paise"] == 45000
    assert rows[0]["transaction_type"] == "expense"
    assert rows[0]["category_name"] == "Food"
    assert rows[1]["amount_paise"] == 3500000
    assert rows[1]["transaction_type"] == "income"


def test_fingerprint_is_stable():
    payload = b"Date,Description,Debit,Credit\n01-11-2026,UPI/SHOP,100.00,,\n"
    rows, _ = parse_statement("statement.csv", payload)
    assert fingerprint(7, rows[0]) == fingerprint(7, rows[0])


def test_pdf_table_rows_keep_table_boundaries():
    tables = [[
        ["Date", "Narration", "Debit", "Credit"],
        ["01-11-2026", "UPI/SHOP/DR", "120.00", None],
    ]]
    rows = list(rows_from_pdf_tables(tables))
    assert len(rows) == 1
    assert rows[0]["Narration"] == "UPI/SHOP/DR"


def test_csv_cp1252_fallback_and_indian_amount():
    csv_text = 'Date,Description,Debit,Credit\n01-11-2026,Café purchase,"1,250.00",\n'
    rows, _ = parse_statement("statement.csv", csv_text.encode("cp1252"))
    assert rows[0]["amount_paise"] == 125000
