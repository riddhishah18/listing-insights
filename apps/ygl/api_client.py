from dataclasses import dataclass
from typing import Any

import requests
from django.conf import settings
from requests import Response

from .classification import SourcePull


@dataclass(frozen=True)
class ListingsPage:
    listings: list[dict[str, Any]]
    subtotal: int
    total: int | None
    page_index: int


class YGLClient:
    def __init__(self, api_key: str | None = None, api_url: str | None = None) -> None:
        self.api_key = api_key if api_key is not None else settings.YGL_API_KEY
        self.api_url = api_url or settings.YGL_API_URL

    def _decode_json(self, response: Response) -> dict[str, Any]:
        try:
            data = response.json()
        except ValueError as exc:
            content_type = response.headers.get("content-type", "unknown")
            snippet = response.text[:500].replace(self.api_key, "[redacted]") if self.api_key else response.text[:500]
            raise ValueError(
                "YGL API returned a non-JSON response. "
                f"HTTP {response.status_code}, content-type={content_type}, body preview={snippet!r}"
            ) from exc
        if not isinstance(data, dict):
            raise ValueError(f"YGL API returned JSON {type(data).__name__}, expected an object.")
        return data

    def fetch_page(self, pull: SourcePull, page_index: int) -> ListingsPage:
        params: dict[str, Any] = {
            "key": self.api_key,
            "request_type": "JSON",
            "detailLevel": 2,
            "page_count": settings.YGL_PAGE_SIZE,
            "page_index": page_index,
            "city_neighborhood": settings.YGL_CITY_NEIGHBORHOOD,
            **pull.params,
        }
        if settings.YGL_ADVANCED_ACCESS:
            params["include_landlord_info"] = 1
        response = requests.get(self.api_url, params=params, timeout=60)
        response.raise_for_status()
        data = self._decode_json(response)
        return ListingsPage(
            listings=data.get("listings") or [],
            subtotal=int(data.get("subTotal") or data.get("SubTotal") or 0),
            total=data.get("total") or data.get("Total"),
            page_index=int(data.get("pageIndex") or data.get("PageIndex") or page_index),
        )
