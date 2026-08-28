"""
旅游 Agent Web 界面 - Streamlit 版
运行方式：streamlit run app.py
"""

import sys
import os
import json
import time

# 把当前目录加入路径，这样可以 import travel_agent_v2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
from openai import OpenAI
import requests
from rag_knowledge import KnowledgeBase

# ========== 配置（从环境变量或 Streamlit Secrets 读取，不硬编码）==========
def get_secret(name, default=""):
    """优先从 Streamlit Secrets 读取，其次从环境变量读取"""
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name, default)

ARK_API_KEY = get_secret("ARK_API_KEY")
QWEATHER_API_KEY = get_secret("QWEATHER_API_KEY")
QWEATHER_HOST = get_secret("QWEATHER_HOST")
AMAP_API_KEY = get_secret("AMAP_API_KEY")
MODEL_ID = get_secret("ARK_MODEL_ID", "doubao-seed-2-1-pro-260628")
EMBEDDING_MODEL_ID = get_secret("ARK_EMBEDDING_MODEL_ID", "")
MEMORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "memory.json")

client = OpenAI(
    api_key=ARK_API_KEY,
    base_url="https://ark.cn-beijing.volces.com/api/v3",
)

# 初始化 RAG 知识库
kb = KnowledgeBase(client=client, embedding_model_id=EMBEDDING_MODEL_ID)

# ========== 页面设置 ==========
st.set_page_config(
    page_title="旅游助手 AI",
    page_icon="🌍",
    layout="centered",
)

# ========== 工具函数 ==========

def get_weather(location: str) -> str:
    geo_url = f"https://{QWEATHER_HOST}/geo/v2/city/lookup"
    try:
        geo_resp = requests.get(geo_url, params={
            "location": location, "key": QWEATHER_API_KEY
        }, timeout=10)
        geo_data = geo_resp.json()
    except Exception as e:
        return f"查询城市信息失败：{e}"

    if not geo_data.get("location"):
        return f"未找到城市：{location}"

    location_id = geo_data["location"][0]["id"]

    weather_url = f"https://{QWEATHER_HOST}/v7/weather/now"
    try:
        weather_resp = requests.get(weather_url, params={
            "location": location_id, "key": QWEATHER_API_KEY
        }, timeout=10)
        weather_data = weather_resp.json()
    except Exception as e:
        return f"查询天气失败：{e}"

    if weather_data.get("code") != "200":
        return f"天气查询失败，错误码：{weather_data.get('code')}"

    now = weather_data["now"]
    return json.dumps({
        "城市": location,
        "天气": now["text"],
        "温度": f"{now['temp']}°C",
        "体感温度": f"{now['feelsLike']}°C",
        "湿度": f"{now['humidity']}%",
        "风向": f"{now.get('windDir', '')} {now.get('windScale', '')}级",
    }, ensure_ascii=False)


def search_attractions(city: str, keyword: str = "景点") -> str:
    url = "https://restapi.amap.com/v3/place/text"
    params = {
        "key": AMAP_API_KEY, "keywords": keyword, "city": city,
        "citylimit": "true", "offset": 8, "page": 1, "extensions": "all",
    }
    try:
        resp = requests.get(url, params=params, timeout=10)
        data = resp.json()
    except Exception as e:
        return f"搜索景点失败：{e}"

    if data.get("status") != "1" or not data.get("pois"):
        return f"未找到{city}的相关景点"

    results = []
    for poi in data["pois"][:8]:
        results.append({
            "名称": poi.get("name", ""),
            "地址": poi.get("address", ""),
            "评分": poi.get("biz_ext", {}).get("rating", "暂无"),
            "电话": poi.get("tel", ""),
        })
    return json.dumps(results, ensure_ascii=False)


def search_hotels(city: str, keyword: str = "酒店") -> str:
    url = "https://restapi.amap.com/v3/place/text"
    params = {
        "key": AMAP_API_KEY, "keywords": keyword, "city": city,
        "citylimit": "true", "types": "100000",
        "offset": 8, "page": 1, "extensions": "all",
    }
    try:
        resp = requests.get(url, params=params, timeout=10)
        data = resp.json()
    except Exception as e:
        return f"搜索酒店失败：{e}"

    if data.get("status") != "1" or not data.get("pois"):
        return f"未找到{city}的相关酒店"

    results = []
    for poi in data["pois"][:8]:
        results.append({
            "名称": poi.get("name", ""),
            "地址": poi.get("address", ""),
            "评分": poi.get("biz_ext", {}).get("rating", "暂无"),
            "价格": poi.get("biz_ext", {}).get("cost", "暂无"),
            "电话": poi.get("tel", ""),
        })
    return json.dumps(results, ensure_ascii=False)


