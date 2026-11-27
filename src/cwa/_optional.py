from importlib import import_module

from .exceptions import MissingDependencyError


def require(extra: str, *modules: str, feature: str = "this export") -> None:
    """Import optional modules, naming the extra that installs them."""
    for module in modules:
        try:
            import_module(module)
        except ModuleNotFoundError as error:
            if error.name != module:
                raise
            raise MissingDependencyError(
                f"Install cwa[{extra}] for {feature}."
            ) from None
