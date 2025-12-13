import pandas as pd
from pymilvus import MilvusClient
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

# --- CONFIGURATION ---
# MILVUS_URI = "http://192.168.0.175:19530"
MILVUS_URI = "http://172.20.10.3:19530"  # phone
COLLECTION_NAME = "glass_catalog"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

# MATCHING THRESHOLD (0.0 to 1.0)
# If similarity score is below this, we consider it "No Match"
# For Cosine Similarity: 0.6+ is usually good, 0.4 is weak, <0.3 is noise.
SIMILARITY_THRESHOLD = 0.45


def analyze_boq(file_path):
    """
    Reads a BOQ Excel file, matches items against Milvus,
    and returns a capability score (x/y).
    """

    # 1. SETUP RESOURCES
    print("⏳ Loading resources...")
    model = SentenceTransformer(EMBEDDING_MODEL)
    client = MilvusClient(uri=MILVUS_URI)

    # Load collection into memory (required for search)
    client.load_collection(COLLECTION_NAME)

    # 2. READ BOQ
    print(f"📂 Reading BOQ: {file_path}")
    try:
        # df = pd.read_excel(file_path)
        df = pd.read_csv(file_path)
    except FileNotFoundError:
        return "❌ Error: File not found."
    except Exception as e:
        return f"❌ Error reading Excel: {e}"

    # Verify headers exist
    required_col = "Item Description"
    if required_col not in df.columns:
        return f"❌ Error: Column '{required_col}' not found in Excel."

    results = []
    matches_found = 0
    total_items = len(df)

    print(f"🔎 Scanning {total_items} items...")

    # 3. SEARCH LOOP
    for index, row in tqdm(df.iterrows(), total=total_items):
        tender_desc = str(row[required_col])
        qty = row.get("Quantity", 0)

        # A. Embed the tender description
        query_vector = model.encode(tender_desc).tolist()

        # B. Search Milvus
        search_res = client.search(
            collection_name=COLLECTION_NAME,
            data=[query_vector],
            limit=1,  # We only want the best match
            output_fields=[
                "sku",
                "product_name",
                "category",
                "brand",
            ],  # What to retrieve
            search_params={"metric_type": "COSINE", "params": {}},
        )

        # C. Process Result
        match_data = search_res[0][0]  # Extract first result
        score = match_data["distance"]  # Cosine Similarity Score

        if score >= SIMILARITY_THRESHOLD:
            matches_found += 1
            status = "✅ Match"
            matched_product = match_data["entity"]["product_name"]
            matched_sku = match_data["entity"]["sku"]
        else:
            status = "❌ No Stock"
            matched_product = f"Low Confidence: {match_data['entity']['product_name']}"
            matched_sku = "N/A"

        # D. Append to Results
        results.append(
            {
                "Tender Item": tender_desc,
                "Qty": qty,
                "Our Status": status,
                "Matched Product": matched_product,
                "SKU": matched_sku,
                "Confidence": round(score, 3),
            }
        )

    # 4. CALCULATE SCORE & EXPORT
    output_df = pd.DataFrame(results)
    output_filename = f"processed_{file_path}"
    output_df.to_excel(output_filename, index=False)

    print("-" * 40)
    print(f"📊 CAPABILITY SCORE: {matches_found}/{total_items}")
    print(f"📄 Detailed report saved to: {output_filename}")
    print("-" * 40)

    return matches_found, total_items


# --- EXECUTION EXAMPLE ---
if __name__ == "__main__":
    # Replace with your actual BOQ filename
    # file_name = "boq.xlsx"
    file_name = (
        "boq_item_sample_file_2025-12-02-18-22-13_68a623a45b91d660c0fec368f0b51e26.csv"
    )
    analyze_boq(file_name)