def search_restaurants(city: str, keyword: str = "美食") -> str:
    url = "https://restapi.amap.com/v3/place/text"
    params = {
        "key": AMAP_API_KEY, "keywords": keyword, "city": city,
        "citylimit": "true", "types": "050000",
        "offset": 8, "page": 1, "extensions": "all",
    }
    try:
        resp = requests.get(url, params=params, timeout=10)
        data = resp.json()
    except Exception as e:
        return f"搜索餐厅失败：{e}"

    if data.get("status") != "1" or not data.get("pois"):
        return f"未找到{city}的相关餐厅"

    results = []
    for poi in data["pois"][:8]:
        results.append({
            "名称": poi.get("name", ""),
            "地址": poi.get("address", ""),
            "评分": poi.get("biz_ext", {}).get("rating", "暂无"),
            "人均消费": poi.get("biz_ext", {}).get("cost", "暂无"),
            "电话": poi.get("tel", ""),
        })
    return json.dumps(results, ensure_ascii=False)


def search_knowledge(query: str) -> str:
    """从旅游知识库中检索相关攻略信息"""
    return kb.search_formatted(query)


# ========== 工具描述 ==========

tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询指定城市的实时天气，包括温度、天气状况、湿度、风力等",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {"type": "string", "description": "城市名称，如：北京、上海、杭州"}
                },
                "required": ["location"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_attractions",
            "description": "搜索指定城市的旅游景点，返回景点名称、地址、评分等信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名称，如：北京、上海"},
                    "keyword": {"type": "string", "description": "搜索关键词，如：景点、博物馆、公园（可选）"}
                },
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_hotels",
            "description": "搜索指定城市的酒店，返回酒店名称、地址、评分、价格等信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名称，如：北京、上海"},
                    "keyword": {"type": "string", "description": "搜索关键词，如：酒店、民宿、快捷酒店（可选）"}
                },
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_restaurants",
            "description": "搜索指定城市的美食餐厅，返回餐厅名称、地址、评分、人均消费等信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名称，如：北京、上海"},
                    "keyword": {"type": "string", "description": "搜索关键词，如：美食、火锅、烤鸭（可选）"}
                },
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_knowledge",
            "description": "从旅游知识库中检索旅行攻略、出行建议、目的地介绍等信息。当用户询问旅游攻略、旅行建议、最佳旅行季节、文化注意事项等知识性问题时调用此工具。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索查询词，如：北京旅游攻略、云南旅行注意事项、四季旅行推荐"}
                },
                "required": ["query"]
            }
        }
    }
]


# ========== 记忆系统 ==========

def load_memory() -> dict:
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_memory(memory: dict):
    try:
        with open(MEMORY_FILE, "w", encoding="utf-8") as f:
            json.dump(memory, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def extract_preferences(user_input: str, assistant_reply: str) -> dict:
    prompt = f"""分析以下对话，提取用户的旅行偏好。只提取用户明确说出的信息，不要猜测。

用户说了：{user_input}
助手回复了：{assistant_reply[:300]}

请用 JSON 格式返回，只包含有明确信息的字段，没有的字段不要写：
{{{{
    "budget": "预算金额或范围",
    "food_preference": "饮食偏好，如喜欢辣、清淡、素食",
    "travel_style": "旅行风格，如穷游、舒适、深度游",
    "dietary_restriction": "饮食禁忌，如不吃香菜、海鲜过敏",
    "interested_cities": "感兴趣的城市",
    "notes": "其他值得记住的偏好信息"
}}}}

只返回 JSON，不要加任何解释或 markdown 标记。"""
    try:
        response = client.chat.completions.create(
            model=MODEL_ID,
            messages=[{"role": "user", "content": prompt}],
        )
        result = response.choices[0].message.content.strip()
        if result.startswith("```"):
            result = result.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        return json.loads(result)
    except Exception:
        return {}


def update_memory(user_input: str, assistant_reply: str, memory: dict) -> dict:
    new_prefs = extract_preferences(user_input, assistant_reply)
    changed = False
    for key, value in new_prefs.items():
        if value and memory.get(key) != value:
            memory[key] = value
            changed = True
    if changed:
        save_memory(memory)
    return memory


def build_system_prompt(memory: dict) -> str:
    base_prompt = (
        "你是一个专业的旅游规划助手。你可以查询天气、搜索景点、酒店和美食，"
        "并根据查询结果为用户推荐旅行方案。"
        "当用户需要实时信息时，主动调用工具获取，不要编造信息。"
        "回答要简洁实用，有条理，用中文回复。"
        "记住用户在对话中提到的偏好，在后续推荐中考虑这些信息。"
    )
    if not memory:
        return base_prompt

    memory_text = "\n\n## 你已知的用户偏好（请据此调整推荐）：\n"
    label_map = {
        "budget": "预算",
        "food_preference": "饮食偏好",
        "travel_style": "旅行风格",
        "dietary_restriction": "饮食禁忌",
        "interested_cities": "感兴趣的城市",
        "notes": "其他备注",
    }
    for key, value in memory.items():
        label = label_map.get(key, key)
        memory_text += f"- {label}：{value}\n"

    return base_prompt + memory_text


# ========== 工具调用 ==========

def call_tool(name: str, args: dict) -> str:
    if name == "get_weather":
        return get_weather(**args)
    elif name == "search_attractions":
        return search_attractions(**args)
    elif name == "search_hotels":
        return search_hotels(**args)
    elif name == "search_restaurants":
        return search_restaurants(**args)
    elif name == "search_knowledge":
        return search_knowledge(**args)
    else:
        return f"未知工具：{name}"


# ========== Agent 推理 ==========

def agent_chat(user_input: str, messages: list, memory: dict):
    """处理一轮对话，返回最终回复和更新后的 messages"""
    messages.append({"role": "user", "content": user_input})

    with st.status("Agent 正在思考...", expanded=True) as status:
        for round_num in range(5):
            try:
                response = client.chat.completions.create(
                    model=MODEL_ID,
                    messages=messages,
                    tools=tools,
                    tool_choice="auto",
                )
            except Exception as e:
                st.error(f"调用 LLM 出错：{e}")
                return messages, memory

            msg = response.choices[0].message

            if not msg.tool_calls:
                messages.append({"role": "assistant", "content": msg.content})
                status.update(label="回答完成", state="complete", expanded=False)

                # 更新记忆
                memory = update_memory(user_input, msg.content, memory)
                return messages, memory

            messages.append(msg.model_dump())

            for tc in msg.tool_calls:
                args = json.loads(tc.function.arguments)
                st.write(f"🔧 调用工具：**{tc.function.name}**({json.dumps(args, ensure_ascii=False)})")

                result = call_tool(tc.function.name, args)
                preview = result[:100] + "..." if len(result) > 100 else result
                st.write(f"📊 工具返回：{preview}")

                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": result,
                    "name": tc.function.name,
                })

        status.update(label="达到最大轮次", state="error", expanded=False)

    return messages, memory


