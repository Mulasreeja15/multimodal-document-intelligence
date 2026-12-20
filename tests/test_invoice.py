import unittest
from docintel.invoice import extract_invoice


def sample(total="108.00", score=None):
    return [dict(text=t, page=1, box=[x,y*20,x+50,y*20+10], confidence=score)
            for y, pair in enumerate([("Subtotal","100.00"),("Tax","8.00"),("Total",total)],1)
            for x,t in zip([0,200],pair)]


class InvoiceTests(unittest.TestCase):
    def test_aligned(self):
        self.assertEqual(extract_invoice(sample()[::-1])["status"], "consistent")

    def test_review(self):
        for words in (sample("109.00"), sample(score=70), sample("1O8.00"),
                      sample()[:-1], sample()+[dict(w,page=2) for w in sample()]):
            self.assertEqual(extract_invoice(words)["status"], "review")

    def test_no_cross_page_pair(self):
        words = sample()
        words[-1]["page"] = 2
        self.assertIsNone(extract_invoice(words)["fields"]["total"]["value"])
