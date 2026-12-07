import re
import numpy as np
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import MinMaxScaler

RETAINED_WORDS = {
    "ini", "inikah", "inilah", "itu", "itukah", "itulah",
    "sini", "sinilah", "disini", "disinilah",
    "begini", "beginian", "beginikah", "beginilah",
    "begitu", "begitukah", "begitulah",
    "ternyata", "nyata", "nyatanya", "rupanya",
    "kenapa", "mengapa", "bagaimana", "bagaimanakah",
    "siapa", "siapakah", "apa", "apaan", "apakah", "berapa", "mana", "kapan",
    "bikin", "buat", "sampai", "hingga", "cuma", "hanya",
    "bukan", "tidak", "tak", "enggak", "jangan", "belum",
    "nomor", "ungkap", "waduh", "wah", "kok", "dong",
}

_stemmer = StemmerFactory().create_stemmer()
CUSTOM_STOPWORDS = set(StopWordRemoverFactory().get_stop_words()) - RETAINED_WORDS
_STEM_CACHE: dict[str, str] = {}
_TEXT_CACHE: dict[str, str] = {}
_MAX_CACHE_SIZE = 50_000

_TRIGGER_PATTERNS = [
    r"nomor\s+\d+",
    r"ke-\d+",
    r"bikin\s+(?:kaget|melongo|haru|ngakak|merinding|penasaran|heboh|geram|salfok|baper)",
    r"(?:tak|tidak|nggak|gak)\s+(?:disangka|nyangka)",
    r"siapa\s+sangka",
    r"ini\s+dia",
    r"hati-hati",
    r"gara-gara",
    r"ternyata",
    r"begini",
    r"begitu",
    r"inilah",
    r"itulah",
    r"terungkap",
    r"terkuak",
    r"fakta(?:nya)?",
    r"rahasia(?:nya)?",
    r"alasan(?:nya)?",
    r"penyebab(?:nya)?",
    r"sosok(?:nya)?",
    r"potret(?:nya)?",
    r"intip",
    r"simak",
    r"viral",
    r"heboh",
    r"geger",
    r"mengejutkan",
    r"mencengangkan",
    r"mengharukan",
    r"miris",
    r"tragis",
    r"sadis",
    r"astaga",
    r"waduh",
    r"wow",
    r"awas",
    r"bikin",
]
_TRIGGER_REGEX = re.compile(r"\b(?:" + "|".join(_TRIGGER_PATTERNS) + r")\b", re.IGNORECASE)
_URL_REGEX = re.compile(r"https?://\S+|www\.\S+")
_NON_ALNUM_REGEX = re.compile(r"[^a-z0-9\s]")
_ALPHA_WORD_REGEX = re.compile(r"[A-Za-z]+")
_LISTICLE_START_REGEX = re.compile(r"^\s*\d+\b")


def find_trigger_words(raw_title: str) -> list[str]:
    text = "" if raw_title is None else str(raw_title)
    seen: list[str] = []
    for match in _TRIGGER_REGEX.finditer(text):
        phrase = re.sub(r"\s+", " ", match.group(0).strip().lower())
        if phrase not in seen:
            seen.append(phrase)
    return seen


def extract_lexical_features(raw_title: str) -> list[float]:
    raw = "" if raw_title is None else str(raw_title)
    stripped = raw.strip()

    exclamation_count = float(raw.count("!"))
    question_count = float(raw.count("?"))

    alpha_words = _ALPHA_WORD_REGEX.findall(raw)
    if alpha_words:
        all_caps_ratio = sum(1 for w in alpha_words if len(w) >= 2 and w.isupper()) / len(alpha_words)
    else:
        all_caps_ratio = 0.0

    char_length = float(len(stripped))
    word_count = float(len(stripped.split())) if stripped else 0.0
    starts_with_number = 1.0 if _LISTICLE_START_REGEX.match(raw) else 0.0
    trigger_score = float(len(find_trigger_words(raw)))

    return [
        exclamation_count,
        question_count,
        all_caps_ratio,
        char_length,
        word_count,
        starts_with_number,
        trigger_score,
    ]


class LexicalFeatureExtractor(BaseEstimator, TransformerMixin):
    FEATURE_NAMES = (
        "jumlah_seru",
        "jumlah_tanya",
        "rasio_all_caps",
        "panjang_karakter",
        "jumlah_kata",
        "diawali_angka",
        "skor_kata_pemicu",
    )

    def fit(self, X, y=None):
        return self

    def transform(self, X) -> np.ndarray:
        return np.asarray([extract_lexical_features(item) for item in X], dtype=np.float64)

    def get_feature_names_out(self, input_features=None) -> np.ndarray:
        return np.asarray(self.FEATURE_NAMES, dtype=object)


def stem_token(token: str) -> str:
    cached = _STEM_CACHE.get(token)
    if cached is None:
        cached = _stemmer.stem(token)
        if len(_STEM_CACHE) < _MAX_CACHE_SIZE:
            _STEM_CACHE[token] = cached
    return cached


def preprocess_text(raw_text: str) -> str:
    raw = "" if raw_text is None else str(raw_text)
    cached_text = _TEXT_CACHE.get(raw)
    if cached_text is not None:
        return cached_text

    lowered = _URL_REGEX.sub(" ", raw.lower())
    cleaned = _NON_ALNUM_REGEX.sub(" ", lowered)

    result_tokens: list[str] = []
    for tok in cleaned.split():
        if tok in CUSTOM_STOPWORDS:
            continue
        if tok.isdigit():
            result_tokens.append(tok)
            continue
        stemmed = stem_token(tok)
        if stemmed:
            result_tokens.append(stemmed)

    processed = " ".join(result_tokens)
    if len(_TEXT_CACHE) < _MAX_CACHE_SIZE:
        _TEXT_CACHE[raw] = processed
    return processed


def build_feature_union() -> FeatureUnion:
    lexical_pipe = Pipeline([
        ("extract", LexicalFeatureExtractor()),
        ("scale", MinMaxScaler(clip=True)),
    ])
    word_tfidf = TfidfVectorizer(
        preprocessor=preprocess_text,
        token_pattern=r"(?u)\b\w+\b",
        ngram_range=(1, 2),
        min_df=2,
        sublinear_tf=True,
    )
    char_tfidf = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(3, 5),
        lowercase=True,
        min_df=3,
        sublinear_tf=True,
    )
    return FeatureUnion([
        ("lexical", lexical_pipe),
        ("word_tfidf", word_tfidf),
        ("char_tfidf", char_tfidf),
    ])
