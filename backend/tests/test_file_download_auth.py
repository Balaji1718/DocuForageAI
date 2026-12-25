import sys
import types
from pathlib import Path
from unittest.mock import MagicMock

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.testclient import TestClient

# Allow running offline in environments without firebase_admin / reportlab installed
if "firebase_admin" not in sys.modules:
    fb_mod = types.ModuleType("firebase_admin")
    fb_fs = types.ModuleType("firebase_admin.firestore")
    fb_fs.SERVER_TIMESTAMP = object()
    fb_mod.firestore = fb_fs
    sys.modules["firebase_admin"] = fb_mod
    sys.modules["firebase_admin.firestore"] = fb_fs

try:
    import python_multipart  # noqa: F401
except ModuleNotFoundError:
    pm_mod = types.ModuleType("python_multipart")
    pm_mod.__version__ = "0.0.20"
    sys.modules["python_multipart"] = pm_mod

try:
    import reportlab  # noqa: F401
except ModuleNotFoundError:
    for mod_name, attrs in (
        ("services.orchestration_service", {"run_generation_pipeline": MagicMock()}),
        ("services.input_service", {"extract_rules": MagicMock(), "merge_extracted_rules": MagicMock()}),
    ):
        stub = types.ModuleType(mod_name)
        for k, v in attrs.items():
            setattr(stub, k, v)
        sys.modules[mod_name] = stub

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from routes.report_routes import create_report_router  # noqa: E402


class _FakeDoc:
    def __init__(self, doc_id: str, data: dict):
        self.id = doc_id
        self._data = data

    def to_dict(self) -> dict:
        return dict(self._data)


class _FakeQuery:
    def __init__(self, docs):
        self._docs = docs

    def where(self, field: str, op: str, value: str):
        assert op == "=="
        return _FakeQuery([d for d in self._docs if d.to_dict().get(field) == value])

    def stream(self):
        return list(self._docs)


class _FakeDB:
    def __init__(self, docs):
        self._docs = docs

    def collection(self, name: str):
        assert name == "reports"
        return _FakeQuery(self._docs)


def _build_app(output_dir: Path) -> FastAPI:
    docs = [
        _FakeDoc(
            "rep-1",
            {
                "userId": "user-a",
                "pdfUrl": "/files/user-a-report.pdf",
                "docxUrl": "/files/user-a-report.docx",
            },
        ),
        _FakeDoc(
            "rep-2",
            {
                "userId": "user-b",
                "pdfUrl": "/files/user-b-report.pdf",
                "docxUrl": "",
            },
        ),
    ]

    def verify_token(authorization: str | None = Header(default=None)):
        if authorization == "Bearer token-a":
            return {"uid": "user-a"}
        if authorization == "Bearer token-b":
            return {"uid": "user-b"}
        raise HTTPException(status_code=401, detail="Unauthorized")

    app = FastAPI()
    app.include_router(create_report_router(_FakeDB(docs), output_dir, 10000, verify_token))
    return app


def test_get_file_requires_authentication(tmp_path: Path):
    (tmp_path / "user-a-report.pdf").write_bytes(b"%PDF-1.4 test")
    client = TestClient(_build_app(tmp_path))
    res = client.get("/files/user-a-report.pdf")
    assert res.status_code == 401


def test_get_file_blocks_cross_user_access(tmp_path: Path):
    (tmp_path / "user-a-report.pdf").write_bytes(b"%PDF-1.4 test")
    client = TestClient(_build_app(tmp_path))
    res = client.get("/files/user-a-report.pdf", headers={"Authorization": "Bearer token-b"})
    assert res.status_code == 403


def test_get_file_allows_owner_download(tmp_path: Path):
    (tmp_path / "user-a-report.pdf").write_bytes(b"%PDF-1.4 test")
    client = TestClient(_build_app(tmp_path))
    res = client.get("/files/user-a-report.pdf", headers={"Authorization": "Bearer token-a"})
    assert res.status_code == 200
    assert res.content == b"%PDF-1.4 test"


def test_get_file_blocks_path_traversal(tmp_path: Path):
    outside_file = tmp_path.parent / "outside-secret.txt"
    outside_file.write_text("TOP_SECRET_OUTSIDE", encoding="utf-8")
    client = TestClient(_build_app(tmp_path))
    res = client.get("/files/..%2Foutside-secret.txt", headers={"Authorization": "Bearer token-a"})
    assert res.status_code in (400, 403, 404)
    assert "TOP_SECRET_OUTSIDE" not in res.text


def test_get_file_returns_404_when_owned_file_missing(tmp_path: Path):
    docs = [
        _FakeDoc(
            "rep-missing",
            {
                "userId": "user-a",
                "pdfUrl": "/files/missing-report.pdf",
                "docxUrl": "",
            },
        )
    ]

    def verify_token(authorization: str | None = Header(default=None)):
        if authorization == "Bearer token-a":
            return {"uid": "user-a"}
        raise HTTPException(status_code=401, detail="Unauthorized")

    app = FastAPI()
    app.include_router(create_report_router(_FakeDB(docs), tmp_path, 10000, verify_token))
    client = TestClient(app)
    res = client.get("/files/missing-report.pdf", headers={"Authorization": "Bearer token-a"})
    assert res.status_code == 404
