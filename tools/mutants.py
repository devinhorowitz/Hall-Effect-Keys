"""Shows that the tests can fail: runs each against every broken copy ("mutant") in its MUTANTS table.

A broken copy must end in a FAIL line. A test that fails without one, or a mutant whose text isn't in
the code exactly once, is reported as a problem, never as caught.

    python tools/mutants.py            every tools/test_*.py
    python tools/mutants.py walk       only test_walk.py
"""
import ast
import glob
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))


def mutant_names(path):
    for node in ast.parse(open(path, encoding="utf-8").read()).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "MUTANTS" for t in node.targets):
            return [k.value for k in node.value.keys]
    return []


def run(test, *mutant):
    r = subprocess.run([sys.executable, "-I", "-B", test, *mutant], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def problem(job):
    """None if all is well: the test passes on the real scripts, or catches the mutant."""
    test, name = job
    label = "%s, %s: " % (os.path.basename(test), name or "without a mutant")
    code, out = run(test, name) if name else run(test)
    if not name:
        return label + out if code else None
    if code == 3:
        return label + "its text isn't in the code exactly once"
    if code == 0:
        return label + "NOT caught"
    if "FAIL " not in out:
        return label + "stopped without a FAIL line:\n" + out[-600:]
    return None


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else "*"
    tests = sorted(glob.glob(os.path.join(HERE, "test_%s.py" % only)))
    if not tests:
        sys.exit("no test_%s.py" % only)
    jobs = [(t, name) for t in tests for name in [None] + mutant_names(t)]
    with ThreadPoolExecutor(max(2, (os.cpu_count() or 4) // 2)) as pool:
        problems = [p for p in pool.map(problem, jobs) if p]
    for p in problems:
        print(p)
    print("%d broken copies, %d tests on the real scripts, %d problems" % (len(jobs) - len(tests), len(tests), len(problems)))
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
