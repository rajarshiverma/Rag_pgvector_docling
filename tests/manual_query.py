import sys
import os

# Add src to path
sys.path.append(os.getcwd())

from src.retriever.query import retrieve_similar_chunks

def main():
    print("🔎 RAG Retrieval Test (Type 'exit' to quit)")
    print("-------------------------------------------")
    
    while True:
        query = input("\nEnter your query: ")
        if query.lower() in ('exit', 'quit'):
            break
            
        if not query.strip():
            continue
            
        try:
            print("Searching...")
            results = retrieve_similar_chunks(query, limit=3)
            
            if not results:
                print("❌ No results found.")
            else:
                print(f"\n✅ Found {len(results)} matches:\n")
                for i, res in enumerate(results, 1):
                    score = res['score']
                    content = res['content'][:200].replace('\n', ' ') + "..."
                    source = res['metadata'].get('source', 'Unknown')
                    print(f"{i}. [Score: {score:.4f}] [{source}]")
                    print(f"   {content}")
                    print("-" * 40)
                    
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
