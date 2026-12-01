import importlib

_EXPORTS = {
    "seed_admin": ("app.db.seeders.admin", "seed_admin"),
    "run_admin_seeder": ("app.db.seeders.admin", "run_admin_seeder"),
}


def __getattr__(name: str) -> object:
    if name not in _EXPORTS:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attr = _EXPORTS[name]
    module = importlib.import_module(module_name)
    value = getattr(module, attr)
    globals()[name] = value
    return value
