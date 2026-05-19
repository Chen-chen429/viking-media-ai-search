import subprocess
import json

cmd = ["./vs", "chat", "run", "--application-id", "97081316098", "--message", "跑车"]
result = subprocess.run(cmd, capture_output=True, text=True)

content = ""
for line in result.stdout.strip().split('\n'):
    if not line.strip(): continue
    try:
        data = json.loads(line)
        if isinstance(data, str):
            data = json.loads(data)
        if "result" in data and "content" in data["result"]:
            content += data["result"]["content"]
    except Exception as e:
        print("ERROR:", e, repr(line[:50]))
print("CONTENT LENGTH:", len(content))
print("CONTENT PREVIEW:", content[:50])
