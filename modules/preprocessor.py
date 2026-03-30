import re

import spacy
from spacy.lang.en.stop_words import STOP_WORDS


def _load_language_model():
    for model_name in ("en_core_web_sm",):
        try:
            return spacy.load(model_name)
        except OSError:
            continue

    nlp = spacy.blank("en")
    if "sentencizer" not in nlp.pipe_names:
        nlp.add_pipe("sentencizer")
    return nlp


NLP = _load_language_model()


def preprocess(text: str) -> str:
    if not text:
        return ""

    normalized_text = re.sub(r"\s+", " ", text.lower()).strip()
    doc = NLP(normalized_text)

    tokens = []
    for token in doc:
        token_text = token.text.strip()
        lemma = token.lemma_.strip() if token.lemma_ else token_text

        if not token_text.isalpha():
            continue
        if token.is_punct or token.is_space:
            continue
        if token_text in STOP_WORDS:
            continue

        candidate = lemma if lemma != "-PRON-" else token_text
        if candidate:
            tokens.append(candidate)

    return " ".join(tokens)
