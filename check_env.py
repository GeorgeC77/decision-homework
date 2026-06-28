import importlib

for name in ("pypdf", "pptx", "fitz", "PIL"):
    try:
        module = importlib.import_module(name)
        version = getattr(module, "__version__", "ok")
        print(f"{name}: {version}")
    except Exception as exc:
        print(f"{name}: ERROR {type(exc).__name__}: {exc}")
