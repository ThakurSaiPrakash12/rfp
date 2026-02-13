import json
import os
from typing import List, Dict
from dotenv import load_dotenv
from langchain_community.embeddings import HuggingFaceEmbeddings
from pymilvus import MilvusClient, DataType

load_dotenv()

ZILLIZ_URI = os.getenv("ZILLIZ_CLOUD_URI")
ZILLIZ_TOKEN = os.getenv("ZILLIZ_CLOUD_API_KEY")
COLLECTION_NAME = "oem_products"
DIMENSION = 384  # all-MiniLM-L6-v2 dimension

def generate_synthetic_data() -> List[Dict]:
    """
    Generates realistic electrical cable products.
    DOMAIN: Electrical cables for industrial applications.
    Includes at least one PERFECT MATCH case for demo reliability.
    
    OEM PRODUCT CATALOG:
    - OEM-101: Industrial Grade Copper 600V XLPE (90C, Braid) - High-voltage power distribution
    - OEM-102: High Voltage Copper 1000V (105C, Foil+Braid) - Premium high-power applications
    - OEM-103: Flame Retardant Copper 600V FR-XLPE (90C, Braid, UL/CSA) - Fire safety critical
    - OEM-104: Marine Grade Tinned Copper 600V (75C, PVC, Unshielded) - Corrosion resistant
    - OEM-105: Aluminum Power 600V XLPE (90C, Foil) - Cost-effective alternative to copper
    - OEM-106: Control Cable Multi-Conductor 300V (75C, 18 conductors) - Automation systems
    - OEM-107: Flexible Portable Cord SOOW 600V (90C, Rubber) - Mobile equipment
    - OEM-108: Shielded Instrumentation 300V (80C, Tinned, 4 conductors) - Precision signals
    - OEM-109: High Temperature Silicone 600V (200C, Silicone) - Extreme heat environments
    - OEM-110: Tray Rated Power TC-ER 600V (90C, XLPE, UL certified) - Cable tray installations
    """
    
    data = []
    
    # OEM-101: PERFECT MATCH PRODUCT (for 600V, 90C, Copper, XLPE cable)
    data.append({
        "sku_id": "OEM-101",
        "product_name": "Industrial Grade Copper Cable 600V XLPE",
        "specs": {
            "voltage_rating": "600V",
            "temperature_rating": "90C",
            "conductor_material": "Copper",
            "insulation": "XLPE",
            "shielding_type": "Braid",
            "conductor_size": "AWG 10",
            "jacket_material": "PVC"
        },
        "description": "Heavy-duty copper cable with XLPE insulation rated for 600V and 90C. Features braided shielding for EMI protection. Ideal for industrial power distribution and motor control applications."
    })
    
    # OEM-102: High voltage copper cable for premium applications
    data.append({
        "sku_id": "OEM-102",
        "product_name": "High Voltage Copper Power Cable 1000V",
        "specs": {
            "voltage_rating": "1000V",
            "temperature_rating": "105C",
            "conductor_material": "Copper",
            "insulation": "XLPE",
            "shielding_type": "Foil + Braid",
            "conductor_size": "AWG 8",
            "jacket_material": "PVC"
        },
        "description": "Premium copper cable rated for 1000V and 105C. Double shielded (foil + braid) for maximum EMI protection. Suitable for high-power industrial machinery."
    })
    
    # OEM-103: Flame retardant copper cable for fire safety compliance
    data.append({
        "sku_id": "OEM-103",
        "product_name": "Flame Retardant Copper Cable 600V FR-XLPE",
        "specs": {
            "voltage_rating": "600V",
            "temperature_rating": "90C",
            "conductor_material": "Copper",
            "insulation": "FR-XLPE",
            "shielding_type": "Braid",
            "conductor_size": "AWG 12",
            "jacket_material": "Flame Retardant PVC",
            "certifications": "UL Listed, CSA Certified"
        },
        "description": "Fire-resistant copper cable with flame retardant XLPE insulation. Meets UL and CSA fire safety standards. Perfect for commercial buildings and critical infrastructure."
    })
    
    # OEM-104: Tinned copper marine cable for corrosion resistance
    data.append({
        "sku_id": "OEM-104",
        "product_name": "Marine Grade Tinned Copper Cable 600V",
        "specs": {
            "voltage_rating": "600V",
            "temperature_rating": "75C",
            "conductor_material": "Tinned Copper",
            "insulation": "PVC",
            "shielding_type": "Unshielded",
            "conductor_size": "AWG 14",
            "jacket_material": "UV Resistant PVC",
            "certifications": "Marine Grade"
        },
        "description": "Corrosion-resistant tinned copper cable for marine and coastal applications. UV-resistant jacket withstands harsh environments."
    })
    
    # OEM-105: Aluminum cable - cost-effective alternative conductor
    data.append({
        "sku_id": "OEM-105",
        "product_name": "Aluminum Power Cable 600V XLPE",
        "specs": {
            "voltage_rating": "600V",
            "temperature_rating": "90C",
            "conductor_material": "Aluminum",
            "insulation": "XLPE",
            "shielding_type": "Foil",
            "conductor_size": "AWG 6",
            "jacket_material": "PVC"
        },
        "description": "Cost-effective aluminum conductor cable with XLPE insulation. Lighter weight alternative to copper for feeder and distribution circuits."
    })
    
    # OEM-106: Low voltage control cable for automation
    data.append({
        "sku_id": "OEM-106",
        "product_name": "Control Cable Copper 300V Multi-Conductor",
        "specs": {
            "voltage_rating": "300V",
            "temperature_rating": "75C",
            "conductor_material": "Copper",
            "insulation": "PVC",
            "shielding_type": "Foil",
            "conductor_size": "AWG 18",
            "number_of_conductors": "18",
            "jacket_material": "PVC"
        },
        "description": "Multi-conductor control cable for instrumentation and automation systems. 18 conductors with individual color coding."
    })
    
    # OEM-107: Flexible portable cord for mobile equipment
    data.append({
        "sku_id": "OEM-107",
        "product_name": "Flexible Portable Cord SOOW 600V",
        "specs": {
            "voltage_rating": "600V",
            "temperature_rating": "90C",
            "conductor_material": "Copper",
            "insulation": "Rubber",
            "shielding_type": "Unshielded",
            "conductor_size": "AWG 12",
            "jacket_material": "Oil Resistant Rubber",
            "flexibility": "Extra Flexible"
        },
        "description": "SOOW portable power cord with oil and water resistant rubber jacket. Extra flexible for temporary power applications and mobile equipment."
    })
    
    # OEM-108: Shielded instrumentation cable for precision signals
    data.append({
        "sku_id": "OEM-108",
        "product_name": "Shielded Instrumentation Cable 300V",
        "specs": {
            "voltage_rating": "300V",
            "temperature_rating": "80C",
            "conductor_material": "Tinned Copper",
            "insulation": "Polyethylene",
            "shielding_type": "Foil + Drain Wire",
            "conductor_size": "AWG 20",
            "number_of_conductors": "4",
            "jacket_material": "PVC"
        },
        "description": "Precision instrumentation cable with 100% foil shielding and drain wire. Low capacitance design for accurate signal transmission in industrial controls."
    })
    
    # OEM-109: High temperature silicone cable for extreme heat
    data.append({
        "sku_id": "OEM-109",
        "product_name": "High Temperature Silicone Cable 600V",
        "specs": {
            "voltage_rating": "600V",
            "temperature_rating": "200C",
            "conductor_material": "Tinned Copper",
            "insulation": "Silicone Rubber",
            "shielding_type": "Braid",
            "conductor_size": "AWG 16",
            "jacket_material": "Silicone Rubber"
        },
        "description": "Extreme high-temperature silicone insulated cable rated to 200C. Ideal for ovens, furnaces, and high-heat industrial processes."
    })
    
    # OEM-110: Tray rated cable for cable tray installations
    data.append({
        "sku_id": "OEM-110",
        "product_name": "Tray Rated Power Cable TC-ER 600V",
        "specs": {
            "voltage_rating": "600V",
            "temperature_rating": "90C",
            "conductor_material": "Copper",
            "insulation": "XLPE",
            "shielding_type": "Unshielded",
            "conductor_size": "AWG 10",
            "jacket_material": "PVC",
            "certifications": "UL Type TC-ER"
        },
        "description": "UL Type TC-ER tray cable for cable tray installations. Exposed run rated for industrial power distribution systems."
    })
    
    # Prepare for embedding
    for product in data:
        product["text_to_embed"] = f"{product['product_name']}. {product['description']} Specs: {json.dumps(product['specs'])}"
    
    return data

