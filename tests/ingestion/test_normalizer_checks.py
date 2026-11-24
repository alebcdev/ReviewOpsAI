import pandas as pd

from backend.app.services.ingestion.normalizer import normalize_dataframe


df = pd.DataFrame({
    "comentario": ["Excelente", "Malo"],
    "rating": [5, 1],
})

cases = [
    ("sin review_text", {"rating": 1}),
    ("posición inexistente", {"review_text": 5}),
    ("posición negativa", {"review_text": -1}),
    ("rol desconocido", {"review_text": 0, "unknown": 1}),
    ("posición duplicada", {"review_text": 0, "rating": 0}),
]

for name, mapping in cases:
    try:
        normalize_dataframe(df, mapping)
        print(f"{name}: ERROR, debería haber fallado")

    except ValueError as error:
        print(f"{name}: OK - {error}")