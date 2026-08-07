#!/usr/bin/env python3
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "audit"


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def line_ref(path: Path, line: int | None = None) -> str:
    return f"{rel(path)}:{line}" if line else rel(path)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def run(cmd: list[str], cwd: Path = ROOT, timeout: int = 120) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            text=True,
            capture_output=True,
            timeout=timeout,
        )
        return proc.returncode, (proc.stdout + proc.stderr).strip()
    except Exception as exc:
        return 999, f"{type(exc).__name__}: {exc}"


def two_level_inventory() -> list[dict[str, str | int]]:
    rows = []
    for path in sorted([ROOT, *[p for p in ROOT.iterdir() if p.is_dir() and p.name not in {".git", "node_modules", ".next", ".venv", "__pycache__"}]]):
        if path == ROOT:
            display = "."
        else:
            display = rel(path)
        files = [p for p in path.rglob("*") if p.is_file() and not any(part in {".git", "node_modules", ".next", ".venv", "__pycache__"} for part in p.parts)]
        size = sum(p.stat().st_size for p in files if p.exists())
        rows.append({"path": display, "files": len(files), "bytes": size})
        if path != ROOT:
            for child in sorted([p for p in path.iterdir() if p.is_dir() and p.name not in {".git", "node_modules", ".next", ".venv", "__pycache__"}]):
                child_files = [p for p in child.rglob("*") if p.is_file() and not any(part in {".git", "node_modules", ".next", ".venv", "__pycache__"} for part in p.parts)]
                rows.append({"path": rel(child), "files": len(child_files), "bytes": sum(p.stat().st_size for p in child_files if p.exists())})
    return rows


def literal(node: ast.AST) -> str:
    if isinstance(node, ast.Constant):
        return str(node.value)
    if isinstance(node, ast.JoinedStr):
        parts = []
        for value in node.values:
            if isinstance(value, ast.Constant):
                parts.append(str(value.value))
            elif isinstance(value, ast.FormattedValue):
                parts.append("{" + ast.unparse(value.value) + "}")
        return "".join(parts)
    try:
        return ast.unparse(node)
    except Exception:
        return ""


def router_prefix(path: Path) -> str:
    try:
        tree = ast.parse(read(path))
    except Exception:
        return ""
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "router" for t in node.targets):
            if isinstance(node.value, ast.Call):
                for kw in node.value.keywords:
                    if kw.arg == "prefix":
                        return literal(kw.value)
    return ""


def main_prefixes() -> dict[str, dict[str, str | bool]]:
    main = ROOT / "backend/app/main.py"
    text = read(main)
    mapping: dict[str, dict[str, str | bool]] = {}
    router_re = re.compile(r"app\.include_router\(([^,\n]+)\.router(?:,|\))(?P<body>.*?)\)", re.S)
    for m in router_re.finditer(text):
        mod = m.group(1).strip()
        body = m.group("body")
        prefix_match = re.search(r"prefix\s*=\s*([^,\n\)]+)", body)
        prefix = prefix_match.group(1).strip() if prefix_match else ""
        prefix = prefix.replace('f"{api_prefix}', "/api/v1").replace('f"{api_prefix}/', "/api/v1/").replace('"', "").replace("'", "")
        prefix = prefix.replace("{api_prefix}", "/api/v1").replace("api_prefix", "/api/v1")
        protected = "protected_dependencies" in body or "Depends(get_current_user)" in body
        mapping[mod] = {"prefix": prefix, "protected": protected}
    # multi-line youth_ml special case
    mapping["youth_ml"] = {"prefix": "/api/v1/youth-ml", "protected": True}
    return mapping


