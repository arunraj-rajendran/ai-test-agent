import re
from difflib import SequenceMatcher
class ElementResolver:

    def rank_locators(self, elements, intent,context=None):
        removable_words = [
            "button",
            "link",
            "textbox",
            "input",
            "field",
            "dropdown",
            "modal",
        ]

        # Normalize before lowercasing so codes like "03LB" become
        # "03 lb" (same as option text), not glued "03lb".
        intent = self.normalize(intent)
        for word in removable_words:
            intent = re.sub(rf"\b{re.escape(word)}\b", " ", intent)
        intent = " ".join(intent.split())

        #print(f"Intent: {intent}")
        candidates = []

        TAG_SCORES = {
            "button": 40,
            "a": 35,
            "input": 35,
            "select": 30,
            "textarea": 30,
            "option": 25,
            "label": 10,
            "img": 5,
            "span": 0,
            "p": -10,
            "li": -10,
            "div": -20
        }

        BAD_IDS = {
            "spa-root",
            "root",
            "__next",
            "app",
            "main"
        }

        intent_words = intent.split()
        intent_word_count = len(intent_words)
        intent_compact = intent.replace(" ", "")
        for e in elements:
            text = self.normalize(e.get("directText") or e.get("text") or "")
            placeholder = self.normalize(e.get("placeholder") or "")
            aria = self.normalize(e.get("ariaLabel") or "")
            label_text = self.normalize(e.get("labelText") or e.get("label") or "")
            element_id = self.normalize(e.get("id") or "")
            element_class = self.normalize(e.get("class") or "")
            alt = self.normalize(e.get("alt") or "")
            role = self.normalize(e.get("role") or "")
            onclick = self.normalize(e.get("onclick") or "")
            tag = (e.get("tag") or "").lower()
            card_title = self.normalize(e.get("cardTitle") or "")
            card_text = self.normalize(e.get("cardText") or "")
            container_id = self.normalize(e.get("containerId") or "")

            element_type = (e.get("type") or "").lower()

            if element_type in ["checkbox", "radio"]:
                text = self.normalize(e.get("labelText") or e.get("text") or "")
            else:
                text = self.normalize(e.get("directText") or e.get("text") or "")

            # Skip root containers

            if element_id in BAD_IDS:
                continue

            # Skip huge text blocks
            if len(text) > 150:
                text = text[:150] + "..."

            relevance = 0
            
            # ----------------------------
            # Exact matches
            # ----------------------------
            if intent == text:
                relevance = max(relevance, 200)
            if intent == aria:
                relevance = max(relevance, 190)
            if intent == label_text:
                relevance = max(relevance, 190)
            if intent == alt:
                relevance = max(relevance, 190)
            if intent == placeholder:
                relevance = max(relevance, 170)
            if intent == element_id:
                relevance = max(relevance, 150)
            if intent == element_class:
                relevance = max(relevance, 130)

            # ----------------------------
            # Strict single-word handling
            # ----------------------------
            if intent_word_count == 1:
                exact_single_word = (
                    text == intent or
                    aria == intent or
                    label_text == intent or
                    alt == intent
                )
                if exact_single_word:
                    relevance += 50
            

            # ----------------------------
            # Phrase matches
            # ----------------------------
            def phrase_score(source, base_score):
                if not source:
                    return 0
                # Intent phrase fully contained in source
                # e.g. intent="valid from", source="valid from date field"
                if self.contains_phrase(source, intent):
                    return max(base_score, 30)
                # Source (label) fully contained in intent
                # e.g. intent="valid from date", label="valid from"
                # Reject weak subsets like intent="service providers management"
                # matching a lone "Management" button.
                if self.contains_phrase(intent, source):
                    source_words = source.split()
                    if len(source_words) < 2:
                        return 0
                    coverage = (
                        len(source_words) / max(intent_word_count, 1)
                    )
                    if coverage < 0.5:
                        return 0
                    bonus = min(len(source_words), 4) * 15
                    return max(base_score + bonus, 30)
                return 0

            def code_or_prefix_score(source, base_score):
                """
                Match mission/option codes: intent "03LB" vs
                text "03LB - NSAC Lebanon" (normalized "03 lb ...").
                """
                if not source or not intent:
                    return 0
                source_words = source.split()
                if not source_words:
                    return 0
                source_compact = source.replace(" ", "")
                if source_compact == intent_compact:
                    return base_score + 50
                if source_words[0] == intent or intent in source_words:
                    return base_score + 40
                if (
                    source.startswith(intent + " ")
                    or source_compact.startswith(intent_compact)
                ):
                    return base_score + 45
                return 0

            text_phrase_score = phrase_score(text, 100)
            aria_phrase_score = phrase_score(aria, 90)
            label_phrase_score = phrase_score(label_text, 90)
            alt_phrase_score = phrase_score(alt, 90)
            placeholder_phrase_score = phrase_score(placeholder, 80)
            id_phrase_score = phrase_score(element_id, 70)
            class_phrase_score = phrase_score(element_class, 60)

            text_code_score = code_or_prefix_score(text, 160)
            value_code_score = code_or_prefix_score(
                self.normalize(e.get("value") or ""),
                150
            )
            id_code_score = code_or_prefix_score(element_id, 140)

            relevance = max(
                relevance,
                text_phrase_score,
                aria_phrase_score,
                label_phrase_score,
                alt_phrase_score,
                placeholder_phrase_score,
                id_phrase_score,
                class_phrase_score,
                text_code_score,
                value_code_score,
                id_code_score,
            )

            # ----------------------------
            # Penalize broad matches
            # ----------------------------
            def is_strong_prefix_hit(source):
                if not source or not intent:
                    return False
                words = source.split()
                source_compact = source.replace(" ", "")
                return bool(
                    words
                    and (
                        words[0] == intent
                        or source.startswith(intent + " ")
                        or source_compact.startswith(intent_compact)
                        or intent in words
                        or source_compact == intent_compact
                    )
                )

            if intent_word_count == 1:
                # Don't punish option/mission codes where the
                # intent is the leading token of a longer label.
                strong_hit = (
                    is_strong_prefix_hit(text)
                    or is_strong_prefix_hit(aria)
                    or is_strong_prefix_hit(label_text)
                    or is_strong_prefix_hit(element_id)
                    or is_strong_prefix_hit(
                        self.normalize(e.get("value") or "")
                    )
                )
                if not strong_hit:
                    if text and text != intent:
                        relevance -= 40
                    if aria and aria != intent:
                        relevance -= 30
                    if label_text and label_text != intent:
                        relevance -= 30

            # Extra confidence if both text and id match
            if (
                self.contains_phrase(text, intent)
                and self.contains_phrase(element_id, intent)
            ):
                relevance = max(relevance, 125)

            # Prefer native options only when their select is accessible.
            if tag == "option" and relevance > 0:
                if e.get("isActiveDropdownOption"):
                    relevance += 40
                else:
                    relevance -= 100

            # ----------------------------
            # Close / Cancel special case
            # ----------------------------

            if "close" in intent or "cancel" in intent:
                if (
                    "close" in aria
                    or "cancel" in aria
                    or "close" in label_text
                    or "cancel" in label_text
                    or "close" in element_id
                    or "cancel" in element_id
                    or "close" in element_class
                    or "cancel" in element_class
                    or "close" in alt
                    or "cancel" in alt
                ):
                    relevance = max(relevance, 150)

            # Ignore unrelated elements (also drop penalty-only scores)
            if relevance <= 0:
                continue

            if context:
                normalized_context = self.normalize(context)
                generic_intents = {
                    "add", "edit", "remove", "delete", "cancel",
                    "close", "save", "ok", "yes", "no", "apply",
                    "continue", "next", "back", "submit", "select",
                }
                title_matches_context = False

                # -----------------------------------------
                # CARD TITLE = strong contextual evidence
                # -----------------------------------------
                if card_title:
                    # Exact card title match
                    if card_title == normalized_context:
                        relevance += 100
                        title_matches_context = True

                    # Card title contains the requested context
                    elif self.contains_phrase(card_title, normalized_context):
                        relevance += 80
                        title_matches_context = True

                    # Fuzzy card-title match
                    elif self.fuzzy_match(card_title, normalized_context) > 0.6:
                        relevance += 60
                        title_matches_context = True

                    # Do NOT boost titles that only contain a generic
                    # intent ("Add Family Member" vs intent "Add").
                    # That steals ranking from the real section.
                    elif (
                        intent not in generic_intents
                        and self.contains_phrase(card_title, intent)
                    ):
                        relevance += 70

                    # Wrong-section penalty: title matches Add but
                    # not "External identifiers"
                    elif (
                        intent in generic_intents
                        and self.contains_phrase(card_title, intent)
                        and not self.contains_phrase(
                            card_title, normalized_context
                        )
                    ):
                        relevance -= 50

                    elif (
                        intent in generic_intents
                        and not self.contains_phrase(
                            card_title, normalized_context
                        )
                    ):
                        relevance -= 150

                # -----------------------------------------
                # CARD TEXT = context, scaled by tightness
                # A page dump that happens to contain the
                # words is much weaker than a short section.
                # -----------------------------------------
                if card_text:
                    if normalized_context in card_text :
                        relevance += 100
                    card_text_words = max(len(card_text.split()), 1)
                    if self.contains_phrase(card_text, normalized_context):
                        if card_text_words <= 20:
                            relevance += 80
                        elif card_text_words <= 80:
                            relevance += 40
                        else:
                            relevance += 10
                    elif (
                        intent not in generic_intents
                        and self.contains_phrase(card_text, intent)
                    ):
                        relevance += 20
                    elif (
                        card_text_words <= 80
                        and self.fuzzy_match(
                            card_text, normalized_context
                        ) > 0.6
                    ):
                        relevance += 15

                    # Prefer the element whose card text is the
                    # section itself, not the whole page.
                    if (
                        not title_matches_context
                        and card_text_words > 80
                        and self.contains_phrase(
                            card_text, normalized_context
                        )
                    ):
                        relevance -= 20

            semantic_score = relevance

            # ----------------------------
            # Tag preference
            # ----------------------------
            semantic_score += TAG_SCORES.get(tag, 0)
            if role:
                semantic_score += 2
            if onclick:
                semantic_score += 2

            # Prefer actionable controls
            if tag in ["button", "input", "a", "select", "option"]:
                semantic_score += 10

            if tag == "input" and e.get("type") in ["checkbox", "radio"]:
                semantic_score += 25

            # clickable div bonus
            if tag == "div":
                if role:
                    semantic_score += 5
                if aria:
                    semantic_score += 5
                if onclick:
                    semantic_score += 5

            if element_type == "dropdown" and tag == "Select":
                semantic_score += 50

            if element_type == "dropdown" and tag == "li":
                semantic_score += 20
            
            # ----------------------------
            # Container scoring
            # ----------------------------            
            container_score = 0
            container_title = self.normalize(e.get("containerTitle", ""))

            if context:
                normalized_context = self.normalize(context)
                if (normalized_context== container_title):
                    container_score += 100
                elif self.contains_phrase(container_title,normalized_context):
                    container_score += 80



            # -----------------------------------------
            # VISUAL RANKING
            # -----------------------------------------
            # Position must NEVER overpower semantic
            # matching such as text, card title, aria,
            # label, etc.
            position_score = 0

            # Top-most is only a small preference.
            if e.get("isTopMost"):
                position_score += 15

            # Modal depth is useful, but should remain
            # a small bonus.
            modal_depth = e.get("modalDepth", 0) or 0
            position_score += min(modal_depth * 5, 15)

            # z-index is only a visibility hint.
            z_index = e.get("zIndex", 0) or 0

            if z_index > 0:
                position_score += min(z_index, 10)

            # Never allow visual ranking to contribute
            # more than 30 points.
            position_score = min(position_score, 30)
            
            final_score = (semantic_score +container_score +position_score)
            
            candidates.append({
                "element": e,
                "semantic_score": semantic_score,
                "container_score": container_score,
                "position_score": position_score,
                "final_score": final_score
            })

        return candidates

    def find_best_match(self, elements, intent,context=None,element_type=""):
        candidates = []
        candidates = self.rank_locators(elements, intent,context)
        if not candidates:
            return None
        
        for candidate in sorted(candidates,key=lambda x: x["final_score"],reverse=True)[:3]:
            text = candidate['element'].get('text') or ""
            if len(text) > 30:
                text = text[:30] + "..."

            scroll_info = candidate["element"].get("scrollInfo", {})
            scrollReq = False
            if scroll_info.get("needsScroll"):
                scrollReq = True
            
            print(
                f"SCORE={candidate['final_score']} ,"
                f" TAG={candidate['element'].get('tag')} ,"
                f" TEXT={text} ,"
                f" ID={candidate['element'].get('id')} ,"
                f" CARD_TITLE={candidate['element'].get('cardTitle')} ,"
                f" ELEMENT_TYPE={candidate['element'].get('type')} ,"
                f" ARIA_LABEL={candidate['element'].get('ariaLabel')} ,"
                f" PLACE_HOLDER={candidate['element'].get('placeholder')} ,"
                f" NAME={candidate['element'].get('name')} ,"
                f" TOP_MOST={candidate['element'].get('isTopMost')} ,"
                f" IN_VIEW_PORT={candidate['element'].get('inViewport')} ,"
                f" NEED_SCROLL={scrollReq} "
            )

        if element_type == "dropdown":
            MIN_CONFIDENCE = 40
        else:
            MIN_CONFIDENCE = 200

        sorted_candidates = sorted(candidates,key=lambda x: x["final_score"],reverse=True)
        best_match = sorted_candidates[0]
        # Ambiguous match detection
        if len(sorted_candidates) > 1:
            score_gap = (best_match["final_score"]- sorted_candidates[1]["final_score"])
            if score_gap<5 and score_gap >0:
                print("Ambiguous match detected. Resolver healing should retry.")
                return None

        for candidate in sorted(candidates,key=lambda x: x["final_score"],reverse=True)[:3]:    
            if candidate["final_score"] < MIN_CONFIDENCE:
                print(f"No confident match found. "f"Best score={candidate['final_score']}")
                return None

            # Element is already accessible.
            if candidate["element"].get("inViewport") and candidate["element"].get("isTopMost"):
                return candidate["element"]

            # Element is not currently accessible, but may become
            # accessible by scrolling its page or container.
            scroll_info = candidate["element"].get("scrollInfo", {})
            if scroll_info.get("needsScroll") or (candidate["element"].get("inViewport") and candidate["element"].get("isObstructed")):
                return candidate["element"]

        return best_match["element"] 

    def find_top_match(self, elements, intent,context=None,limit=5):
        candidates = []
        candidates = self.rank_locators(elements, intent,context)
        if not candidates:
            return None

        for candidate in sorted(candidates,key=lambda x: x["final_score"],reverse=True)[:5]:
            print(
                f"SCORE={candidate['final_score']} "
                f"TAG={candidate['element'].get('tag')} "
                f"TEXT={candidate['element'].get('text')}"
            )


        sorted_candidates = sorted(candidates,key=lambda x: x["final_score"],reverse=True)
        return sorted_candidates[:limit]

    def find_best_match_relaxed(self,elements,target,context="",element_type=""):
        target = self.normalize_relaxed(target)
        candidates = []
        target_words = set(target.split())
        for e in elements:
            fields = [
                e.get("directText"),
                e.get("text"),
                e.get("value"),
                e.get("label"),
                e.get("ariaLabel"),
                e.get("alt"),
                e.get("placeholder"),
                e.get("id"),
                e.get("containerTitle"),
                e.get("containerId"),
                e.get("cardTitle"),
                e.get("cardText")
            ]

            best_score = 0
            target_compact = target.replace(" ", "")

            for field in fields:
                value = self.normalize_relaxed(field or "")
                if not value:
                    continue

                # ---------------------------------
                # Exact match bonus
                # ---------------------------------
                if value == target or value.replace(" ", "") == target_compact:
                    best_score = max(best_score, 100)
                    continue

                value_words = set(value.split())
                overlap = len(
                    target_words.intersection(
                        value_words
                    )
                )

                # Mission/option codes: "03LB" in "03LB - NSAC Lebanon"
                value_tokens = value.split()
                value_compact = value.replace(" ", "")
                if value_tokens and (
                    value_tokens[0] == target
                    or value.startswith(target + " ")
                    or value_compact.startswith(target_compact)
                    or target in value_tokens
                ):
                    best_score = max(best_score, 90)
                    continue

                if overlap == 0:
                    continue

                # ---------------------------------
                # Extra word penalty
                # ---------------------------------
                extra_words = max(0,len(value_words)- len(target_words))
                score = (overlap * 15) - (extra_words * 5)

                if score > best_score:
                    best_score = score

            # ---------------------------------
            # Tag preference
            # ---------------------------------
            tag = (e.get("tag") or "").lower()
            if tag == "button":
                best_score += 20
            elif tag == "option":
                best_score += 25
            elif tag in ["input", "select"]:
                best_score += 15
            elif tag == "a":
                best_score += 10
            elif tag == "div":
                best_score -= 10

            # ---------------------------------
            # Container context scoring
            # ---------------------------------
            if context:
                card_title = self.normalize_relaxed(e.get("cardTitle", ""))
                normalized_context = (self.normalize_relaxed(context))
                if card_title == normalized_context:
                    best_score += 50
                elif self.contains_phrase(card_title,normalized_context):
                    best_score += 30
                    
            if best_score > 0:
                candidates.append(
                    (
                        best_score,
                        e
                    )
                )

        if not candidates:
            return None
        candidates.sort(
            key=lambda x: x[0],
            reverse=True
        )

        # ---------------------------------
        # Debug logging
        # ---------------------------------
        for score, element in candidates[:5]:
            print(
                f"RELAXED SCORE={score} "
                f"TAG={element.get('tag')} "
                f"TEXT={element.get('text')}"
            )

        best_score, best_element = candidates[0]
        print(
            f"RELAXED MATCH "
            f"score={best_score}"
        )

        # ---------------------------------
        # Minimum confidence
        # ---------------------------------
        min_confidence = 0
        if element_type != "text" and element_type != "dropdown":
            min_confidence = 90
        else:
            min_confidence = 40

        if best_score < min_confidence:
            return None
        

        # ---------------------------------
        # Ambiguous match detection
        # ---------------------------------
        if len(candidates) > 1:
            gap = (candidates[0][0]- candidates[1][0])
            if gap ==0:
                print("Relaxed resolver found ambiguous candidates")
                return None
        return best_element
    
    def normalize(self, text):
        if not text:
            return ""
        text = str(text)
        # Split camelCase / PascalCase: validFrom -> valid From
        text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
        text = text.lower()
        # remove special chars
        text = re.sub(r'[^a-z0-9\s]', ' ', text)
        # remove extra spaces
        text = " ".join(text.split())
        return text

    def normalize_relaxed(self, text):
        text = self.normalize(text)
        replacements = {
            "classes": "class",
            "options": "option",
            "details": "detail",
            "members": "member",
            "flights": "flight"
        }
        words = []
        for word in text.split():
            if word in replacements:
                word = replacements[word]
            elif word.endswith("s") and len(word) > 4:
                word = word[:-1]
            words.append(word)
        return " ".join(words)

    def contains_phrase(self, source, target):
        if not source or not target:
            return False
        
        source_words = self.normalize(source).split()
        target_words = self.normalize(target).split()
        return all(word in source_words for word in target_words)

    def fuzzy_match(self, source, target):
        source = self.normalize(source)
        target = self.normalize(target)
        if not source or not target:
            return 0
        return SequenceMatcher(
            None,
            source,
            target
        ).ratio()

    def rank_file_inputs(self, elements, intent, context=None):
        """
        Rank native HTML file inputs for upload actions.

        Uses semantic metadata collected by UIObserver.

        Important:
            - Hidden file inputs are supported.
            - Visibility is not used for ranking.
            - Topmost status is not required.
            - Existing rank_locators() remains unchanged.
        """

        intent = self.normalize(intent or "")
        context = self.normalize(context or "")

        candidates = []

        def match_score(source, requested, exact_score, phrase_score):
            source = self.normalize(source or "")

            if not source or not requested:
                return 0

            if source == requested:
                return exact_score

            if self.contains_phrase(source, requested):
                return phrase_score

            # A short source may be a useful subset of a longer
            # requested phrase, but a single generic word is not.
            if (
                len(source.split()) >= 2
                and self.contains_phrase(requested, source)
            ):
                return int(phrase_score * 0.65)

            return 0

        for element in elements:

            if element.get("tag") != "input":
                continue

            if element.get("type") != "file":
                continue

            if element.get("disabled"):
                continue

            score = 0
            matched_fields = []

            # -----------------------------------------
            # Upload field title
            # -----------------------------------------

            field_title_score = match_score(
                element.get("fieldTitle"),
                intent,
                exact_score=250,
                phrase_score=200
            )

            if field_title_score:
                score += field_title_score
                matched_fields.append("fieldTitle")

            # -----------------------------------------
            # Associated label
            # -----------------------------------------

            label_score = match_score(
                element.get("labelText"),
                intent,
                exact_score=180,
                phrase_score=140
            )

            if label_score:
                score += label_score
                matched_fields.append("labelText")

            # -----------------------------------------
            # ARIA label
            # -----------------------------------------

            aria_score = match_score(
                element.get("ariaLabel"),
                intent,
                exact_score=180,
                phrase_score=140
            )

            if aria_score:
                score += aria_score
                matched_fields.append("ariaLabel")

            # -----------------------------------------
            # Test ID
            # -----------------------------------------

            test_id_score = match_score(
                element.get("testId"),
                intent,
                exact_score=170,
                phrase_score=120
            )

            if test_id_score:
                score += test_id_score
                matched_fields.append("testId")

            # -----------------------------------------
            # Element ID
            # -----------------------------------------

            id_score = match_score(
                element.get("id"),
                intent,
                exact_score=160,
                phrase_score=110
            )

            if id_score:
                score += id_score
                matched_fields.append("id")

            # -----------------------------------------
            # Name
            # -----------------------------------------

            name_score = match_score(
                element.get("name"),
                intent,
                exact_score=150,
                phrase_score=100
            )

            if name_score:
                score += name_score
                matched_fields.append("name")

            # -----------------------------------------
            # Title
            # -----------------------------------------

            title_score = match_score(
                element.get("title"),
                intent,
                exact_score=150,
                phrase_score=100
            )

            if title_score:
                score += title_score
                matched_fields.append("title")

            # -----------------------------------------
            # Field descriptive text
            # -----------------------------------------

            field_text_score = match_score(
                element.get("fieldText"),
                intent,
                exact_score=100,
                phrase_score=70
            )

            if field_text_score:
                score += field_text_score
                matched_fields.append("fieldText")

            # -----------------------------------------
            # Card title
            # -----------------------------------------

            card_title_score = match_score(
                element.get("cardTitle"),
                intent,
                exact_score=140,
                phrase_score=90
            )

            if card_title_score:
                score += card_title_score
                matched_fields.append("cardTitle")

            # -----------------------------------------
            # Nearby upload controls
            # -----------------------------------------

            nearby_score = 0

            for control in element.get("nearbyControls", []):

                control_score = max(
                    match_score(
                        control.get("text"),
                        intent,
                        exact_score=120,
                        phrase_score=80
                    ),
                    match_score(
                        control.get("ariaLabel"),
                        intent,
                        exact_score=120,
                        phrase_score=80
                    )
                )

                nearby_score = max(
                    nearby_score,
                    control_score
                )

            if nearby_score:
                score += nearby_score
                matched_fields.append("nearbyControls")

            # -----------------------------------------
            # Context matching
            # -----------------------------------------

            context_score = 0

            if context:

                context_fields = [
                    ("fieldTitle", 180, 130),
                    ("cardTitle", 170, 120),
                    ("modalTitle", 160, 110),
                    ("containerId", 140, 90),
                    ("fieldText", 100, 60),
                    ("cardText", 80, 40),
                ]

                for field, exact, phrase in context_fields:

                    current_score = match_score(
                        element.get(field),
                        context,
                        exact_score=exact,
                        phrase_score=phrase
                    )

                    context_score = max(
                        context_score,
                        current_score
                    )

                # Check nearby ancestor metadata.
                for ancestor in element.get("hierarchy", []):

                    ancestor_score = max(
                        match_score(
                            ancestor.get("ariaLabel"),
                            context,
                            exact_score=100,
                            phrase_score=70
                        ),
                        match_score(
                            ancestor.get("text"),
                            context,
                            exact_score=80,
                            phrase_score=40
                        )
                    )

                    context_score = max(
                        context_score,
                        ancestor_score
                    )

                if context_score:
                    matched_fields.append("context")

            score += context_score

            # -----------------------------------------
            # Reject unrelated candidates
            # -----------------------------------------

            if score <= 0:
                continue

            candidates.append({
                "element": element,
                "score": score,
                "matched_fields": matched_fields,
                "context_score": context_score
            })

        return sorted(
            candidates,
            key=lambda candidate: candidate["score"],
            reverse=True
        )

    def find_best_file_input(
        self,
        elements,
        intent,
        context=None,
        min_confidence=70
    ):
        """
        Find the most appropriate native file input.

        Returns:
            dict: Matched observer element.
            None: No confident match.

        Raises:
            ValueError: Multiple equally plausible inputs.
        """

        candidates = self.rank_file_inputs(
            elements,
            intent,
            context
        )

        if not candidates:
            print(
                "No matching file input candidates found."
            )
            return None

        print("\nFILE INPUT CANDIDATES")
        print("-" * 60)

        for candidate in candidates[:5]:

            element = candidate["element"]

            print(
                f"SCORE={candidate['score']} "
                f"FIELD_TITLE={element.get('fieldTitle')} "
                f"LABEL={element.get('labelText')} "
                f"TEST_ID={element.get('testId')} "
                f"ID={element.get('id')} "
                f"CONTEXT_SCORE={candidate['context_score']} "
                f"MATCHED={candidate['matched_fields']}"
            )

        best = candidates[0]

        if best["score"] < min_confidence:

            print(
                "No confident file input match. "
                f"Best score={best['score']}"
            )

            return None

        # -----------------------------------------
        # Ambiguity detection
        # -----------------------------------------

        if len(candidates) > 1:

            second = candidates[1]

            score_gap = (
                best["score"] - second["score"]
            )

            if score_gap < 20:

                raise ValueError(
                    "Ambiguous file input match. "
                    "Multiple upload controls have "
                    "similar matching scores. "
                    f"Target='{intent}', "
                    f"Context='{context}'."
                )

        return best["element"]