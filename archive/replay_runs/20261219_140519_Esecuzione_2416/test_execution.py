import sys
import os
sys.path.insert(0, 'wordstats')

# Test that we can import and run the module
try:
    from wordstats import count_words
    print("Import successful")
    
    # Try to run with sample.txt
    count_words('wordstats/sample.txt')
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()