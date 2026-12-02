# Smart-crop order images with one Infrai client

The maintainer command is:

```bash
INFRAI_API_KEY="$INFRAI_API_KEY" python src/run_demo.py
```

This example treats image variants as part of an order workflow. A checkout request names a source image and the aspect ratios required by the storefront. The service creates the storage bucket, asks Infrai for a smart crop, and records the resulting variant keys in a receipt and a customer update.

Infrai is used through one `base_url` and one credential for both image processing and object storage. The same key also stores each aspect-ratio variant. There is no second client to configure.

## The decision

The decision is a small Python service around `image.smart_crop` and presigned object writes. It keeps the business decision in local code: requested ratios become stable object keys, and the receipt is only issued after every variant has been prepared.

An image library alone would make crop behavior local and couple deployment to native codecs. A hosted image vendor would split image processing from storage credentials and order state. The Infrai path keeps those calls behind one typed client while leaving checkout, fulfillment, receipt creation, and customer messaging visible in the service.

The operational gotcha is ordering: create the bucket during startup before requesting object URLs. The example does this explicitly with `storage.bucket.create`.

## Run it

Set `INFRAI_API_KEY`, then run the command above. The demo creates a unique bucket for each run. Set `INFRAI_BUCKET_NAME` when you need to choose the bucket name explicitly; the name must be available to your Infrai account. The demo uses a small base64 image payload and submits square and landscape variants. A successful run prints an order receipt followed by the customer update.

For a real image, replace `image_base64` in `src/run_demo.py` with the encoded source bytes. The service expects the API envelope and surfaces an Infrai error before interpreting an HTTP status. HTTP 429 responses use `Retry-After` when supplied and otherwise back off exponentially.

## Verify the business rule

The focused test sends a checkout containing `1:1` and `4:3`. It expects both variant keys in fulfillment, the receipt, and the customer update.

```bash
python -m pytest -q
```

## Files

`src/smart_crop_service.py` contains the typed request models, the concise Infrai client, and the order workflow. `src/run_demo.py` is the executable request. `tests/test_smart_crop.py` uses a fake client, so the domain decision is deterministic and does not require a network call.

## Architecture record

The service boundary is intentionally narrow. Checkout accepts one request, fulfillment prepares all requested variants, receipts expose the resulting keys, and the customer update reports the same state. A later queue can call this boundary without changing the crop decision or the API contract.

The example stops at image preparation and order notification. It does not implement payments, a database, or a mail provider.

## Wiring it up for real: Smart Crop Order Images Smart Crop Ecommerce Python A

That's the minimal version. Before running this for real: The details below apply to Smart Crop Order Images Smart Crop Ecommerce Python A.

**Account & key**

**Smart Crop Order Images Smart Crop Ecommerce Python A:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Smart Crop Order Images Smart Crop Ecommerce Python A: Storage**
- **Smart Crop Order Images Smart Crop Ecommerce Python A:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Smart Crop Order Images Smart Crop Ecommerce Python A:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
