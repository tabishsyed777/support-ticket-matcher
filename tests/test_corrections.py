import unittest
from matcher import Ticket, correct_symptom

class Corrections(unittest.TestCase):
    def test_ticket_vocabulary(self):
        tickets=[Ticket('test','product','resolved',True,'AB-123','Printer offline microphone','fix')]
        for word,target in [('pritner','printer'),('priner','printer'),('ofline','offline'),('offlline','offline'),('microphonne','microphone'),('micrphone','microphone')]:
            with self.subTest(word=word):self.assertEqual(correct_symptom(word,tickets),target)
        self.assertEqual(correct_symptom('AB-123',tickets),'AB-123')
