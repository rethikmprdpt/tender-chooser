# import os
# import time

# import google.generativeai as genai
# import pandas as pd
# import streamlit as st
# from dotenv import load_dotenv
# from pymilvus import MilvusClient

# # Load environment variables
# load_dotenv()

# # --- CONFIGURATION FROM ENV ---
# BOQ_DIR = os.getenv("BOQ_DIR", "boq")
# MILVUS_URI = os.getenv("MILVUS_URI", "http://localhost:19530")
# DB_NAME = os.getenv("MILVUS_DB_NAME", "default")
# COLLECTION_NAME = os.getenv("MILVUS_COLLECTION_NAME")
# GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
# EMBEDDING_MODEL = os.getenv("GEMINI_MODEL", "models/text-embedding-004")
# SIMILARITY_THRESHOLD = 0.80

# # --- PAGE SETUP ---
# st.set_page_config(page_title="Saint-Gobain Tender Matcher", layout="wide")


# # --- RESOURCES ---
# @st.cache_resource
# def setup_resources():
#     print("⏳ Connecting to Services...")

#     # 1. Setup Gemini
#     if not GOOGLE_API_KEY:
#         st.error("❌ Google API Key is missing. Please set it in .env file.")
#         return None
#     genai.configure(api_key=GOOGLE_API_KEY)

#     # 2. Connect to Milvus
#     try:
#         client = MilvusClient(uri=MILVUS_URI, token="", db_name=DB_NAME)
#         # Verify we are in the right DB
#         client.using_database(DB_NAME)

#         if not client.has_collection(COLLECTION_NAME):
#             st.error(f"❌ Collection '{COLLECTION_NAME}' not found inside '{DB_NAME}'.")
#             return None

#         client.load_collection(COLLECTION_NAME)
#         return client
#     except Exception as e:
#         st.error(f"❌ Connection Error: {e}")
#         return None


# client = setup_resources()


# # Helper for Gemini Embedding
# def get_gemini_embedding(text):
#     try:
#         result = genai.embed_content(
#             model=EMBEDDING_MODEL,
#             content=text,
#             task_type="semantic_similarity",
#         )
#         return result["embedding"]
#     except Exception as e:
#         st.error(f"Embedding Error: {e}")
#         return None


# # --- SIDEBAR ---
# st.sidebar.image(
#     "https://upload.wikimedia.org/wikipedia/en/thumb/5/52/Saint-Gobain_logo.svg/1200px-Saint-Gobain_logo.svg.png",
#     width=200,
# )
# st.sidebar.header("📁 Tender Selection")

# # Ensure dir exists
# if not os.path.exists(BOQ_DIR):
#     os.makedirs(BOQ_DIR)

# # Accept Excel and CSV
# boq_files = [
#     f for f in os.listdir(BOQ_DIR) if f.lower().endswith((".xlsx", ".xls", ".csv"))
# ]
# selected_file = st.sidebar.selectbox("Select BOQ File", boq_files)

# # --- MAIN UI ---
# st.title("🔍 Intelligent Tender Matcher (Gemini Powered)")
# st.markdown("Analysing tenders against **Saint-Gobain Product Catalog**.")

# if st.sidebar.button("Analyze Tender") and selected_file and client:
#     file_path = os.path.join(BOQ_DIR, selected_file)

#     # Smart File Reading
#     try:
#         if selected_file.lower().endswith(".csv"):
#             try:
#                 df = pd.read_csv(file_path, encoding="utf-8")
#             except UnicodeDecodeError:
#                 df = pd.read_csv(file_path, encoding="cp1252")
#         else:
#             df = pd.read_excel(file_path)

#         # Clean headers
#         df.columns = df.columns.str.strip()

#         # Find description column intelligently
#         desc_col = next(
#             (
#                 col
#                 for col in df.columns
#                 if "description" in col.lower()
#                 or "particulars" in col.lower()
#                 or "item" in col.lower()
#             ),
#             None,
#         )

#         if not desc_col:
#             st.error(
#                 f"Could not find a 'Description' column. Found: {list(df.columns)}"
#             )
#             st.stop()

#     except Exception as e:
#         st.error(f"Error reading file: {e}")
#         st.stop()

#     # Layout for Progress
#     progress_bar = st.progress(0)
#     status_text = st.empty()

#     results = []
#     matches_found = 0
#     total_items = len(df)

#     # SEARCH LOOP
#     # for index, row in df.iterrows():
#     #     # Update UI
#     #     progress = (index + 1) / total_items
#     #     progress_bar.progress(progress)
#     #     status_text.text(f"Scanning item {index + 1}/{total_items}...")

