"""Build or inspect the versioned player ability catalog using saved files."""
from __future__ import annotations

import argparse
from collections import Counter, deque
import hashlib
import html
import json
import re
import struct
import tempfile
from pathlib import Path
from zipfile import ZipFile

from _build_dragon_application_knowledge import discover, load_locale
from _pbdump import read_varint
from analyze_update import logical_name


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CATALOG = ROOT / "data" / "dragon_ability_catalog.json"
ROSTER = ROOT / "data" / "dragon_application_knowledge.json"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def fields(raw):
    offset = 0
    while offset < len(raw):
        token, offset = read_varint(raw, offset)
        tag, wire = token >> 3, token & 7
        if not tag or wire not in (0, 1, 2, 5):
            raise ValueError(f"Unsupported protobuf field {tag}/{wire}")
        if wire == 0:
            value, offset = read_varint(raw, offset)
        else:
            if wire == 2:
                length, offset = read_varint(raw, offset)
            else:
                length = 8 if wire == 1 else 4
            end = offset + length
            if end > len(raw):
                raise ValueError("Truncated protobuf payload")
            value, offset = raw[offset:end], end
        yield tag, wire, value


def data_id(raw):
    parts = list(fields(raw))
    if [(tag, wire) for tag, wire, _ in parts] != [(1, 1), (2, 2)]:
        raise ValueError("Unexpected DataID layout")
    return str(struct.unpack("<q", parts[0][2])[0]), parts[1][2].decode()


def read_table(raw, progression):
    result = {}
    seen_keys = set()
    for tag, wire, entry in fields(raw):
        if progression and (tag, wire, entry) == (1000, 2, b""):
            continue
        if (tag, wire) != (1, 2):
            raise ValueError("Unexpected static table envelope")
        key_field, body_field = list(fields(entry))
        if key_field[:2] != (1, 0 if progression else 2) or body_field[:2] != (2, 2):
            raise ValueError("Unexpected static table entry")
        body = list(fields(body_field[2]))
        if progression:
            ident, key = data_id(single(body, 1, 2))
            if int(ident) % (1 << 64) != key_field[2]:
                raise ValueError("Progression ID differs between map and body")
        else:
            ident, key = data_id(key_field[2])
        if key in seen_keys or ident in result:
            raise ValueError(f"Duplicate static key or ID {key}")
        result[ident] = (key, body, sha(entry))
        seen_keys.add(key)
    return result


def values(body, tag, wire):
    return [value for field, kind, value in body if (field, kind) == (tag, wire)]


def single(body, tag, wire, default=None):
    matches = values(body, tag, wire)
    if len(matches) > 1:
        raise ValueError(f"Repeated singular field {tag}")
    return matches[0] if matches else default


def progression_data(body):
    subtype = list(fields(single(body, 1000, 2)))
    if len(subtype) == 1 and subtype[0][:2] == (1002, 2):
        entries = list(fields(subtype[0][2]))
        if all((tag, wire) == (2, 1) for tag, wire, _ in entries):
            return {"status": "configured_double_table", "values": [
                struct.unpack("<d", value)[0] for _, _, value in entries
            ]}
    return {"status": "unsupported_subtype", "tags": [tag for tag, _, _ in subtype]}


