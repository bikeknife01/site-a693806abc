from __future__ import annotations

import copy
import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
MODULE_PATH = ROOT / "projects" / "combat-report-extractor" / "validate_combat_report_rules.py"
SPEC = importlib.util.spec_from_file_location("validate_combat_report_rules", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(MODULE)
FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class CombatReportRuleValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.rules = fixture("rules_valid.json")
        self.observations = fixture("observations_valid.json")

    def validate(self):
        return MODULE.validate_stores(self.rules, self.observations, ROOT)

    def test_valid_minimal_stores(self) -> None:
        self.assertEqual([], self.validate())
        self.assertEqual([], MODULE.validate_stores(
            {"metadata": {"schema_version": "1.0.0", "updated": "2026-10-08", "purpose": "Empty"}, "rules": []},
            {"metadata": {"schema_version": "1.0.0", "updated": "2026-10-08"}, "observations": []}, ROOT,
        ))

    def test_controlled_enums_are_rejected(self) -> None:
        paths = [
            ("status", "invalid"), ("relationship", "causal"),
        ]
        for key, value in paths:
            with self.subTest(key=key):
                rules = copy.deepcopy(self.rules)
                rules["rules"][0][key] = value
                errors = MODULE.validate_stores(rules, self.observations, ROOT)
                self.assertTrue(any("invalid enum value" in error for error in errors), errors)
        for section, key, value in [
            ("source", "ability_type", "spell"), ("match", "owner_scope", "nearby"),
            ("interpretation", "provenance", "guessed"), ("interpretation", "confidence", "likely"),
        ]:
            with self.subTest(key=key):
                rules = copy.deepcopy(self.rules)
                rules["rules"][0][section][key] = value
                errors = MODULE.validate_stores(rules, self.observations, ROOT)
                self.assertTrue(any("invalid enum value" in error for error in errors), errors)
        observations = copy.deepcopy(self.observations)
        observations["observations"][0]["quality"]["visual_review"] = "maybe"
        self.assertTrue(any("invalid enum value" in error for error in MODULE.validate_stores(self.rules, observations, ROOT)))

    def test_duplicate_and_dangling_ids(self) -> None:
        self.rules["rules"].append(copy.deepcopy(self.rules["rules"][0]))
        self.assertIn("duplicate rule ID", "\n".join(self.validate()))
        self.rules = fixture("rules_valid.json")
        self.rules["rules"][0]["evidence"]["supports"] = ["observation.missing.001"]
        self.assertIn("dangling supports observation", "\n".join(self.validate()))

    def test_invalid_canonical_names(self) -> None:
        self.rules["rules"][0]["source"]["dragon"] = "Not A Dragon"
        self.assertIn("unknown canonical dragon", "\n".join(self.validate()))
        self.rules = fixture("rules_valid.json")
        self.rules["rules"][0]["source"]["ability"] = "Not An Ability"
        self.assertIn("unknown canonical ability", "\n".join(self.validate()))

    def test_inferred_rule_requires_limitations(self) -> None:
        self.rules["rules"][0]["limitations"] = []
        self.assertIn("requires at least one limitation", "\n".join(self.validate()))

    def test_unsafe_evidence_path_and_account_identifier(self) -> None:
        self.observations["observations"][0]["location"]["frame_basename"] = "C:\\private\\frame.jpg"
        self.assertIn("absolute local path", "\n".join(self.validate()))
        self.observations = fixture("observations_valid.json")
        self.observations["observations"][0]["quality"]["notes"] = ["player_id=123"]
        self.assertIn("account identifier", "\n".join(self.validate()))

    def test_disputed_rule_requires_counterevidence(self) -> None:
        rule = self.rules["rules"][0]
        rule["status"] = "disputed"
        rule["interpretation"]["confidence"] = "disputed"
        self.assertIn("disputed rule requires counterevidence", "\n".join(self.validate()))

    def test_timing_correlation_rejects_causal_wording(self) -> None:
        rule = self.rules["rules"][0]
        rule["relationship"] = "timing_correlation"
        rule["interpretation"]["summary"] = "Eclipse Cover causes Advantage."
        self.assertIn("uses causal wording", "\n".join(self.validate()))


    def fields_rule(self, relationship: str = "explicit", **clause):
        rule = self.rules["rules"][0]
        rule["relationship"] = relationship
        rule["match"]["fields"] = [{
            "field": "evidence.modifiers.statModifier_.instinct", "operator": "less_than", "value": 0,
            **clause,
        }]
        return rule

    def test_field_clause_on_explicit_and_ui_alias_rules_is_valid(self) -> None:
        for relationship in ("explicit", "ui_alias"):
            with self.subTest(relationship=relationship):
                self.rules = fixture("rules_valid.json")
                self.fields_rule(relationship)
                self.assertEqual([], self.validate())
        production = json.loads((ROOT / "data" / "combat_report_rules.json").read_text(encoding="utf-8"))
        self.assertTrue(any(rule["match"].get("fields") for rule in production["rules"]))

    def test_field_clause_rejects_unknown_field_operator_and_value_type(self) -> None:
        cases = [
            ({"field": "evidence.modifiers.statModifier_.speed"}, "invalid enum value"),
            ({"field": "actor"}, "invalid enum value"),
            ({"operator": "contains"}, "invalid enum value"),
            ({"operator": "less_than", "field": "evidence.action_outcome_type_name", "value": "Statmod"},
             "needs a numeric field"),
            ({"value": "negative"}, "value for 'evidence.modifiers.statModifier_.instinct' must be number"),
            ({"field": "evidence.modifiers.statModifier_.is_additive", "operator": "equals", "value": 0},
             "must be boolean"),
        ]
        for clause, message in cases:
            with self.subTest(clause=clause):
                self.rules = fixture("rules_valid.json")
                self.fields_rule(**clause)
                self.assertIn(message, "\n".join(self.validate()))

    def test_field_clause_rejects_unknown_keys_and_empty_lists(self) -> None:
        rule = self.fields_rule()
        rule["match"]["fields"][0]["note"] = "extra"
        self.assertIn("additional property is not allowed", "\n".join(self.validate()))
        rule["match"]["fields"] = []
        self.assertIn("requires at least 1 item", "\n".join(self.validate()))

    def test_field_clause_requires_non_null_source_dragon_and_ability(self) -> None:
        for key in ("dragon", "ability"):
            with self.subTest(null=key):
                self.rules = fixture("rules_valid.json")
                rule = self.fields_rule()
                rule["source"][key] = None
                self.assertIn(f"match.fields requires a non-null source.{key}", "\n".join(self.validate()))
        # A rule without clauses may still leave them null; the check is only on field clauses.
        self.rules = fixture("rules_valid.json")
        rule = self.rules["rules"][0]
        rule["source"]["ability"] = None
        self.assertNotIn("match.fields requires", "\n".join(self.validate()))

    def test_schema_field_and_operator_enums_match_the_validator_vocabulary(self) -> None:
        schema = json.loads((ROOT / "projects" / "combat-report-extractor" / "schemas"
                             / "combat-report-rules.schema.json").read_text(encoding="utf-8"))
        properties = schema["properties"]["rules"]["items"]["properties"]["match"]["properties"]
        clause = properties["fields"]["items"]["properties"]
        self.assertEqual(set(MODULE.FIELD_CLAUSE_FIELDS), set(clause["field"]["enum"]))
        self.assertEqual(set(MODULE.FIELD_CLAUSE_OPERATORS), set(clause["operator"]["enum"]))

    def test_field_clause_requires_explicit_or_ui_alias_relationship(self) -> None:
        for relationship in ("emitted_effect", "unnamed_result", "inferred_exclusive_mapping",
                             "timing_correlation", "unresolved"):
            with self.subTest(relationship=relationship):
                self.rules = fixture("rules_valid.json")
                self.fields_rule(relationship)
                self.assertIn("match.fields requires an explicit or ui_alias relationship",
                              "\n".join(self.validate()))


if __name__ == "__main__":
    unittest.main()
