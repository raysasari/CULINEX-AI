
import pandas as pd
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma

# 1. Membaca dataset resep
df = pd.read_csv("data/cookmate_recipes_preprocessed.csv")

print("Jumlah resep:", len(df))

# 2. Memuat model embedding
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    model_kwargs={"device": "cpu"},
    encode_kwargs={"batch_size": 32}
)

# 3. Membuat dokumen dari setiap resep
documents = []

for _, row in df.iterrows():

    # Mengambil informasi resep
    title = str(row["Title"])
    category = str(row["Category"])
    ingredients = str(row["Ingredients"])
    steps = str(row["Steps"])
    url = str(row["URL"])

    # Menggabungkan informasi resep
    recipe_content = f"""
Nama Resep: {title}

Kategori: {category}

Bahan:
{ingredients}

Langkah Memasak:
{steps}
"""

    # Menyimpan informasi resep sebagai metadata
    metadata = {
        "title": title,
        "category": category,
        "ingredients": ingredients,
        "steps": steps,
        "url": url
    }

    # Membuat dokumen resep
    document = Document(
        page_content=recipe_content,
        metadata=metadata
    )

    documents.append(document)

# 4. Membagi dokumen menjadi beberapa bagian
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1800,
    chunk_overlap=200
)

chunks = text_splitter.split_documents(documents)

print("Jumlah potongan teks:", len(chunks))

# 5. Menghapus collection database lama
old_vector_store = Chroma(
    collection_name="cookmate_recipes",
    embedding_function=embeddings,
    persist_directory="chroma_db"
)

old_vector_store.delete_collection()

print("Database lama berhasil dihapus.")

# 6. Membuat database ChromaDB baru
vector_store = Chroma(
    collection_name="cookmate_recipes",
    embedding_function=embeddings,
    persist_directory="chroma_db"
)

# 7. Menyimpan resep secara bertahap
batch_size = 64

for i in range(0, len(chunks), batch_size):

    batch = chunks[i:i + batch_size]

    vector_store.add_documents(batch)

    print(
        f"Berhasil menyimpan "
        f"{min(i + batch_size, len(chunks))} "
        f"dari {len(chunks)}"
    )

print("Database CULINEX AI berhasil diperbarui!")