def checked_inputs(snapshot, schema):
    manifest = json.loads((snapshot / "analysis/snapshot_manifest.json").read_bytes())
    marker, = (snapshot / "android_data").glob("*/files/Application.current-version")
    resources = marker.parent / "Resources"

    if "files" in manifest:
        version = manifest["package_version"], str(manifest["version_code"])
        date = manifest["snapshot_date"]
        recorded_files = manifest["files"]
        resource_hashes = {}
    else:
        package_fields = dict(
            field.split("=", 1) for line in manifest["package_fields"] for field in line.split()
            if "=" in field
        )
        version = package_fields["versionName"], package_fields["versionCode"]
        date = manifest["snapshot_date_pacific"]
        recorded_files = manifest["source_file_hashes"]
        comparison = json.loads((snapshot / "analysis/comparison_metadata.json").read_bytes())
        if (comparison["new_client_version"], str(comparison["new_version_code"]),
                comparison["snapshot_date"]) != (*version, date):
            raise ValueError("Resource inventory differs from the captured package")
        resource_hashes = comparison["new_root_sha256_manifest"]

    if version != (schema["client_version"], str(schema["version_code"])):
        raise ValueError("The protobuf field map is pinned to a different client build")
    file_index = {item["path"]: item for item in recorded_files}

    def checked(path):
        raw = path.read_bytes()
        relative = path.relative_to(snapshot).as_posix()
        if path.parent == resources and resource_hashes:
            matches = sha(raw) == resource_hashes[logical_name(path)]
        else:
            recorded = file_index[relative]
            matches = (len(raw), sha(raw)) == (recorded["bytes"], recorded["sha256"])
        if not matches:
            raise ValueError(f"Snapshot manifest mismatch for {path.name}")
        return raw

    if checked(marker).decode().strip() != schema["client_version"]:
        raise ValueError("Resource marker differs from the schema build")
    if sha(checked(marker.parent / "il2cpp/Metadata/global-metadata.dat")) != schema["metadata_sha256"]:
        raise ValueError("Metadata differs from the schema build")
    apk_path = snapshot / "apks/split_config.arm64_v8a.apk"
    if apk_path.relative_to(snapshot).as_posix() in file_index:
        checked(apk_path)
    with ZipFile(apk_path) as apk:
        if sha(apk.read("lib/arm64-v8a/libil2cpp.so")) != schema["elf_sha256"]:
            raise ValueError("Native code differs from the schema build")

    tables, hashes = {}, {}
    for table, spec in schema["tables"].items():
        path = discover(resources, spec["stem"], "pb")
        raw = checked(path)
        tables[table] = read_table(raw, table == "ProgressionTable")
        hashes[path.name] = sha(raw)
    for locale_name in ("enUS", "Deltas_enUS"):
        path = discover(resources, locale_name, "txt")
        hashes[path.name] = sha(checked(path))
    if "reviewed_resource_set_sha256" in schema:
        if sha(json.dumps(hashes, sort_keys=True).encode()) != schema["reviewed_resource_set_sha256"]:
            raise ValueError("Resources differ from the set reviewed for field-map compatibility")
    locale, _ = load_locale(resources)
    return date, tables, hashes, locale


def scalar(wire, value, model_type, enums):
    if wire == 0:
        if model_type == "bool" and value in (0, 1):
            return bool(value)
        if model_type in {"int", "Int32", "Nullable<Int32>"}:
            return (value + (1 << 31)) % (1 << 32) - (1 << 31)
        if model_type in enums:
            return enums[model_type].get(str(value), {"unmapped_enum_value": str(value)})
        return value if value < 1 << 53 else str(value)
    if wire == 1 and model_type == "double":
        return struct.unpack("<d", value)[0]
    if wire == 5 and model_type in {"float", "Single", "Nullable<Single>"}:
        return struct.unpack("<f", value)[0]
    if wire == 2 and model_type in {"string", "String"}:
        return value.decode()
    if wire == 2 and model_type == "DataID":
        if value == b"":
            return None
        ident, key = data_id(value)
        return {"id_decimal": ident, "key": key}
    return {"wire_type": wire}