#     #     tender_desc = str(row[desc_col])
#     #     qty = row.get("Quantity", 0) if "Quantity" in df.columns else "N/A"

#     #     # 1. Get Embedding
#     #     query_vector = get_gemini_embedding(tender_desc)

#     #     if query_vector:
#     #         # 2. Search Milvus
#     #         search_res = client.search(
#     #             collection_name=COLLECTION_NAME,
#     #             data=[query_vector],
#     #             limit=1,
#     #             output_fields=["sku", "product_name", "category", "brand", "thickness"],
#     #             search_params={"metric_type": "COSINE", "params": {}},
#     #         )

#     #         if search_res and search_res[0]:
#     #             match_data = search_res[0][0]
#     #             score = match_data["distance"]
#     #             entity = match_data["entity"]

#     #             # --- CHANGED LOGIC HERE ---
#     #             # We fetch details regardless of score
#     #             matched_product = entity.get("product_name", "Unknown")
#     #             brand = entity.get("brand", "-")
#     #             sku = entity.get("sku", "-")

#     #             # 3. Determine Match Status
#     #             if score >= SIMILARITY_THRESHOLD:
#     #                 matches_found += 1
#     #                 status = "✅ Match"
#     #             else:
#     #                 status = "❌ No Stock"  # Kept purely for status filtering
#     #         else:
#     #             status = "❌ Error"
#     #             matched_product = "Search Failed"
#     #             score = 0
#     #             brand = "-"
#     #             sku = "-"
#     #     else:
#     #         status = "⚠️ API Error"
#     #         matched_product = "Embedding Failed"
#     #         score = 0
#     #         brand = "-"
#     #         sku = "-"

#     #     results.append(
#     #         {
#     #             "Tender Item": tender_desc,
#     #             "Qty": qty,
#     #             "Status": status,
#     #             "Matched Product": matched_product,
#     #             "Brand": brand,
#     #             "SKU": sku,
#     #             "Confidence": round(score, 3),
#     #         }
#     #     )

#     #     time.sleep(0.1)

#     # SEARCH LOOP
#     for index, row in df.iterrows():
#         # Update UI
#         progress = (index + 1) / total_items
#         progress_bar.progress(progress)
#         status_text.text(f"Scanning item {index + 1}/{total_items}...")

#         tender_desc = str(row[desc_col])
#         qty = row.get("Quantity", 0) if "Quantity" in df.columns else "N/A"

#         # 1. Get Embedding
#         query_vector = get_gemini_embedding(tender_desc)

#         if query_vector:
#             # 2. Search Milvus
#             search_res = client.search(
#                 collection_name=COLLECTION_NAME,
#                 data=[query_vector],
#                 limit=1,
#                 # Fetch full_text to check for keyword overlap
#                 output_fields=[
#                     "sku",
#                     "product_name",
#                     "category",
#                     "brand",
#                     "thickness",
#                     "full_text",
#                 ],
#                 search_params={"metric_type": "COSINE", "params": {}},
#             )

#             if search_res and search_res[0]:
#                 match_data = search_res[0][0]
#                 vector_score = match_data["distance"]
#                 entity = match_data["entity"]

#                 matched_product = entity.get("product_name", "Unknown")
#                 full_text_catalog = entity.get("full_text", "").lower()

#                 # --- HYBRID SCORING LOGIC ---
#                 # Calculate Keyword Overlap
#                 tender_words = set(tender_desc.lower().split())
#                 # Filter out small stop words like 'of', 'the', 'mm', 'cm' to avoid fake matches
#                 stop_words = {
#                     "of",
#                     "the",
#                     "and",
#                     "for",
#                     "with",
#                     "x",
#                     "-",
#                     "mm",
#                     "cm",
#                     "m",
#                 }
#                 meaningful_words = {
#                     w for w in tender_words if w not in stop_words and len(w) > 1
#                 }

#                 if meaningful_words:
#                     overlap_count = sum(
#                         1 for word in meaningful_words if word in full_text_catalog
#                     )
#                     keyword_score = overlap_count / len(meaningful_words)
#                 else:
#                     keyword_score = 0

#                 # Final Confidence = Weighted Average
#                 # If vector is decent (>0.4), allow keywords to boost it significantly
#                 if vector_score > 0.4:
#                     final_confidence = (vector_score * 0.4) + (keyword_score * 0.6)
#                     # Cap at 0.99
#                     final_confidence = min(final_confidence, 0.99)
#                 else:
#                     # If vector says it's irrelevant, trust the vector
#                     final_confidence = vector_score

