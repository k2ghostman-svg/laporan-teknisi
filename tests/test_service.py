import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from verify_service import TestServiceSuite

if __name__ == '__main__':
    unittest.main()
