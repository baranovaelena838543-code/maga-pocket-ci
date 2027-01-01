# Local measurements · 0.3.0

One Linux run of this project's 20 Python 3.12 tests passed. Run python -B benchmark.py to repeat. The original verbose run.txt is 1,221 bytes. With an 800-byte budget, excerpt.txt is 799 bytes, down 34.6%. Ten unique nonblank lines were omitted and one shortened. This lossy figure excludes JSON metadata and does not measure tokens, cost or performance on outside projects.

A regression test exposed an invalid pass in version 0.2.0. With the same minimal synthetic report as both inputs, review.py --gate returned 0 even though the suite declared an unaccounted error. Version 0.3.0 rejects the input with exit 2. See test_ci.py.

    <testsuite errors="1"><testcase name="ok"/></testsuite>

The bundled before.xml and after.xml are examples. They demonstrate one regression, one recovery, one persistent failure, one skipped test and one missing test. The action entry point was exercised locally with simulated GitHub output files. No hosted run or external adoption is claimed.