def endpoints() -> list[dict[str, str]]:
    prefixes = main_prefixes()
    rows = []
    files = sorted((ROOT / "backend/app/routers").glob("*.py")) + [ROOT / "backend/app/ml/api/endpoints.py"]
    method_names = {"get", "post", "put", "patch", "delete"}
    for path in files:
        mod = path.stem
        if path.name == "endpoints.py":
            mod = "youth_ml"
        try:
            tree = ast.parse(read(path))
        except Exception as exc:
            rows.append({"router": mod, "method": "PARSE_ERROR", "path": "", "auth": "", "validated": "", "ref": f"{rel(path)}:1 {exc}"})
            continue
        local_prefix = router_prefix(path)
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for dec in node.decorator_list:
                if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute) and dec.func.attr in method_names:
                    if not (isinstance(dec.func.value, ast.Name) and dec.func.value.id == "router"):
                        continue
                    route = literal(dec.args[0]) if dec.args else ""
                    method = dec.func.attr.upper()
                    base = str(prefixes.get(mod, {}).get("prefix", ""))
                    full = (base + local_prefix + route).replace("//", "/")
                    if full.endswith("/") and full != "/":
                        full = full[:-1]
                    protected = bool(prefixes.get(mod, {}).get("protected", False))
                    fn_src = ast.get_source_segment(read(path), node) or ""
                    has_current = "get_current_user" in fn_src or "current_user" in fn_src
                    # questionnaires has public endpoints and endpoint-level auth.
                    auth = "yes" if protected or has_current else "no"
                    if "public/" in route:
                        auth = "no/public-token"
                    validated = "yes"
                    if any(isinstance(arg.annotation, ast.Name) and arg.annotation.id in {"dict", "Request"} for arg in node.args.args):
                        validated = "partial/raw"
                    if "UploadFile" in fn_src or "File(" in fn_src or "Form(" in fn_src:
                        validated = "partial/file-form"
                    if not any("response_model" == kw.arg for kw in dec.keywords):
                        validated = "partial/no-response-model" if validated == "yes" else validated
                    rows.append({
                        "router": mod,
                        "method": method,
                        "path": full or (local_prefix + route),
                        "auth": auth,
                        "validated": validated,
                        "ref": line_ref(path, node.lineno),
                    })
    # app-level endpoints
    main = ROOT / "backend/app/main.py"
    for line, method, route in [(156, "GET", "/healthz"), (162, "GET", "/readyz"), (240, "GET", "/metrics"), (380, "GET", "/")]:
        rows.append({"router": "main", "method": method, "path": route, "auth": "no", "validated": "n/a", "ref": line_ref(main, line)})
    return sorted(rows, key=lambda r: (r["path"], r["method"]))


def frontend_routes() -> list[dict[str, str]]:
    rows = []
    for p in sorted((ROOT / "frontend/app").rglob("page.tsx")):
        route = "/" + rel(p.parent).removeprefix("frontend/app").strip("/")
        route = route.replace("page.tsx", "").replace("/index", "")
        if route == "/":
            route = "/"
        text = read(p)
        uses_ds = "ng-" in text or "nextgoal-design-system" in text
        hardcoded = bool(re.search(r"#[0-9a-fA-F]{3,8}|style=\{\{|bg-(blue|red|green|gray|white|amber|yellow|purple|violet)|text-(blue|red|green|gray|white|amber|yellow|purple|violet)", text))
        mock = "mock" in text.lower()
        rows.append({"route": route, "design_system": "yes" if uses_ds else "no", "hardcoded_styles": "yes" if hardcoded else "no", "mock": "yes" if mock else "no", "ref": line_ref(p, 1)})
    return rows


def mobile_routes() -> list[dict[str, str]]:
    rows = []
    for p in sorted((ROOT / "mobile/app").rglob("*.tsx")):
        route = "/" + rel(p).removeprefix("mobile/app/").removesuffix(".tsx")
        route = route.replace("(tabs)/", "").replace("index", "").replace("_layout", "_layout")
        text = read(p)
        calls_api = "getMobile" in text or "submitMobile" in text or "loginMobile" in text or "api" in text
        mock = "Mock" in text or "mock" in text
        rows.append({"screen": route, "api_calls": "yes" if calls_api else "no", "mock_data": "yes" if mock else "no", "ref": line_ref(p, 1)})
    return rows


def models_and_migrations() -> tuple[list[str], list[str], list[str]]:
    models = []
    for p in sorted((ROOT / "backend/app/models").glob("*.py")):
        text = read(p)
        for m in re.finditer(r"^class\s+(\w+)\([^)]*Base[^)]*\):", text, re.M):
            line = text[:m.start()].count("\n") + 1
            tab = re.search(r"__tablename__\s*=\s*['\"]([^'\"]+)", text[m.start():m.start()+800])
            models.append(f"- `{tab.group(1) if tab else m.group(1)}` via `{m.group(1)}` at {line_ref(p, line)}")
    migrations = [f"- {line_ref(p, 1)}" for p in sorted((ROOT / "backend/alembic/versions").glob("*.py"))]
    root_migrations = [f"- {line_ref(p, 1)}" for p in sorted((ROOT / "alembic/versions").glob("*.py"))]
    return models, migrations, root_migrations


def dependency_summary() -> list[str]:
    lines = []
    for p in [ROOT / "backend/requirements.txt", ROOT / "pyproject.toml", ROOT / "frontend/package.json", ROOT / "mobile/package.json"]:
        if not p.exists():
            continue
        text = read(p)
        if p.name == "package.json":
            data = json.loads(text)
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            loose = [f"{k}@{v}" for k, v in deps.items() if str(v).startswith(("^", "~", "*")) or str(v) == "latest"]
            lines.append(f"- {line_ref(p, 1)}: {len(deps)} deps; loose ranges: {len(loose)} ({', '.join(loose[:12])}{'...' if len(loose)>12 else ''})")
        elif p.name == "requirements.txt":
            reqs = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
            unpinned = [r for r in reqs if "==" not in r and " @ " not in r]
            lines.append(f"- {line_ref(p, 1)}: {len(reqs)} requirements; non-`==` pinned: {len(unpinned)} ({', '.join(unpinned[:12])}{'...' if len(unpinned)>12 else ''})")
        else:
            lines.append(f"- {line_ref(p, 1)} present")
    return lines


