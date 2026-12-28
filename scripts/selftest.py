"""Run every test in scripts/tests/, several at a time. They work on throwaway copies, never on this base.

    sh scripts/run.sh test                 everything
    sh scripts/run.sh test test_gate       only the names that contain this
"""

import concurrent.futures
import os
import subprocess
import sys
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "tests")]


def ids(suite):
    for t in suite:
        yield from ids(t) if isinstance(t, unittest.TestSuite) else [t.id()]


def run_one(name):
    r = subprocess.run([sys.executable, os.path.abspath(__file__), "--one", name], capture_output=True)
    return name, r.returncode, r.stderr.decode("utf-8", errors="replace")


def main():
    if sys.argv[1:2] == ["--one"]:
        suite = unittest.defaultTestLoader.loadTestsFromName(sys.argv[2])
        return 0 if unittest.TextTestRunner(verbosity=0).run(suite).wasSuccessful() else 1
    began = time.time()
    names = [n for n in ids(unittest.defaultTestLoader.discover(os.path.join(HERE, "tests")))
             if not sys.argv[1:] or any(a in n for a in sys.argv[1:])]
    if not names:
        print("No such test.")
        return 1
    failed = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(6, os.cpu_count() or 2)) as pool:
        for name, code, said in pool.map(run_one, names):
            if code:
                failed += 1
                print(f"FAILED {name}\n{said}")
    print(f"{len(names) - failed} of {len(names)} tests passed in {time.time() - began:.0f} seconds.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
