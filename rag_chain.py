import hashlib
import json
import os
import re
import time
from collections import Counter

import numpy as np
import streamlit as st
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()

# Batas skor (0 - 1). Sesuaikan setelah dicoba dengan dataset asli.
MIN_SCORE = 0.30      # di bawah ini dianggap tidak ketemu
STRONG_SCORE = 0.55   # di atas ini pasti resep, walau LLM bilang di luar topik

# Kata yang ada di lebih dari 20% resep dianggap terlalu umum untuk diwajibkan
COMMON_WORD_RATIO = 0.20
# Resep yang tidak memuat SEMUA kata yang dicari, skornya dikali angka ini
PARTIAL_MATCH_FACTOR = 0.5

# Kata pembuka pertanyaan yang bukan nama masakan/bahan. Tidak pernah diwajibkan.
QUERY_STOPWORDS = {
    "resep", "masakan", "makanan", "menu", "cara", "membuat", "buat", "bikin",
    "bikinin", "buatin", "masak", "memasak", "carikan", "cari", "tolong",
    "aku", "saya", "mau", "ingin", "dong", "aja", "saja", "yang", "dan",
    "dengan", "untuk", "enak", "mudah", "simple", "sederhana"
}


# ==========================================
# 1. MEMUAT MODEL
# ==========================================

llm = ChatOpenAI(
    model=os.getenv("KENARI_MODEL", "glm-4-7-flash:free"),
    api_key=os.getenv("KENARI_API_KEY"),
    base_url="https://kenari.id/v1",
    temperature=0,
    timeout=30,
    max_retries=2
)


@st.cache_resource
def load_embeddings():
    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True}
    )


embeddings = load_embeddings()

# Lokasi database mengikuti lokasi file ini, bukan folder tempat dijalankan
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.path.join(BASE_DIR, "chroma_db")
DB_FILE = os.path.join(DB_DIR, "chroma.sqlite3")

# Dicek sebelum Chroma dibuka, karena Chroma membuat file kosong kalau tidak ada
DB_SIZE = os.path.getsize(DB_FILE) if os.path.exists(DB_FILE) else None

vector_store = Chroma(
    collection_name="cookmate_recipes",
    embedding_function=embeddings,
    persist_directory=DB_DIR
)


def normalize_text(text):
    text = str(text or "").lower()
    return re.sub(r"\s+", " ", text).strip()


def embed_with_cache(texts, name):
    """Hitung embedding sekali saja, lalu simpan ke file."""

    fingerprint = hashlib.md5("\n".join(texts).encode("utf-8")).hexdigest()[:10]
    path = os.path.join(BASE_DIR, f"index_{name}_{fingerprint}.npy")

    if os.path.exists(path):
        return np.load(path)

    vectors = []

    for start in range(0, len(texts), 256):
        vectors.extend(embeddings.embed_documents(texts[start:start + 256]))
        done = min(start + 256, len(texts))
        print(f"Mengindeks {name}: {done}/{len(texts)}", flush=True)

    vectors = np.array(vectors)
    np.save(path, vectors)

    return vectors


# ==========================================
# 2. MEMBUAT INDEKS PENCARIAN (sekali saja)
#    Semua "kosakata" diambil dari dataset,
#    tidak ada daftar kata yang ditulis manual.
# ==========================================

