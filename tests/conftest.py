# INSTRUCTIONS §4.54 (22.12.2026): the Note_and_Letter builder prints Marathi digits in Marathi text. The layout tests
# compare printed text with ASCII-digit expectations, so they run with the conversion off; tests/test_marathi_digits.py
# builds with it on.
import os

os.environ.setdefault("LJ_ASCII_DIGITS", "1")
