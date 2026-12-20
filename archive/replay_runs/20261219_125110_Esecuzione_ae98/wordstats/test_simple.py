#!/usr/bin/env python3

# Simple test to verify the implementation works correctly
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wordstats import count_words

# Test with sample file
print("Testing with sample.txt:")
result = count_words('sample.txt')

print("\nResult:", result)