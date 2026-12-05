"""
API Route: /api/upload
Demonstrates file uploads, listing, and deletion with nextpy.utils.file_upload.

  POST /api/upload            multipart/form-data with field "file"
                              optional field "directory" (default "general")
  POST /api/upload?action=delete   form field "path" removes a file
  GET  /api/upload?directory=avatars   lists uploaded files

For typed FastAPI-style routes (UploadFile, FileResponse, StreamingResponse)
use the nx.api router in api.py instead — it is a real APIRouter.
"""

from nextpy.utils import file_upload


async def get(request, params):
    """GET /api/upload — list uploaded files."""
    directory = (request.query_params.get("directory") or "").strip()
    try:
        files = file_upload.list_uploads(directory)
        return {"files": files, "total": len(files)}
    except ValueError as e:
        return {"success": False, "error": str(e)}


async def post(request, params):
    """POST /api/upload — upload a file, or delete one with ?action=delete."""
    action = request.query_params.get("action", "")

    try:
        form = await request.form()

        if action == "delete":
            path = form.get("path", "")
            deleted = await file_upload.delete_file(path)
            return {"success": deleted, "deleted": path}

        upload = form.get("file")
        if upload is None or not hasattr(upload, "read"):
            return {"success": False, "error": "Missing 'file' field in multipart form"}

        directory = (
            form.get("directory")
            or request.query_params.get("directory")
            or "general"
        )

        # image=1 (form field or ?image=1) → WebP + responsive variants
        wants_image = (
            str(form.get("image", "")).lower() in {"1", "true", "yes"}
            or request.query_params.get("image", "").lower() in {"1", "true", "yes"}
        )
        if wants_image:
            from nextpy.utils import images
            result = await images.save_image(upload, directory=directory)
            return {"success": True, "image": result}

        saved = await file_upload.upload_file(upload, directory=directory)
        return {
            "success": True,
            "path": saved,
            "url": file_upload.get_upload_url(saved),
        }
    except ValueError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e)}
