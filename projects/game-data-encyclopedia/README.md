# Game-Data Encyclopedia

A dependency-free static reference generated from the repository's canonical
normalized data. The first vertical slice covers dragons, Commands, Vanguard
abilities, Habits, effects/statuses, breed and rarity metadata, troop affinities,
Star/Habit gates, evidence, uncertainty, full-text search, structured filters, and
bidirectional relationship links.

The Commander guide combines official system information and individually dated installed-client talent text with the November 13 progression audit. Its rank selector shows traced values from that audit; unresolved placeholders remain in captured wording. The audit is in `wiki/Commander-Value-Audit-2026-11-13.md`; values are not planner scores. Staged Coldmoat and Standfast POI references include regional property links but no coordinates or asserted live bonuses. The December 10 review adds the five Citadel display mappings, Tumbleton and Isle of Faces asset references, and dedicated art references for Coldmoat and Standfast. The Citadel description and related assets retain their installed-client evidence status. These maintained references are built from `data/commanders.json`, `data/commander_value_audit.json`, and `data/staged_poi_references.json` and are not part of the generated semantic version-history baseline.

The Atlas integration adds 7,912 captured Bravo map-placement records, searchable map entity
pages, inferred crossing relationships with explicit uncertainty, and reciprocal deep
links that preserve the exact selected Atlas node.

`#/client-updates` opens the installed-client build reviews. The December 10
review indexes UI, combat configuration, POI, event, and package findings for
26.12.59367 and links to affected encyclopedia records. Its entries are searchable.
The [December 21 review](../../wiki/client-updates/2026-12-21.md) covers the nine dedicated Commander sets and two placeholder records.
The December Commander records show the exact client talent text. Their rank
values remain unverified, and the November 13 progression audit continues to
supply only its reviewed Commander records.

The second milestone adds first-class graph records for schedules, conditions,
targeters, prioritizers, and status operations, plus a semantic version-history view.

## Build, test, and preview

```powershell
python projects/game-data-encyclopedia/scripts/build.py --preview
python -m unittest discover -s projects/game-data-encyclopedia/tests -v
python -m http.server 8000 --directory projects/game-data-encyclopedia/preview
```

Then open `http://localhost:8000/encyclopedia/`. The preview mirrors the deployed
layout: `/` serves the tool index, `/map/` serves the season selector for the Atlas,
and `/encyclopedia/` serves this application. The Atlas offers Season 1 Alpha,
Season 2 Bravo, Season 3 Charlie and Season 4 CharlieX (default). The Encyclopedia map-node catalog
continues to describe Bravo placements; Alpha, Charlie and CharlieX map links therefore open its general map
record index rather than claiming an exact cross-season record match.
According to the user, POI locations and values are server- and season-specific
and remain static within that season. The player identified server 628 for Season 4 only.
These records and row IDs do not establish locations or values on another server.
Existing unscoped `?node=` Atlas links still open Bravo; new Charlie links use
`?season=season3&node=map-node%3A000000`. Charlie's terrain cache is partial, so routes
remain estimates. See [Atlas source notes](../strategic-atlas-overlays/README.md).
Entity URLs use client logical keys or stable map
row IDs in hash routes, so display-name changes do not break links. Map records use
`#/map-nodes/000000`; Atlas links use `../map/?node=map-node%3A000000`.

`#/history` compares the generated dataset with
`public/data/version-baseline.json`. Normal builds never replace that baseline. After
reviewing and accepting a client update, explicitly advance it with:

```powershell
python projects/shared-data-foundation/src/normalize/build_encyclopedia_data.py --update-baseline
```

The generated `changes.json` records added, changed, and removed stable entities,
changed fields, and changed source hashes. Serialization formatting does not produce a
semantic change.

## Content model decisions (GDE-011 through GDE-015)

Dragon ability details and ability search use the
[versioned ability catalog](../../wiki/Dragon-Ability-Catalog.md). The original
wording and normalized interpretation remain available inside the historical
details panel. The legacy encyclopedia dataset continues to supply scoring inputs.

- **Page types:** the slice has dragon index/detail, effect/status index/detail, map-node index/detail, search,
  and progression-mechanics views. Each entity requires a stable ID, lifecycle,
  evidence object, source version, exact text, normalized fields, and relationships.
- **Relationship vocabulary:** `applies`, `consumes`, `counters`, and `mentions` are
  generated from explicit wording. Reverse status links group sources, consumers,
  counters, and category-based cleanses. A generic Cleanse is never presented as a
  guaranteed selection of a particular effect.
- **Exact versus normalized:** verbatim strings are displayed in bordered source
  blocks. Search tags, schedules, targets, damage types, and derived traits appear in a
  separately labeled normalized treatment and never overwrite source wording.
- **Staged and unknown:** staged records are excluded by default and require the
  explicit “Show staged” filter. They use a distinct evidence badge and retain all
  missing-evidence notes. Unknown values are text or `null`, never numeric zero.
- **Canonical URLs:** dragons use installed-client `client_key`; abilities combine the
  dragon client key with the ability client key; effects use a versioned normalized
  registry ID. Display names are presentation fields only.
- **Map identities:** map placements use the zero-based row position in
  `clean_map_nodes.csv`, padded in `map-node:000000` form. The row order is the same
  placement identity already used by crossing-chain data; repeating `instance_id`
  values are retained only as source metadata.
- **Structured combat graph:** text-derived schedules, conditions, targeters,
  prioritizers, and status operations are separate stable records referenced by each
  ability. They retain their exact supporting phrase and are labeled `derived` so they
  cannot silently replace the source text.

## Publication boundary

The built site depends only on tracked JSON/CSV generated from canonical data. It
does not read ignored snapshots, raw protobuf files, emulator data, or generated
diagnostic outputs. The existing strategic map remains available at `/map/` and
round-trips exact selections through the `node` query parameter.
