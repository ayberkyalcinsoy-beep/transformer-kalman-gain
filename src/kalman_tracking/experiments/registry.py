"""Name-to-factory registries used to build objects from configuration."""

import inspect
from collections.abc import Callable, Mapping
from typing import Any

from kalman_tracking.experiments.config import ConfigError


class Registry[T]:
    """Maps the `type` name used in config files to a factory function.

    A new component is added by registering one more factory; the code that builds and
    uses the components does not change.
    """

    def __init__(self, kind: str) -> None:
        self._kind = kind
        self._factories: dict[str, Callable[..., T]] = {}

    def register(self, name: str) -> Callable[[Callable[..., T]], Callable[..., T]]:
        """Decorator that registers a factory under the given name."""

        def decorator(factory: Callable[..., T]) -> Callable[..., T]:
            if name in self._factories:
                raise ValueError(f"{self._kind} '{name}' is already registered")
            self._factories[name] = factory
            return factory

        return decorator

    @property
    def names(self) -> tuple[str, ...]:
        """Registered type names, sorted."""
        return tuple(sorted(self._factories))

    def build(self, spec: Mapping[str, Any], **context: Any) -> T:
        """Build the object described by `spec`.

        `spec` holds a `type` name plus the parameters of that type. `context` adds
        values that come from the caller rather than from the config file.
        """
        if not isinstance(spec, Mapping) or "type" not in spec:
            raise ConfigError(f"a {self._kind} config needs a 'type' entry, got {spec!r}")
        name = spec["type"]
        if name not in self._factories:
            raise ConfigError(f"unknown {self._kind} '{name}'; known: {', '.join(self.names)}")
        factory = self._factories[name]
        parameters = {key: value for key, value in spec.items() if key != "type"}
        try:
            inspect.signature(factory).bind(**parameters, **context)
        except TypeError as error:
            raise ConfigError(f"invalid parameters for {self._kind} '{name}': {error}") from error
        return factory(**parameters, **context)