@st.cache_resource(show_spinner="Menyiapkan indeks resep...")
def load_index():

    data = vector_store.get(include=["metadatas", "documents", "embeddings"])

    docs, titles, full_texts, stored = [], [], [], []

    for metadata, content, vector in zip(
        data["metadatas"], data["documents"], data["embeddings"]
    ):

        if not metadata:
            continue

        title = normalize_text(metadata.get("title"))
        ingredients = normalize_text(metadata.get("ingredients"))

        if not title or not ingredients:
            continue

        docs.append(Document(page_content=content or "", metadata=metadata))
        titles.append(title)
        full_texts.append(f"{title}. {ingredients}")
        stored.append(vector)

    if not docs:
        if DB_SIZE is None:
            reason = f"file {DB_FILE} tidak ada di server"
        else:
            reason = f"chroma.sqlite3 ada ({DB_SIZE} byte) tapi tidak berisi resep"

        raise ValueError(f"Database resep kosong: {reason}.")

    # Embedding resep sudah ada di ChromaDB, tidak perlu dihitung ulang
    full_vectors = np.array(stored, dtype=float)
    full_vectors /= np.linalg.norm(full_vectors, axis=1, keepdims=True) + 1e-12

    # Kemiripan huruf: tahan typo dan urutan kata terbalik
    char_vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 4))
    title_chars = char_vectorizer.fit_transform(titles)

    # Kata yang ada di judul + bahan
    word_vectorizer = CountVectorizer(binary=True)
    full_words = word_vectorizer.fit_transform(full_texts)

    # Kata yang jarang muncul diberi bobot lebih besar
    doc_freq = np.asarray(full_words.sum(axis=0)).ravel()
    idf = np.log((1 + len(docs)) / (1 + doc_freq))

    # Hitung berapa resep yang memuat tiap kata di langkah memasak
    step_counts = Counter()

    for doc in docs:
        steps = normalize_text(doc.metadata.get("steps"))
        step_counts.update(set(re.findall(r"\w+", steps)))

    # Kata basa-basi (aduk, tambahkan, angkat, ...) = sering di langkah,
    # jarang di judul/bahan, DAN jauh lebih sering di langkah daripada di
    # judul/bahan. Syarat terakhir melindungi bahan seperti "cumi" yang
    # memang sering disebut di langkah tapi juga nama bahan.
    vocabulary = word_vectorizer.vocabulary_
    rare_limit = 0.005 * len(docs)
    filler_words = set()

    for word, steps_n in step_counts.items():

        if steps_n < 20:
            continue

        column = vocabulary.get(word)
        title_n = doc_freq[column] if column is not None else 0

        if title_n < rare_limit and steps_n > 5 * max(title_n, 1):
            filler_words.add(word)

    # Pasangan kata di judul, dipakai untuk membaca singkatan
    pair_counts = Counter()

    for title in titles:
        words = re.findall(r"\w+", title)
        pair_counts.update(set(zip(words, words[1:])))

    # Kata dari nama kategori di dataset (ikan, udang, tahu, ...)
    category_words = set()

    for doc in docs:
        category = normalize_text(doc.metadata.get("category"))
        category_words.update(w for w in re.findall(r"\w+", category) if len(w) >= 3)

    return {
        "pairs": {pair: n for pair, n in pair_counts.items() if n >= 5},
        "filler_words": filler_words,
        "category_words": category_words,
        "docs": docs,
        "titles": titles,
        # Kemiripan makna
        "title_vectors": embed_with_cache(titles, "judul"),
        "full_vectors": full_vectors,
        "char_vectorizer": char_vectorizer,
        "title_chars": title_chars,
        "word_vectorizer": word_vectorizer,
        "full_words": full_words,
        "idf": idf,
        "word_counts": doc_freq
    }


# ==========================================
# 3. MEMAHAMI PERTANYAAN DENGAN LLM (GLM)
#    Hasil LLM hanya MEMBANTU pencarian,
#    tidak pernah membuang resep.
# ==========================================

