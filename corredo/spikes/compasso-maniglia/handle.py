"""Loads spikes/maniglia/maniglia.py UNCHANGED and hands back its module, so the case can use the handle's own parts and
its interface numbers. maniglia.py writes its STLs, facts and sheet at import, next to itself; here it is told that it
lives in a scratch folder (deleted afterwards), so nothing in spikes/maniglia/ is touched.
"""
import os, sys, types, tempfile, shutil, io, contextlib

HERE = os.path.dirname(os.path.abspath(__file__))
CORREDO = os.path.dirname(os.path.dirname(HERE))
SOURCE = os.path.join(CORREDO, "spikes", "maniglia", "maniglia.py")
if CORREDO not in sys.path:
    sys.path.insert(0, CORREDO)


def load():
    if "maniglia" in sys.modules:
        return sys.modules["maniglia"]
    scratch = tempfile.mkdtemp(prefix=".maniglia-", dir=HERE)
    mod = types.ModuleType("maniglia"); mod.__file__ = os.path.join(scratch, "maniglia.py")
    argv, path = list(sys.argv), list(sys.path)
    try:
        sys.argv = [SOURCE, "--no-render"]
        with contextlib.redirect_stdout(io.StringIO()) as said:
            exec(compile(open(SOURCE).read(), SOURCE, "exec"), mod.__dict__)
    finally:
        sys.argv, sys.path[:] = argv, path
        shutil.rmtree(scratch, ignore_errors=True)
    mod.SAID = said.getvalue()
    sys.modules["maniglia"] = mod
    return mod


M = load()
