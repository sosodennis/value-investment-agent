import time
import traceback
from fundamental_service.parser_action_identity import ParserBuildChecks

started = time.monotonic()
try:
    print(ParserBuildChecks().current())
except Exception as error:
    print(type(error).__name__, repr(str(error)))
    traceback.print_exc()
finally:
    print("elapsed_seconds", round(time.monotonic() - started, 3))
