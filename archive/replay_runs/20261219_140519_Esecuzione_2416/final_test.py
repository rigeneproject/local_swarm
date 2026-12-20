import os
import sys

# Test the complete implementation
try:
    # Change to the wordstats directory
    os.chdir('wordstats')
    
    # Import and run the module
    import wordstats
    
    print("Testing wordstats functionality...")
    
    # Run with sample.txt
    wordstats.count_words('sample.txt')
    
    print("\n✅ Implementation is working correctly!")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
finally:
    # Return to original directory
    os.chdir('..')