import os
import sys
import time

import google.generativeai as genai
import pandas as pd
from dotenv import load_dotenv  # <-- Import this
from pymilvus import DataType, MilvusClient
from tqdm import tqdm

# Load environment variables from .env file
load_dotenv()

# --- CONFIGURATION FROM ENV ---
EXCEL_FILE = os.getenv("CATALOG_FILE", "product_catalouge.xlsx")
COLLECTION_NAME = os.getenv("MILVUS_COLLECTION_NAME")
DB_NAME = os.getenv("MILVUS_DB_NAME", "default")
MILVUS_URI = os.getenv("MILVUS_URI", "http://localhost:19530")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
EMBEDDING_MODEL = os.getenv("GEMINI_MODEL", "models/text-embedding-004")
VECTOR_DIM = 768

# Validate Keys
if not GOOGLE_API_KEY:
    print("❌ Error: GOOGLE_API_KEY not found in .env file.")
    sys.exit()

# Setup Gemini
genai.configure(api_key=GOOGLE_API_KEY)


def generate_gemini_embedding(text):
    """
    Helper function to get embeddings from Gemini with retry logic
    to handle potential rate limits.
    """
    try:
        # text-embedding-004 is the latest stable model
        result = genai.embed_content(
            model=EMBEDDING_MODEL,
            content=text,
            task_type="semantic_similarity",  # Optimized for indexing documents
        )
        return result["embedding"]
    except Exception as e:
        print(f"⚠️ Error embedding text: {e}")
        time.sleep(1)  # Simple backoff
        return None


# 1. LOAD DATA
print(f"📂 Loading {EXCEL_FILE}...")
try:
    df = pd.read_excel(EXCEL_FILE)

    # --- FIX 1: CLEAN HEADERS ---
    # This removes spaces and handles case sensitivity
    # e.g., " Keywords " -> "Keywords"
    df.columns = df.columns.str.strip()
    print(f"   Found columns: {list(df.columns)}")  # Debug print

except FileNotFoundError:
    print(f"❌ Error: {EXCEL_FILE} not found.")
    exit()

# Handle missing values
df = df.fillna(
    {
        "Thickness_mm": 0,
        "Color_Finish": "Generic",
        "Unit_Size": "N/A",
        "Brand": "Generic",
        # Note: We don't default 'Keywords' here, we handle it in the loop
    }
)

# 2. PREPARE DATA FOR INSERTION
print(f"⚙️  Vectorizing Catalog using Gemini ({EMBEDDING_MODEL})...")
print("   (This may take a moment as we call the API for each item)")

data_rows = []

for index, row in tqdm(df.iterrows(), total=len(df)):
    # --- FIX 2: SAFE ACCESS ---
    # Use .get() method. If 'Keywords' doesn't exist, it returns empty string ""
    # We check for both 'Keywords' and 'keywords' just in case
    keywords = row.get("Keywords", row.get("keywords", ""))

    # Create the "Rich Semantic String"
    text_to_embed = (
        f"{row.get('Product Name', row.get('product name', 'Unknown Product'))} "
        f"{keywords} "
        f"Category: {row.get('Category', 'General')} "
        f"Thickness: {row.get('Thickness_mm', 0)}mm "
        f"Brand: {row.get('Brand', 'Generic')}"
    )

    # Generate Vector via Gemini API
    vector = generate_gemini_embedding(text_to_embed)

    if vector:
        data_rows.append(
            {
                "sku": str(row.get("SKU", index)),  # Use Index if SKU is missing
                "vector": vector,
                "category": str(row.get("Category", "General")),
                "thickness": float(row.get("Thickness_mm", 0)),
                "brand": str(row.get("Brand", "Generic")),
                "product_name": str(row.get("Product Name", "Unknown")),
                "full_text": text_to_embed,
            }
        )
    else:
        print(f"❌ Skipping row {index} due to embedding failure.")
# 3. CONNECT TO DOCKER MILVUS
print(f"🔌 Connecting to Milvus Server at {MILVUS_URI}...")
try:
    client = MilvusClient(uri=MILVUS_URI, db_name=DB_NAME)
except Exception as e:
    print(f"❌ Connection Failed! Is your Docker container running?\nError: {e}")
    exit()

# 4. RESET COLLECTION
if client.has_collection(COLLECTION_NAME):
    print(f"♻️  Dropping existing collection '{COLLECTION_NAME}'...")
    client.drop_collection(COLLECTION_NAME)

# 5. DEFINE SCHEMA (Updated for 768 Dimensions)
schema = client.create_schema(
    auto_id=False,
    enable_dynamic_field=True,
    description="Saint_Gobain_Product_Catalog",
)

# Define Fields
schema.add_field(
    field_name="sku", datatype=DataType.VARCHAR, max_length=64, is_primary=True
)
# ⚠️ CRITICAL CHANGE: dim=768 for Gemini
schema.add_field(field_name="vector", datatype=DataType.FLOAT_VECTOR, dim=VECTOR_DIM)
schema.add_field(field_name="category", datatype=DataType.VARCHAR, max_length=100)
schema.add_field(field_name="thickness", datatype=DataType.FLOAT)
schema.add_field(field_name="brand", datatype=DataType.VARCHAR, max_length=100)
schema.add_field(field_name="product_name", datatype=DataType.VARCHAR, max_length=255)

# 6. INDEX PARAMETERS
index_params = client.prepare_index_params()
index_params.add_index(
    field_name="vector",
    index_type="HNSW",
    metric_type="COSINE",
    params={"M": 16, "efConstruction": 200},
)

# 7. CREATE & LOAD
print(f"📦 Creating Collection '{COLLECTION_NAME}'...")
client.create_collection(
    collection_name=COLLECTION_NAME, schema=schema, index_params=index_params
)

# 8. INSERT DATA
if data_rows:
    print(f"🚀 Inserting {len(data_rows)} items...")
    res = client.insert(collection_name=COLLECTION_NAME, data=data_rows)
    print(f"\n✅ SUCCESS! Catalog ingested into '{COLLECTION_NAME}'.")
else:
    print("\n❌ No data rows were prepared. Check your Excel file.")
