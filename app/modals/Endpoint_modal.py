# app/modals/Endpoint_modal.py

from dataclasses import dataclass, field
from typing import Sequence, Mapping, Iterable, Optional, Union
from urllib.parse import urlencode

from app.config import config
from app.helpers.local_cache.main import cache_helper

@dataclass(frozen=True)
class Endpoint:
    """
    Represents an API endpoint.

    Attributes:
        path (str): The route path for the endpoint.
        description (str): A human-readable description of the endpoint.
        params (Sequence[str]): Names of required query parameters.
        prefix (str): Router prefix, injected by the factory.
        base_url (str): The base URL for the endpoint, typically from config.
    """
    path: str
    description: str = ""
    params: Sequence[str] = field(default_factory=tuple)
    prefix: str = ""
    base_url: str = config.this_node_cache_url

    def _build_query(
        self,
        values: Optional[Union[Mapping[str, object], Iterable[object]]] = None
    ) -> str:
        """
        Build a query string from provided parameter values.

        Args:
            values: Either a mapping (dict) of param names to values, or a sequence
                (list/tuple) of values in the order of self.params.

        Returns:
            str: The query string, starting with '?' if parameters are present.

        Raises:
            ValueError: If required parameters are missing or count mismatches.
        """
        if not values:
            return ""

        if isinstance(values, Mapping):
            # Only include keys that are defined in self.params (preserve order)
            data = {k: values[k] for k in self.params if k in values}
            missing = [k for k in self.params if k not in data]
            if missing:
                raise ValueError(f"Missing required params: {', '.join(missing)}")
        else:
            seq = list(values)
            if len(seq) != len(self.params):
                raise ValueError(
                    f"Expected {len(self.params)} params ({', '.join(self.params)}), "
                    f"got {len(seq)}."
                )
            data = dict(zip(self.params, seq))

        qs = urlencode(data, doseq=True, safe='*')
        return f"?{qs}" if qs else ""

    def url(self, params: Optional[Union[Mapping[str, object], Iterable[object]]] = None) -> str:
        """
        Construct the full URL for the endpoint, including query parameters.

        Args:
            params: Optional mapping or sequence of parameter values.

        Returns:
            str: The full URL.
        """
        return f"{self.base_url}{self.prefix}{self.path}{self._build_query(params)}"

    def clear_cache(self, params: Optional[Union[Mapping[str, object], Iterable[object]]] = None) -> None:
        """
        Clear the cache for this endpoint using the constructed URL.

        Args:
            params: Optional mapping or sequence of parameter values.
        """
        cache_helper.purge_one(self.url(params))

class EndpointFactory:
    """
    Factory for creating Endpoint instances with a bound router prefix and base URL.

    Usage:
        factory = EndpointFactory('/api/v1/')
        endpoint = factory('/items', description='Get items', params=['item_id'])
    """
    def __init__(self, prefix: str, base_url: str = config.this_node_cache_url):
        """
        Initialize the factory.

        Args:
            prefix (str): Router prefix to prepend to all endpoints.
            base_url (str): Base URL for endpoints (default: from config).
        """
        self.prefix = prefix
        self.base_url = base_url

    def __call__(self, path: str, *, description: str = "", params: Sequence[str] = ()) -> Endpoint:
        """
        Create an Endpoint instance.

        Args:
            path (str): The route path for the endpoint.
            description (str): Human-readable description.
            params (Sequence[str]): Names of required query parameters.

        Returns:
            Endpoint: The constructed endpoint instance.
        """
        return Endpoint(
            path=path,
            description=description,
            params=tuple(params),
            prefix=self.prefix,
            base_url=self.base_url,
        )