def build(snapshot, schema_path, roster_path):
    raw_schema = schema_path.read_bytes().replace(b"\r\n", b"\n")
    schema = json.loads(raw_schema)
    if base := schema.get("compatible_field_map"):
        basis = schema_path.with_name(base["name"]).read_bytes().replace(b"\r\n", b"\n")
        if sha(basis) != base["sha256"]:
            raise ValueError("Compatible field map does not match its reviewed hash")
        basis = json.loads(basis)
        schema["tables"] = basis["tables"]
        schema["enums"] = basis["enums"]
        field_evidence = {
            "field_map_compatibility": base,
            "reviewed_resource_set_sha256": schema["reviewed_resource_set_sha256"],
            "native_reader_verified_fields": {},
            "field_evidence": "Matched protobuf tags and wire types against 58533. Named fields and enum labels reuse the 58533 map. December native readers have not been independently verified.",
        }
    else:
        field_evidence = {
            "native_reader_verified_fields": schema["native_reader_verified_fields"],
            "native_reader_proof_sha256": schema["native_reader_proof_sha256"],
            "collector_revision": schema["collector_revision"],
            "field_evidence": "Selected tags verified in exact-build native readers. Other named tags use retained generated declarations. Enum names use the pinned build metadata.",
        }
    date, tables, hashes, locale = checked_inputs(snapshot, schema)
    raw_roster = roster_path.read_bytes().replace(b"\r\n", b"\n")
    roster = json.loads(raw_roster)["dragons"]
    dragons_by_key = {row[0]: row[1] for row in tables["DragonTable"].values()}
    pending = deque()
    unresolved = Counter()

    def reference(table, raw):
        if raw == b"":
            return None
        ident, key = data_id(raw)
        if table in tables and ident in tables[table]:
            if tables[table][ident][0] != key:
                raise ValueError(f"DataID key mismatch in {table}: {key}")
            pending.append((table, ident))
            return {"table": table, "key": key}
        unresolved[table] += 1
        return {"table": table, "key": key, "id_decimal": ident, "status": "unresolved"}

    def localized_token(token):
        if not token:
            return None
        raw = locale.get(token)
        return {"token": token, "text": raw, "display_text": (
            html.unescape(re.sub(r"<[^>]+>", "", raw)).strip() if raw else None
        )}

    def localized(body, tag):
        return localized_token(single(body, tag, 2, b"").decode())

    def template(raw, kind, slot):
        table = "DragonCommandsTable" if kind == "command" else "DragonHabitsTable"
        ident, key = data_id(raw)
        row_key, body, entry_hash = tables[table][ident]
        if key != row_key:
            raise ValueError(f"Template key mismatch: {key}")
        level_tag = 8 if kind == "command" else 5
        levels = [reference("DragonAbilitiesTable", item) for item in values(body, level_tag, 2)]
        if not levels or any(item is None or "status" in item for item in levels):
            raise ValueError(f"Missing ability definition in {key}")
        return {
            "kind": kind, "slot": slot, "template_id_decimal": ident, "template_sha256": entry_hash,
            "name": localized(body, 2), "description": localized(body, 3),
            "detailed_description": localized(body, 11) if kind == "command" else None,
            "ability_levels" if kind == "command" else "ability_ranks": levels,
            **({"ability_ranks": [
                reference("DragonAbilitiesTable", item) for item in values(body, 9, 2)
            ]} if kind == "command" else {}),
        }

    dragons = {}
    for entry in roster:
        key = entry["client_key"]
        body = dragons_by_key[key]
        command, = values(body, 8, 2)
        habit_refs = values(body, 9, 2)
        slots = entry["client_ability_slots"]
        if [data_id(raw)[1] for raw in [command, *habit_refs]] != [
            slot["client_key"] for slot in [slots["command"], *slots["habits_in_slot_order"]]
        ]:
            raise ValueError(f"Indexed client slots differ from the saved build for {key}")
        abilities = {data_id(command)[1]: template(command, "command", None)}
        for slot, raw in enumerate(habit_refs, start=1):
            kind = "vanguard" if slot == 1 else "habit"
            abilities[data_id(raw)[1]] = template(raw, kind, slot)
        name = localized(body, 1)
        if not name or name["display_text"] != entry["name"]:
            raise ValueError(f"Indexed dragon name differs from the saved localization for {key}")
        dragons[key] = {"name": name["display_text"], "abilities": abilities}

    definitions = {}
    while pending:
        table, ident = pending.popleft()
        key, body, entry_hash = tables[table][ident]
        records = definitions.setdefault(table, {})
        if key in records:
            continue
        record = {"id_decimal": ident, "entry_sha256": entry_hash}
        records[key] = record
        if table == "ProgressionTable":
            record.update(progression_data(body))
            continue
        decoded, unknown_tags = {}, set()
        field_map = schema["tables"][table]["fields"]
        for tag, wire, value in body:
            spec = field_map.get(str(tag))
            if spec is None:
                unknown_tags.add(tag)
                continue
            name, model_type, ref_table = spec
            if name == "Id":
                # Some StaticDataObject-derived rows store an empty body ID;
                # the enclosing map carries their exact identity.
                if value == b"":
                    decoded["Id"] = None
                elif wire != 2 or data_id(value) != (ident, key):
                    raise ValueError(f"Row ID differs between map and body: {key}")
                continue
            repeated = model_type.startswith("List<")
            if repeated:
                model_type = model_type[5:-1]
            if ref_table:
                if wire != 2:
                    raise ValueError(f"Unexpected reference wire type in {table}.{name}")
                item = reference(ref_table, value)
            else:
                item = scalar(wire, value, model_type, schema["enums"])
            if repeated:
                decoded.setdefault(name, []).append(item)
            elif name in decoded:
                raise ValueError(f"Repeated singular field {table}.{name} in {key}")
            else:
                decoded[name] = item
        record["fields"] = decoded
        if table == "DragonAbilityLabelTable" and "LocNameToken" in decoded:
            record["localized_name"] = localized_token(decoded["LocNameToken"])
        if unknown_tags:
            record["unmapped_tags"] = sorted(unknown_tags)

    return {
        "metadata": {
            "schema_version": "1.0.0", "client_version": schema["client_version"],
            "version_code": schema["version_code"], "snapshot_date": date,
            "resource_origin": "downloaded_client_snapshot",
            "authority": "installed_client_configuration",
            "runtime_validation": "unvalidated", "planner_scoring_eligible": False,
            "source_files_sha256": hashes, "roster_index_sha256": sha(raw_roster),
            "field_map": schema_path.name, "field_map_sha256": sha(raw_schema),
            **field_evidence,
            "progression_evidence": "Ordered configured entries. Skill-level indexing and runtime application require separate validation.",
            "unresolved_reference_occurrences": dict(sorted(unresolved.items())),
        },
        "dragons": dragons,
        "definitions": definitions,
    }


