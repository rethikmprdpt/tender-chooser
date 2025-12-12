import sys

import pandas as pd
from pymilvus import DataType, MilvusClient
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

# --- CONFIGURATION ---
CSV_FILE = "product_catalouge.csv"
COLLECTION_NAME = "glass_catalog"

# 🐳 DOCKER CONFIGURATION
# Standard Milvus Docker port is 19530
MILVUS_URI = "http://192.168.0.175:19530"

EMBEDDING_MODEL = "all-MiniLM-L6-v2"
VECTOR_DIM = 384

# 1. LOAD DATA
print(f"📂 Loading {CSV_FILE}...")
try:
    df = pd.read_csv(CSV_FILE)
except FileNotFoundError:
    print("❌ Error: product_catalouge.csv not found. Please create it first.")
    sys.exit()

# Handle missing values
df = df.fillna(
    {"Thickness_mm": 0, "Color_Finish": "Generic", "Unit_Size": "N/A", "Keywords": ""},
)

# 2. PREPARE EMBEDDING MODEL
print(f"🧠 Loading Embedding Model ({EMBEDDING_MODEL})...")
model = SentenceTransformer(EMBEDDING_MODEL)

# 3. PREPARE DATA FOR INSERTION
print("⚙️  Vectorizing Catalog...")
data_rows = []

for _, row in tqdm(df.iterrows(), total=len(df)):
    # Create the "Rich Semantic String"
    text_to_embed = (
        f"{row['Product Name']} "
        f"{row['Keywords']} "
        f"Category: {row['Category']} "
        f"Thickness: {row['Thickness_mm']}mm "
        f"Brand: {row['Brand']}"
    )

    vector = model.encode(text_to_embed).tolist()

    data_rows.append(
        {
            "sku": str(row["SKU"]),
            "vector": vector,
            "category": str(row["Category"]),
            "thickness": float(row["Thickness_mm"]),
            "brand": str(row["Brand"]),
            "product_name": str(row["Product Name"]),
            "full_text": text_to_embed,  # Useful for debugging matches later
        },
    )

# 4. CONNECT TO DOCKER MILVUS
print(f"🔌 Connecting to Milvus Server at {MILVUS_URI}...")
try:
    client = MilvusClient(uri=MILVUS_URI)
except Exception as e:  # noqa: BLE001
    print(f"❌ Connection Failed! Is your Docker container running?\nError: {e}")
    sys.exit()

# 5. RESET COLLECTION (For Clean POC State)
if client.has_collection(COLLECTION_NAME):
    print(f"♻️  Dropping existing collection '{COLLECTION_NAME}'...")
    client.drop_collection(COLLECTION_NAME)

# 6. DEFINE SCHEMA
schema = client.create_schema(
    auto_id=False,
    enable_dynamic_field=True,
    description="Glass Product Catalog",
)

# Define Fields
schema.add_field(
    field_name="sku",
    datatype=DataType.VARCHAR,
    max_length=64,
    is_primary=True,
)
schema.add_field(field_name="vector", datatype=DataType.FLOAT_VECTOR, dim=VECTOR_DIM)
schema.add_field(field_name="category", datatype=DataType.VARCHAR, max_length=100)
schema.add_field(field_name="thickness", datatype=DataType.FLOAT)
schema.add_field(field_name="brand", datatype=DataType.VARCHAR, max_length=100)
schema.add_field(field_name="product_name", datatype=DataType.VARCHAR, max_length=255)

# 7. INDEX PARAMETERS (Optimized for HNSW on Server)
index_params = client.prepare_index_params()
index_params.add_index(
    field_name="vector",
    index_type="HNSW",  # Explicitly using HNSW for Docker instance
    metric_type="COSINE",
    params={"M": 16, "efConstruction": 200},  # HNSW specific params
)

# 8. CREATE & LOAD
print(f"📦 Creating Collection '{COLLECTION_NAME}'...")
client.create_collection(
    collection_name=COLLECTION_NAME,
    schema=schema,
    index_params=index_params,
)

# 9. INSERT DATA
print("🚀 Inserting data...")
res = client.insert(collection_name=COLLECTION_NAME, data=data_rows)

print(f"\n✅ SUCCESS! Ingested {res['insert_count']} items.")
print("   Milvus is ready for search queries.")
