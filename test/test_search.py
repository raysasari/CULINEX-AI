
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_chroma import Chroma

# 1. Memuat model embedding
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    model_kwargs={"device": "cpu"}
)

# 2. Membuka database yang sudah dibuat
vector_store = Chroma(
    collection_name="cookmate_recipes",
    embedding_function=embeddings,
    persist_directory="chroma_db"
)

# 3. Mencari resep berdasarkan pertanyaan
query = "Resep masakan menggunakan telur dan tempe"

results = vector_store.similarity_search(
    query,
    k=3
)

# 4. Menampilkan hasil pencarian
for i, doc in enumerate(results, 1):
    print(f"\nHasil {i}")
    print("Nama Resep:", doc.metadata["title"])
    print("Kategori:", doc.metadata["category"])
    print("Isi Resep:", doc.page_content[:500])
