import unittest
import sys
import os

# Aggiungi la cartella wordstats al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_wordstats import TestWordStats

if __name__ == "__main__":
    unittest.main(verbosity=2)
