import json

behavior_file = '行为数据.jsonl'
media_file = '素材平台数据集.jsonl'
output_file = 'behavior-data-converted.json'

event_type_mapping = {
    'Product View (Impression)': '曝光',
    'Product Click': '点击',
    'Like Product': '点赞',
    'Add to Cart': '加购',
    'Add to Wishlist': '收藏',
    'Share Product': '分享',
    'Initiate Checkout': '访问',
    'Complete Purchase': '购买',
    'Follow Brand': '访问'
}

media_img_id_map = {}
with open(media_file, 'r', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if line:
            data = json.loads(line)
            img_path = data.get('img_path1', '')
            img_id = data.get('img_id', '')
            if img_path and img_id:
                media_img_id_map[img_path] = str(img_id)

converted_items = []
with open(behavior_file, 'r', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if line:
            data = json.loads(line)
            item_id_url = data.get('item_id', '')
            event_type = data.get('event_type', '')
            
            mapped_event_type = event_type_mapping.get(event_type, '访问')
            mapped_item_id = media_img_id_map.get(item_id_url, item_id_url)
            
            converted_item = {
                'user_id': data.get('user_id', ''),
                'item_id': mapped_item_id,
                'event_type': mapped_event_type,
                'event_timestamp': data.get('event_timestamp', 0),
                'event_scene': data.get('event_scene', '')
            }
            converted_items.append(converted_item)

with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(converted_items, f, ensure_ascii=False)

print(f'转换完成！共 {len(converted_items)} 条数据')
print(f'输出文件: {output_file}')

event_type_counts = {}
for item in converted_items:
    et = item['event_type']
    event_type_counts[et] = event_type_counts.get(et, 0) + 1

print(f'\n转换后的 event_type 分布：')
for et, count in sorted(event_type_counts.items()):
    print(f'  {et}: {count}')
