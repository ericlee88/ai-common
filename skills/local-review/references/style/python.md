# Python

Formatter/linter: if the repo has ruff/black configured, defer to them for formatting and lint rules.

### PY-1 Type hints on public functions
Public functions and methods have parameter and return annotations. *Why:* the contract is documented and checked.

### PY-2 Use context managers for resources
Files, locks, sockets and temp dirs are opened with `with`. *Why:* cleanup on every path, including exceptions.

### PY-3 Prefer pathlib over os.path string munging
*Why:* fewer separator and join bugs, clearer intent.

### PY-4 Subprocess without a shell
Use `subprocess.run([...], check=True)` with an argument list; never `shell=True` with interpolated values. *Why:* injection and quoting bugs.

### PY-5 No mutable default arguments
Use `None` and create inside the function. *Why:* the default is shared across calls.

### PY-6 Narrow exceptions
Catch the specific exception you can handle; never a bare `except:`. *Why:* a bare except catches KeyboardInterrupt and real bugs.

### PY-7 Timezone-aware datetimes
Use `datetime.now(tz=...)`, never naive `utcnow()`. *Why:* naive datetimes compare and serialize wrongly across zones.
