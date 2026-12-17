
from langchain_ollama import ChatOllama

llm = ChatOllama(
    model="qwen2.5:1.5b",
    temperature=0
)

question = "Lagi pengen makan yang pedas, ada ide?"

prompt = f"""
Kamu bertugas memahami permintaan pengguna untuk mencari resep.

Ubah pertanyaan pengguna menjadi deskripsi singkat
tentang makanan atau resep yang dicari.

Jangan menjawab pertanyaan.
Jangan memberikan nama resep.
Cukup tuliskan kebutuhan pencariannya.

Pertanyaan pengguna:
{question}
"""

response = llm.invoke(prompt)

print("Pertanyaan:", question)
print("Kebutuhan pencarian:", response.content)
