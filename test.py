from pymilvus import connections, utility

# If on the SAME laptop: use "localhost"
# If on a DIFFERENT laptop: use the IP, e.g., "192.168.1.5"
# connections.connect("default", host="192.168.0.175", port="19530")
connections.connect("default", host="172.20.10.3", port="19530")  # phone

if utility.has_collection("glass_catalog"):
    print("✅ Milvus is ALIVE and reachable on port 19530!")
else:
    print("✅ Connected, but no collections yet (Expected).")
