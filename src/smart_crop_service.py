from __future__ import annotations

import base64
import json
import os
import time
import uuid
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Protocol, Sequence


class InfraiError(RuntimeError):
    def __init__(self, error: Any, status: int):
        super().__init__(str(error))
        self.error = error
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str, base_url="https://api.infrai.cc/v1"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        payload = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(
            self.base_url + path.removeprefix("/v1"),
            data=payload,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method=method,
        )
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    status = response.status
                    raw = response.read()
            except urllib.error.HTTPError as exc:
                status = exc.code
                raw = exc.read()
                retry_after = exc.headers.get("Retry-After")
                if status == 429 and attempt < 3:
                    time.sleep(float(retry_after) if retry_after else 2**attempt)
                    continue
            except urllib.error.URLError as exc:
                raise RuntimeError(f"Infrai transport error: {exc.reason}") from exc

            envelope = json.loads(raw.decode())
            if not envelope.get("ok"):
                raise InfraiError(envelope.get("error", "request rejected"), status)
            if status >= 500:
                raise RuntimeError(f"Infrai service response: {status}")
            return envelope.get("data")
        raise RuntimeError("Infrai request retry budget exhausted")

    def create_bucket(self, name: str) -> Any:
        return self.request("POST", "/v1/storage/bucket/create", {"name": name})

    def smart_crop(self, image: str, aspect: str) -> Any:
        return self.request("POST", "/v1/image/smart_crop", {"image": image, "aspect": aspect})

    def presign_put(self, bucket: str, key: str, content_type: str = "image/jpeg") -> str:
        data = self.request(
            "POST",
            f"/v1/storage/object/presign/{bucket}/{key}",
            {"op": "put", "expires_seconds": 900, "content_type": content_type},
        )
        return str(data["url"])


class CropClient(Protocol):
    def create_bucket(self, name: str) -> Any:
        pass

    def smart_crop(self, image: str, aspect: str) -> Any:
        pass

    def presign_put(self, bucket: str, key: str, content_type: str = "image/jpeg") -> str:
        pass


@dataclass(frozen=True)
class CheckoutRequest:
    order_id: str
    image_base64: str
    aspects: Sequence[str]


@dataclass(frozen=True)
class OrderResult:
    order_id: str
    variant_keys: tuple[str, ...]
    receipt: str
    customer_update: str


class OrderImageService:
    def __init__(self, client: CropClient, bucket: str = "order-images"):
        self.client = client
        self.bucket = bucket

    def prepare_checkout(self, request: CheckoutRequest) -> OrderResult:
        self.client.create_bucket(self.bucket)
        keys: list[str] = []
        for aspect in request.aspects:
            cropped = self.client.smart_crop(request.image_base64, aspect)
            if isinstance(cropped, dict):
                if "image" in cropped:
                    variant = cropped["image"]
                else:
                    variant = cropped["url"].split(",", 1)[1]
            else:
                variant = str(cropped)
            key = f"{request.order_id}/{aspect.replace(':', '-')}.jpg"
            upload_url = self.client.presign_put(self.bucket, key)
            self._put_variant(upload_url, variant)
            keys.append(key)
        joined = ", ".join(keys)
        return OrderResult(
            request.order_id,
            tuple(keys),
            f"Receipt {request.order_id}: variants {joined}",
            f"Order {request.order_id} is fulfilled with image variants {joined}",
        )

    @staticmethod
    def _put_variant(url: str, image: str) -> None:
        request = urllib.request.Request(url, data=base64.b64decode(image), method="PUT")
        request.add_header("Content-Type", "image/jpeg")
        with urllib.request.urlopen(request, timeout=30):
            return


def service_from_environment() -> OrderImageService:
    key = os.environ.get("INFRAI_API_KEY")
    if not key:
        raise RuntimeError("Set INFRAI_API_KEY before running the service")
    bucket = os.environ.get("INFRAI_BUCKET_NAME") or f"order-images-{uuid.uuid4().hex[:12]}"
    return OrderImageService(InfraiClient(key), bucket=bucket)
