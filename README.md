# Week 2 - Debugging and Troubleshooting Python Applications

Folder contents
- `buggy_script.py`  - original script with 12 bugs
- `fixed_script.py`  - corrected and refactored script
- `orders.csv`       - sample data (includes 4 deliberately bad rows)
- `test_fixed_script.py` - 17 unit tests
- `debugging_log.md` - full debugging log (bugs, hypotheses, steps, before/after code)
- `report.txt`, `processing.log` - sample output of the fixed script

Run
```
python fixed_script.py            # uses orders.csv, writes report.txt + processing.log
python -m unittest -v             # runs all tests
```
