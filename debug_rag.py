import chromadb

client = chromadb.PersistentClient(path='./chroma_data')
col = client.get_or_create_collection('indian_law')

query = "What is IPC Section 302"
res = col.query(query_texts=[query], n_results=5, include=['documents','metadatas','distances'])

print(f"Query: {query}")
print(f"Results found: {len(res['documents'][0])}")
print()

for i, (doc, meta, dist) in enumerate(zip(res['documents'][0], res['metadatas'][0], res['distances'][0])):
    relevance = round(1 - (dist / 2), 4)
    print(f"--- Result {i+1} (relevance={relevance}, distance={dist:.4f}) ---")
    print(f"  Act: {meta.get('act')}, Section: {meta.get('section')}, Title: {meta.get('title')}")
    print(f"  Text: {doc[:200]}")
    print()
