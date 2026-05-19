import subprocess
import json

cmd = ["./vs", "chat", "run", "--application-id", "97081316098", "--message", "跑车"]
result = subprocess.run(cmd, capture_output=True, text=True)

lines = result.stdout.strip().split('\n')
print(repr(lines[0]))
