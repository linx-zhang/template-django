from datetime import timedelta

from botocore.exceptions import ClientError
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from . import s3
from .models import Asset

ACTIVE = (Asset.Status.PENDING, Asset.Status.UPLOADED, Asset.Status.ATTACHED)


def quota_for(user) -> int:
    return user.storage_quota_bytes or settings.STORAGE_USER_QUOTA_BYTES


def used_bytes(user) -> int:
    total = Asset.objects.filter(owner=user, status__in=ACTIVE).aggregate(total=Sum("size"))[
        "total"
    ]
    return int(total or 0)


def validate_upload(content_type: str, size: int) -> None:
    if content_type not in settings.STORAGE_ALLOWED_CONTENT_TYPES:
        raise ValueError("content type is not allowed")
    if size <= 0 or size > settings.STORAGE_MAX_FILE_BYTES:
        raise ValueError("file exceeds max size")


def part_count(size: int, part_size: int) -> int:
    return (size + part_size - 1) // part_size


def expected_part_size(total: int, part_size: int, part_number: int, count: int) -> int:
    if part_number < count:
        return part_size
    return total - part_size * (count - 1)


@transaction.atomic
def create_upload(*, user, filename: str, content_type: str, size: int) -> Asset:
    validate_upload(content_type, size)
    get_user_model().objects.select_for_update().get(pk=user.pk)
    if used_bytes(user) + size > quota_for(user):
        raise OverflowError("storage quota exceeded")
    multipart = size > settings.S3_MULTIPART_THRESHOLD
    asset = Asset.objects.create(
        owner=user,
        key=s3.make_object_key(user.pk, filename),
        filename=s3.safe_filename(filename),
        content_type=content_type,
        size=size,
        part_size=settings.S3_MULTIPART_PART_SIZE if multipart else None,
    )
    if multipart:
        asset.upload_id = s3.create_multipart(asset.key, content_type)
        asset.save(update_fields=["upload_id", "updated_at"])
    return asset


def abandon(asset: Asset) -> None:
    s3.delete_object(asset.key, asset.upload_id)
    asset.status = Asset.Status.ABANDONED
    asset.deleted_at = timezone.now()
    asset.object_deleted_at = timezone.now()
    asset.upload_id = None
    asset.save(
        update_fields=["status", "deleted_at", "object_deleted_at", "upload_id", "updated_at"]
    )


@transaction.atomic
def complete_upload(asset: Asset) -> Asset:
    asset = Asset.objects.select_for_update().get(pk=asset.pk)
    if asset.status != Asset.Status.PENDING:
        raise ValueError("asset is not pending")
    if asset.upload_id:
        try:
            parts = s3.list_parts(asset.key, asset.upload_id)
        except ClientError as exc:
            raise FileNotFoundError("multipart upload not found in storage") from exc
        count = part_count(asset.size, asset.part_size)
        parts = sorted(parts, key=lambda item: item["PartNumber"])
        if len(parts) != count:
            raise FileNotFoundError("multipart upload is incomplete")
        for index, part in enumerate(parts, start=1):
            expected = expected_part_size(asset.size, asset.part_size, index, count)
            if part["PartNumber"] != index or int(part.get("Size") or 0) != expected:
                raise ValueError("multipart part size does not match declared upload")
        s3.complete_multipart(asset.key, asset.upload_id, parts)
        asset.upload_id = None
    try:
        head = s3.head_object(asset.key)
    except ClientError as exc:
        raise FileNotFoundError("object not found in storage") from exc
    actual_size = int(head.get("ContentLength") or 0)
    actual_type = head.get("ContentType") or asset.content_type
    if actual_size != asset.size or actual_type != asset.content_type:
        abandon(asset)
        raise ValueError("uploaded object does not match declared size or type")
    asset.status = Asset.Status.UPLOADED
    asset.uploaded_at = timezone.now()
    asset.save(update_fields=["status", "uploaded_at", "upload_id", "updated_at"])
    return asset


@transaction.atomic
def mark_attached(asset: Asset) -> Asset:
    asset = Asset.objects.select_for_update().get(pk=asset.pk)
    if asset.status not in {Asset.Status.UPLOADED, Asset.Status.ATTACHED}:
        raise ValueError("asset is not uploaded")
    asset.status = Asset.Status.ATTACHED
    asset.save(update_fields=["status", "updated_at"])
    return asset


@transaction.atomic
def release_attachment(asset: Asset) -> Asset:
    asset = Asset.objects.select_for_update().get(pk=asset.pk)
    if asset.status == Asset.Status.ATTACHED:
        asset.status = Asset.Status.UPLOADED
        asset.save(update_fields=["status", "updated_at"])
    return asset


def delete_asset(asset: Asset) -> None:
    if asset.status == Asset.Status.ATTACHED:
        raise ValueError("asset is attached")
    abandon(asset)


def cleanup_assets() -> dict[str, int]:
    cutoff = timezone.now() - timedelta(seconds=settings.S3_PRESIGN_EXPIRES * 2)
    abandoned = 0
    stale = Asset.objects.filter(status=Asset.Status.PENDING, created_at__lt=cutoff)
    for asset in stale:
        abandon(asset)
        abandoned += 1
    return {"abandoned": abandoned}
