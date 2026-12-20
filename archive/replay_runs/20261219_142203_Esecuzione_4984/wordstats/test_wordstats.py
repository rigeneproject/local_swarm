import unittest
import os
import sys
import tempfile

# Aggiungi la cartella wordstats al path per importare il modulo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wordstats import read_and_count_words

class TestWordStats(unittest.TestCase):
    def setUp(self):
        """Crea un file temporaneo di test"""
        self.test_content = """
        Hello world! This is a test. Hello again, world. Test test test.
        Python is great. Python is fun. Great programming skills.
        The quick brown fox jumps over the lazy dog. The dog is lazy.
        Programming is fun. Fun fun fun.
        """
        self.temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt', encoding='utf-8')
        self.temp_file.write(self.test_content)
        self.temp_file.close()

    def tearDown(self):
        """Rimuove il file temporaneo"""
        if os.path.exists(self.temp_file.name):
            os.remove(self.temp_file.name)

    def test_read_and_count_words(self):
        """Testa la lettura e il conteggio delle parole"""
        word_counts, total_words = read_and_count_words(self.temp_file.name)

        # Verifica che il conteggio totale sia corretto
        self.assertEqual(total_words, 26)

        # Verifica che 'hello' sia presente con la frequenza corretta
        self.assertIn('hello', word_counts)
        self.assertEqual(word_counts['hello'], 2)

        # Verifica che 'world' sia presente con la frequenza corretta
        self.assertIn('world', word_counts)
        self.assertEqual(word_counts['world'], 2)

        # Verifica che 'test' sia presente con la frequenza corretta
        self.assertIn('test', word_counts)
        self.assertEqual(word_counts['test'], 3)

        # Verifica che 'python' sia presente con la frequenza corretta
        self.assertIn('python', word_counts)
        self.assertEqual(word_counts['python'], 2)

        # Verifica che 'fun' sia presente con la frequenza corretta
        self.assertIn('fun', word_counts)
        self.assertEqual(word_counts['fun'], 3)

    def test_case_insensitivity(self):
        """Testa che il conteggio sia case-insensitive"""
        word_counts, _ = read_and_count_words(self.temp_file.name)

        # Verifica che maiuscole e minuscole siano unite
        self.assertEqual(word_counts['hello'], word_counts['Hello'])
        self.assertEqual(word_counts['python'], word_counts['Python'])

    def test_punctuation_removal(self):
        """Testa che la punteggiatura venga rimossa"""
        word_counts, _ = read_and_count_words(self.temp_file.name)

        # Verifica che le parole con punteggiatura siano state processate
        self.assertIn('hello', word_counts)
        self.assertNotIn('hello!', word_counts)
        self.assertNotIn('again', word_counts)
        self.assertNotIn('again,', word_counts)

    def test_top_words(self):
        """Testa che le 10 parole più frequenti siano corrette"""
        word_counts, _ = read_and_count_words(self.temp_file.name)

        # Verifica che le parole più frequenti siano presenti
        top_words = word_counts.most_common(10)
        self.assertEqual(len(top_words), 10)

        # Verifica che 'test' sia tra le parole più frequenti
        self.assertIn('test', [word for word, count in top_words])

    def test_sample_file(self):
        """Testa il funzionamento con il file sample.txt"""
        sample_path = os.path.join(os.path.dirname(__file__), 'sample.txt')

        if os.path.exists(sample_path):
            word_counts, total_words = read_and_count_words(sample_path)

            # Verifica che il conteggio sia corretto
            self.assertEqual(total_words, 26)
            self.assertIn('hello', word_counts)
            self.assertIn('world', word_counts)
        else:
            self.skipTest("sample.txt non trovato")

if __name__ == '__main__':
    unittest.main(verbosity=2)
