from smart_crop_service import CheckoutRequest, service_from_environment


def main() -> None:
    image = {
        "base64": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
    }
    request = CheckoutRequest("order-1042", image, ("1:1", "4:3"))
    service = service_from_environment()
    print(f"Bucket: {service.bucket}")
    result = service.prepare_checkout(request)
    print(result.receipt)
    print(result.customer_update)


if __name__ == "__main__":
    main()
