from agent import planner
from agent.locator.locator_builder import LocatorBuilder
from agent.locator.locator_service import LocatorService
import re

class AILocatorService:

    def __init__(
        self,
        planner,
        locator_builder,
        locator_service

    ):
        self.planner = planner
        self.locator_builder = locator_builder
        self.locator_service = locator_service

    def ai_locator_healing(self, elements,step_name, agent_prompt,target,context):
        print(f"AI locator healing for {step_name}")
        ai_response = planner.get_locators(elements,step_name,agent_prompt)
        if not ai_response:
            print("No AI response for locator healing")
            return None
        ai_locators = ai_response["locators"]
        if not ai_locators:
            print("No AI locators returned from planner")
            return None
        ranked_locators = self.rank_ai_locators(ai_locators,target,context)
        locator = self.try_ai_locators(ranked_locators,elements)
        return locator
    
    def rank_ai_locators(self,locators,target,context=None):
        STRATEGY_WEIGHT = {
            "role": 700,
            "label": 600,
            "id": 550,
            "placeholder": 500,
            "text": 400,
            "aria": 300,
            "css": 200,
            "xpath": 100,
            "class": 100
        }

        target = self.locator_builder.normalize(target or "")
        context = self.locator_builder.normalize(context or "")

        target_words = set(target.split())

        ranked = []

        for locator in locators:

            strategy = (
                locator.get("strategy", "")
                .strip()
                .lower()
            )

            confidence = locator.get(
                "confidence",
                0
            )

            score = (
                STRATEGY_WEIGHT.get(
                    strategy,
                    0
                )
                + confidence
            )

            value = self.locator_builder.normalize(
                locator.get(
                    "value",
                    locator.get(
                        "name",
                        ""
                    )
                )
            )

            # ---------------------------------
            # Semantic similarity with target
            # ---------------------------------

            if target_words and value:

                value_words = set(
                    value.split()
                )

                overlap = len(
                    target_words.intersection(
                        value_words
                    )
                )

                coverage = (
                    overlap /
                    len(target_words)
                )

                # Max +300
                score += int(
                    coverage * 300
                )

                # Penalize extra words
                extra_words = max(
                    0,
                    len(value_words) - overlap
                )

                score -= (
                    extra_words * 15
                )

            # ---------------------------------
            # Context boost
            # ---------------------------------

            if context and value:

                if context == value:
                    score += 200

                elif context in value:
                    score += 100

            locator["_final_score"] = score

            ranked.append(locator)

        ranked.sort(
            key=lambda x: x["_final_score"],
            reverse=True
        )

        print("\nRANKED AI LOCATORS")
        print("-" * 80)

        for locator in ranked:

            print(
                f"Score={locator['_final_score']} | "
                f"Strategy={locator.get('strategy')} | "
                f"Confidence={locator.get('confidence')} | "
                f"Value={locator.get('value') or locator.get('name')}"
            )

        return ranked

    def try_ai_locators(self,sorted_ai_locators,element=None):
        candidates = sorted_ai_locators
        for candidate in candidates:
            print(f"Trying AI locator: {candidate}")
            locator = (self.locator_builder.build_locator_from_ai_candidate(candidate))
            if not locator:
                continue
            if self.locator_service.validate_ai_locator(locator,element):
                print("✅ AI locator succeeded")
                return locator.first
        return None