def show(catalog, dragon_name, ability_name=None):
    matches = [(key, dragon) for key, dragon in catalog["dragons"].items()
               if dragon_name.casefold() in (key.casefold(), dragon["name"].casefold())]
    if len(matches) != 1:
        raise ValueError(f"No unique catalog dragon named {dragon_name!r}")
    key, dragon = matches[0]
    abilities = dragon["abilities"]
    if ability_name:
        abilities = {slot: item for slot, item in abilities.items() if ability_name.casefold() in (
            slot.casefold(), ((item["name"] or {}).get("display_text") or "").casefold()
        )}
        if len(abilities) != 1:
            raise ValueError(f"No unique catalog ability named {ability_name!r} for {dragon_name}")
    selected = {}
    pending = deque(abilities.values())
    while pending:
        item = pending.popleft()
        if isinstance(item, list):
            pending.extend(item)
        elif isinstance(item, dict):
            if "table" in item and "key" in item and "status" not in item:
                group = selected.setdefault(item["table"], {})
                if item["key"] not in group:
                    group[item["key"]] = catalog["definitions"][item["table"]][item["key"]]
                    pending.append(group[item["key"]])
            else:
                pending.extend(item.values())
    return {"metadata": catalog["metadata"], "dragon_key": key, "name": dragon["name"],
            "abilities": abilities, "definitions": selected}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    generate = commands.add_parser("build")
    generate.add_argument("--snapshot", type=Path, required=True)
    generate.add_argument("--field-map", type=Path, default=HERE / "dragon_ability_catalog_schema_59367.json")
    generate.add_argument("--output", type=Path, default=CATALOG)
    generate.add_argument("--check", action="store_true")
    lookup = commands.add_parser("show")
    lookup.add_argument("--catalog", type=Path, default=CATALOG)
    lookup.add_argument("--dragon", required=True)
    lookup.add_argument("--ability")
    args = parser.parse_args()
    if args.mode == "show":
        result = show(json.loads(args.catalog.read_bytes()), args.dragon, args.ability)
        print(json.dumps(result, indent=2))
        return
    result = build(args.snapshot, args.field_map, ROSTER)
    raw = (json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()
    if args.check:
        if args.output.read_bytes().replace(b"\r\n", b"\n") != raw:
            parser.error("Catalog differs from the saved build output")
    else:
        output = tempfile.NamedTemporaryFile(dir=args.output.parent, delete=False)
        temporary = Path(output.name)
        try:
            with output:
                output.write(raw)
            temporary.replace(args.output)
        finally:
            temporary.unlink(missing_ok=True)
    print(f"{len(result['dragons'])} dragons; " + ", ".join(
        f"{len(result['definitions'][table])} {label}"
        for table, label in (("DragonAbilitiesTable", "abilities"),
                             ("DragonEffectGroupsTable", "groups"), ("DragonEffectsTable", "effects"))
    ))


if __name__ == "__main__":
    main()
