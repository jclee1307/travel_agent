# 🌍 AI 旅游助手

基于大语言模型的智能旅游规划 Agent，支持实时天气查询、景点/酒店/美食搜索、RAG 知识库检索和用户偏好记忆。

## ✨ 核心功能

| 功能 | 技术实现 |
|------|---------|
| 🌤️ 实时天气查询 | 和风天气 API + 城市定位 |
| 🏛️ 景点搜索 | 高德地图 POI API |
| 🏨 酒店搜索 | 高德地图 POI API（按分类码过滤） |
| 🍜 美食推荐 | 高德地图 POI API |
| 📖 RAG 知识库 | 向量语义检索 + 关键词匹配降级方案 |
| 🧠 对话记忆 | 短期记忆（上下文）+ 长期记忆（JSON 持久化） |
| 💬 多轮对话 | ReAct 模式 + Function Calling |

## 🏗️ 技术架构

```
用户输入
  ↓
豆包 LLM（火山方舟）── Function Calling ──→ 工具层
  │                                         ├── 和风天气 API（天气）
  │                                         ├── 高德地图 API（景点/酒店/美食）
  │                                         └── RAG 知识库（旅游攻略）
  ↓
综合工具返回结果 → 生成旅行方案
  ↓
更新用户偏好到长期记忆
```

## 🛠️ 技术栈

- **LLM**: 火山方舟（豆包 doubao-seed-2-1-pro）
- **框架**: OpenAI SDK（兼容火山方舟 API）
- **Web 界面**: Streamlit
- **天气数据**: 和风天气 API
- **地图数据**: 高德地图 Web 服务 API
- **RAG**: 自建向量检索（余弦相似度）+ 关键词匹配降级
- **记忆系统**: JSON 持久化 + LLM 偏好提取
- **部署**: Streamlit Community Cloud

## 🚀 本地运行

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

创建 `.streamlit/secrets.toml` 文件：

```toml
ARK_API_KEY = "你的火山方舟 API Key"
QWEATHER_API_KEY = "你的和风天气 API Key"
QWEATHER_HOST = "你的和风天气专属 Host"
AMAP_API_KEY = "你的高德地图 API Key"
ARK_MODEL_ID = "你的模型接入点 ID"
```

### 3. 启动

```bash
streamlit run app.py
```

## 📁 项目结构

```
travel_agent/
├── app.py                 # Web 界面 + Agent 主逻辑
├── rag_knowledge.py       # RAG 知识库模块
├── requirements.txt       # Python 依赖
├── .gitignore
└── knowledge_embeddings.json  # 向量缓存（自动生成）
```

## 🔧 Agent 工具说明

| 工具名 | 功能 | 调用的 API |
|--------|------|------------|
| `get_weather` | 查询城市实时天气 | 和风天气 |
| `search_attractions` | 搜索景点 | 高德 POI |
| `search_hotels` | 搜索酒店 | 高德 POI（分类码 100000） |
| `search_restaurants` | 搜索餐厅 | 高德 POI（分类码 050000） |
| `search_knowledge` | 检索旅游攻略 | RAG 知识库 |

## 📝 License

MIT
