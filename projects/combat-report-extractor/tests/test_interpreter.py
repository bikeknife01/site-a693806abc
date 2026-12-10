from __future__ import annotations

import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
MODULE_PATH = ROOT / "projects" / "combat-report-extractor" / "combat_report_interpreter.py"
SPEC = importlib.util.spec_from_file_location("combat_report_interpreter", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(MODULE)
FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class CombatReportInterpreterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.report = fixture("interpreter_synthetic.json")
        self.rules = fixture("rules_valid.json")
        self.observations = fixture("observations_valid.json")

    def model(self):
        return MODULE.build_analysis_model(self.report, self.rules, self.observations, ROOT)

    def test_exact_match_event_link_and_source_preservation(self) -> None:
        original = copy.deepcopy(self.report)
        model = self.model()
        self.assertEqual(1, len(model["links"]))
        link = model["links"][0]
        self.assertEqual("rule.vhagar.eclipse-cover-advantage.v1", link["rule_id"])
        self.assertEqual(0, link["round_offset"])
        result = next(event for event in model["events"] if event["event_id"] == link["result_event_id"])
        self.assertEqual("corroborated", result["annotations"][0]["confidence"])
        self.assertEqual(original, model["source_report"])
        self.assertEqual(original["actions"], [event["source_action"] for event in model["events"]])

    def test_owner_and_round_offset_bounds(self) -> None:
        self.rules["rules"][0]["match"]["owner_scope"] = "opponent"
        self.assertEqual([], self.model()["links"])
        self.rules = fixture("rules_valid.json")
        self.rules["rules"][0]["match"]["round_offset"] = {"minimum": 1, "maximum": 1}
        self.assertEqual([], self.model()["links"])

    def test_more_specific_rule_suppresses_broad_rule(self) -> None:
        broad = copy.deepcopy(self.rules["rules"][0])
        broad["id"] = "rule.vhagar.broad-advantage.v1"
        broad["source"]["ability"] = None
        broad["source"]["ability_type"] = None
        self.rules["rules"].append(broad)
        model = self.model()
        annotation = next(event for event in model["events"] if event["annotations"])["annotations"][0]
        self.assertEqual("rule.vhagar.eclipse-cover-advantage.v1", annotation["rule_id"])
        self.assertEqual(["rule.vhagar.broad-advantage.v1"], annotation["suppressed_rule_ids"])

    def test_equally_specific_rules_are_ambiguous(self) -> None:
        second = copy.deepcopy(self.rules["rules"][0])
        second["id"] = "rule.vhagar.eclipse-cover-advantage-alternative.v1"
        self.rules["rules"].append(second)
        model = self.model()
        self.assertEqual([], model["links"])
        self.assertEqual(1, len(model["ambiguous_matches"]))
        self.assertFalse(any(event["annotations"] for event in model["events"]))

    def test_disputed_and_deprecated_rules_do_not_interpret(self) -> None:
        disputed = self.rules["rules"][0]
        disputed["status"] = "disputed"
        disputed["interpretation"]["confidence"] = "disputed"
        counter = copy.deepcopy(self.observations["observations"][0])
        counter["id"] = "observation.synthetic-report.002"
        counter["disposition"] = "contradicts"
        self.observations["observations"].append(counter)
        disputed["evidence"]["contradicts"] = [counter["id"]]
        self.assertEqual([], self.model()["links"])

        self.rules = fixture("rules_valid.json")
        deprecated = self.rules["rules"][0]
        deprecated["status"] = "deprecated"
        deprecated["review"]["rationale"] = "Synthetic retirement."
        self.assertEqual([], self.model()["links"])

    def test_unmatched_events_are_retained(self) -> None:
        model = self.model()
        event_ids = {event["event_id"] for event in model["events"]}
        self.assertTrue(set(model["unmatched_events"]) < event_ids)
        unresolved = next(event for event in model["events"] if event["source_action"]["ability"] == "Unresolved Pulse")
        self.assertIn(unresolved["event_id"], model["unmatched_events"])

    def test_repeated_output_is_byte_identical_and_markdown_agrees(self) -> None:
        with tempfile.TemporaryDirectory() as first_dir, tempfile.TemporaryDirectory() as second_dir:
            report_path = FIXTURES / "interpreter_synthetic.json"
            rules_path = FIXTURES / "rules_valid.json"
            observations_path = FIXTURES / "observations_valid.json"
            first = MODULE.interpret_paths(report_path, Path(first_dir), rules_path, observations_path, ROOT)
            second = MODULE.interpret_paths(report_path, Path(second_dir), rules_path, observations_path, ROOT)
            for key in ("enriched", "analysis", "markdown", "candidates"):
                self.assertEqual(first[key].read_bytes(), second[key].read_bytes(), key)
            enriched = json.loads(first["enriched"].read_text(encoding="utf-8"))
            markdown = first["markdown"].read_text(encoding="utf-8")
            annotation = next(event for event in enriched["events"] if event["annotations"])["annotations"][0]
            self.assertIn(annotation["rule_id"], markdown)
            self.assertIn(annotation["confidence"], markdown)
            user_damage = enriched["insights"]["by_owner"]["user"]["visible_parsed_damage_total"]
            self.assertIn(f"{user_damage:,} visible parsed damage", markdown)

    def test_unsupported_report_major_is_actionable(self) -> None:
        self.report["schema_version"] = "2.0.0"
        with self.assertRaisesRegex(ValueError, "unsupported combat-report schema"):
            self.model()

    def test_candidate_counts_reports_and_formations_independently(self) -> None:
        first = self.model()
        repeated_same_report = MODULE.discover_candidates([first, first], self.rules, self.observations, ROOT)
        candidate = next(
            item for item in repeated_same_report["candidates"]
            if item["pattern"]["result_phrase"] == "Unresolved Pulse remains visible."
        )
        self.assertEqual(2, candidate["counts"]["occurrences"])
        self.assertEqual(1, candidate["counts"]["distinct_reports"])
        self.assertEqual(1, candidate["counts"]["distinct_formations"])
        self.assertEqual("timing_correlation", candidate["proposed_relationship"])

        second_report = copy.deepcopy(self.report)
        second_report["source"]["sha256"] = "synthetic-second-report"
        for action in second_report["actions"]:
            if action["owner"] == "enemy":
                action["actor"] = "Arrax"
        second = MODULE.build_analysis_model(second_report, self.rules, self.observations, ROOT)
        varied = MODULE.discover_candidates([first, second], self.rules, self.observations, ROOT)
        candidate = next(
            item for item in varied["candidates"]
            if item["pattern"]["result_phrase"] == "Unresolved Pulse remains visible."
        )
        self.assertEqual(2, candidate["counts"]["distinct_reports"])
        self.assertEqual(2, candidate["counts"]["distinct_formations"])

    def test_candidate_preserves_alternatives_and_stable_fingerprint(self) -> None:
        first = MODULE.discover_candidates([self.model()], self.rules, self.observations, ROOT)
        second = MODULE.discover_candidates([self.model()], self.rules, self.observations, ROOT)
        self.assertEqual(MODULE.canonical_bytes(first), MODULE.canonical_bytes(second))
        candidate = next(
            item for item in first["candidates"]
            if item["pattern"]["result_phrase"] == "Protect for 2 rounds."
        )
        abilities = {item["ability"] for item in candidate["known_alternative_sources"]}
        self.assertIn("Bronze Fury", abilities)
        self.assertIn("Noble Sacrifice", abilities)
        self.assertEqual("Protect", candidate["pattern"]["normalized_result"])
        self.assertEqual("unresolved", candidate["proposed_relationship"])

    def test_candidate_correlates_actor_alias_to_canonical_formation_ability(self) -> None:
        report = copy.deepcopy(self.report)
        report["source"]["sha256"] = "synthetic-canonical-clue"
        report["actions"] = [{
            "round": 1, "section": "ROUND 1", "owner": "enemy", "kind": "affect",
            "actor": "Persistent Hunter", "ability": "Bloodscale Terror", "target": "Vhagar",
            "target_lane": "Vanguard", "damage": None, "losses": None, "remaining": None,
            "recovery": None, "modifiers": [],
            "evidence": {
                "timestamp_seconds": 1.0, "frame": "synthetic-clue.jpg", "ocr_confidence": 1.0,
                "head_text": "[Persistent Hunter] activates [Bloodscale Terror] affecting [Vhagar].",
                "detail_text": "Stun applied. Lasts for 2 rounds.",
            },
        }]
        report["coverage"].update({"rounds_with_actions": [1], "action_count": 1})
        model = MODULE.build_analysis_model(report, self.rules, self.observations, ROOT)
        candidates = MODULE.discover_candidates([model], self.rules, self.observations, ROOT)
        clue = candidates["candidates"][0]["canonical_source_clues"][0]
        self.assertEqual(("Persistent Hunter", "Crimson", "Bloodscale Terror"), (
            clue["report_actor"], clue["canonical_dragon"], clue["canonical_ability"],
        ))
        self.assertTrue(any("Stun" in text for item in clue["canonical_text"] for text in item["verbatim"]))
        enemy = candidates["formation_contexts"][0]["owners"]["enemy"][0]
        self.assertEqual(["Crimson"], enemy["canonical_dragon_clues"])

    def test_unique_canonical_ability_owner_can_match_an_actor_alias(self) -> None:
        rule = copy.deepcopy(self.rules["rules"][0])
        rule["source"] = {"dragon": "Crimson", "ability": "Bloodscale Terror", "ability_type": "command"}
        action = {"actor": "Persistent Hunter", "ability": "Bloodscale Terror", "kind": "affect"}
        owners = MODULE.canonical_ability_owners(MODULE.load_canonical_ability_catalog(ROOT))
        self.assertTrue(MODULE.source_matches(rule, action, owners))
        action["ability"] = "Basic Attack"
        self.assertFalse(MODULE.source_matches(rule, action, owners))

    def test_counterevidence_is_a_review_candidate(self) -> None:
        counter = copy.deepcopy(self.observations["observations"][0])
        counter["id"] = "observation.synthetic-report.002"
        counter["disposition"] = "contradicts"
        self.observations["observations"].append(counter)
        self.rules["rules"][0]["evidence"]["contradicts"] = [counter["id"]]
        candidates = MODULE.discover_candidates([self.model()], self.rules, self.observations, ROOT)
        contradiction = next(item for item in candidates["candidates"] if item["contradictions"])
        self.assertEqual("rule.vhagar.eclipse-cover-advantage.v1", contradiction["contradictions"][0]["rule_id"])
        self.assertEqual("unresolved", contradiction["proposed_relationship"])

    def test_interpret_does_not_modify_canonical_stores_and_propose_is_draft(self) -> None:
        canonical_rules = ROOT / "data" / "combat_report_rules.json"
        canonical_observations = ROOT / "data" / "combat_report_observations.json"
        before = (canonical_rules.read_bytes(), canonical_observations.read_bytes())
        with tempfile.TemporaryDirectory() as directory:
            paths = MODULE.interpret_paths(
                FIXTURES / "interpreter_synthetic.json", Path(directory),
                FIXTURES / "rules_valid.json", FIXTURES / "observations_valid.json", ROOT,
            )
            candidate_store = json.loads(paths["candidates"].read_text(encoding="utf-8"))
            candidate = next(
                item for item in candidate_store["candidates"]
                if item["pattern"]["result_phrase"] == "Unresolved Pulse remains visible."
            )
            fragment = MODULE.draft_candidate_fragment(candidate_store, candidate["candidate_id"])
            self.assertTrue(fragment["review_required"])
            self.assertEqual("draft", fragment["draft_rule"]["status"])
            self.assertIn(fragment["draft_rule"]["relationship"], {"timing_correlation", "unresolved"})
        self.assertEqual(before, (canonical_rules.read_bytes(), canonical_observations.read_bytes()))

    def test_canonical_explicit_rule_links_one_card_to_itself(self) -> None:
        report = {
            "schema_version": "1.0.0",
            "source": {"path": "synthetic.mp4", "sha256": "synthetic-explicit"},
            "ownership_rule": {"blue": "user", "red": "enemy", "authority": "user-supplied"},
            "coverage": {"rounds_with_actions": [6], "action_count": 1, "rejected_action_count": 0, "warnings": []},
            "actions": [{
                "round": 6, "section": "ROUND 6", "owner": "user", "kind": "affect",
                "actor": "Velar", "ability": "Gales of Power", "target": "Moondancer", "target_lane": "Right Flank",
                "damage": None, "losses": None, "remaining": None, "recovery": None, "modifiers": [],
                "evidence": {"timestamp_seconds": 12.0, "frame": "synthetic.jpg", "ocr_confidence": 1.0,
                             "head_text": "[Velar] activates [Gales of Power] affecting [Moondancer].",
                             "detail_text": "First-Strikestatus applied."},
            }],
            "rejected_actions": [],
        }
        rules = json.loads((ROOT / "data" / "combat_report_rules.json").read_text(encoding="utf-8"))
        observations = json.loads((ROOT / "data" / "combat_report_observations.json").read_text(encoding="utf-8"))
        model = MODULE.build_analysis_model(report, rules, observations, ROOT)
        self.assertEqual(1, len(model["links"]))
        self.assertEqual(model["links"][0]["source_event_id"], model["links"][0]["result_event_id"])
        annotation = model["events"][0]["annotations"][0]
        self.assertEqual("observed", annotation["provenance"])
        self.assertEqual("corroborated", annotation["confidence"])

        empty_rules = {"metadata": {"schema_version": "1.0.0", "updated": "2026-10-08", "purpose": "Test"}, "rules": []}
        empty_observations = {"metadata": {"schema_version": "1.0.0", "updated": "2026-10-08"}, "observations": []}
        unmatched = MODULE.build_analysis_model(report, empty_rules, empty_observations, ROOT)
        candidate = MODULE.discover_candidates([unmatched], empty_rules, empty_observations, ROOT)["candidates"][0]
        self.assertEqual("First-Strike", candidate["pattern"]["normalized_result"])

    def test_every_accepted_rule_matches_reviewed_evidence_and_rejects_changed_result(self) -> None:
        rules = json.loads((ROOT / "data" / "combat_report_rules.json").read_text(encoding="utf-8"))
        observations = json.loads(
            (ROOT / "data" / "combat_report_observations.json").read_text(encoding="utf-8")
        )
        observations_by_id = {item["id"]: item for item in observations["observations"]}

        for rule in (item for item in rules["rules"] if item["status"] == "accepted"):
            with self.subTest(rule=rule["id"]):
                observation = observations_by_id[rule["evidence"]["supports"][0]]
                action = {
                    "round": observation["location"]["round"],
                    "section": f"ROUND {observation['location']['round']}",
                    "owner": observation["normalized"]["owner"],
                    "kind": rule["match"]["event_kind"],
                    "actor": observation["normalized"]["actor"],
                    "ability": observation["normalized"]["ability"],
                    "target": None,
                    "target_lane": None,
                    "damage": None,
                    "losses": None,
                    "remaining": None,
                    "recovery": None,
                    "modifiers": [],
                    "evidence": {
                        "timestamp_seconds": observation["location"]["timestamp_seconds"],
                        "frame": observation["location"]["frame_basename"],
                        "ocr_confidence": 1.0,
                        "head_text": observation["verbatim"]["head_text"],
                        "detail_text": observation["verbatim"]["detail_text"],
                    },
                }
                report = {
                    "schema_version": "1.0.0",
                    "source": {"path": "synthetic.mp4", "sha256": f"synthetic-{rule['id']}"},
                    "ownership_rule": {"blue": "user", "red": "enemy", "authority": "user-supplied"},
                    "coverage": {
                        "rounds_with_actions": [action["round"]], "action_count": 1,
                        "rejected_action_count": 0, "warnings": [],
                    },
                    "actions": [action],
                    "rejected_actions": [],
                }
                if rule["relationship"] not in {"explicit", "ui_alias"}:
                    source_action = copy.deepcopy(action)
                    source_action["round"] = max(1, action["round"] - rule["match"]["round_offset"]["maximum"])
                    source_action["section"] = f"ROUND {source_action['round']}"
                    source_action["actor"] = rule["source"]["dragon"]
                    source_action["ability"] = rule["source"]["ability"]
                    source_action["evidence"]["head_text"] = (
                        f"[{rule['source']['dragon']}] activates [{rule['source']['ability']}]."
                    )
                    source_action["evidence"]["detail_text"] = ""
                    report["actions"] = [source_action, action]
                    report["coverage"]["rounds_with_actions"] = sorted({source_action["round"], action["round"]})
                    report["coverage"]["action_count"] = 2
                model = MODULE.build_analysis_model(report, rules, observations, ROOT)
                self.assertEqual([rule["id"]], [item["rule_id"] for item in model["links"]])

                changed = copy.deepcopy(report)
                changed["actions"][-1]["evidence"]["detail_text"] = "Different result wording."
                changed_model = MODULE.build_analysis_model(changed, rules, observations, ROOT)
                self.assertNotIn(rule["id"], [item["rule_id"] for item in changed_model["links"]])

    def test_strategist_handoff_is_proposal_only_and_gated(self) -> None:
        rules = json.loads((ROOT / "data" / "combat_report_rules.json").read_text(encoding="utf-8"))
        observations = json.loads((ROOT / "data" / "combat_report_observations.json").read_text(encoding="utf-8"))
        with self.assertRaisesRegex(ValueError, "durable-mechanic confirmation"):
            MODULE.build_strategist_handoff(
                "rule.velar.gales-of-power.first-strike.v1", rules, observations, ROOT,
                ["data/effects.json"], ["python -m unittest"], False,
            )
        with self.assertRaisesRegex(ValueError, "repository-relative"):
            MODULE.build_strategist_handoff(
                "rule.velar.gales-of-power.first-strike.v1", rules, observations, ROOT,
                ["C:\\private\\effects.json"], ["python -m unittest"], True,
            )
        proposal = MODULE.build_strategist_handoff(
            "rule.velar.gales-of-power.first-strike.v1", rules, observations, ROOT,
            ["data/effects.json"],
            ["python -m unittest discover -s projects/combat-report-extractor/tests -v"], True,
        )
        self.assertTrue(proposal["review_required"])
        self.assertFalse(proposal["automatic_changes"])
        self.assertEqual("habits[2].verbatim", proposal["finding"]["canonical_ability"]["field"])
        self.assertIn("generated local report results", proposal["excluded_inputs"])
        self.assertEqual(2, len(proposal["evidence"]["supports"]))

        draft_rules = copy.deepcopy(rules)
        draft_rules["rules"][0]["status"] = "draft"
        with self.assertRaisesRegex(ValueError, "accepted, corroborated"):
            MODULE.build_strategist_handoff(
                "rule.velar.gales-of-power.first-strike.v1", draft_rules, observations, ROOT,
                ["data/effects.json"], ["python -m unittest"], True,
            )


FEARSOME_RULE_ID = "rule.zivern.fearsome-reach.instinct-reduction.v1"
PLACED_REPORT = (
    ROOT / "Game_Details" / "Resources" / "_snapshots" / "2026-12-02" / "analysis"
    / "combat-report-59110-0629885f" / "combat-report.json"
)


def production_rules():
    return json.loads((ROOT / "data" / "combat_report_rules.json").read_text(encoding="utf-8"))


def production_observations():
    return json.loads((ROOT / "data" / "combat_report_observations.json").read_text(encoding="utf-8"))


def annotated_positions(model, rule_id: str = FEARSOME_RULE_ID) -> list[int]:
    """Positions of events carrying an annotation by the rule (not unmatched_events: that list
    also drops the source of every link)."""
    return [
        event["position"] for event in model["events"]
        if any(item["rule_id"] == rule_id for item in event["annotations"])
    ]


def faulty_rule_set(name: str):
    """The production rule with its structured clause replaced by a known-faulty matcher."""
    rules = production_rules()
    rule = next(item for item in rules["rules"] if item["id"] == FEARSOME_RULE_ID)
    match = rule["match"]
    del match["fields"]
    if name != "phrase_without_ability":
        match["report_patterns"] = []
    clause = {
        "outcome_only": ("evidence.action_outcome_type_name", "Statmod"),
        "lifecycle_only": ("evidence.lifecycle_event_type_name", "Apply"),
    }.get(name)
    if clause:
        match["fields"] = [{"field": clause[0], "operator": "equals", "value": clause[1]}]
    if name == "any_same_owner_affect":
        rule["interpretation"]["effect"] = None
    elif name == "any_row_of_ability":
        rule["interpretation"]["effect"] = "Fearsome Reach"
    return rules


def with_instinct_phrases(report):
    """Synthetic card text on every decoded negative non-additive Instinct Apply row."""
    report = copy.deepcopy(report)
    for action in report["actions"]:
        stat = (action["evidence"].get("modifiers") or {}).get("statModifier_")
        if (
            action["evidence"].get("lifecycle_event_type_name") == "Apply"
            and stat and not stat["is_additive"] and stat["instinct"] < 0
        ):
            action["evidence"]["head_text"] = f"{abs(stat['instinct']) * 100:.3f}% Instinct."
    return report


class FieldClauseTests(unittest.TestCase):
    """Rule `match.fields` on decoded collector rows (A5 first slice).

    collector_rows_v1.json starts with five rows of build 59110 export combat-report-0629885f in
    the order of their export positions 70, 71, 139, 234, 48 (fixture positions 0 to 4); rows 5
    to 15 belong to the second slice (SecondSliceFieldClauseTests).
    """

    FIXTURE_POSITION = {70: 0, 71: 1, 139: 2, 234: 3, 48: 4}

    def setUp(self) -> None:
        # The first slice's counts are defined on its own five rows; later rows in the shared
        # fixture would join "any same-owner affect" in the same rounds and change them.
        self.report = fixture("collector_rows_v1.json")
        self.report["actions"] = self.report["actions"][:5]
        self.report["coverage"].update(action_count=5, rounds_with_actions=[1, 3, 5])
        self.rules = production_rules()
        self.observations = production_observations()

    def model(self, report=None, rules=None):
        return MODULE.build_analysis_model(
            report or self.report, rules or self.rules, self.observations, ROOT,
        )

    def test_fixture_rows_are_the_named_export_rows(self) -> None:
        positions = [action["evidence"]["collector_position"] for action in self.report["actions"]]
        self.assertEqual(sorted(self.FIXTURE_POSITION), sorted(positions))
        for position, index in self.FIXTURE_POSITION.items():
            self.assertEqual(position, positions[index])
        self.assertEqual("Battle Mastery", self.report["actions"][self.FIXTURE_POSITION[48]]["ability"])

    def test_only_apply_rows_with_negative_instinct_are_annotated(self) -> None:
        model = self.model()
        expected = [self.FIXTURE_POSITION[70], self.FIXTURE_POSITION[234]]
        self.assertEqual(expected, annotated_positions(model))
        for position in (71, 139, 48):
            self.assertFalse(model["events"][self.FIXTURE_POSITION[position]]["annotations"], position)
        fearsome_links = [link for link in model["links"] if link["rule_id"] == FEARSOME_RULE_ID]
        self.assertEqual(2, len(fearsome_links))
        for link in fearsome_links:
            self.assertEqual(link["source_event_id"], link["result_event_id"])
        for index in expected:
            annotation = model["events"][index]["annotations"][0]
            self.assertTrue(annotation["match_basis"].startswith("structured fields "), annotation["match_basis"])
            for name in ("action_outcome_type_name", "lifecycle_event_type_name", "is_additive", "instinct"):
                self.assertIn(name, annotation["match_basis"])
            self.assertEqual("Instinct reduction", annotation["effect"])

    def test_faulty_matchers_give_counts_the_check_rejects(self) -> None:
        wanted = [self.FIXTURE_POSITION[70], self.FIXTURE_POSITION[234]]
        report = with_instinct_phrases(self.report)
        faulty = {
            "any_same_owner_affect": 5, "any_row_of_ability": 4, "outcome_only": 3,
            "lifecycle_only": 3, "phrase_without_ability": 3,
        }
        for name, count in faulty.items():
            with self.subTest(matcher=name):
                model = self.model(report, faulty_rule_set(name))
                positions = annotated_positions(model)
                self.assertEqual(count, len(positions))
                self.assertNotEqual(wanted, positions)
        # The unbound phrase matcher is the only one that also claims Battle Mastery (export 48).
        phrase_model = self.model(report, faulty_rule_set("phrase_without_ability"))
        self.assertIn(self.FIXTURE_POSITION[48], annotated_positions(phrase_model))

    def test_clause_needs_the_row_itself_and_never_borrows_another_rows_fields(self) -> None:
        report = copy.deepcopy(self.report)
        report["actions"] = [report["actions"][self.FIXTURE_POSITION[71]], report["actions"][self.FIXTURE_POSITION[48]]]
        report["coverage"]["action_count"] = 2
        model = self.model(report)
        self.assertEqual([], annotated_positions(model))
        self.assertEqual([], model["links"])

    def test_absent_null_and_zero_do_not_satisfy_a_negative_clause(self) -> None:
        for mutate in (
            lambda stat, evidence: stat.update(instinct=0.0),
            lambda stat, evidence: stat.update(instinct=None),
            lambda stat, evidence: stat.pop("instinct"),
            lambda stat, evidence: stat.update(is_additive=True),
            lambda stat, evidence: stat.update(is_additive=0),
            lambda stat, evidence: evidence["modifiers"].pop("statModifier_"),
            lambda stat, evidence: evidence.update(lifecycle_event_type_name="apply"),
        ):
            report = copy.deepcopy(self.report)
            evidence = report["actions"][0]["evidence"]
            mutate(evidence["modifiers"]["statModifier_"], evidence)
            self.assertNotIn(0, annotated_positions(self.model(report)))

    def test_report_text_still_matches_and_either_form_is_named(self) -> None:
        report = with_instinct_phrases(self.report)
        report["actions"][self.FIXTURE_POSITION[70]]["evidence"]["modifiers"] = {}
        model = self.model(report)
        basis = model["events"][self.FIXTURE_POSITION[70]]["annotations"][0]["match_basis"]
        self.assertTrue(basis.startswith("constrained report pattern "), basis)
        self.assertTrue(
            model["events"][self.FIXTURE_POSITION[234]]["annotations"][0]["match_basis"].startswith(
                "constrained report pattern "
            )
        )

    def test_clause_raises_specificity_by_its_clause_count_only_on_the_structured_basis(self) -> None:
        rule = next(item for item in self.rules["rules"] if item["id"] == FEARSOME_RULE_ID)
        plain = copy.deepcopy(rule)
        del plain["match"]["fields"]
        self.assertEqual(
            MODULE.rule_specificity(plain)[0] + 4, MODULE.rule_specificity(rule, True)[0],
        )
        # Matched on report text (the OCR form): the clauses are not counted.
        self.assertEqual(MODULE.rule_specificity(plain), MODULE.rule_specificity(rule, False))
        self.assertEqual(MODULE.rule_specificity(plain), MODULE.rule_specificity(rule))
        self.assertEqual("1.2.0", MODULE.TOOL_VERSION)

    def test_ocr_matched_link_ranks_as_before_clauses_existed(self) -> None:
        """A rule matched on report text must not outrank a competitor because of its clauses.

        The competitor (no clauses, an exact phrase) is (5, 2, ...) against the clause rule's
        (5, 1, ...) on text; counting the four clauses on the text match would make the clause
        rule (9, 1, ...) and win wrongly."""
        report = with_instinct_phrases(self.report)
        index = self.FIXTURE_POSITION[70]
        report["actions"][index]["evidence"]["modifiers"] = {}
        phrase = report["actions"][index]["evidence"]["head_text"]
        rules = copy.deepcopy(self.rules)
        competitor = copy.deepcopy(next(item for item in rules["rules"] if item["id"] == FEARSOME_RULE_ID))
        competitor["id"] = "rule.test.fearsome-reach.exact-phrase.v1"
        del competitor["match"]["fields"]
        competitor["match"]["report_patterns"] = []
        competitor["match"]["report_phrases"] = [phrase]
        rules["rules"].append(competitor)
        model = self.model(report, rules)
        annotation = model["events"][index]["annotations"][0]
        self.assertEqual(competitor["id"], annotation["rule_id"])
        self.assertTrue(annotation["match_basis"].startswith("exact report phrase "), annotation["match_basis"])
        self.assertEqual([FEARSOME_RULE_ID], annotation["suppressed_rule_ids"])

    @unittest.skipUnless(PLACED_REPORT.is_file(), "placed collector export is not in this checkout")
    def test_full_placed_export_counts(self) -> None:
        report = json.loads(PLACED_REPORT.read_text(encoding="utf-8"))
        self.assertEqual([70, 234], annotated_positions(self.model(report)))
        phrased = with_instinct_phrases(report)
        for name, count in {
            # 60 before the second slice; its rules now claim 4 of those rows (2 Fiery Bonds, 2 Dawnsong
            # in this export) by higher specificity, so the faulty matcher no longer annotates them.
            "any_same_owner_affect": 56, "any_row_of_ability": 24, "outcome_only": 8,
            "lifecycle_only": 6, "phrase_without_ability": 3,
        }.items():
            with self.subTest(matcher=name):
                self.assertEqual(count, len(annotated_positions(self.model(phrased, faulty_rule_set(name)))))


class FieldClauseHoldsTests(unittest.TestCase):
    """field_clause_holds directly: absent and null are never read as zero."""

    def holds(self, action, operator, value, field="evidence.modifiers.statModifier_.instinct"):
        return MODULE.field_clause_holds(action, {"field": field, "operator": operator, "value": value})

    def action(self, instinct):
        return {"evidence": {"modifiers": {"statModifier_": {"instinct": instinct}}}}

    def test_absent_field_is_false_for_every_operator(self) -> None:
        for action in ({}, {"evidence": {}}, {"evidence": {"modifiers": {}}},
                       {"evidence": {"modifiers": {"statModifier_": {}}}}, {"evidence": None}):
            with self.subTest(action=action):
                self.assertFalse(self.holds(action, "less_than", 1))
                self.assertFalse(self.holds(action, "equals", 0))
                self.assertFalse(self.holds(action, "greater_than", -1))

    def test_null_field_is_false_for_every_operator(self) -> None:
        action = self.action(None)
        self.assertFalse(self.holds(action, "less_than", 1))
        self.assertFalse(self.holds(action, "equals", 0))
        self.assertFalse(self.holds(action, "greater_than", -1))

    def test_observed_values_hold_so_the_false_results_are_not_vacuous(self) -> None:
        self.assertTrue(self.holds(self.action(0), "equals", 0))
        self.assertTrue(self.holds(self.action(0.0), "equals", 0))
        self.assertTrue(self.holds(self.action(0.5), "less_than", 1))
        self.assertTrue(self.holds(self.action(-0.165912), "less_than", 0))
        self.assertFalse(self.holds(self.action(0), "less_than", 0))
        self.assertTrue(self.holds(self.action(2), "greater_than", 1))


# --- A5 second slice: five more rules with field clauses --------------------------------------

SLICE2_RULES = {
    "dawnsong": "rule.rhysarion.dawnsong.recovery.v1",
    "fiery_bonds": "rule.vhagar.fiery-bonds.taunt-wording.v1",
    "gales": "rule.velar.gales-of-power.first-strike.v1",
    "silent_shade": "rule.zivern.silent-shade.tactical-vulnerability.v1",
    "cleansing_wrath": "rule.seasmoke.cleansing-wrath.infectious-wrath.v1",
}
PLACED_SNAPSHOTS = ROOT / "Game_Details" / "Resources" / "_snapshots"
PLACED_REPORTS = sorted(PLACED_SNAPSHOTS.glob("*/analysis/combat-report-59110-*/combat-report.json"))
# Expected annotated events per rule over the placed build 59110 exports, by export key.
PLACED_EXPECTED = {
    "dawnsong": {"0629885f": 4, "579d78c4": 3, "c35f2b9a": 2, "0cb0f015": 2},
    "fiery_bonds": {"0629885f": 2, "579d78c4": 2},
    "gales": {"e208200b": 1},
    "silent_shade": {"579d78c4": 2, "c48c152d": 1},
    "cleansing_wrath": {"0ca880cb": 8, "f154da27": 4},
}


def annotated_by(model, rule_ids) -> list[int]:
    ids = set(rule_ids)
    return [
        event["position"] for event in model["events"]
        if any(item["rule_id"] in ids for item in event["annotations"])
    ]


def rule_set_with(mutate, rule_key: str):
    """Production rules with one slice-2 rule's clause list changed by mutate(clauses) -> clauses."""
    rules = production_rules()
    rule = next(item for item in rules["rules"] if item["id"] == SLICE2_RULES[rule_key])
    rule["match"]["fields"] = mutate(rule["match"]["fields"])
    return rules


def without(*field_suffixes: str):
    """A mutation that drops the clauses whose field ends with one of the suffixes."""
    return lambda clauses: [c for c in clauses if not c["field"].endswith(field_suffixes)]


def ability_unbound_dawnsong_rules(extra_sources):
    """Dawnsong's rule plus one clone per other (dragon, ability): the clone set is what a matcher
    with the source ability binding dropped annotates. The validator forbids a null source on a
    clause rule, so the binding cannot be removed in place."""
    rules = production_rules()
    original = next(item for item in rules["rules"] if item["id"] == SLICE2_RULES["dawnsong"])
    ids = [original["id"]]
    for number, (dragon, ability) in enumerate(extra_sources):
        clone = copy.deepcopy(original)
        clone["id"] = f"rule.test.unbound-recover.{number}.v1"
        clone["source"].update(dragon=dragon, ability=ability)
        rules["rules"].append(clone)
        ids.append(clone["id"])
    return rules, ids


class SecondSliceFieldClauseTests(unittest.TestCase):
    """Rules 15, 3, 1, 7 and 12 on rows 5 to 15 of collector_rows_v1.json.

    Fixture rows (collector_export, collector_position): 5 Dawnsong Recover Apply (0629885f, 108)
    and 6 Ebbing Fury Recover Apply (0629885f, 180); 7 Fiery Bonds TargetingMod Apply (0629885f,
    132) and 8 its Expire (0629885f, 218); 9 Gales of Power TurnPriority +1 Apply (e208200b, 176),
    10 the -1 Apply (c35f2b9a, 136) and 11 the -1 Expire (c35f2b9a, 217); 12 Silent Shade
    DamageReceivedMod Apply (c48c152d, 117) and 13 Expire (c48c152d, 181); 14 Cleansing Wrath
    RecoveryReceivedMod Apply (0ca880cb, 69) and 15 Expire (0ca880cb, 162)."""

    TRUE_ROW = {"dawnsong": 5, "fiery_bonds": 7, "gales": 9, "silent_shade": 12, "cleansing_wrath": 14}
    DISCRIMINATORS = (6, 8, 10, 11, 13, 15)

    def setUp(self) -> None:
        self.report = fixture("collector_rows_v1.json")
        self.rules = production_rules()
        self.observations = production_observations()

    def model(self, report=None, rules=None):
        return MODULE.build_analysis_model(
            report or self.report, rules or self.rules, self.observations, ROOT,
        )

    def test_fixture_rows_are_the_named_export_rows(self) -> None:
        expected = [
            ("Dawnsong", "0629885f", 108), ("Ebbing Fury", "0629885f", 180),
            ("Fiery Bonds", "0629885f", 132), ("Fiery Bonds", "0629885f", 218),
            ("Gales of Power", "e208200b", 176), ("Gales of Power", "c35f2b9a", 136),
            ("Gales of Power", "c35f2b9a", 217), ("Silent Shade", "c48c152d", 117),
            ("Silent Shade", "c48c152d", 181), ("Cleansing Wrath", "0ca880cb", 69),
            ("Cleansing Wrath", "0ca880cb", 162),
        ]
        rows = self.report["actions"][5:]
        self.assertEqual(16, len(self.report["actions"]))
        self.assertEqual(self.report["coverage"]["action_count"], len(self.report["actions"]))
        for row, (ability, key, position) in zip(rows, expected):
            self.assertEqual(ability, row["ability"])
            self.assertEqual(f"combat-report-59110-{key}", row["evidence"]["collector_export"])
            self.assertEqual(position, row["evidence"]["collector_position"])
        pairs = {(row["evidence"]["collector_export"], row["evidence"]["collector_position"]) for row in rows}
        self.assertEqual(len(rows), len(pairs))

    def test_each_rule_annotates_exactly_its_true_row_with_a_structured_basis(self) -> None:
        model = self.model()
        for key, rule_id in SLICE2_RULES.items():
            with self.subTest(rule=key):
                self.assertEqual([self.TRUE_ROW[key]], annotated_positions(model, rule_id))
                annotation = model["events"][self.TRUE_ROW[key]]["annotations"][0]
                self.assertEqual(rule_id, annotation["rule_id"])
                self.assertTrue(annotation["match_basis"].startswith("structured fields "), annotation["match_basis"])
                self.assertIn("action_outcome_type_name", annotation["match_basis"])
                self.assertIn("lifecycle_event_type_name", annotation["match_basis"])
        links = [link for link in model["links"] if link["rule_id"] in SLICE2_RULES.values()]
        self.assertEqual(5, len(links))
        for link in links:
            self.assertEqual(link["source_event_id"], link["result_event_id"])
        # Each discriminator row is left with no annotation at all, by any rule.
        for index in self.DISCRIMINATORS:
            self.assertFalse(model["events"][index]["annotations"], index)
        # The first slice's rule still annotates exactly its two rows.
        self.assertEqual([0, 3], annotated_positions(model))

    def test_basis_names_the_decoded_value_conditions(self) -> None:
        model = self.model()
        for key, name in (("dawnsong", "recovery"), ("gales", "turn_priority"),
                          ("silent_shade", "damage_mod"), ("cleansing_wrath", "recovery_mod")):
            self.assertIn(name, model["events"][self.TRUE_ROW[key]]["annotations"][0]["match_basis"])
        self.assertNotIn("turn_priority", model["events"][self.TRUE_ROW["fiery_bonds"]]["annotations"][0]["match_basis"])

    def test_faulty_matchers_give_the_fixture_counts_the_check_rejects(self) -> None:
        """Counts are annotated events over the 16 fixture rows. The same weakenings give the
        design's counts on all 27 placed files (26, 16, 2, 1, 3, 6, 13); see PlacedExportTests."""
        true = self.TRUE_ROW
        cases = [
            # (rule, weakening, expected annotated rows)
            ("fiery_bonds", without("lifecycle_event_type_name"), [7, 8]),       # + the Expire row
            ("gales", without("turn_priority"), [9, 10]),                        # + the -1 Apply row
            ("gales", without("lifecycle_event_type_name"), [9]),                # the only Expire is -1: still excluded by sign
            ("gales", without("lifecycle_event_type_name", "turn_priority"), [9, 10, 11]),
            ("silent_shade", without("lifecycle_event_type_name"), [12, 13]),
            ("cleansing_wrath", without("lifecycle_event_type_name"), [14, 15]),
            ("dawnsong", without("action_outcome_type_name"), [5]),              # guards future data only
            ("dawnsong", without("recovery"), [5]),
        ]
        for key, mutate, expected in cases:
            with self.subTest(rule=key, positions=expected):
                model = self.model(rules=rule_set_with(mutate, key))
                self.assertEqual(expected, annotated_positions(model, SLICE2_RULES[key]))
                self.assertIn(true[key], expected)
        # Dawnsong with the source ability binding dropped (clone per other ability) also claims Ebbing Fury.
        rules, ids = ability_unbound_dawnsong_rules([("Rhysarion", "Ebbing Fury")])
        self.assertEqual([5, 6], annotated_by(self.model(rules=rules), ids))

    def test_missing_null_or_wrong_valued_fields_do_not_satisfy_a_clause(self) -> None:
        def modifier_value(row, path):
            *keys, leaf = path
            node = row["evidence"]["modifiers"]
            for part in keys:
                node = node[part]
            return node, leaf

        mutations = [
            ("dawnsong", lambda r: r.update(recovery=None)),
            ("dawnsong", lambda r: r.pop("recovery")),
            ("dawnsong", lambda r: r.update(recovery=0)),
            ("dawnsong", lambda r: r["evidence"].update(lifecycle_event_type_name="Expire")),
            ("fiery_bonds", lambda r: r["evidence"].update(action_outcome_type_name="Statmod")),
            ("gales", lambda r: r["evidence"]["modifiers"].clear()),
            ("gales", lambda r: modifier_value(r, ("turnPriorityModifier_", "turn_priority"))[0].update(turn_priority=0)),
            ("gales", lambda r: modifier_value(r, ("turnPriorityModifier_", "turn_priority"))[0].update(turn_priority=None)),
            ("silent_shade", lambda r: r["evidence"]["modifiers"].clear()),
            ("silent_shade", lambda r: modifier_value(r, ("dmgReceivedModifier_", "damage_mod"))[0].update(damage_mod=-0.15)),
            ("cleansing_wrath", lambda r: r["evidence"]["modifiers"].clear()),
            ("cleansing_wrath", lambda r: modifier_value(r, ("recoveryReceivedModifier_", "recovery_mod"))[0].update(recovery_mod=0.15)),
            ("cleansing_wrath", lambda r: modifier_value(r, ("recoveryReceivedModifier_", "recovery_mod"))[0].update(recovery_mod=0)),
        ]
        for key, mutate in mutations:
            with self.subTest(rule=key):
                report = copy.deepcopy(self.report)
                mutate(report["actions"][self.TRUE_ROW[key]])
                self.assertEqual([], annotated_positions(self.model(report), SLICE2_RULES[key]))

    def test_rows_of_a_different_ability_with_the_same_shape_are_not_claimed(self) -> None:
        for key, ability in (("gales", "Blazing Fury"), ("silent_shade", "Ancestral Shield"),
                             ("cleansing_wrath", "Ancestral Shield"), ("fiery_bonds", "Basic Attack"),
                             ("dawnsong", "Ebbing Fury")):
            report = copy.deepcopy(self.report)
            report["actions"][self.TRUE_ROW[key]]["ability"] = ability
            self.assertEqual([], annotated_positions(self.model(report), SLICE2_RULES[key]), key)

    def test_ocr_style_events_still_match_phrase_and_pattern_rules_as_before(self) -> None:
        cases = [
            ("gales", "First-Strikestatus applied.", "exact report phrase "),
            ("silent_shade", "\u219015%Tactical damagereceived.", "exact report phrase "),
            ("cleansing_wrath", "15% recovery received. Lasts for 3 rounds.", "constrained report pattern "),
            ("dawnsong", "Recovers 133 total troops.", "constrained report pattern "),
            ("fiery_bonds", "BasicAttackswill forcefully target[Vhagar].", "exact report phrase "),
        ]
        for key, text, basis_prefix in cases:
            with self.subTest(rule=key):
                report = copy.deepcopy(self.report)
                row = report["actions"][self.TRUE_ROW[key]]
                row["evidence"].update(head_text=text, modifiers={}, action_outcome_type_name=None,
                                       lifecycle_event_type_name=None)
                row["recovery"] = None
                model = self.model(report)
                self.assertEqual([self.TRUE_ROW[key]], annotated_positions(model, SLICE2_RULES[key]))
                annotation = next(item for item in model["events"][self.TRUE_ROW[key]]["annotations"]
                                  if item["rule_id"] == SLICE2_RULES[key])
                self.assertTrue(annotation["match_basis"].startswith(basis_prefix), annotation["match_basis"])

    def test_negative_velar_row_with_card_text_still_matches_on_text_only(self) -> None:
        report = copy.deepcopy(self.report)
        report["actions"][10]["evidence"]["head_text"] = "First-Strikestatus applied."
        model = self.model(report)
        self.assertEqual([9, 10], annotated_positions(model, SLICE2_RULES["gales"]))
        self.assertTrue(model["events"][10]["annotations"][0]["match_basis"].startswith("exact report phrase "))
        self.assertTrue(model["events"][9]["annotations"][0]["match_basis"].startswith("structured fields "))

    def test_each_clause_raises_structured_specificity_by_its_clause_count(self) -> None:
        for key, rule_id in SLICE2_RULES.items():
            rule = next(item for item in self.rules["rules"] if item["id"] == rule_id)
            plain = copy.deepcopy(rule)
            del plain["match"]["fields"]
            with self.subTest(rule=key):
                self.assertEqual(
                    MODULE.rule_specificity(plain)[0] + len(rule["match"]["fields"]),
                    MODULE.rule_specificity(rule, True)[0],
                )
                self.assertEqual(MODULE.rule_specificity(plain), MODULE.rule_specificity(rule, False))


@unittest.skipUnless(PLACED_REPORTS, "placed collector exports are not in this checkout")
class PlacedExportTests(unittest.TestCase):
    """The design's counts over every placed build 59110 export (A5 section 5.2 and 5.3).

    Skipped where the Git-ignored snapshot tree is absent. The totals describe the 27 files placed
    on December 9, 2026; later placements add exports, so the per-file table is checked for the
    exports it names and every other export must stay at zero for these rules."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.rules = production_rules()
        cls.observations = production_observations()
        cls.reports = {
            path.parent.name.rsplit("-", 1)[-1]: json.loads(path.read_text(encoding="utf-8"))
            for path in PLACED_REPORTS
        }

    def count(self, rules, rule_ids, key):
        model = MODULE.build_analysis_model(self.reports[key], rules, self.observations, ROOT)
        return len(annotated_by(model, rule_ids))

    def total(self, rules, rule_ids):
        return sum(self.count(rules, rule_ids, key) for key in self.reports)

    def test_clause_counts_match_the_table_per_file(self) -> None:
        for rule_key, expected in PLACED_EXPECTED.items():
            for key in self.reports:
                with self.subTest(rule=rule_key, export=key):
                    self.assertEqual(
                        expected.get(key, 0), self.count(self.rules, [SLICE2_RULES[rule_key]], key),
                    )

    def test_faulty_matchers_reproduce_the_designs_numbers(self) -> None:
        def total(mutate, rule_key):
            return self.total(rule_set_with(mutate, rule_key), [SLICE2_RULES[rule_key]])

        self.assertEqual(16, total(without("lifecycle_event_type_name"), "fiery_bonds"))
        self.assertEqual(2, total(without("turn_priority"), "gales"))
        self.assertEqual(1, total(without("lifecycle_event_type_name"), "gales"))
        self.assertEqual(3, total(without("lifecycle_event_type_name", "turn_priority"), "gales"))
        self.assertEqual(6, total(without("lifecycle_event_type_name"), "silent_shade"))
        self.assertEqual(13, total(without("lifecycle_event_type_name"), "cleansing_wrath"))
        self.assertEqual(11, total(without("action_outcome_type_name"), "dawnsong"))
        self.assertEqual(11, total(without("recovery"), "dawnsong"))
        others = sorted({
            (action["actor"], action["ability"])
            for report in self.reports.values() for action in report["actions"]
            if action["ability"] != "Dawnsong" and action["kind"] == "affect"
            and action["evidence"].get("action_outcome_type_name") == "Recover"
            and action["evidence"].get("lifecycle_event_type_name") == "Apply"
            and isinstance(action.get("recovery"), (int, float)) and action["recovery"] > 0
        })
        rules, ids = ability_unbound_dawnsong_rules(others)
        self.assertEqual(26, self.total(rules, ids))

    def test_total_annotated_by_the_five_rules(self) -> None:
        self.assertEqual(31, self.total(self.rules, list(SLICE2_RULES.values())))


if __name__ == "__main__":
    unittest.main()
