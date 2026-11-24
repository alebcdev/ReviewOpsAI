import re
import unicodedata


ROLE_SYNONYMS = {
    "review_text": {
        "review_text",
        "review",
        "review_content",
        "comentario",
        "comentarios",
        "opinion",
        "opinion_cliente",
        "resena",
        "texto",
        "feedback",
    },
    "rating": {
        "rating",
        "stars",
        "star_rating",
        "estrellas",
        "puntuacion",
        "calificacion",
        "score",
    },
    "product": {
        "product",
        "producto",
        "item",
        "articulo",
        "product_name",
        "nombre_producto",
    },
    "review_date": {
        "date",
        "review_date",
        "created_at",
        "fecha",
        "fecha_resena",
        "fecha_compra",
    },
    "user_id": {
        "user_id",
        "customer_id",
        "usuario",
        "cliente",
        "id_usuario",
        "id_cliente",
    },
    "country": {
        "country",
        "pais",
        "ubicacion",
        "location",
    },
    "source": {
        "source",
        "origin",
        "origen",
        "fuente",
        "platform",
        "channel",
    },
}


# Expresiones que pueden indicar una opinión o valoración.
# Evitamos términos genéricos como "producto" o "servicio".
OPINION_KEYWORDS = {
    "excelente",
    "excelentes",
    "bueno",
    "buena",
    "buenos",
    "buenas",
    "malo",
    "mala",
    "malos",
    "malas",
    "recomendable",
    "recomendables",
    "recomiendo",
    "recomendado",
    "recomendada",
    "roto",
    "rota",
    "rotos",
    "rotas",
    "defectuoso",
    "defectuosa",
    "danado",
    "danada",
    "pesimo",
    "pesima",
    "horrible",
    "horribles",
    "perfecto",
    "perfecta",
    "perfectos",
    "perfectas",
    "rapido",
    "rapida",
    "lento",
    "lenta",
    "decepcionado",
    "decepcionada",
    "satisfecho",
    "satisfecha",
    "insatisfecho",
    "insatisfecha",
    "tarde",
    "fallo",
    "fallos",
    "problema",
    "problemas",
    "excellent",
    "great",
    "good",
    "bad",
    "broken",
    "damaged",
    "terrible",
    "perfect",
    "recommended",
    "disappointed",
    "satisfied",
    "defective",
    "slow",
    "fast",
    "late",
}

OPINION_PHRASES = {
    "no_repetir",
    "no_recomiendo",
    "muy_malo",
    "muy_mala",
    "muy_bueno",
    "muy_buena",
    "not_recommended",
    "would_not_recommend",
}


def normalize_column_name(name: str) -> str:
    """Normalize a column name or text for comparison."""

    normalized = unicodedata.normalize("NFKD", str(name))
    normalized = normalized.encode("ascii", "ignore").decode("ascii")
    normalized = normalized.lower().strip()
    normalized = re.sub(r"[^a-z0-9]+", "_", normalized)

    return normalized.strip("_")


def _contains_opinion_signal(value: str) -> bool:
    """Check whether a text value contains opinion-related vocabulary."""

    normalized = normalize_column_name(value)
    tokens = set(normalized.split("_"))

    if tokens.intersection(OPINION_KEYWORDS):
        return True

    return any(
        phrase in normalized
        for phrase in OPINION_PHRASES
    )


def _detect_review_text_from_content(
    profile: dict,
) -> tuple[float, str]:
    """Estimate whether a column contains customer review text."""

    if profile["semantic_type"] != "text":
        return 0.0, "Column is not classified as text."

    if profile["non_null_count"] < 2:
        return 0.0, "Insufficient non-null values."

    average_length = profile["average_length"] or 0
    unique_count = profile["unique_count"]
    non_null_count = profile["non_null_count"]

    uniqueness_ratio = unique_count / non_null_count

    confidence = 0.0
    reasons = []

    # Structural evidence: length and diversity.
    if average_length >= 20 and unique_count >= 2:
        if uniqueness_ratio >= 0.5:
            confidence = 0.65
            reasons.extend([
                "Long average text length.",
                "Multiple distinct values.",
            ])

            if average_length >= 40:
                confidence += 0.10
                reasons.append("Very long average text length.")

            if uniqueness_ratio >= 0.8:
                confidence += 0.10
                reasons.append("High content diversity.")

    # Linguistic evidence: opinion-related words and expressions.
    sample_values = profile.get("sample_values", [])

    opinion_matches = [
        value
        for value in sample_values
        if _contains_opinion_signal(str(value))
    ]

    sample_count = len(sample_values)

    opinion_ratio = (
        len(opinion_matches) / sample_count
        if sample_count > 0
        else 0.0
    )

    if len(opinion_matches) >= 2 and opinion_ratio >= 0.5:
        if confidence == 0.0:
            confidence = 0.75
        else:
            confidence = min(confidence + 0.15, 0.95)

        reasons.append(
            "Opinion-related vocabulary detected in multiple values."
        )

    if confidence == 0.0:
        return (
            0.0,
            "Insufficient structural or linguistic evidence.",
        )

    return confidence, " ".join(reasons)


def _get_confidence_level(confidence: float) -> str:
    """Convert a confidence score into a readable classification."""

    if confidence >= 0.80:
        return "high_confidence"

    if confidence > 0:
        return "low_confidence"

    return "unclassified"


def detect_column_roles(profiles: list[dict]) -> list[dict]:
    """Suggest semantic roles using column names and content."""

    detections = []

    for profile in profiles:
        original_name = profile["column_name"]
        normalized_name = normalize_column_name(original_name)

        suggested_role = None
        confidence = 0.0
        reason = "No matching evidence found."
        detection_method = "none"

        # First: exact matching against known column names.
        for role, synonyms in ROLE_SYNONYMS.items():
            if normalized_name in synonyms:
                suggested_role = role
                confidence = 0.95
                reason = (
                    "Column name matches a known synonym "
                    "for this role."
                )
                detection_method = "column_name"
                break

        # Second: infer review text from content.
        if suggested_role is None:
            content_confidence, content_reason = (
                _detect_review_text_from_content(profile)
            )

            if content_confidence > 0:
                suggested_role = "review_text"
                confidence = content_confidence
                reason = content_reason
                detection_method = "content"

        detections.append(
            {
                "column_position": profile["column_position"],
                "original_name": original_name,
                "normalized_name": normalized_name,
                "suggested_role": suggested_role,
                "confidence": confidence,
                "confidence_level": _get_confidence_level(confidence),
                "detection_method": detection_method,
                "reason": reason,
            }
        )

    # Identify roles suggested for more than one column.
    role_counts = {}

    for detection in detections:
        role = detection["suggested_role"]

        if role is not None:
            role_counts[role] = role_counts.get(role, 0) + 1

    for detection in detections:
        role = detection["suggested_role"]

        has_conflict = (
            role is not None
            and role_counts[role] > 1
        )

        detection["has_conflict"] = has_conflict

        if has_conflict:
            detection["reason"] += (
                " Multiple columns match this role. "
                "User confirmation is required."
            )

    return detections