# ========== 主界面 ==========

def main():
    # 初始化 session state
    if "memory" not in st.session_state:
        st.session_state.memory = load_memory()

    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "system", "content": build_system_prompt(st.session_state.memory)}
        ]

    # 侧边栏
    with st.sidebar:
        st.title("🌍 旅游助手 AI")
        st.caption("你的私人旅行规划顾问")
        st.divider()

        st.subheader("💡 功能")
        st.markdown("""
        - 🌤️ **实时天气查询**
        - 🏛️ **景点搜索推荐**
        - 🏨 **酒店搜索**
        - 🍜 **美食推荐**
        - 📖 **RAG 知识库检索**
        - 🧠 **记忆用户偏好**
        """)

        st.divider()
        st.subheader("📖 知识库")
        docs = kb.list_docs()
        st.caption(f"共 {len(docs)} 篇旅游攻略文档")
        for doc in docs:
            st.markdown(f"• {doc['title']}")
        if EMBEDDING_MODEL_ID:
            st.caption("检索方式：语义向量检索 (Embedding)")
        else:
            st.caption("检索方式：关键词匹配（未配置 Embedding 模型）")

        st.divider()
        st.subheader("🧠 我的偏好")
        if st.session_state.memory:
            label_map = {
                "budget": "预算",
                "food_preference": "饮食偏好",
                "travel_style": "旅行风格",
                "dietary_restriction": "饮食禁忌",
                "interested_cities": "感兴趣的城市",
                "notes": "其他备注",
            }
            for key, value in st.session_state.memory.items():
                label = label_map.get(key, key)
                st.markdown(f"**{label}**：{value}")
        else:
            st.caption("还没有记住任何偏好")
            st.caption("试着告诉我你的预算、饮食偏好等信息")

        if st.button("🔄 清除记忆", type="secondary"):
            if os.path.exists(MEMORY_FILE):
                os.remove(MEMORY_FILE)
            st.session_state.memory = {}
            st.session_state.messages = [
                {"role": "system", "content": build_system_prompt({})}
            ]
            st.success("记忆已清除")
            st.rerun()

        st.divider()
        st.caption("基于豆包大模型 · 和风天气 · 高德地图 · RAG知识库")

    # 主聊天区
    # 显示历史消息（跳过 system 和 tool 消息）
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            with st.chat_message("user", avatar="🧑"):
                st.markdown(msg["content"])
        elif msg["role"] == "assistant":
            with st.chat_message("assistant", avatar="🌍"):
                st.markdown(msg["content"])

    # 输入框
    if prompt := st.chat_input("想去哪里玩？告诉我你的需求..."):
        # 显示用户消息
        with st.chat_message("user", avatar="🧑"):
            st.markdown(prompt)

        # Agent 回复
        with st.chat_message("assistant", avatar="🌍"):
            st.session_state.messages, st.session_state.memory = agent_chat(
                prompt, st.session_state.messages, st.session_state.memory
            )
            # 找到最后一条 assistant 消息并显示
            for msg in reversed(st.session_state.messages):
                if msg["role"] == "assistant":
                    st.markdown(msg["content"])
                    break

        st.rerun()


if __name__ == "__main__":
    main()
