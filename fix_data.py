import json

with open('./data.jsonl', 'r', encoding='utf-8') as f_in, \
     open('./data_fixed.jsonl', 'w', encoding='utf-8') as f_out:
    for line in f_in:
        line = line.strip()
        if not line:
            continue
        record = json.loads(line)
        # 确保 score_final 是浮点数
        if 'score_final' in record:
            record['score_final'] = float(record['score_final'])
        f_out.write(json.dumps(record, ensure_ascii=False) + '\n')

print("数据修复完成！")
