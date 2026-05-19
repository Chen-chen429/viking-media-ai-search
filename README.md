# Viking AI Search - 多模态智能素材库最佳实践

本项目展示了如何使用 [Viking AI 搜索 CLI](https://www.volcengine.com/docs/84313/1495914) 快速构建一个多模态智能素材库。通过本指南，你可以实现从 0 到 1 的应用搭建，并体验自动化策略评测与调优（A/B Test）闭环。

## 🌟 核心特性
- **开箱即用**：使用 CLI 一键完成数据集创建、清洗和导入。
- **多模态搜索**：支持文本搜图、以图搜图，并结合大模型进行结果重排（Rerank）。
- **个性化推荐**：包含基于用户行为的首页推荐（For You）和素材详情页相关推荐（Related）。
- **智能对话**：内置大模型驱动的对话式搜索（Conversational Search），提供海报设计建议、配色推荐等灵感。
- **自动化评测闭环**：自带 Python 脚本，自动化跑通基准测试、评估指标，并应用优化策略。

---

## 🛠️ 快速上手指南

### 1. 环境准备
- 下载并安装对应系统的 **Viking AI 搜索 CLI** 二进制文件（例如 `vs` 或 `vs-macos-arm64`）。
- 确保已配置火山引擎的 AK/SK 环境变量：
  ```bash
  export VIKING_AK="your_ak_here"
  export VIKING_SK="your_sk_here"
  ./vs auth import-env
  ```
- 准备数据文件：将你的素材数据（如 `素材平台数据集.jsonl`）和行为数据（如 `行为数据.jsonl`）放在项目根目录。

### 2. 数据清洗与准备
由于原始数据可能存在类型不一致，先运行修复脚本标准化数据：
```bash
# 修复素材数据中的 score_final 类型
python3 fix_data.py

# 映射用户行为数据中的事件类型和 ID
python3 convert_behavior_data.py
```

### 3. 创建数据集与应用
使用 CLI 的 `item` onboarding 流程快速创建：
```bash
./vs item profile --file ./data_fixed.jsonl --pretty
./vs item plan --file ./data_fixed.jsonl --goal "Build item search"
./vs item apply --plan-dir ./.viking/item-plans/<生成的时间戳目录> --confirm-review --wait-ready
```
*提示：记下命令行输出的 `APP_ID` 和 `DATASET_ID`。*

### 4. 导入用户行为数据与配置推荐
创建一个 User Event 数据集并导入刚刚转换好的行为数据：
```bash
./vs dataset create --data @./user-event-dataset-create.json --format json
# 分批导入行为数据
./vs dataset ingest --dataset-id <USER_EVENT_DATASET_ID> --fields @./behavior-data-converted.json
```
将行为数据集绑定至你的应用：
```bash
./vs app dataset bind --application-id <APP_ID> --dataset-id <USER_EVENT_DATASET_ID>
```

### 5. 开启智能对话 (Conversational Search)
更新数据集配置，告诉大模型哪些字段用于生成回答：
```bash
./vs dataset update --id <DATASET_ID> --data @./dataset-update-chat.json
```

---

## 📊 自动化策略评测与调优 (A/B Test)

我们在 `eval_pipeline.py` 中内置了一套自动化测试流程，用于对比默认策略和优化后策略的效果。

### 步骤 1：设置环境变量
```bash
export APP_ID="你的应用ID"
export SEARCH_SCENE_ID="你的搜索场景ID"
export REC_SCENE_FOR_YOU="你的首页推荐场景ID"
export REC_SCENE_RELATED="你的相关推荐场景ID"
```

### 步骤 2：运行基准测试（优化前）
```bash
python3 eval_pipeline.py
```
你将看到当前 Top-5 搜索结果的相关性均分。

### 步骤 3：应用优化策略
编辑 `optimized-search.json`，将 `<YOUR_DATASET_ID>` 替换为你的真实 Dataset ID。然后更新场景配置：
```bash
# 更新搜索策略：调整文本/语义权重，开启高分排序优先
./vs search scene update --application-id $APP_ID --scene-id $SEARCH_SCENE_ID --config @./optimized-search.json

# 更新推荐策略：增加全局冷启动兜底
./vs recommend scene update --application-id $APP_ID --scene-id $REC_SCENE_FOR_YOU --config @./optimized-recommend.json --confirm-entry-binding
```

### 步骤 4：运行对比测试（优化后）
```bash
python3 eval_pipeline_after.py
```
终端将直观地输出优化前后的指标提升（如具象 Query 匹配精准度显著改善）。

---

## 📝 目录结构说明
- `fix_data.py` / `convert_behavior_data.py`：数据清洗与转换脚本。
- `eval_pipeline.py` / `eval_pipeline_after.py`：A/B Test 自动化评测脚本。
- `dataset-update-chat.json`：配置智能对话上下文的 Schema。
- `optimized-search.json` / `optimized-recommend.json`：调优后的搜索与推荐高级配置模板。
