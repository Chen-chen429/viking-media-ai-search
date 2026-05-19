import os
import json
import subprocess
import time

APP_ID = os.getenv("APP_ID", "53340814938")
SEARCH_SCENE_ID = os.getenv("SEARCH_SCENE_ID", "1HuHLsDf")
REC_SCENE_FOR_YOU = os.getenv("REC_SCENE_FOR_YOU", "scene-3CbxAEIc")
REC_SCENE_RELATED = os.getenv("REC_SCENE_RELATED", "scene-zWZa9tSh")

# 测试集
TEST_QUERIES = [
    "阳光落满的房间",
    "极简风格木画架",
    "秋日落叶背景",
    "色彩丰富的水彩画",
    "带着猫的舒适沙发"
]

TEST_USERS = ["user_101", "user_102"]
TEST_PARENTS = ["746871", "239205"] # 之前搜索出的 valid item id

def run_cmd(cmd):
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Command failed: {cmd}\n{result.stderr}")
        return None
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        return result.stdout

def evaluate_search():
    results = []
    total_rerank_score = 0
    valid_queries = 0
    
    for q in TEST_QUERIES:
        cmd = f'./vs search run --application-id {APP_ID} --scene-id {SEARCH_SCENE_ID} --query "{q}" --format json'
        res = run_cmd(cmd)
        if res and "result" in res:
            items = res["result"].get("search_results", [])
            avg_score = 0
            if items:
                scores = [item.get("rerank_info", {}).get("rerank_score", 0) for item in items[:5]]
                avg_score = sum(scores) / len(scores) if scores else 0
                total_rerank_score += avg_score
                valid_queries += 1
            results.append({
                "query": q,
                "hit_count": res["result"].get("total_items", 0),
                "top5_avg_rerank": avg_score
            })
    
    overall_score = total_rerank_score / valid_queries if valid_queries else 0
    return {"overall_rerank_score": overall_score, "details": results}

def evaluate_recommend():
    results = []
    # Test for_you
    for u in TEST_USERS:
        cmd = f'./vs recommend run --application-id {APP_ID} --scene-id {REC_SCENE_FOR_YOU} --user-id "{u}" --format json'
        res = run_cmd(cmd)
        hit = len(res.get("result", {}).get("rec_results", [])) if res else 0
        results.append({"type": "for_you", "user": u, "hit_count": hit})
        
    # Test related
    for p in TEST_PARENTS:
        cmd = f'./vs recommend run --application-id {APP_ID} --scene-id {REC_SCENE_RELATED} --user-id "test_user" --parent-id "{p}" --format json'
        res = run_cmd(cmd)
        hit = len(res.get("result", {}).get("rec_results", [])) if res else 0
        results.append({"type": "related", "parent": p, "hit_count": hit})
        
    return results

print("=== 开始基准测试 (优化前) ===")
search_before = evaluate_search()
rec_before = evaluate_recommend()

print("\n[搜索基准结果]")
print(f"整体 Top-5 平均相关性得分: {search_before['overall_rerank_score']:.4f}")
for d in search_before["details"]:
    print(f"  Query: '{d['query']}' -> 召回数量: {d['hit_count']}, Top-5 均分: {d['top5_avg_rerank']:.4f}")

print("\n[推荐基准结果]")
for r in rec_before:
    if r["type"] == "for_you":
        print(f"  首页推荐 (User {r['user']}) -> 推荐数量: {r['hit_count']}")
    else:
        print(f"  相关推荐 (Parent {r['parent']}) -> 推荐数量: {r['hit_count']}")

# 将结果保存到文件，供下一步使用
with open("eval_results_before.json", "w") as f:
    json.dump({"search": search_before, "rec": rec_before}, f)

print("\n=== 基准测试完成 ===")
