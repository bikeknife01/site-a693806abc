# Prompt for reviewing Dragonfire Android build 26.12.59367

Review the December 10, 2026 Android client capture for Game of Thrones: Dragonfire. Produce a build identity table, a categorized change list, and a short list of the conclusions that still require runtime evidence. Cite the relevant manifest, table row, locale key, or asset inventory for each substantive finding.

## Build identity

- Package ID `com.wb.goog.hotd.socialstrategy`, versionName `26.12.59367`, versionCode `353`, min SDK `25`, target SDK `36`. The installed package version and the downloaded `Application.current-version` marker agree.
- The ARM64 `libil2cpp.so` GNU build ID is `4232aa137e517fd403abce7b98e8183731affea4`. The library is 192,130,152 bytes with SHA-256 `4f1954fb1b2c20650f77a43d00c63bb23586ff0e69cd1f627c18c8293fb6bf31`.
- The paired `global-metadata.dat` is 33,959,600 bytes with SHA-256 `5cdaa586afadb8685972f779ea91d00ac12b77e24089719fc8d70d3aae9ffb42`. Its metadata magic is `0xfab11baf` and its header version field remains `39`. Treat the native library and metadata as a pair identified by their individual hashes.
- The intervening build `26.11.59110` (350) had IL2CPP build ID `c4b7a75e1db0f534d4f73c8d37d41e07bb67d4a9`, a 191,731,408-byte library, and 33,873,984-byte metadata with header version 39. The retained 350 evidence covers those two native artifacts. Relative to 350, the library grew by 398,744 bytes and the metadata grew by 85,616 bytes.
- The full resource baseline is November 17, build `26.11.58533` (347). Its IL2CPP build ID was `222ccaaf1ec04ec462e8698b7cddc71e9d217aa6`. The Unity library also changed between the two full snapshots. Its GNU build ID went from `b09065759f35ed79` to `8975fc45e74c5678`. A Unity-library comparison against 350 is unavailable.
- All three APK hashes changed relative to 347. The new split identities are below. All three signatures verified against the same signer certificate as 347, whose SHA-256 is `e463d4d1c36dfd68e8b72882b862568420aafa3bee0798be4e08c87b1f552e42`. The decoded base Android manifest changed only in version name and code.

| APK | Bytes | SHA-256 |
| --- | ---: | --- |
| `base.apk` | 100,825,211 | `5c2b0b088a3640e3bd488b0f45568f8fba39775579fc8c633c2f90df1a13acb4` |
| `split_EmbeddedAssets.apk` | 353,348,770 | `a82c3028dd352ac222ac6d51fef90eeeb0b52479c732fced4320e17b00c89f62` |
| `split_config.arm64_v8a.apk` | 62,932,285 | `cb5dce788724f0f14881dc39031af3a11a8713d4a73ea464b91cec11ba70ccb7` |

Check for build-specific changes in APK member inventories, native build IDs, file sizes and hashes, downloaded resource versions, the effective base-plus-delta locale, and the field map used to interpret tables. The identical metadata header version establishes the recorded header value. Field interpretation still requires a reviewed field map for 59367.

## Known differences to verify

The full comparison covers 347 through 353. Resource inventory grew from 1,795 to 2,016 files, with 222 logical additions, one removal, 115 byte-changing resources, and zero version-only renames. Effective English has 478 added, 22 removed, and 88 changed entries.

- **Chat and reports.** New chat and HUD assets contain battle-report send and message previews with attacker, defender, result, and location elements. English adds Reply, Copy, Block, Report, and an unknown-location fallback.
- **Army cosmetics.** New equipment text describes per-army banners and restrictions for empty, locked, unsaved, and marching armies. The build includes Finery Coins, nine banner or mount names, a cosmetics shop row, and two sample banner rows.
- **Alliance, settings, and help.** Alliance gifts gain history and claim elements. Store-purchase gifts use the Gilded Merits label, with new mail text and ten alliance shop slots. English adds Clear Cache, account-link and recovery confirmations, and a Stronghold Durability label. The siege guide points to a Durability illustration.
- **Aemond Targaryen.** The Commander table assigns The Kinslayer, Wounded Pride, and Eye for an Eye, with Dominant and Ruthless affinities. The talent text uses Sapphire Gaze and Grudge, raises the listed Grudge cap from four to six, and describes Tactical strikes on rounds 3 and 6 for Eye for an Eye.
- **Egg Targaryen and Lady Webber.** Egg has The Prince Revealed, The Unlikely, and Outwit. Lady Webber has The Red Widow, Widow’s Wine, and Silken Snare. Both gain shard, stamina, and power records, while their art references still point to Corlys and their talent icons are placeholders.
- **Dragon configuration.** Meleys’ Brisk Might changes the targeter priority from highest Intelligence to highest Strength. Rhysarion’s Inspiring Melody splits Initiative and Resistance into two effect groups. Clever Maneuver’s effect rows switch scaling from Intelligence to Instinct. Its separately described highest-Intelligence target priority remains in the text.
- **Encounters and alliance calculations.** Winter Boar and an Alpha puppet encounter gain spawn records. Six Alpha Savage Dragon spawn definitions and 120 named defender rows change. The Alliance Cooldown calculation adds a serialized base value of 3,600, with live applicability and overrides unverified.
- **Map and POIs.** Five existing level-4 Alpha Dragonlord Sanctum rows now use the Dragonlord Citadel display name and description. The map filter reads Dragonlord. The already-present description mentions one Durability, multiple defenders, and uncapped alliance scroll generation. Coldmoat, Standfast, and Tumbleton gain dedicated map models, with dedicated key art for the first two. The Isle of Faces gains a Riverlands region record and diorama, and Nagga’s Hill moves into a diorama bundle. The Charlie spatial index and map manifest are byte-identical. Most additions are cached map files, and the shared Charlie description changes only its serializer version from 4.46.0.0 to 4.49.0.0.
- **Events.** Winter’s Feast and Winter’s Tribute add Winter Boar hunting and daily login definitions. Christmas and New Year’s promotions appear, together with a first-season *A Knight of the Seven Kingdoms* watch-along and Puppet Show, Tourney Melee, and Trial by Combat references. Several associated strings are placeholders.

## Sources and output

Start with the [dated update review](2026-12-10.md). If the original workstation files are available, verify against the ignored December 10 snapshot at `Game_Details/Resources/_snapshots/2026-12-10/analysis/`. The primary inputs are `snapshot_manifest.json`, `build_binary_comparison.json`, `resource_manifest.json`, `effective_locale_diff.json`, `table_diff_summary.json`, `reviewed_row_comparison.json`, and `ui_bundle_named_objects.json`.

Label client assets, configured table differences, staged content, and independently observed runtime behavior where applicable. Keep release attribution scoped to the available baseline. Leave live UI availability, event activation, POI coordinates, and combat outcomes unverified unless independent evidence establishes them. Flag unclear protobuf fields and any mismatch between the client text and the underlying table. Keep the raw snapshot local.
