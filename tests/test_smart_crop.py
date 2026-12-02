import base64

from src.smart_crop_service import CheckoutRequest, OrderImageService


class FakeClient:
    def __init__(self):
        self.created = []
        self.crops = []
        self.urls = []
        self.uploads = []

    def create_bucket(self, name):
        self.created.append(name)

    def smart_crop(self, image, aspect):
        self.crops.append((image, aspect))
        return {"image": base64.b64encode(aspect.encode()).decode()}

    def presign_put(self, bucket, key, content_type="image/jpeg"):
        self.urls.append((bucket, key, content_type))
        return "https://upload.invalid/" + key


def test_checkout_fulfills_every_requested_aspect_and_reports_it(monkeypatch):
    client = FakeClient()
    uploaded = []
    monkeypatch.setattr(
        "src.smart_crop_service.OrderImageService._put_variant",
        staticmethod(lambda url, image: uploaded.append((url, image))),
    )

    result = OrderImageService(client).prepare_checkout(
        CheckoutRequest("order-1042", "source", ("1:1", "4:3"))
    )

    assert client.created == ["order-images"]
    assert result.variant_keys == ("order-1042/1-1.jpg", "order-1042/4-3.jpg")
    assert "order-1042/1-1.jpg" in result.receipt
    assert "order-1042/4-3.jpg" in result.customer_update
    assert len(uploaded) == 2