def understand_question(question):

    prompt = f"""
Kamu membantu pencarian resep masakan Indonesia.

Jawab hanya JSON:
{{"intent": "recipe", "query": ""}}

Aturan:
- intent: "recipe" jika tentang makanan atau masakan, selain itu "outside".
- query: inti yang dicari (nama masakan, bahan, atau rasa) dalam bahasa Indonesia.
- Buang kata basa-basi (buatin, aku, dong, aja, resep, cara). Jangan menambahkan informasi sendiri.
- JANGAN membuang nama bahan atau jenis makanan (ikan, ayam, udang, cumi, tahu, tempe, nasi, dst).
- Panjangkan singkatan dan perbaiki salah ketik.

Contoh:
"buatin aku resep makanan kangkung" -> {{"intent": "recipe", "query": "kangkung"}}
"resep toppoki" -> {{"intent": "recipe", "query": "toppoki"}}
"mau masak chicken yang pedas dong" -> {{"intent": "recipe", "query": "ayam pedas"}}
"ikan dabu dabu" -> {{"intent": "recipe", "query": "ikan dabu dabu"}}
"cumi tepung" -> {{"intent": "recipe", "query": "cumi tepung"}}
"siapa presiden indonesia" -> {{"intent": "outside", "query": ""}}

Pertanyaan: {question}
"""

    try:
        text = str(llm.invoke(prompt).content)

        # Sebagian model menulis penalaran (<think>...</think>) atau teks lain
        # di sekitar JSON. Buang penalarannya, lalu ambil objek JSON terakhir.
        text = re.sub(r"<think>[\s\S]*?</think>", "", text)
        matches = re.findall(r"\{[^{}]*\}", text)
        data = json.loads(matches[-1])

        return {
            "intent": normalize_text(data.get("intent")),
            "query": normalize_text(data.get("query"))
        }

    except Exception as e:
        print("Error pemahaman pertanyaan:", e)
        return {"intent": "recipe", "query": ""}


# ==========================================
# 4. MENCARI RESEP
# ==========================================

def score_recipes(query, index):

    query_vector = np.array(embeddings.embed_query(query))

    title_meaning = index["title_vectors"] @ query_vector
    full_meaning = index["full_vectors"] @ query_vector

    query_chars = index["char_vectorizer"].transform([query])
    title_spelling = (index["title_chars"] @ query_chars.T).toarray().ravel()

    # Berapa banyak kata yang dicari ada di judul/bahan.
    # Kata yang tidak dikenal dataset otomatis diabaikan.
    query_words = index["word_vectorizer"].transform([query])
    weights = query_words.toarray().ravel() * index["idf"]
    word_match = np.zeros(len(index["docs"]))

    if weights.sum() > 0:
        word_match = (index["full_words"] @ weights) / weights.sum()

    score = (
        0.35 * title_meaning
        + 0.30 * title_spelling
        + 0.15 * full_meaning
        + 0.20 * word_match
    )

    # Harus ada bukti nyata: katanya ada di resep, atau ejaannya mirip judul
    relevant = (word_match >= 0.3) | (title_spelling >= 0.35)

    return np.where(relevant, score, 0)


def expand_abbreviations(text, index):
    """nasgor -> nasi goreng, dipelajari dari judul di dataset."""

    vocabulary = index["word_vectorizer"].vocabulary_

    def expand(match):
        word = match.group()

        if len(word) < 6:
            return word

        column = vocabulary.get(word)
        word_count = index["word_counts"][column] if column is not None else 0

        # Kata yang memang sering dipakai tidak diutak-atik
        if word_count >= 0.005 * len(index["docs"]) and word_count >= 5:
            return word

        candidates = [
            (count, f"{first} {second}")
            for (first, second), count in index["pairs"].items()
            for cut in range(3, len(word) - 2)
            if first.startswith(word[:cut]) and second.startswith(word[cut:])
            and count > 2 * word_count
        ]

        return max(candidates)[1] if candidates else word

    return re.sub(r"\w+", expand, text)


def remove_filler(text, index):
    """Buang kata basa-basi (sering di langkah, bukan nama/bahan masakan)."""

    kept = [w for w in text.split() if w not in index["filler_words"]]

    return " ".join(kept) or text


