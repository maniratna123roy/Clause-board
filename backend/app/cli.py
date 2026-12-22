"""CLI: init-db | seed | reset. The seed uses the same service functions as the API."""

import argparse
import json
import shutil

from app.core.config import REPO_ROOT, get_settings
from app.core.logging import configure_logging
from app.db import connection as db
from app.db.migrate import apply_migrations
from app.services import cases as cases_service
from app.services import documents as documents_service
from app.services import extraction as extraction_service
from app.services import files as files_service
from app.services import firm as firm_service

SEED_DIR = REPO_ROOT / "database" / "seed"


def _load_seed() -> tuple[dict, dict]:
    seed = json.loads((SEED_DIR / "sample_data" / "seed_data.json").read_text(encoding="utf-8"))
    passwords = json.loads((SEED_DIR / "demo_accounts.json").read_text(encoding="utf-8"))
    return seed, passwords


def _password(passwords: dict, email: str) -> str:
    password = passwords.get(email)
    if password is None:
        raise SystemExit(f"Missing demo password for {email}")
    return password


def init_db() -> None:
    settings = get_settings()
    apply_migrations(settings.database_path)


def seed(with_demo_work: bool = False) -> None:  # noqa: ARG001 (flag arrives with Phase 5)
    seed_pack, passwords = _load_seed()
    manifest = json.loads(
        (SEED_DIR / "sample_data" / "source_manifest.json").read_text(encoding="utf-8")
    )
    sources_dir = SEED_DIR / "sample_data" / "sources"
    with db.write_tx() as conn:
        firm_partners: dict[str, dict] = {}
        for user in seed_pack["users"]:
            firm_partners.setdefault(user["firm_id"], user)
        for firm_row in seed_pack["firms"]:
            partner = firm_partners[firm_row["id"]]
            firm_service.register_firm(
                conn,
                firm_name=firm_row["name"],
                code_prefix=firm_row["code_prefix"],
                partner_name=partner["name"],
                partner_email=partner["email"],
                partner_password=_password(passwords, partner["email"]),
                firm_id=firm_row["id"],
                partner_user_id=partner["id"],
            )
        for user in seed_pack["users"]:
            if user["id"] == firm_partners[user["firm_id"]]["id"]:
                continue
            firm_service.seed_staff_member(
                conn,
                firm_id=user["firm_id"],
                user_id=user["id"],
                name=user["name"],
                email=user["email"],
                password=_password(passwords, user["email"]),
                role=user["firm_role"],
                invited_by=user.get("invited_by"),
            )
        clients: dict[str, dict] = {}
        for client in seed_pack["clients"]:
            actor = firm_partners[client["firm_id"]]["id"]
            firm_service.create_client(
                conn, actor_id=actor, firm_id=client["firm_id"],
                name=client["name"], client_id=client["id"],
            )
            clients[client["id"]] = client
        case_actors: dict[str, str] = {}
        for case in seed_pack["cases"]:
            members = [(m["user_id"], m["role"]) for m in case["members"]]
            cases_service.create_case(
                conn,
                actor_id=case["created_by"],
                firm_id=case["firm_id"],
                name=case["name"],
                client_id=case["client_id"],
                code=case["code"],
                members=[(uid, role) for uid, role in members if uid != case["created_by"]],
                case_id=case["id"],
            )
            case_actors[case["id"]] = case["created_by"]
        file_ids = _import_sources(conn, manifest, sources_dir, case_actors)
        for case_id, actor_id in case_actors.items():
            extraction_service.extract_findings(conn, actor_id=actor_id, case_id=case_id)
        for filename, title in DOCUMENT_SEED.items():
            file_id = file_ids.get(filename)
            if file_id is None:
                continue
            case_id = FOLDER_LAYOUT[filename][0]
            documents_service.import_as_document(
                conn, actor_id=case_actors[case_id], case_id=case_id,
                file_id=file_id, title=title,
            )
    print("Seed applied.")
    for user in seed_pack["users"]:
        print(f"  {user['email']}  password={_password(passwords, user['email'])}")


FOLDER_LAYOUT = {
    "01_acquisition_agreement_v1.docx": ("case-sahyadri", "Agreements"),
    "02_commercial_terms.pdf": ("case-sahyadri", "Client materials"),
    "03_bilingual_client_note.docx": ("case-sahyadri", "Client materials"),
    "04_cap_amendments.docx": ("case-sahyadri", "Agreements"),
    "05_confidentiality_memorandum.docx": ("case-sahyadri", "Agreements"),
    "06_closing_checklist.docx": ("case-sahyadri", "Agreements"),
    "08_aravali_private_memo.docx": ("case-aravali", "Private"),
    "09_malabar_restructuring_note.docx": ("case-malabar", "Matters"),
}


DOCUMENT_SEED = {
    "01_acquisition_agreement_v1.docx": "Acquisition agreement",
    "03_bilingual_client_note.docx": "Bilingual client note",
}


def _import_sources(conn, manifest: dict, sources_dir, case_actors: dict) -> dict:
    file_ids: dict[str, str] = {}
    folder_ids: dict[tuple[str, str], str] = {}
    for entry in manifest["files"]:
        if entry["filename"].startswith("07_"):
            continue
        case_id, folder_name = FOLDER_LAYOUT[entry["filename"]]
        actor_id = case_actors[case_id]
        key = (case_id, folder_name)
        if key not in folder_ids:
            folder_ids[key] = files_service.create_folder(
                conn, actor_id=actor_id, case_id=case_id, name=folder_name, parent_id=None
            )
        data = (sources_dir / entry["filename"]).read_bytes()
        file_ids[entry["filename"]] = files_service.store_file(
            conn,
            actor_id=actor_id,
            case_id=case_id,
            folder_id=folder_ids[key],
            filename=entry["filename"],
            data=data,
            logical_source_id=entry["logical_source_id"],
            source_revision=entry["source_revision"],
            expected_sha256=entry["sha256"],
        )
    return file_ids


def reset(with_demo_work: bool = False) -> None:
    settings = get_settings()
    data_dir = settings.database_path.parent
    if data_dir.exists():
        shutil.rmtree(data_dir)
    settings.blob_dir.mkdir(parents=True, exist_ok=True)
    settings.key_dir.mkdir(parents=True, exist_ok=True)
    init_db()
    seed(with_demo_work)


def main() -> None:
    parser = argparse.ArgumentParser(prog="app.cli")
    parser.add_argument("command", choices=["init-db", "seed", "reset"])
    parser.add_argument("--with-demo-work", action="store_true")
    args = parser.parse_args()
    configure_logging()
    if args.command == "init-db":
        init_db()
    elif args.command == "seed":
        seed(args.with_demo_work)
    else:
        reset(args.with_demo_work)


if __name__ == "__main__":
    main()
