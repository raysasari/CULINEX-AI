
import json
import re

from langchain_ollama import ChatOllama
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma


# ==========================================
# 1. MEMUAT MODEL
# ==========================================

llm = ChatOllama(
    model="qwen2.5:1.5b",
    temperature=0
)

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    model_kwargs={"device": "cpu"}
)

vector_store = Chroma(
    collection_name="cookmate_recipes",
    embedding_function=embeddings,
    persist_directory="chroma_db"
)


# ==========================================
# 2. PERTANYAAN PENGGUNA
# ==========================================

question = "Lagi pengen makanan pedas, ada ide?" 

# ==========================================
# 3. FUNGSI NORMALISASI TEKS
# ==========================================

def normalize_text(text):
    text = str(text).lower()

    # Menyamakan variasi penulisan
    text = re.sub(r"\bcabe\b", "cabai", text)

    # Merapikan spasi
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def contains_word(text, word):
    text = normalize_text(text)
    word = normalize_text(word)

    pattern = r"\b" + re.escape(word) + r"\b"

    return bool(re.search(pattern, text))


# ==========================================
# 4. MEMAHAMI PERTANYAAN DENGAN QWEN
# ==========================================

prompt = f"""
Kamu adalah sistem pemahaman permintaan resep.

Analisis pertanyaan pengguna dan keluarkan JSON saja.

Gunakan format berikut:

{{
    "intent": "recipe",
    "ingredients": [],
    "taste": [],
    "category": "",
    "dish_name": ""
}}

Aturan:

1. intent harus recipe atau outside.
2. recipe untuk permintaan resep, ide makanan,
    rekomendasi makanan, atau pencarian resep.
3. outside untuk pertanyaan yang tidak berhubungan
    dengan resep atau makanan.
4. ingredients hanya berisi bahan yang benar-benar
    disebutkan pengguna.
5. Jangan menambahkan bahan berdasarkan pengetahuan umum.
6. taste hanya berisi rasa yang benar-benar diminta
    pengguna: pedas, manis, asin, asam, atau gurih.
7. Jangan menebak rasa jika tidak disebutkan.
8. category berisi kategori bahan utama jika diketahui.
9. Kategori yang tersedia:
    Ayam, Ikan, Telur, Sapi, Kambing,
    Tempe, Tahu, Udang.
10. dish_name berisi nama masakan spesifik yang diminta.
11. Contoh: "ayam goreng" menghasilkan dish_name "ayam goreng".
12. Contoh: "nasi goreng" menghasilkan dish_name "nasi goreng".
13. Jika hanya meminta resep ayam tanpa nama masakan,
    dish_name harus kosong.
14. Jangan memasukkan kata seperti resep, masak, atau dong
    ke dalam dish_name.
15. Jika tidak diketahui, gunakan string kosong.
16. Jangan memberikan penjelasan di luar JSON.

Pertanyaan pengguna:

{question}
"""

response = llm.invoke(prompt)


# ==========================================
# 5. MEMBACA DAN MEMVALIDASI JSON
# ==========================================

def parse_response(response_text):

    match = re.search(
        r"\{.*\}",
        response_text,
        re.DOTALL
    )

    if not match:
        raise ValueError("JSON tidak ditemukan.")

    data = json.loads(match.group())

    if not isinstance(data, dict):
        raise ValueError("Format JSON tidak valid.")

    return data


try:
    result = parse_response(response.content)

except (json.JSONDecodeError, ValueError, TypeError):
    print("Gagal memahami pertanyaan dari Qwen.")
    raise SystemExit


# Memastikan format data benar

if not isinstance(result.get("ingredients"), list):
    result["ingredients"] = []

if not isinstance(result.get("taste"), list):
    result["taste"] = []

if not isinstance(result.get("dish_name"), str):
    result["dish_name"] = ""


# ==========================================
# 6. MEMVALIDASI BAHAN
# ==========================================

valid_ingredients = []

for ingredient in result["ingredients"]:

    if not isinstance(ingredient, str):
        continue

    ingredient = normalize_text(ingredient)

    if ingredient and contains_word(question, ingredient):
        valid_ingredients.append(ingredient)


result["ingredients"] = list(set(valid_ingredients))


# ==========================================
# 7. MEMVALIDASI RASA
# ==========================================

allowed_tastes = [
    "pedas",
    "manis",
    "asin",
    "asam",
    "gurih"
]

valid_tastes = []

for taste in result["taste"]:

    if not isinstance(taste, str):
        continue

    taste = normalize_text(taste)

    if taste in allowed_tastes and contains_word(question, taste):
        valid_tastes.append(taste)


result["taste"] = list(set(valid_tastes))


# ==========================================
# 8. MEMVALIDASI NAMA MASAKAN
# ==========================================

dish_name = normalize_text(result["dish_name"])

if dish_name:

    dish_words = dish_name.split()

    # Semua kata nama masakan harus ada di pertanyaan
    if not all(
        contains_word(question, word)
        for word in dish_words
    ):
        dish_name = ""

result["dish_name"] = dish_name


# ==========================================
# 9. MENENTUKAN KATEGORI DENGAN PYTHON
# ==========================================

categories = {
    "ayam": "Ayam",
    "ikan": "Ikan",
    "telur": "Telur",
    "sapi": "Sapi",
    "kambing": "Kambing",
    "tempe": "Tempe",
    "tahu": "Tahu",
    "udang": "Udang"
}

