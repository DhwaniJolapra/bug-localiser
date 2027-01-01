"""Projects and investigations, saved in SQLite. API under /api/v1."""
import json
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from buglocaliser.analysis.checkup import checkup
from buglocaliser.analysis.codemap import build_map, read_zip

DB = Path("data/app.db")
router = APIRouter(prefix="/api/v1")


def query(sql: str, *args) -> list[dict]:
    DB.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DB)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("CREATE TABLE IF NOT EXISTS project(id INTEGER PRIMARY KEY, name TEXT, files INT,"
                   " functions INT, links INT, zip BLOB, created TEXT DEFAULT CURRENT_TIMESTAMP)")
        db.execute("CREATE TABLE IF NOT EXISTS investigation(id INTEGER PRIMARY KEY, project_id INT"
                   " REFERENCES project ON DELETE CASCADE, report TEXT, suspects TEXT,"
                   " created TEXT DEFAULT CURRENT_TIMESTAMP)")
        cursor = db.execute(sql, args)
        if sql.startswith("INSERT"):
            return [{"id": cursor.lastrowid}]
        return [dict(row) for row in cursor]


@router.get("/summary")
def summary():
    projects = query("SELECT id,name,files,functions,links,created FROM project ORDER BY id DESC")
    found = query("SELECT i.id,i.project_id,p.name project,i.report,i.suspects,i.created"
                  " FROM investigation i JOIN project p ON p.id=i.project_id ORDER BY i.id DESC")
    for item in found:
        item["suspects"] = json.loads(item["suspects"])
    repeats = Counter((i["project"], path) for i in found for path in {s["path"] for s in i["suspects"][:3]})
    hotspots = [{"project": p, "path": f, "count": n} for (p, f), n in repeats.most_common(5) if n > 1]
    return {"projects": projects, "investigations": found, "hotspots": hotspots}


@router.post("/projects")
async def create_project(name: str, request: Request):
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > 20_000_000:
            raise HTTPException(413, "ZIP is over 20 MB")
    try:
        codemap = build_map(read_zip(bytes(data)))
    except ValueError as error:
        raise HTTPException(400, str(error))
    return query("INSERT INTO project(name,files,functions,links,zip) VALUES(?,?,?,?,?)", name[:80],
                 codemap["files"], len(codemap["functions"]), len(codemap["edges"]), bytes(data))[0]


@router.delete("/projects/{project_id}")
def delete_project(project_id: int):
    query("DELETE FROM project WHERE id=?", project_id)
    return {"ok": True}


@router.get("/projects/{project_id}/checkup")
def project_checkup(project_id: int):
    rows = query("SELECT zip FROM project WHERE id=?", project_id)
    if not rows:
        raise HTTPException(404, "Project not found")
    return {"findings": checkup(read_zip(rows[0]["zip"]))}


class Report(BaseModel):
    report: str = Field(min_length=10, max_length=20000)


@router.post("/projects/{project_id}/investigations")
def create_investigation(project_id: int, body: Report):
    from buglocaliser.web.server import investigate

    rows = query("SELECT zip FROM project WHERE id=?", project_id)
    if not rows:
        raise HTTPException(404, "Project not found")
    suspects = investigate(read_zip(rows[0]["zip"]), body.report)["suspects"]
    return query("INSERT INTO investigation(project_id,report,suspects) VALUES(?,?,?)",
                 project_id, body.report, json.dumps(suspects))[0]
