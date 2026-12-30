from django.conf import settings


def test_storage_backend_is_s3_compatible():
    assert settings.STORAGES["default"]["BACKEND"] == "storages.backends.s3boto3.S3Boto3Storage"
    assert settings.AWS_STORAGE_BUCKET_NAME
