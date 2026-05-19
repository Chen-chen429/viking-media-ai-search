import json
from collections import Counter

behavior_file = '行为数据.jsonl'
media_file = '素材平台数据集.jsonl'

event_types = Counter()
behavior_item_ids = set()

with open(behavior_file, 'r', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if line:
            data = json.loads(line)
            event_types[data.get('event_type', '')] += 1
            behavior_item_ids.add(data.get('item_id', ''))

print('行为数据统计：')
print(f'  总条数: {len(behavior_item_ids)}')
print(f'  event_type 分布:')
for et, count in event_types.most_common():
    print(f'    {et}: {count}')

media_img_paths = set()
media_img_id_map = {}

with open(media_file, 'r', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if line:
            data = json.loads(line)
            img_path = data.get('img_path1', '')
            img_id = data.get('img_id', '')
            if img_path:
                media_img_paths.add(img_path)
                media_img_id_map[img_path] = img_id

print(f'\n素材数据集统计：')
print(f'  总条数: {len(media_img_paths)}')

matched = 0
unmatched = 0

for item_id in behavior_item_ids:
    if item_id in media_img_paths:
        matched += 1
    else:
        unmatched += 1

print(f'\n行为数据 item_id 匹配情况：')
print(f'  匹配成功: {matched}')
print(f'  未匹配: {unmatched}')
