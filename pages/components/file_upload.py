"""PSX file upload component — drop-in uploader backed by /api/upload.

Usage (register once, then drop into any page/layout):

    from pages.components.file_upload import FileUpload
    register_component('FileUpload', FileUpload)

    <FileUpload endpoint="/api/upload?directory=docs" accept=".png,.jpg,.pdf" />

Props:
  endpoint  POST target (default "/api/upload"); may include ?directory=...
  accept    file-picker filter, e.g. ".png,.jpg,.pdf"
  label     button/label text
  action    optional @server_action name — when set, the file is sent to
            /__nextpy/actions/execute instead of endpoint (server actions
            can touch the DB, run AI inference, etc.)

The component calls ``window.nextpy.uploadFile`` (see
``psx/runtime/js_actions_runtime.py``) which POSTs multipart/form-data,
reports progress via ``nextpy:upload-progress`` / ``nextpy:upload-done``
window events, and writes the resulting URL into the ``status`` state key
that the ``{status}`` binding below renders.
"""

from nextpy.psx import interactive_component, useState, psx


@interactive_component
def FileUpload(props=None):
    props = props or {}
    endpoint = props.get("endpoint", "/api/upload")
    accept = props.get("accept", "")
    label = props.get("label", "Choose file")
    action = props.get("action", "")
    [status, set_status] = useState("No file chosen")

    def handle_file(e):
        if action:
            window.nextpy.callAction(action, e.target.files[0], "status")
        else:
            window.nextpy.uploadFile(e.target.files[0], endpoint, "status")

    return psx(f"""
        <div class="flex flex-col gap-3 p-4 border border-gray-200 rounded-xl bg-white">
            <label class="inline-flex items-center justify-center px-4 py-2 text-sm font-medium text-white bg-black rounded-lg cursor-pointer hover:bg-gray-800 transition-colors">
                {label}
                <input type="file" accept="{accept}" onchange="handle_file" class="hidden" />
            </label>
            <p class="text-sm text-gray-500 truncate">{status}</p>
        </div>
    """)