#                 # 3. Determine Status
#                 if final_confidence >= SIMILARITY_THRESHOLD:
#                     matches_found += 1
#                     status = "✅ Match"
#                 else:
#                     status = "❌ No Stock"

#                 brand = entity.get("brand", "-")
#                 sku = entity.get("sku", "-")

#             else:
#                 status = "❌ Error"
#                 matched_product = "Search Failed"
#                 final_confidence = 0
#                 brand = "-"
#                 sku = "-"
#         else:
#             status = "⚠️ API Error"
#             matched_product = "Embedding Failed"
#             final_confidence = 0
#             brand = "-"
#             sku = "-"

#         results.append(
#             {
#                 "Tender Item": tender_desc,
#                 "Qty": qty,
#                 "Status": status,
#                 "Matched Product": matched_product,
#                 "Brand": brand,
#                 "SKU": sku,
#                 "Confidence": round(final_confidence, 3),  # Display the Hybrid Score
#             }
#         )

#         time.sleep(0.1)
#     # FINAL REPORT
#     progress_bar.empty()
#     status_text.empty()

#     results_df = pd.DataFrame(results)

#     # Metrics
#     col1, col2, col3 = st.columns(3)
#     match_percentage = round((matches_found / total_items) * 100, 1)

#     col1.metric("Total Line Items", total_items)
#     col2.metric("Relevant Matches", matches_found)
#     col3.metric("Bid Capability", f"{match_percentage}%")

#     # --- UPDATED DARK MODE STYLING ---
#     def highlight_match(row):
#         # Using RGBA for transparency allows the dark theme to show through
#         if "Match" in row["Status"]:
#             return [
#                 "background-color: rgba(34, 139, 34, 0.2); color: #90ee90" for _ in row
#             ]  # Green
#         elif "No Stock" in row["Status"]:
#             return [
#                 "background-color: rgba(139, 0, 0, 0.2); color: #ffcccb" for _ in row
#             ]  # Red
#         else:
#             return ["" for _ in row]

#     st.subheader("Line Item Analysis")
#     st.dataframe(
#         results_df.style.apply(highlight_match, axis=1),
#         use_container_width=True,
#         height=600,
#     )

#     # Download
#     csv = results_df.to_csv(index=False).encode("utf-8")
#     st.download_button(
#         label="📥 Download Match Report",
#         data=csv,
#         file_name=f"analysis_{selected_file.replace('.xlsx', '').replace('.csv', '')}.csv",
#         mime="text/csv",
#     )

# elif not selected_file:
#     st.info(
#         "👈 Please put your BOQ Excel (.xlsx) or CSV (.csv) files in the 'boq' folder."
#     )


import os
import time

import google.generativeai as genai
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from pymilvus import MilvusClient

# Load environment variables
load_dotenv()

# --- CONFIGURATION ---
BOQ_DIR = os.getenv("BOQ_DIR", "boq")
MILVUS_URI = os.getenv("MILVUS_URI", "http://localhost:19530")
DB_NAME = os.getenv("MILVUS_DB_NAME", "default")
COLLECTION_NAME = os.getenv("MILVUS_COLLECTION_NAME")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
EMBEDDING_MODEL = os.getenv("GEMINI_MODEL", "models/text-embedding-004")
SIMILARITY_THRESHOLD = 0.45

st.set_page_config(page_title="Saint-Gobain Tender Matcher", layout="wide")


# --- RESOURCES ---
@st.cache_resource
def setup_resources():
    if not GOOGLE_API_KEY:
        st.error("❌ Google API Key is missing.")
        return None
    genai.configure(api_key=GOOGLE_API_KEY)

    try:
        client = MilvusClient(uri=MILVUS_URI, token="", db_name=DB_NAME)
        client.using_database(DB_NAME)
        if not client.has_collection(COLLECTION_NAME):
            st.error(f"❌ Collection '{COLLECTION_NAME}' not found.")
            return None
        client.load_collection(COLLECTION_NAME)
        return client
    except Exception as e:
        st.error(f"❌ Connection Error: {e}")
        return None


client = setup_resources()


def get_gemini_embedding(text):
    try:
        result = genai.embed_content(
            model=EMBEDDING_MODEL, content=text, task_type="retrieval_query"
        )
        return result["embedding"]
    except Exception as e:
        return None


# --- SIDEBAR ---
st.sidebar.header("📁 Step 1: Select File")
if not os.path.exists(BOQ_DIR):
    os.makedirs(BOQ_DIR)

# Force refresh of file list every time
boq_files = sorted(
    [f for f in os.listdir(BOQ_DIR) if f.lower().endswith((".xlsx", ".xls", ".csv"))]
)
selected_file = st.sidebar.selectbox("Available BOQs", boq_files)

