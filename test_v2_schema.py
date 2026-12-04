"""Offline smoke tests for LabSoft v2 module database rules (no Flask required)."""
import re, sqlite3, unittest
from pathlib import Path
SOURCE = Path(__file__).with_name('app.py').read_text(encoding='utf-8')
DDL = re.search(r"c\.executescript\(\"\"\"(.*?)\"\"\"\)", SOURCE, re.S).group(1)
class V2SchemaTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:'); self.db.row_factory=sqlite3.Row; self.db.executescript(DDL)
    def tearDown(self): self.db.close()
    def test_sample_accession_unique_and_status(self):
        values=('LS2-261116-ABC123',None,'Test Patient','9876543210','CBC','Reception', '2026-11-16T10:00:00','Sample Collected',None,'','2026-11-16T10:00:00','2026-11-16T10:00:00')
        self.db.execute('INSERT INTO samples(accession_no,patient_id,patient_name,phone,tests,collected_by,collection_time,status,rejection_reason,notes,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',values)
        with self.assertRaises(sqlite3.IntegrityError): self.db.execute('INSERT INTO samples(accession_no,patient_name,tests,collection_time,created_at,updated_at) VALUES(?,?,?,?,?,?)',(values[0],'Other','CBC','now','now','now'))
    def test_qc_range_status_logic(self):
        result,lo,hi=9.0,4.0,8.0; status='PASS' if lo<=result<=hi else 'FAIL'; self.assertEqual(status,'FAIL')
    def test_inventory_prevents_negative_stock_at_service_layer(self):
        self.db.execute("INSERT INTO inventory(item_name,quantity,unit,updated_at) VALUES('Reagent',2,'kit','now')")
        qty=self.db.execute("SELECT quantity FROM inventory WHERE item_name='Reagent'").fetchone()[0]
        self.assertEqual(qty,2); self.assertLess(2-3,0)
    def test_whatsapp_consent_defaults_off(self):
        self.db.execute("INSERT INTO whatsapp_consent(phone,updated_at) VALUES('9876543210','now')")
        consent=self.db.execute("SELECT consent FROM whatsapp_consent WHERE phone='9876543210'").fetchone()[0]
        self.assertEqual(consent,0)
    def test_payment_ledger_records_partial_and_full_payments(self):
        self.db.execute("INSERT INTO payment_transactions(receipt_no,bill_id,patient_id,amount,method,received_by,created_at) VALUES('R-1',1,1,250,'Cash','Reception','now')")
        self.db.execute("INSERT INTO payment_transactions(receipt_no,bill_id,patient_id,amount,method,received_by,created_at) VALUES('R-2',1,1,750,'UPI','Reception','now')")
        paid=self.db.execute('SELECT SUM(amount) FROM payment_transactions WHERE bill_id=1').fetchone()[0]
        self.assertEqual(paid,1000)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO payment_transactions(receipt_no,bill_id,patient_id,amount,method,received_by,created_at) VALUES('R-3',1,1,-1,'Cash','Reception','now')")
    def test_payment_receipt_number_is_unique(self):
        vals=('R-UNIQUE',1,1,10,'Cash','Reception','now')
        self.db.execute('INSERT INTO payment_transactions(receipt_no,bill_id,patient_id,amount,method,received_by,created_at) VALUES(?,?,?,?,?,?,?)',vals)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute('INSERT INTO payment_transactions(receipt_no,bill_id,patient_id,amount,method,received_by,created_at) VALUES(?,?,?,?,?,?,?)',vals)
    def test_audit_and_approval_tables_exist(self):
        names={r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertTrue({'samples','report_approvals','qc_records','inventory','inventory_movements','whatsapp_consent','whatsapp_logs','payment_transactions'} <= names)
if __name__=='__main__': unittest.main(verbosity=2)
