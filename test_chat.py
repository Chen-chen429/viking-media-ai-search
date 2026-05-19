import subprocess
import json

cmd = ["./vs", "chat", "run", "--application-id", "97081316098", "--message", "跑车"]
result = subprocess.run(cmd, capture_output=True, text=True)

content = ""
related_items = []
for line in result.stdout.strip().split('\n'):
    if not line.strip(): continue
    try:
        data = json.loads(line)
        if "result" in data:
            if "content" in data["result"]:
                content += data["result"]["content"]
            if "payload" in data["result"] and "related_items" in data["result"]["payload"]:
                related_items.extend(data["result"]["payload"]["related_items"])
    except Exception as e:
        print(f"Error parsing line: {line[:50]}... Error: {e}")

print("CONTENT:", content)
print("RELATED:", len(related_items))
