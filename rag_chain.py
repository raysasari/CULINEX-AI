import hashlib
import json
import os
import re
import time
from collections import Counter, defaultdict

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
MIN_SCORE = 0.30      # di bawah ini dianggap tidak ketemu (jalur makna)
STRONG_SCORE = 0.55   # di atas ini pasti resep, walau LLM bilang di luar topik

# Kemiripan makna judul minimal agar resep tanpa kata persis (mis. "cumi crispy"
# untuk "cumi goreng tepung") boleh tampil. Naikkan kalau ada resep nyasar,
# set ke 1.1 untuk mematikan jalur ini.
SEMANTIC_TITLE = 0.85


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

    # Kata yang ada di judul + bahan.
    # Disimpan per kolom (CSC) karena pencarian mengambil kolom per kata.
    word_vectorizer = CountVectorizer(binary=True)
    full_words = word_vectorizer.fit_transform(full_texts).tocsc()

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

    # Indeks kata di judul: kata -> nomor resep yang judulnya memuat kata itu
    title_rows = defaultdict(list)
    title_words = []

    for row, title in enumerate(titles):
        words = set(re.findall(r"\w+", title))
        title_words.append(words)

        for word in words:
            title_rows[word].append(row)

    title_index = {word: np.array(rows) for word, rows in title_rows.items()}

    return {
        "pairs": {pair: n for pair, n in pair_counts.items() if n >= 5},
        "filler_words": filler_words,
        "docs": docs,
        "titles": titles,
        "title_index": title_index,
        "title_words": title_words,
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
#    GLM yang mengubah kalimat apa pun menjadi
#    kata kunci. Kode tidak menambahkan kata
#    dari kalimat asli ke syarat pencarian.
# ==========================================

# Hanya hasil yang berhasil disimpan, supaya kegagalan sementara
# (timeout, API error) tidak ikut tersimpan.
_understanding_cache = {}


def understand_question(question):

    if question in _understanding_cache:
        return _understanding_cache[question]

    prompt = f"""
Kamu membantu pencarian resep masakan Indonesia. Pengguna bisa mengetik
dengan kalimat apa saja: santai, panjang, singkatan, atau salah ketik.

Jawab hanya JSON:
{{"intent": "recipe", "mode": "specific", "query": ""}}

Aturan:
- intent: "recipe" jika tentang makanan atau masakan, selain itu "outside".
- mode: "specific" jika pengguna menyebut nama masakan tertentu
  (cumi goreng tepung, nasi goreng seafood, ayam bakar kecap).
  "general" jika pengguna meminta ide/rekomendasi atau hanya menyebut
  satu bahan/jenis makanan (ikan, ayam, olahan cumi).
- query (specific): nama masakan lengkap. JANGAN buang kata yang menentukan
  jenis masakan: goreng, bakar, kuah, tepung, crispy, seafood, saus, pedas.
  Urutan kata jangan diubah.
- query (general): hanya nama bahan atau jenis masakan utamanya (1-2 kata).
  Buang semua kata sifat, keterangan, dan basa-basi.
- query hanya berisi nama masakan, bahan, atau rasa. Semua kata lain dibuang.
- Jangan menambahkan informasi sendiri.
- Panjangkan singkatan dan perbaiki salah ketik.

Contoh:
"buatin aku resep makanan kangkung" -> {{"intent": "recipe", "mode": "general", "query": "kangkung"}}
"cumi goreng tepung" -> {{"intent": "recipe", "mode": "specific", "query": "cumi goreng tepung"}}
"olahan cumi" -> {{"intent": "recipe", "mode": "general", "query": "cumi"}}
"resep ayam bakar kecap dong" -> {{"intent": "recipe", "mode": "specific", "query": "ayam bakar kecap"}}
"nasi goreng seafood" -> {{"intent": "recipe", "mode": "specific", "query": "nasi goreng seafood"}}
"aku ada bahan ikan enaknya buat apa" -> {{"intent": "recipe", "mode": "general", "query": "ikan"}}
"ide masakan ayam khas indonesia" -> {{"intent": "recipe", "mode": "general", "query": "ayam"}}
"resep toppoki" -> {{"intent": "recipe", "mode": "specific", "query": "toppoki"}}
"mau masak chicken yang pedas dong" -> {{"intent": "recipe", "mode": "specific", "query": "ayam pedas"}}
"siapa presiden indonesia" -> {{"intent": "outside", "mode": "specific", "query": ""}}

Pertanyaan: {question}
"""

    try:
        text = str(llm.invoke(prompt).content)

        # Sebagian model menulis penalaran (<think>...</think>) atau teks lain
        # di sekitar JSON. Buang penalarannya, lalu ambil objek JSON terakhir.
        text = re.sub(r"<think>[\s\S]*?</think>", "", text)
        matches = re.findall(r"\{[^{}]*\}", text)
        data = json.loads(matches[-1])

        mode = normalize_text(data.get("mode"))

        result = {
            "intent": normalize_text(data.get("intent")),
            "mode": "general" if mode == "general" else "specific",
            "query": normalize_text(data.get("query"))
        }

        if len(_understanding_cache) > 500:
            _understanding_cache.clear()

        _understanding_cache[question] = result

        return result

    except Exception as e:
        print("Error pemahaman pertanyaan (GLM gagal, pakai kalimat asli):", e)
        return {"intent": "recipe", "mode": "specific", "query": ""}


# ==========================================
# 4. MENCARI RESEP
# ==========================================

def score_recipes(query, index):
    """Skor urutan saja. Penyaringan dilakukan di find_recipes()."""

    query_vector = np.array(embeddings.embed_query(query))

    title_meaning = index["title_vectors"] @ query_vector
    full_meaning = index["full_vectors"] @ query_vector

    query_chars = index["char_vectorizer"].transform([query])
    title_spelling = (index["title_chars"] @ query_chars.T).toarray().ravel()

    score = (
        0.45 * title_meaning
        + 0.35 * title_spelling
        + 0.20 * full_meaning
    )

    return score, title_meaning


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
    Mengembalikan (missing, required).
    missing  : kata panjang yang tidak ada di dataset.
    required : dipertahankan agar kompatibel, selalu kosong. Syarat resep
               sekarang ditangani find_recipes() lewat kata di judul.
    """

    vocabulary = index["word_vectorizer"].vocabulary_
    missing = []

    for word in re.findall(r"\w+", text):

        if len(word) < 4 or word in index["filler_words"]:
            continue

        if word not in vocabulary:
            missing.append(word)

    return missing, []


def word_variants(word):
    """goreng -> digoreng, gorengan. Awalan/akhiran umum saja."""

    return {word, "di" + word, word + "an", word + "nya"}


def title_mask(word, index):
    """Resep yang JUDULNYA memuat kata ini."""

    mask = np.zeros(len(index["docs"]), dtype=bool)

    for variant in word_variants(word):
        rows = index["title_index"].get(variant)

        if rows is not None:
            mask[rows] = True

    return mask


def ingredient_mask(word, index):
    """Resep yang judul/bahannya memuat kata ini."""

    column = index["word_vectorizer"].vocabulary_.get(word)

    if column is None:
        return np.zeros(len(index["docs"]), dtype=bool)

    return index["full_words"][:, column].toarray().ravel() > 0


def keep_title_words(text, index):
    """
    Untuk kalimat asli (kalau GLM gagal): simpan hanya kata yang ada di judul
    resep mana pun. Kata percakapan (aku, ada, buat, apa, ...) hilang sendiri
    karena memang tidak dipakai di judul. Ditentukan dari dataset.
    """

    kept = [
        w for w in text.split()
        if len(w) >= 3 and title_mask(w, index).any()
    ]

    return " ".join(kept)


def rarest_term(terms, index):
    """Kata paling jarang di dataset = biasanya bahan/masakan utamanya."""

    vocabulary = index["word_vectorizer"].vocabulary_

    return max(
        terms,
        key=lambda w: index["idf"][vocabulary[w]] if w in vocabulary else 0
    )


def split_query_terms(text, index):
    """
    title_terms      : kata yang ada di judul resep (wajib ada di judul)
    ingredient_terms : kata yang hanya ada di bahan, misalnya rasa
                       (wajib ada di bahan)
    """

    vocabulary = index["word_vectorizer"].vocabulary_
    total = len(index["docs"])
    title_terms, ingredient_terms = [], []

    for word in dict.fromkeys(re.findall(r"\w+", text)):

        if len(word) < 3 or word in index["filler_words"]:
            continue

        if title_mask(word, index).any():
            title_terms.append(word)

        elif word in vocabulary:
            # Kata yang ada di hampir semua resep tidak membedakan apa-apa
            if index["word_counts"][vocabulary[word]] < 0.2 * total:
                ingredient_terms.append(word)

    return title_terms, ingredient_terms


def find_recipes(text, index, limit):
    """
    Pencarian berbasis judul:
    - Judul harus memuat SEMUA kata nama masakan di query.
    - Kata yang hanya ada di bahan (rasa, dll.) harus ada di bahan.
    - Makin banyak kata, makin spesifik; resep tidak diisi hanya
      untuk menggenapi jumlah hasil.
    """

    title_terms, ingredient_terms = split_query_terms(text, index)

    if not title_terms and not ingredient_terms:
        return []

    total = len(index["docs"])

    # 1. Syarat utama
    strict = np.ones(total, dtype=bool)

    for word in title_terms:
        strict &= title_mask(word, index)

    for word in ingredient_terms:
        strict &= ingredient_mask(word, index)

    # Diagnosis: berapa judul yang memuat tiap kata, dan berapa yang cocok semua
    print(
        "  Judul per kata:",
        {w: int(title_mask(w, index).sum()) for w in title_terms},
        "| kata hanya di bahan:", ingredient_terms,
        "| cocok semua:", int(strict.sum())
    )

    scores, title_meaning = score_recipes(text, index)

    # 2. Jalur makna: judul tanpa kata persis tapi sangat mirip artinya
    #    (hanya untuk query spesifik, dan harus memuat kata terjarang dari query)
    semantic = np.zeros(total, dtype=bool)

    if len(title_terms) >= 2:
        anchor = rarest_term(title_terms, index)
        semantic = title_mask(anchor, index) & (title_meaning >= SEMANTIC_TITLE)

        for word in ingredient_terms:
            semantic &= ingredient_mask(word, index)

        semantic &= ~strict

    keep = strict | semantic

    if not keep.any():
        return []

    # 3. Urutan: makna + ejaan + judul yang ringkas
    sizes = np.array([len(words) for words in index["title_words"]])
    n_terms = max(len(title_terms), 1)
    compact = n_terms / np.maximum(sizes, n_terms)

    final = 0.8 * scores + 0.2 * compact

    rows = np.flatnonzero(keep)
    rows = rows[np.argsort(final[rows])[::-1]]

    # 4. Query umum (<= 2 kata): beri variasi, jangan ambil resep yang
    #    kata tambahannya sama. Query spesifik: tampilkan apa adanya.
    general = len(title_terms) + len(ingredient_terms) <= 2
    matched = (
        set().union(*(word_variants(w) for w in title_terms))
        if title_terms else set()
    )

    selected, leftovers = [], []
    seen_titles, seen_extra = set(), set()

    for i in rows:

        if semantic[i] and final[i] < MIN_SCORE:
            continue

        title = index["titles"][i]

        if title in seen_titles:
            continue

        seen_titles.add(title)

        extra = next(
            (w for w in re.findall(r"\w+", title) if w not in matched), ""
        )

        if general and extra in seen_extra:
            leftovers.append(i)
            continue

        seen_extra.add(extra)
        selected.append(i)

        if len(selected) == limit:
            break

    if general:
        selected += leftovers[:limit - len(selected)]

    results = []

    for i in selected:
        doc = index["docs"][i]
        results.append(Document(
            page_content=doc.page_content,
            metadata={
                **doc.metadata,
                "score": round(float(final[i]), 3),
                "match": "makna" if semantic[i] else "judul",
                "searched_for": text
            }
        ))

    return results


def relax_general(text, index, limit):
    """
    Hanya untuk pertanyaan umum (minta ide) yang katanya terlalu banyak.
    Kata yang paling jarang di judul dibuang satu per satu (biasanya kata
    keterangan seperti "khas"), kata yang paling sering di judul (bahan
    utamanya: ayam, ikan, ...) dipertahankan paling akhir.
    """

    words = [
        w for w in dict.fromkeys(re.findall(r"\w+", text))
        if len(w) >= 3 and w not in index["filler_words"]
        and title_mask(w, index).any()
    ]

    words.sort(key=lambda w: title_mask(w, index).sum())

    while len(words) > 1:
        words = words[1:]
        attempt = " ".join(words)
        print("  Dilonggarkan menjadi:", attempt)
        results = find_recipes(attempt, index, limit)

        if results:
            return results

    return []


def suggest_similar(text, index, limit=3):
    """
    Saran judul yang hampir cocok: memuat bahan utamanya dan kurang satu kata.
    Hanya untuk teks saran, resepnya tidak ditampilkan sebagai hasil.
    """

    title_terms, _ = split_query_terms(text, index)

    if len(title_terms) < 2:
        return []

    counts = np.zeros(len(index["docs"]), dtype=int)

    for word in title_terms:
        counts += title_mask(word, index)

    best = counts.max()

    if best < len(title_terms) - 1 or best >= len(title_terms):
        return []

    # Wajib memuat kata utamanya (mis. "cumi"), bukan sekadar kata pendamping
    anchor = title_mask(rarest_term(title_terms, index), index)
    rows = np.flatnonzero((counts == best) & anchor)

    if len(rows) == 0:
        return []

    sizes = np.array([len(index["title_words"][i]) for i in rows])
    rows = rows[np.argsort(sizes)]

    titles, seen = [], set()

    for i in rows:
        title = index["docs"][i].metadata.get("title", "")
        key = normalize_text(title)

        if key in seen:
            continue

        seen.add(key)
        titles.append(title)

        if len(titles) == limit:
            break

    return titles


def search_recipes(question, understanding=None, limit=3):

    index = load_index()

    question = expand_abbreviations(normalize_text(question), index)

    if understanding is None:
        understanding = understand_question(question)

    mode = understanding.get("mode", "specific")

    # Kata kunci dari GLM = sumber utama.
    cleaned = fix_typos(
        expand_abbreviations(understanding["query"], index), index
    )
    cleaned = remove_filler(cleaned, index) if cleaned else ""

    if cleaned:
        # Kata yang tidak ada di dataset (setelah GLM membersihkan) = resep
        # memang tidak ada, mis. nama masakan yang tidak ada di database.
        missing, _ = check_words(cleaned, index)

        if missing:
            print("Kata yang tidak ada di dataset:", missing)
            return []

        attempts = [cleaned]

    else:
        # GLM gagal / tidak memberi kata kunci: pakai kalimat asli, tapi hanya
        # kata yang dikenal judul resep. Kata asing tidak memblokir pencarian.
        fallback = keep_title_words(
            remove_filler(fix_typos(question, index), index), index
        )

        if not fallback:
            return []

        attempts = [fallback]

    for text in attempts:
        print("Mencari dengan kata:", text, "| mode:", mode)
        results = find_recipes(text, index, limit)

        if results:
            return results

        # Pertanyaan umum yang katanya terlalu banyak: longgarkan bertahap.
        # Pertanyaan spesifik tidak pernah dilonggarkan.
        if mode == "general" and len(text.split()) >= 2:
            results = relax_general(text, index, limit)

            if results:
                return results

    return []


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
        print(
            " ", doc.metadata["score"],
            doc.metadata["match"],
            doc.metadata.get("title")
        )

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

        query_text = understanding["query"] or question
        fixed = fix_typos(query_text, index)

        # Kata asing hanya dilaporkan kalau GLM memberi kata kunci.
        # Dari kalimat asli, kata percakapan memang tidak ada di dataset.
        missing = []

        if understanding["query"]:
            missing, _ = check_words(fixed, index)

        if missing:
            answer = (
                f"Maaf, resep dengan kata '{', '.join(missing)}' belum ada "
                "di database. Cek ejaannya, atau coba nama masakan lain."
            )
            return answer, [], "recipe"

        answer = (
            f"Maaf, resep '{query_text}' belum ditemukan di database. "
            "Coba gunakan nama masakan atau bahan yang berbeda."
        )

        suggestions = suggest_similar(remove_filler(fixed, index), index)

        if suggestions:
            answer += (
                "\n\nResep yang paling mendekati (bukan yang kamu minta): "
                + ", ".join(f"*{title}*" for title in suggestions)
                + ". Ketik nama resep itu kalau mau melihatnya."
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
