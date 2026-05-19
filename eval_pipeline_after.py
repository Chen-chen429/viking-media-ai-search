import os
import json
import subprocess

APP_ID = os.getenv("APP_ID", "53340814938")
SEARCH_SCENE_ID = os.getenv("SEARCH_SCENE_ID", "1HuHLsDf")
REC_SCENE_FOR_YOU = os.getenv("REC_SCENE_FOR_YOU", "scene-3CbxAEIc")
REC_SCENE_RELATED = os.getenv("REC_SCENE_RELATED", "scene-zWZa9tSh")

TEST_QUERIES = [
    "阳光落满的房间",
    "极简风格木画架",
    "秋日落叶背景",
    "色彩丰富的水彩画",
    "带着猫的舒适沙发"
]

TEST_USERS = ["user_101", "user_102"]
TEST_PARENTS = ["746871", "239205"]

def run_cmd(cmd):
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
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
    for u in TEST_USERS:
        cmd = f'./vs recommend run --application-id {APP_ID} --scene-id {REC_SCENE_FOR_YOU} --user-id "{u}" --format json'
        res = run_cmd(cmd)
        hit = len(res.get("result", {}).get("rec_results", [])) if res else 0
        results.append({"type": "for_you", "user": u, "hit_count": hit})
        
    for p in TEST_PARENTS:
        cmd = f'./vs recommend run --application-id {APP_ID} --scene-id {REC_SCENE_RELATED} --user-id "test_user" --parent-id "{p}" --format json'
        res = run_cmd(cmd)
        hit = len(res.get("result", {}).get("rec_results", [])) if res else 0
        results.append({"type": "related", "parent": p, "hit_count": hit})
        
    return results

print("=== 开始基准测试 (优化后) ===")
search_after = evaluate_search()
rec_after = evaluate_recommend()

print("\n[搜索基准结果]")
print(f"整体 Top-5 平均相关性得分: {search_after['overall_rerank_score']:.4f}")
for d in search_after["details"]:
    print(f"  Query: '{d['query']}' -> 召回数量: {d['hit_count']}, Top-5 均分: {d['top5_avg_rerank']:.4f}")

print("\n[推荐基准结果]")
for r in rec_after:
    if r["type"] == "for_you":
        print(f"  首页推荐 (User {r['user']}) -> 推荐数量: {r['hit_count']}")
    else:
        print(f"  相关推荐 (Parent {r['parent']}) -> 推荐数量: {r['hit_count']}")

with open("eval_results_before.json", "r") as f:
    before = json.load(f)

print("\n=== 优化前后效果对比 ===")
print(f"搜索整体 Top-5 均分: {before['search']['overall_rerank_score']:.4f} -> {search_after['overall_rerank_score']:.4f}")
for b, a in zip(before["search"]["details"], search_after["details"]):
    print(f"  Query '{b['query']}': {b['top5_avg_rerank']:.4f} -> {a['top5_avg_rerank']:.4f}")

print("\n推荐冷启动覆盖 (首页无行为用户推荐数):")
for b, a in zip(before["rec"], rec_after):
    if b["type"] == "for_you":
        print(f"  User {b['user']}: {b['hit_count']} -> {a['hit_count']}")
