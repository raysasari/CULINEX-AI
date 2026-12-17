
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_ollama import ChatOllama

# Model LLM
llm = ChatOllama(
    model="qwen2.5:1.5b",
    temperature=0
)

# Model embedding
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    model_kwargs={"device": "cpu"}
)

# Membuka database ChromaDB
vector_store = Chroma(
    collection_name="cookmate_recipes",
    embedding_function=embeddings,
    persist_directory="chroma_db"
)

# Pertanyaan pengguna
question = "Aku punya ayam dan cabai, mau masak yang pedas" 

# Memahami maksud pertanyaan menggunakan Qwen
prompt = f"""
Ubah pertanyaan pengguna menjadi deskripsi singkat
untuk mencari resep makanan.

Jangan menjawab pertanyaan.
Jangan memberikan nama resep.
Cukup tuliskan kebutuhan pencariannya.

Pertanyaan: {question}
"""

search_query = llm.invoke(prompt).content.strip()

print("Pertanyaan:", question)
print("Kebutuhan pencarian:", search_query)

# Mencari resep menggunakan Semantic Search
results = vector_store.similarity_search_with_score(
    search_query,
    k=5
)

print("\n=== HASIL PENCARIAN ===")

for i, (doc, score) in enumerate(results, 1):
    print(f"\n{i}. {doc.metadata.get('title', '')}")
    print("Kategori:", doc.metadata.get("category", ""))
    print("Jarak:", score)
