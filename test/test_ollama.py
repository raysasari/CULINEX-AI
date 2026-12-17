
from langchain_ollama import ChatOllama

# 1. Menghubungkan Python dengan model Ollama
llm = ChatOllama(
    model="qwen2.5:1.5b",
    temperature=0.3
)

# 2. Memberikan pertanyaan kepada AI
response = llm.invoke(
    "Halo! Perkenalkan dirimu sebagai CULINEX AI, "
    "asisten yang membantu pengguna menemukan resep masakan Indonesia."
)

# 3. Menampilkan jawaban AI
print("\n=== JAWABAN CULINEX AI ===")
print(response.content)