normalized_question = normalize_text(question)

detected_categories = []

for keyword, category in categories.items():

    if contains_word(normalized_question, keyword):
        detected_categories.append(category)


# Kategori hanya dipakai jika satu kategori disebutkan.
# Jika lebih dari satu, pencarian tidak dibatasi kategori.

if len(detected_categories) == 1:
    result["category"] = detected_categories[0]

else:
    result["category"] = ""


# ==========================================
# 10. MEMVALIDASI INTENT
# ==========================================

if result.get("intent") not in ["recipe", "outside"]:

    recipe_words = [
        "resep",
        "masak",
        "makanan",
        "masakan",
        "hidangan",
        "menu",
        "kuliner"
    ]

    if any(
        contains_word(normalized_question, word)
        for word in recipe_words
    ):
        result["intent"] = "recipe"

    else:
        result["intent"] = "outside"


# ==========================================
# 11. MENAMPILKAN HASIL PEMAHAMAN QWEN
# ==========================================

print("\n=== HASIL PEMAHAMAN QWEN ===")

print(
    json.dumps(
        result,
        indent=4,
        ensure_ascii=False
    )
)


# ==========================================
# 12. PENILAIAN KECocOKAN RASA
# ==========================================

taste_keywords = {

    "pedas": [
        "cabai",
        "sambal",
        "rawit",
        "saus sambal"
    ],

    "manis": [
        "gula",
        "gula merah",
        "kecap manis",
        "madu",
        "sirup"
    ],

    "asin": [
        "garam",
        "kecap asin",
        "saus ikan"
    ],

    "asam": [
        "asam jawa",
        "jeruk nipis",
        "lemon",
        "cuka"
    ],

    "gurih": [
        "santan",
        "kaldu",
        "keju",
        "saus tiram"
    ]
}


def calculate_taste_score(recipe_text, tastes):

    score = 0

    recipe_text = normalize_text(recipe_text)

    for taste in tastes:

        keywords = taste_keywords.get(taste, [])

        for keyword in keywords:

            if contains_word(recipe_text, keyword):
                score += 1
                break

    return score


# ==========================================
# 13. PENCARIAN RESEP DI CHROMADB
# ==========================================

if result["intent"] == "recipe":

    print("\n=== PROSES PENCARIAN RESEP ===")

    database = vector_store.get(
        limit=20000,
        include=["metadatas"]
    )

    metadatas = database.get("metadatas", [])

    filtered_recipes = {}

    for metadata in metadatas:

        if not metadata:
            continue

        title = metadata.get("title", "")

        if not title:
            continue

        category = metadata.get("category", "")

        ingredients_text = metadata.get("ingredients", "")

        normalized_title = normalize_text(title)

        normalized_ingredients = normalize_text(
            ingredients_text
        )

        # --------------------------------------
        # FILTER 1: NAMA MASAKAN
        # --------------------------------------

        if result["dish_name"]:

            if result["dish_name"] not in normalized_title:
                continue

        # --------------------------------------
        # FILTER 2: KATEGORI
        # --------------------------------------

        if result["category"]:

            if normalize_text(category) != normalize_text(
                result["category"]
            ):
                continue

        # --------------------------------------
        # FILTER 3: SEMUA BAHAN WAJIB
        # --------------------------------------

        all_ingredients_found = True

        for ingredient in result["ingredients"]:

            if not contains_word(
                normalized_ingredients,
                ingredient
            ):

                all_ingredients_found = False
                break

        if not all_ingredients_found:
            continue

        # --------------------------------------
        # FILTER 4: MENGHINDARI DUPLIKAT
        # --------------------------------------

        title_key = normalize_text(title)

        if title_key in filtered_recipes:
            continue

        # --------------------------------------
        # PENILAIAN RASA
        # --------------------------------------

        recipe_text = (
            title + " " +
            ingredients_text
        )

        taste_score = calculate_taste_score(
            recipe_text,
            result["taste"]
        )

        filtered_recipes[title_key] = {

            "metadata": metadata,

            "taste_score": taste_score

        }


    # ==========================================
    # 14. MENGURUTKAN HASIL RESEP
    # ==========================================

    ranked_recipes = sorted(
        filtered_recipes.values(),

        key=lambda item: item["taste_score"],

        reverse=True
    )


    # ==========================================
    # 15. MENAMPILKAN HASIL RESEP
    # ==========================================

    print("\n=== HASIL PENCARIAN RESEP ===")

    if not ranked_recipes:

        if result["dish_name"]:

            print(
                f"Maaf, resep {result['dish_name']} "
                "belum ditemukan di dataset."
            )

        else:

            print(
                "Maaf, belum ditemukan resep yang "
                "memenuhi kriteria pencarian."
            )

    else:

        for i, item in enumerate(ranked_recipes[:3], 1):

            doc = item["metadata"]

            print(f"\n{i}. {doc.get('title', '')}")

            print(
                "Kategori:",
                doc.get("category", "")
            )

            print("\nBahan:")

            print(
                doc.get("ingredients", "")
            )

            print("\nLangkah:")

            print(
                doc.get("steps", "")
            )

            print("\nLink:")

            print(
                doc.get("url", "")
            )

            print(
                "\nSkor kecocokan rasa:",
                item["taste_score"]
            )


else:

    print(
        "\nMaaf, CULINEX AI hanya membantu "
        "pencarian resep."
    )
