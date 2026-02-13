import os
import json
from typing import List, Dict, Any
from dotenv import load_dotenv
from langchain_community.embeddings import HuggingFaceEmbeddings
from pymilvus import MilvusClient

load_dotenv()

ZILLIZ_URI = os.getenv("ZILLIZ_CLOUD_URI")
ZILLIZ_TOKEN = os.getenv("ZILLIZ_CLOUD_API_KEY")
COLLECTION_NAME = "oem_products"

def get_milvus_client():
    if not ZILLIZ_URI or not ZILLIZ_TOKEN:
        raise ValueError("ZILLIZ_CLOUD_URI and ZILLIZ_CLOUD_API_KEY must be set in .env")
    return MilvusClient(uri=ZILLIZ_URI, token=ZILLIZ_TOKEN)

def search_similar_products(query_specs: str, limit: int = 5) -> List[Dict[str, Any]]:
    """
    Converts the query to an embedding and searches the oem_products collection.
    """
    try:
        client = get_milvus_client()
        
        embeddings_model = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        query_vector = embeddings_model.embed_query(query_specs)
        
        search_res = client.search(
            collection_name=COLLECTION_NAME,
            data=[query_vector],
            limit=limit,
            output_fields=["sku_id", "product_name", "specs", "description"]
        )
        
        results = []
        for hits in search_res:
            for hit in hits:
                entity = hit["entity"]
                # Parse specs back to dict if it's a string
                if isinstance(entity.get("specs"), str):
                    try:
                        entity["specs"] = json.loads(entity["specs"])
                    except:
                        pass
                
                results.append({
                    "sku_id": entity.get("sku_id"),
                    "product_name": entity.get("product_name"),
                    "specs": entity.get("specs"),
                    "description": entity.get("description"),
                    "score": hit["distance"]
                })
                
        return results
        
    except Exception as e:
        print(f"Error searching vector DB: {e}")
        # Return empty list or mock data if DB is not connected for testing purposes
        return []
