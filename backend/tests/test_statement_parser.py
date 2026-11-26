from app.services.statement_parser import parse_statement, fingerprint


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
