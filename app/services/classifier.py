from __future__ import annotations

import json
import re
from dataclasses import dataclass

from app.models import MenuItem


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9\s]", " ", text.lower()).strip()


def _tokenize(text: str) -> set[str]:
    return {token for token in _normalize(text).split() if token}


def _priority_rank(priority: str) -> int:
    return {"low": 1, "medium": 2, "high": 3}.get(priority, 2)


@dataclass
class ComplaintRule:
    complaint_type: str
    priority: str
    action: str
    team: str
    keywords: tuple[str, ...]


COMPLAINT_RULES = [
    ComplaintRule(
        complaint_type="food_temperature_issue",
        priority="medium",
        action="Offer a remake or replacement for the affected item.",
        team="kitchen",
        keywords=("cold", "not hot", "lukewarm", "thanda"),
    ),
    ComplaintRule(
        complaint_type="taste_issue",
        priority="medium",
        action="Review the recipe and remake the item as per customer preference.",
        team="kitchen",
        keywords=("too salty", "too sweet", "too spicy", "bland", "sugar", "salt", "taste"),
    ),
    ComplaintRule(
        complaint_type="freshness_issue",
        priority="high",
        action="Replace the item immediately and check current ingredient stock.",
        team="inventory",
        keywords=("stale", "smelled bad", "not fresh", "spoiled", "freshness"),
    ),
    ComplaintRule(
        complaint_type="wrong_order",
        priority="high",
        action="Send the correct order immediately and apologize to the customer.",
        team="counter",
        keywords=("wrong order", "received wrong", "different item", "not what i ordered"),
    ),
    ComplaintRule(
        complaint_type="missing_item",
        priority="high",
        action="Check the order and send the missing item immediately.",
        team="service",
        keywords=("missing", "not received", "forgot", "left out"),
    ),
    ComplaintRule(
        complaint_type="late_service",
        priority="medium",
        action="Escalate to service staff and update the customer on the delay.",
        team="service",
        keywords=("late", "delay", "waiting", "slow service", "long time"),
    ),
    ComplaintRule(
        complaint_type="quantity_issue",
        priority="medium",
        action="Verify the portion size and offer a replacement if needed.",
        team="kitchen",
        keywords=("less quantity", "very less", "small portion", "not enough", "quantity"),
    ),
    ComplaintRule(
        complaint_type="customization_issue",
        priority="medium",
        action="Remake the item according to the requested customization.",
        team="kitchen",
        keywords=("without sugar", "less sugar", "extra spicy", "asked for"),
    ),
    ComplaintRule(
        complaint_type="billing_issue",
        priority="medium",
        action="Verify the bill and resolve the payment mismatch.",
        team="cash_counter",
        keywords=("charged twice", "billing", "wrong bill", "extra charge", "refund", "money deducted"),
    ),
    ComplaintRule(
        complaint_type="hygiene_issue",
        priority="high",
        action="Escalate to the manager immediately and inspect hygiene standards.",
        team="manager",
        keywords=("dirty", "hair", "insect", "hygiene", "unclean", "smell"),
    ),
]


GROUP_TEAM_MAP = {
    "Chai": "beverage_counter",
    "Juices": "beverage_counter",
    "Maggi": "kitchen",
    "Parathas": "kitchen",
    "Bun Omelette": "egg_station",
}


class ComplaintClassifier:
    def classify(self, complaint_text: str, menu_items: list[MenuItem]) -> dict:
        normalized = _normalize(complaint_text)
        tokens = _tokenize(complaint_text)
        menu_matches = self._match_menu_items(normalized, tokens, menu_items)
        rule_matches = self._match_rules(normalized)
        context = self._build_context(tokens, menu_matches, rule_matches)

        menu_groups = list(dict.fromkeys(match["menu_group"] for match in menu_matches))
        item_names = list(dict.fromkeys(match["item_name"] for match in menu_matches))
        complaint_types = [rule.complaint_type for rule in rule_matches] or ["general_feedback"]
        priority = max([rule.priority for rule in rule_matches] or ["medium"], key=_priority_rank)
        assigned_team = sorted(
            {rule.team for rule in rule_matches}
            or {GROUP_TEAM_MAP[group] for group in menu_groups if group in GROUP_TEAM_MAP}
            or {"service"}
        )
        recommended_action = " ".join(dict.fromkeys(rule.action for rule in rule_matches)) or (
            "Review the complaint manually and contact the customer with a resolution."
        )

        summary_targets = ", ".join(item_names or menu_groups or ["order"])
        summary_issues = ", ".join(issue.replace("_", " ") for issue in complaint_types)
        summary = (
            f"Customer reported {summary_issues} for {summary_targets}. "
            f"Original complaint: {complaint_text.strip()}"
        )

        result = {
            "menu_group": menu_groups,
            "item_names": item_names,
            "complaint_type": complaint_types,
            "priority": priority,
            "sentiment": "negative",
            "summary": summary,
            "recommended_action": recommended_action,
            "assigned_team": assigned_team,
        }
        return {
            "result": result,
            "retrieved_context": context,
            "customer_response": (
                "Thanks for reporting this to Chai House Cafe. "
                f"We have logged your complaint as {priority} priority. {summary}"
            ),
            "result_json": json.dumps(result, indent=2),
        }

    def _match_menu_items(self, normalized: str, tokens: set[str], menu_items: list[MenuItem]) -> list[dict]:
        matches = []
        for item in menu_items:
            phrases = [item.name.lower(), *[alias.strip().lower() for alias in item.aliases.split(",") if alias.strip()]]
            phrase_hits = sum(1 for phrase in phrases if phrase and phrase in normalized)
            token_hits = sum(len(_tokenize(phrase) & tokens) for phrase in phrases)
            if not phrase_hits and not token_hits:
                continue
            matches.append(
                {
                    "item_name": item.name,
                    "menu_group": item.category,
                    "score": phrase_hits * 2 + token_hits,
                    "phrases": phrases,
                }
            )
        matches.sort(key=lambda item: item["score"], reverse=True)
        return matches[:5]

    def _match_rules(self, normalized: str) -> list[ComplaintRule]:
        return [rule for rule in COMPLAINT_RULES if any(keyword in normalized for keyword in rule.keywords)]

    def _build_context(self, tokens: set[str], menu_matches: list[dict], rule_matches: list[ComplaintRule]) -> list[dict]:
        context = []
        for match in menu_matches:
            context.append(
                {
                    "source": "menu",
                    "title": match["item_name"],
                    "menu_group": match["menu_group"],
                    "keyword_score": match["score"],
                    "semantic_score": len(tokens & set().union(*(_tokenize(phrase) for phrase in match["phrases"]))),
                    "matched_text": f"{match['item_name']} belongs to {match['menu_group']}.",
                }
            )
        for rule in rule_matches:
            context.append(
                {
                    "source": "policy",
                    "title": rule.complaint_type,
                    "menu_group": "",
                    "keyword_score": 1,
                    "semantic_score": len(tokens & set().union(*(_tokenize(keyword) for keyword in rule.keywords))),
                    "matched_text": rule.action,
                }
            )
        context.sort(key=lambda item: (item["keyword_score"], item["semantic_score"]), reverse=True)
        return context[:6]