def docker_summary() -> list[str]:
    files = [ROOT / "docker-compose.yml", ROOT / "docker-compose.prod.yml", ROOT / "infra/docker-compose.yml", ROOT / "Dockerfile", ROOT / "backend/Dockerfile", ROOT / "frontend/Dockerfile"]
    lines = []
    for p in files:
        if not p.exists():
            continue
        text = read(p)
        ports = re.findall(r"^\s*-\s*['\"]?([0-9.:]+:[0-9]+)['\"]?", text, re.M)
        images = re.findall(r"^\s*image:\s*([^\n]+)", text, re.M)
        health = len(re.findall(r"healthcheck:", text))
        restart = len(re.findall(r"restart:", text))
        vols = len(re.findall(r"^\s*-\s*[^#\n]*:", text, re.M))
        lines.append(f"- {line_ref(p, 1)}: images={images[:8]}, ports={ports}, healthcheck={health}, restart={restart}, volume-like entries={vols}")
    return lines


def markdown_table(headers: list[str], rows: list[dict[str, str | int]], limit: int | None = None) -> str:
    selected = rows if limit is None else rows[:limit]
    out = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in selected:
        out.append("| " + " | ".join(str(row.get(h, "")).replace("\n", " ") for h in headers) + " |")
    return "\n".join(out)


def write_phase1() -> None:
    inv = two_level_inventory()
    eps = endpoints()
    fr = frontend_routes()
    mr = mobile_routes()
    models, migrations, root_migrations = models_and_migrations()
    out = []
    out.append("# 01 - Inventario Completo\n")
    out.append("Generato da analisi statica locale del repo. Le righe `ref` puntano al sorgente verificato.\n")
    out.append("## Albero repo a 2 livelli\n")
    out.append(markdown_table(["path", "files", "bytes"], inv))
    out.append("\n## Backend - endpoint FastAPI\n")
    out.append("Prefisso API ricavato da `backend/app/main.py:296-371`. `auth=yes` include dipendenza globale o `Depends(get_current_user)` nel singolo endpoint; `no/public-token` indica endpoint pubblico con token nel path.\n")
    out.append(markdown_table(["router", "method", "path", "auth", "validated", "ref"], eps))
    out.append("\n## Frontend - route Next.js\n")
    out.append("`design_system=yes` significa presenza di classi `ng-*`; `hardcoded_styles=yes` segnala colori hex, inline style o Tailwind legacy nel file.\n")
    out.append(markdown_table(["route", "design_system", "hardcoded_styles", "mock", "ref"], fr))
    out.append("\n## Mobile Expo - schermate\n")
    out.append(markdown_table(["screen", "api_calls", "mock_data", "ref"], mr))
    out.append("\n## Database - modelli e migrations\n")
    out.append(f"- Modelli SQLAlchemy trovati: {len(models)}\n")
    out.extend(models)
    out.append("\n### Alembic backend\n")
    out.extend(migrations)
    out.append("\n### Alembic root separato\n")
    out.extend(root_migrations)
    out.append("\nNota: presenza di due alberi Alembic (`alembic/` e `backend/alembic/`) da riconciliare: `alembic/versions/001_enable_rls_multi_tenant.py:1` e `backend/alembic/versions/26557e0037df_initial_schema.py:1`.\n")
    out.append("\n## Docker\n")
    out.extend(docker_summary())
    out.append("\n## Dipendenze\n")
    out.extend(dependency_summary())
    out.append("\n## Evidenze chiave fase 1\n")
    out.append("- FastAPI registra router protetti globalmente in `backend/app/main.py:300-371`, ma `mobile.router` non ha dipendenza globale e protegge solo alcuni endpoint a livello funzione (`backend/app/main.py:303`, `backend/app/routers/mobile.py:452`).")
    out.append("- `players.router` e altri router sono protetti dal main, ma `players.py` continua a usare una demo organization hardcoded (`backend/app/routers/players.py:33`, `backend/app/routers/players.py:49`).")
    out.append("- Questionnaires è montato senza protezione globale per supportare public token (`backend/app/main.py:370-371`); le route CRUD usano `get_current_user` ma richiamano ancora `get_demo_org_id` (`backend/app/routers/questionnaires.py:49`, `backend/app/routers/questionnaires.py:60`).")
    out.append("- Mobile ha schermate native ma molte partono da mock/fallback (`mobile/src/lib/api.ts:148`, `mobile/app/(tabs)/dashboard.tsx:17`, `mobile/app/teams/index.tsx:10`).")
    out.append("- Docker espone porte di infrastruttura in compose; dettagli nella sezione Docker generata da `docker-compose.yml:1` e `docker-compose.prod.yml:1`.")
    (AUDIT / "01-inventario.md").write_text("\n".join(out) + "\n", encoding="utf-8")


def main() -> None:
    write_phase1()


if __name__ == "__main__":
    main()
