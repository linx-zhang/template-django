import re
import uuid
from urllib.parse import quote

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError
from django.conf import settings


def _client(endpoint: str):
    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=settings.S3_ACCESS_KEY,
        aws_secret_access_key=settings.S3_SECRET_KEY,
        region_name=settings.S3_REGION,
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
    )


def internal_client():
    return _client(settings.S3_ENDPOINT_URL)


def public_client():
    return _client(settings.S3_PUBLIC_ENDPOINT_URL)


def safe_filename(filename: str) -> str:
    name = (filename or "file").replace("\\", "/").split("/")[-1].strip()
    name = re.sub(r"[^\w.\-]+", "_", name, flags=re.UNICODE)
    return name or "file"


def make_object_key(owner_id, filename: str) -> str:
    return f"uploads/{owner_id}/{uuid.uuid4().hex}/{safe_filename(filename)}"


def ensure_bucket() -> None:
    client = internal_client()
    bucket = settings.S3_BUCKET
    existing = {item["Name"] for item in client.list_buckets().get("Buckets", [])}
    if bucket not in existing:
        client.create_bucket(Bucket=bucket)
    origins = settings.CORS_ALLOWED_ORIGINS or ["http://127.0.0.1:5173"]
    client.put_bucket_cors(
        Bucket=bucket,
        CORSConfiguration={
            "CORSRules": [
                {
                    "AllowedOrigins": origins,
                    "AllowedMethods": ["GET", "PUT", "HEAD"],
                    "AllowedHeaders": ["*"],
                    "ExposeHeaders": ["ETag", "Content-Type", "Content-Length"],
                    "MaxAgeSeconds": 3600,
                }
            ]
        },
    )


def bucket_ready() -> None:
    internal_client().head_bucket(Bucket=settings.S3_BUCKET)


def presign_put(key: str, content_type: str, size: int) -> str:
    return public_client().generate_presigned_url(
        "put_object",
        Params={
            "Bucket": settings.S3_BUCKET,
            "Key": key,
            "ContentType": content_type,
            "ContentLength": size,
        },
        ExpiresIn=settings.S3_PRESIGN_EXPIRES,
        HttpMethod="PUT",
    )


def create_multipart(key: str, content_type: str) -> str:
    response = internal_client().create_multipart_upload(
        Bucket=settings.S3_BUCKET, Key=key, ContentType=content_type
    )
    return response["UploadId"]


def presign_part(key: str, upload_id: str, part_number: int, size: int) -> str:
    return public_client().generate_presigned_url(
        "upload_part",
        Params={
            "Bucket": settings.S3_BUCKET,
            "Key": key,
            "UploadId": upload_id,
            "PartNumber": part_number,
            "ContentLength": size,
        },
        ExpiresIn=settings.S3_PRESIGN_EXPIRES,
        HttpMethod="PUT",
    )


def list_parts(key: str, upload_id: str) -> list[dict]:
    client = internal_client()
    parts: list[dict] = []
    marker = None
    while True:
        kwargs = {"Bucket": settings.S3_BUCKET, "Key": key, "UploadId": upload_id}
        if marker is not None:
            kwargs["PartNumberMarker"] = marker
        response = client.list_parts(**kwargs)
        parts.extend(response.get("Parts") or [])
        if not response.get("IsTruncated"):
            break
        marker = response.get("NextPartNumberMarker")
    return parts


def complete_multipart(key: str, upload_id: str, parts: list[dict]) -> None:
    internal_client().complete_multipart_upload(
        Bucket=settings.S3_BUCKET,
        Key=key,
        UploadId=upload_id,
        MultipartUpload={
            "Parts": [
                {"ETag": part["ETag"], "PartNumber": part["PartNumber"]}
                for part in sorted(parts, key=lambda item: item["PartNumber"])
            ]
        },
    )


def abort_multipart(key: str, upload_id: str) -> None:
    try:
        internal_client().abort_multipart_upload(
            Bucket=settings.S3_BUCKET, Key=key, UploadId=upload_id
        )
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code")
        if code not in {"NoSuchUpload", "404", "NotFound"}:
            raise


def head_object(key: str) -> dict:
    return internal_client().head_object(Bucket=settings.S3_BUCKET, Key=key)


def get_object_bytes(key: str) -> bytes:
    response = internal_client().get_object(Bucket=settings.S3_BUCKET, Key=key)
    return response["Body"].read()


def presign_get(key: str, filename: str) -> str:
    encoded = quote(filename or safe_filename(filename))
    disposition = f"attachment; filename=\"{safe_filename(filename)}\"; filename*=UTF-8''{encoded}"
    return public_client().generate_presigned_url(
        "get_object",
        Params={
            "Bucket": settings.S3_BUCKET,
            "Key": key,
            "ResponseContentDisposition": disposition,
        },
        ExpiresIn=settings.S3_PRESIGN_EXPIRES,
        HttpMethod="GET",
    )


def delete_object(key: str, upload_id: str | None = None) -> None:
    if upload_id:
        abort_multipart(key, upload_id)
    internal_client().delete_object(Bucket=settings.S3_BUCKET, Key=key)
