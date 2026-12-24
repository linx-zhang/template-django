from django.conf import settings
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from config.exceptions import Conflict, Unprocessable

from . import s3, services
from .models import Asset


def asset_payload(asset: Asset) -> dict:
    return {
        "id": str(asset.id),
        "filename": asset.filename,
        "content_type": asset.content_type,
        "size": asset.size,
        "status": asset.status,
        "created_at": asset.created_at,
        "uploaded_at": asset.uploaded_at,
    }


def owned_asset(user, asset_id):
    return Asset.objects.filter(pk=asset_id, owner=user).first()


class UsageView(APIView):
    def get(self, request):
        used = services.used_bytes(request.user)
        quota = services.quota_for(request.user)
        return Response(
            {"used_bytes": used, "quota_bytes": quota, "remaining_bytes": max(quota - used, 0)}
        )


class AssetListView(APIView):
    def get(self, request):
        limit = min(max(int(request.query_params.get("limit", 20)), 1), 100)
        offset = max(int(request.query_params.get("offset", 0)), 0)
        queryset = Asset.objects.filter(owner=request.user)
        total = queryset.count()
        items = [asset_payload(asset) for asset in queryset[offset : offset + limit]]
        return Response({"items": items, "total": total, "limit": limit, "offset": offset})

    def post(self, request):
        try:
            asset = services.create_upload(
                user=request.user,
                filename=str(request.data.get("filename") or ""),
                content_type=str(request.data.get("content_type") or ""),
                size=int(request.data.get("size") or 0),
            )
        except (TypeError, ValueError) as exc:
            raise Unprocessable(str(exc)) from exc
        except OverflowError as exc:
            raise Conflict(str(exc)) from exc
        if asset.upload_id:
            return Response(
                {
                    "asset": asset_payload(asset),
                    "mode": "multipart",
                    "part_size": asset.part_size,
                    "part_count": services.part_count(asset.size, asset.part_size),
                    "expires_in": settings.S3_PRESIGN_EXPIRES,
                },
                status=status.HTTP_201_CREATED,
            )
        return Response(
            {
                "asset": asset_payload(asset),
                "mode": "put",
                "upload_url": s3.presign_put(asset.key, asset.content_type, asset.size),
                "method": "PUT",
                "headers": {"Content-Type": asset.content_type},
                "expires_in": settings.S3_PRESIGN_EXPIRES,
            },
            status=status.HTTP_201_CREATED,
        )


class PartUrlView(APIView):
    def post(self, request, asset_id):
        asset = owned_asset(request.user, asset_id)
        if asset is None:
            raise NotFound("Asset not found")
        if asset.status != Asset.Status.PENDING or not asset.upload_id or not asset.part_size:
            raise Conflict("Asset is not a pending multipart upload")
        part_number = int(request.data.get("part_number") or 0)
        size = int(request.data.get("size") or 0)
        count = services.part_count(asset.size, asset.part_size)
        if part_number < 1 or part_number > count:
            raise Unprocessable("part_number is out of range")
        if size != services.expected_part_size(asset.size, asset.part_size, part_number, count):
            raise Unprocessable("part size does not match declared upload")
        return Response(
            {
                "part_number": part_number,
                "upload_url": s3.presign_part(asset.key, asset.upload_id, part_number, size),
                "method": "PUT",
                "expires_in": settings.S3_PRESIGN_EXPIRES,
            }
        )


class CompleteView(APIView):
    def post(self, request, asset_id):
        asset = owned_asset(request.user, asset_id)
        if asset is None:
            raise NotFound("Asset not found")
        try:
            asset = services.complete_upload(asset)
        except FileNotFoundError as exc:
            raise Conflict(str(exc)) from exc
        except ValueError as exc:
            raise Unprocessable(str(exc)) from exc
        return Response(asset_payload(asset))


class DownloadView(APIView):
    def get(self, request, asset_id):
        asset = owned_asset(request.user, asset_id)
        if asset is None or asset.status not in {Asset.Status.UPLOADED, Asset.Status.ATTACHED}:
            raise NotFound("Asset not found")
        return Response(
            {
                "id": str(asset.id),
                "filename": asset.filename,
                "url": s3.presign_get(asset.key, asset.filename),
                "expires_in": settings.S3_PRESIGN_EXPIRES,
            }
        )


class AssetDetailView(APIView):
    def delete(self, request, asset_id):
        asset = owned_asset(request.user, asset_id)
        if asset is None:
            raise NotFound("Asset not found")
        try:
            services.delete_asset(asset)
        except ValueError as exc:
            raise Conflict(str(exc)) from exc
        return Response(status=status.HTTP_204_NO_CONTENT)