def setup_vector_db():
    """Creates the collection and inserts data."""
    if not ZILLIZ_URI or not ZILLIZ_TOKEN:
        print("Error: ZILLIZ_CLOUD_URI and ZILLIZ_CLOUD_API_KEY must be set in .env")
        return

    client = MilvusClient(uri=ZILLIZ_URI, token=ZILLIZ_TOKEN)
    
    # Check if collection exists, drop if so to reset
    if client.has_collection(COLLECTION_NAME):
        client.drop_collection(COLLECTION_NAME)
        print(f"Dropped existing collection: {COLLECTION_NAME}")

    # Create collection
    client.create_collection(
        collection_name=COLLECTION_NAME,
        dimension=DIMENSION,
        auto_id=True,  # Let Milvus handle primary key if we don't want to enforce sku_id as int PK
        enable_dynamic_field=True
    )
    print(f"Created collection: {COLLECTION_NAME}")

    # Generate Data
    products = generate_synthetic_data()
    
    # Embed Data
    print("Generating embeddings locally (this is free)...")
    embeddings_model = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    texts = [p["text_to_embed"] for p in products]
    vectors = embeddings_model.embed_documents(texts)
    
    # Prepare for insertion
    insert_data = []
    for product, vector in zip(products, vectors):
        insert_data.append({
            "sku_id": product["sku_id"],
            "product_name": product["product_name"],
            "specs": json.dumps(product["specs"]), # Store as string for easier retrieval
            "description": product["description"],
            "vector": vector
        })
        
    # Insert Data
    res = client.insert(collection_name=COLLECTION_NAME, data=insert_data)
    print(f"Inserted {res['insert_count']} records into {COLLECTION_NAME}")

if __name__ == "__main__":
    setup_vector_db()
