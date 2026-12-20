import os
import sys

# Add the current directory to Python path
sys.path.insert(0, '.')

# Test that we can run the wordstats module
try:
    import wordstats.wordstats as ws
    print("Module imported successfully")
    
    # Run the function with sample.txt
    print("\nRunning count_words on sample.txt:")
    ws.count_words('wordstats/sample.txt')
    
    print("\nTest completed successfully!")
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()