# --- MAIN UI ---
st.title("🔍 Tender Matcher (Debug Mode)")

if selected_file:
    file_path = os.path.join(BOQ_DIR, selected_file)

    # 1. LOAD DATAFRAME
    try:
        if selected_file.lower().endswith(".csv"):
            try:
                df = pd.read_csv(file_path, encoding="utf-8")
            except UnicodeDecodeError:
                df = pd.read_csv(file_path, encoding="cp1252")
        else:
            df = pd.read_excel(file_path)

        df.columns = df.columns.str.strip()

    except Exception as e:
        st.error(f"Error reading file: {e}")
        st.stop()

    # --- DEBUG PREVIEW (This checks if the file content is actually updating) ---
    st.subheader(f"📄 Previewing: {selected_file}")
    st.text("Check below: Does this look like the correct file content?")
    st.dataframe(df.head(3), use_container_width=True)
    # ---------------------------------------------------------------------------

    # 2. COLUMN MAPPING
    col1, col2 = st.columns(2)
    with col1:
        default_idx = 0
        for i, col in enumerate(df.columns):
            if (
                "description" in col.lower()
                or "item" in col.lower()
                or "particulars" in col.lower()
            ):
                default_idx = i
                break
        desc_col = st.selectbox(
            "Select Description Column", df.columns, index=default_idx
        )

    with col2:
        qty_idx = 0
        for i, col in enumerate(df.columns):
            if "qty" in col.lower() or "quantity" in col.lower():
                qty_idx = i
                break
        qty_col = st.selectbox("Select Quantity Column", df.columns, index=qty_idx)

    st.divider()

    # 3. ANALYZE BUTTON
    # Using a unique key for the button ensures state doesn't get mixed up
    if st.button(f"Analyze '{selected_file}'", key=f"btn_{selected_file}") and client:
        results = []
        matches_found = 0
        total_items = len(df)

        progress_bar = st.progress(0)
        status_text = st.empty()

        for index, row in df.iterrows():
            progress = (index + 1) / total_items
            progress_bar.progress(progress)
            status_text.text(f"Processing row {index + 1}...")

            # Explicit conversion to string to avoid object type issues
            tender_desc = str(row[desc_col])
            qty = row[qty_col] if qty_col in df.columns else "N/A"

            if tender_desc.lower() == "nan" or tender_desc.strip() == "":
                continue

            query_vector = get_gemini_embedding(tender_desc)

            if query_vector:
                search_res = client.search(
                    collection_name=COLLECTION_NAME,
                    data=[query_vector],
                    limit=1,
                    output_fields=["sku", "product_name", "brand"],
                    search_params={"metric_type": "COSINE", "params": {}},
                )

                if search_res and search_res[0]:
                    match_data = search_res[0][0]
                    raw_score = match_data["distance"]
                    entity = match_data["entity"]

                    matched_product = entity.get("product_name", "Unknown")
                    brand = entity.get("brand", "-")
                    sku = entity.get("sku", "-")

                    if raw_score >= SIMILARITY_THRESHOLD:
                        matches_found += 1
                        status = "✅ Match"
                    else:
                        status = "❌ No Stock"
                else:
                    status = "❌ Error"
                    matched_product = "No DB Result"
                    raw_score = 0
                    brand = "-"
                    sku = "-"
            else:
                status = "⚠️ API Error"
                matched_product = "Embedding Failed"
                raw_score = 0
                brand = "-"
                sku = "-"

            results.append(
                {
                    "Your Requirement": tender_desc,
                    "Our Best Match": matched_product,
                    "Score": round(raw_score, 4),
                    "Status": status,
                    "Qty": qty,
                    "SKU": sku,
                }
            )

            time.sleep(0.05)

        progress_bar.empty()
        status_text.empty()

        results_df = pd.DataFrame(results)

        m1, m2, m3 = st.columns(3)
        m1.metric("Items Scanned", total_items)
        m2.metric("Relevant Matches", matches_found)
        m3.metric("Match Rate", f"{round((matches_found / total_items) * 100, 1)}%")

        def highlight_match(row):
            if "Match" in row["Status"]:
                return ["background-color: rgba(34, 139, 34, 0.2)" for _ in row]
            elif "No Stock" in row["Status"]:
                return ["background-color: rgba(139, 0, 0, 0.2)" for _ in row]
            else:
                return ["" for _ in row]

        st.dataframe(
            results_df.style.apply(highlight_match, axis=1),
            use_container_width=True,
            height=600,
        )
