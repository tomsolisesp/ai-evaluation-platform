import json, os, sqlite3, uuid
from pathlib import Path
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from .core import evaluate


class Case(BaseModel):
    id: str = Field(min_length=1, max_length=100)
    prompt: str = Field(min_length=1, max_length=4000)
    expected: str = Field(min_length=1, max_length=1000)


class Run(BaseModel):
    cases: list[Case] = Field(min_length=1, max_length=100)
    models: list[str] = Field(min_length=1, max_length=5)


def create_app(db_path=None, runner=evaluate):
    app = FastAPI(title="AI evaluation platform", version="0.1.0")
    path = Path(db_path or os.getenv("EVALUATION_DB", "runs.sqlite3"))
    path.parent.mkdir(exist_ok=True, parents=True)
    with sqlite3.connect(path) as c:
        c.execute(
            "CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, created_at TEXT, result TEXT)"
        )

    @app.get("/")
    def home():
        return FileResponse(Path(__file__).parents[1] / "index.html")

    @app.get("/models")
    def models():
        return [
            s.strip()
            for s in os.getenv("EVALUATION_MODELS", "local").split(",")
            if s.strip()
        ]

    @app.post("/runs", status_code=201)
    def run(request: Run):
        if len({c.id for c in request.cases}) != len(request.cases):
            raise HTTPException(422, "Case IDs must be unique")
        if len(set(request.models)) != len(request.models) or set(request.models) - set(
            models()
        ):
            raise HTTPException(422, "Choose distinct configured models")
        prices = json.loads(os.getenv("EVALUATION_PRICES", "{}"))
        rows = runner(
            [c.model_dump() for c in request.cases],
            request.models,
            os.getenv("EVALUATION_ENDPOINT", "http://127.0.0.1:18086"),
            prices=prices,
            key=os.getenv("EVALUATION_API_KEY"),
        )
        rid = uuid.uuid4().hex
        record = {
            "id": rid,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "rows": rows,
        }
        with sqlite3.connect(path) as c:
            c.execute(
                "INSERT INTO runs VALUES (?,?,?)",
                (rid, record["created_at"], json.dumps(record)),
            )
        return record

    @app.get("/runs")
    def runs():
        with sqlite3.connect(path) as c:
            return [
                {"id": row[0], "created_at": row[1]}
                for row in c.execute(
                    "SELECT id,created_at FROM runs ORDER BY created_at DESC LIMIT 100"
                )
            ]

    @app.get("/runs/{rid}")
    def get(rid: str):
        with sqlite3.connect(path) as c:
            row = c.execute("SELECT result FROM runs WHERE id=?", (rid,)).fetchone()
        if not row:
            raise HTTPException(404, "Run not found")
        return json.loads(row[0])

    return app


app = create_app()