def is_small_typo(typed, word):
    """Satu huruf salah, tertukar, atau ketinggalan."""

    if len(word) == len(typed):
        diff = [i for i in range(len(word)) if word[i] != typed[i]]

        if len(diff) == 1:
            return True

        return (
            len(diff) == 2 and diff[1] == diff[0] + 1
            and word[diff[0]] == typed[diff[1]]
            and word[diff[1]] == typed[diff[0]]
        )

    if len(word) == len(typed) + 1:
        return any(word[:i] + word[i + 1:] == typed for i in range(len(word)))

    return False


def fix_typos(text, index):
    """Betulkan typo memakai kata yang sering muncul di dataset."""

    vocabulary = index["word_vectorizer"].vocabulary_

    def fix(match):
        typed = match.group()

        if len(typed) < 5 or typed in vocabulary or typed in index["filler_words"]:
            return typed

        candidates = [
            (index["word_counts"][column], word)
            for word, column in vocabulary.items()
            if index["word_counts"][column] >= 5 and is_small_typo(typed, word)
        ]

        return max(candidates)[1] if candidates else typed

    return re.sub(r"\w+", fix, text)


def check_words(text, index, min_count=1):
    """
    missing  : kata yang tidak ada di dataset
    required : kata jarang yang WAJIB ada di resep yang ditampilkan
    """

    vocabulary = index["word_vectorizer"].vocabulary_
    total = len(index["docs"])
    missing, required = [], []

    for word in re.findall(r"\w+", text):

        if len(word) < 4 or word in index["filler_words"]:
            continue

        if word not in vocabulary:
            missing.append(word)
            continue

        column = index["full_words"][:, vocabulary[word]].toarray().ravel()

        if min_count <= column.sum() < max(5, 0.01 * total):
            required.append(column > 0)

    return missing, required


def penalize_partial_matches(scores, original, cleaned, index):
    """
    Kata yang dicari harus dimuat resep. Resep yang tidak memuat semuanya
    diturunkan skornya, jadi "ikan dabu dabu" tidak menampilkan resep udang
    di atas resep ikan, dan "nasi goreng seafood" tidak menampilkan sapo tahu.

    Kata yang diwajibkan:
    - semua kata hasil LLM (cleaned), dan
    - kata di pertanyaan asli yang merupakan nama kategori (ikan, udang, ...),
      karena LLM kadang membuangnya.
    Kata pembuka seperti "resep" / "masakan" TIDAK diwajibkan.
    Kata yang terlalu umum (ada di > COMMON_WORD_RATIO resep) dilewati.
    """

    vocabulary = index["word_vectorizer"].vocabulary_
    total = len(index["docs"])

    candidates = re.findall(r"\w+", cleaned or original)
    candidates += [
        w for w in re.findall(r"\w+", original)
        if w in index["category_words"]
    ]

    must_words = []

    for word in dict.fromkeys(candidates):

        if len(word) < 3 or word not in vocabulary:
            continue

        if word in index["filler_words"] or word in QUERY_STOPWORDS:
            continue

        if index["word_counts"][vocabulary[word]] >= COMMON_WORD_RATIO * total:
            continue

        must_words.append(word)

    if not must_words:
        return scores

    has_all = np.logical_and.reduce([
        index["full_words"][:, vocabulary[word]].toarray().ravel() > 0
        for word in must_words
    ])

    return np.where(has_all, scores, scores * PARTIAL_MATCH_FACTOR)


