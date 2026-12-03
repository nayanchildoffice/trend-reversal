import os, sys, tempfile, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
_tmp = tempfile.mkdtemp(prefix="ti_test_")
os.environ["TI_ROOT"] = _tmp
os.environ.setdefault("TI_TEST", "1")
