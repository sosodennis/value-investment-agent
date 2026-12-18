# Pre-freeze refresh candidate attempt

The first candidate mapping replay, before the final V12 closure refresh, reached all 500 decisions and produced the expected 490 approved and 10 abstained outcomes. The next invocation failed closed when `write_once` found the prior qualification witness in the same candidate output directory. That invocation exited `1`; its stdout is retained in `candidate-mapping.stdout.txt`. The old candidate output is kept for diagnosis only and is not used for V12 qualification.
