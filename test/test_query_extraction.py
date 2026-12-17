
import json
import re
from langchain_ollama import ChatOllama

# Memuat model Qwen
llm = ChatOllama(
    model="qwen2.5:1.5b",
    temperature=0
)

# Pertanyaan pengguna
question = "Aku mau bikin makanan manis dari telur"

# Fungsi untuk memvalidasi bahan
def validate_ingredients(question, ingredients):
    valid_ingredients = []

    question = question.lower()

    for ingredient in ingredients:
        ingredient = ingredient.lower().strip()

        pattern = r"\b" + re.escape(ingredient) + r"\b"

        if re.search(pattern, question):
            valid_ingredients.append(ingredient)

    return valid_ingredients


# Prompt untuk mengambil informasi dari pertanyaan
prompt = f"""
Kamu adalah sistem pemahaman permintaan resep.

Tugasmu adalah mengambil informasi dari pertanyaan pengguna.

Gunakan format JSON berikut:
{{
    "intent": "recipe atau outside",
    "ingredients": [],
    "taste": [],
    "category": ""
}}

Aturan:
- ingredients hanya berisi bahan yang disebutkan pengguna.
- Jangan menambahkan bahan berdasarkan pengetahuan umum.
- taste hanya berisi rasa yang diminta pengguna.
- category berisi kategori bahan utama jika diketahui.
- Gunakan nama kategori: Ayam, Ikan, Telur, Sapi,
  Kambing, Tempe, Tahu, atau Udang.
- Jika tidak diketahui, gunakan array kosong atau string kosong.
- Jika pertanyaan tidak berkaitan dengan resep, gunakan intent outside.
- Jangan memberikan penjelasan di luar JSON.

Pertanyaan: {question}
"""

# Meminta Qwen memahami pertanyaan
response = llm.invoke(prompt)

print("Pertanyaan:", question)
print("\nHasil ekstraksi:")

try:
    # Mengubah output menjadi JSON
    result = json.loads(response.content)

    # Memvalidasi bahan berdasarkan pertanyaan asli
    result["ingredients"] = validate_ingredients(
        question,
        result.get("ingredients", [])
    )

    # Menampilkan hasil
    print(json.dumps(result, indent=4, ensure_ascii=False))

except (json.JSONDecodeError, TypeError):
    print("Output belum berupa JSON valid:")
    print(response.content)