def search_recipes(question, understanding=None, limit=3):

    index = load_index()

    question = expand_abbreviations(normalize_text(question), index)

    if understanding is None:
        understanding = understand_question(question)

    original = fix_typos(question, index)
    cleaned = fix_typos(
        expand_abbreviations(understanding["query"], index), index
    )

    # Kalau LLM hanya membuang kata, pakai versi bersihnya saja.
    # Kalau LLM mengganti kata (misalnya menerjemahkan), pakai dua-duanya.
    only_removed = bool(cleaned) and set(cleaned.split()) <= set(original.split())

    if only_removed:
        queries = {cleaned}
    else:
        queries = {original, cleaned} - {""}

    if not queries:
        return []

    original = remove_filler(original, index)
    cleaned = remove_filler(cleaned, index) if cleaned else ""
    queries = {remove_filler(q, index) for q in queries}

    missing, required = check_words(cleaned or original, index)

    if missing:
        print("Kata yang tidak ada di dataset:", missing)
        return []

    # Kalau LLM membuang nama yang dikenal dataset, tetap diwajibkan
    if only_removed:
        _, required = check_words(original, index, min_count=3)

    scores = np.max([score_recipes(q, index) for q in queries], axis=0)

    # Resep wajib memuat nama/bahan jarang yang diminta
    for has_word in required:
        scores = np.where(has_word, np.maximum(scores, MIN_SCORE), 0)

    # Resep yang tidak memuat semua kata pertanyaan asli diturunkan
    scores = penalize_partial_matches(scores, original, cleaned, index)

    results, seen_titles = [], set()

    for i in np.argsort(scores)[::-1]:

        if scores[i] < MIN_SCORE or len(results) == limit:
            break

        if index["titles"][i] in seen_titles:
            continue

        seen_titles.add(index["titles"][i])
        doc = index["docs"][i]

        results.append(Document(
            page_content=doc.page_content,
            metadata={
                **doc.metadata,
                "score": round(float(scores[i]), 3),
                # Tampilkan pertanyaan asli, bukan hasil potongan LLM
                "searched_for": original or cleaned
            }
        ))

    return results


# ==========================================
# 5. MEMBUAT JAWABAN CULINEX AI
# ==========================================

def ask_culinex(question):

    question = expand_abbreviations(normalize_text(question), load_index())

    if not question:
        return (
            "Silakan masukkan pertanyaan tentang resep makanan.",
            [],
            "outside"
        )

    start = time.time()
    understanding = understand_question(question)
    print("Hasil LLM:", understanding)

    docs = search_recipes(question, understanding)
    print("Waktu proses:", round(time.time() - start, 2), "detik")

    for doc in docs:
        print(" ", doc.metadata["score"], doc.metadata.get("title"))

    best_score = docs[0].metadata["score"] if docs else 0

    if understanding["intent"] == "outside" and best_score < STRONG_SCORE:
        answer = (
            "Maaf, aku hanya bisa membantu mencari resep makanan "
            "dari database Indonesian Food Recipes berdasarkan "
            "nama masakan, bahan, atau rasa. Yuk, tanyakan resep makanan!"
        )
        return answer, [], "outside"

    if not docs:
        index = load_index()
        missing, _ = check_words(
            fix_typos(understanding["query"] or question, index), index
        )
        answer = (
            "Maaf, aku belum menemukan resep yang cocok "
            "di database. Coba gunakan nama masakan atau "
            "bahan yang berbeda."
        )

        if missing:
            answer = (
                f"Maaf, resep dengan kata '{', '.join(missing)}' belum ada "
                "di database. Cek ejaannya, atau coba nama masakan lain."
            )

        return answer, [], "recipe"

    answer = (
        "Aku menemukan beberapa resep untuk "
        f"'{docs[0].metadata['searched_for']}'.\n"
    )

    for i, recipe in enumerate(docs, 1):
        meta = recipe.metadata

        answer += f"""

## {i}. {meta.get("title", "")}

**Kategori:** {meta.get("category", "")}

### Bahan-bahan

{meta.get("ingredients", "")}

### Langkah Memasak

{meta.get("steps", "")}

**Link resep:** {meta.get("url", "")}

"""

    return answer, docs, "recipe"


if __name__ == "__main__":

    load_index()

    while True:
        question = input("\nPertanyaan (ketik 'keluar' untuk berhenti): ")

        if question.strip().lower() == "keluar":
            break

        answer, docs, question_type = ask_culinex(question)
        print(answer) 
