"""
RAG 知识库模块
使用火山方舟 Embedding API 进行语义检索，让 Agent 能查阅旅游攻略文档。
如果未配置 Embedding 模型，自动降级为关键词匹配。
"""

import os
import json
import math

# 预置旅游知识文档
KNOWLEDGE_DOCS = [
    {
        "id": "beijing_guide",
        "title": "北京旅游攻略",
        "content": """北京是中国的首都，历史文化底蕴深厚。最佳旅游季节是秋季（9-10月），天高气爽，温度适宜。
春季（4-5月）也适合，但偶有沙尘暴。夏季炎热多雨，冬季寒冷干燥。
必去景点：故宫博物院（需提前10天预约，建议预留3-4小时，从午门进神武门出）、
天安门广场（看升旗需凌晨到达）、长城（八达岭最经典但人多，慕田峪人少景美）、
颐和园（皇家园林，建议预留半天）、天坛公园、南锣鼓巷（体验胡同文化）。
交通：地铁是最方便的出行方式，覆盖所有主要景点。建议办一张交通卡。
美食：北京烤鸭（全聚德、大董、四季民福）、炸酱面、卤煮、豆汁焦圈、涮羊肉。
注意事项：故宫周一闭馆（法定节假日除外），长城建议穿运动鞋带足水，
部分景点需要实名预约，建议提前在官方小程序上预约。"""
    },
    {
        "id": "shanghai_guide",
        "title": "上海旅游攻略",
        "content": """上海是国际化大都市，东西方文化交汇。最佳旅游季节是春秋两季（3-5月，9-11月），
气候宜人。夏季湿热，冬季阴冷但不严寒。
必去景点：外滩（夜景必看，建议傍晚去，看日落和亮灯）、
东方明珠塔（可登塔俯瞰浦江两岸）、豫园（江南古典园林，附近有城隍庙小吃）、
南京路步行街（购物）、迪士尼乐园（需提前买票，建议工作日去人少）、
武康路（网红打卡，老洋房街区）、上海博物馆（免费，需预约）。
交通：地铁网络非常发达，覆盖全市。建议下载Metro大都会App扫码乘车。
美食：小笼包（佳家汤包、麟笼）、生煎包（小杨生煎）、蟹壳黄、葱油拌面、
本帮菜（红烧肉、油爆虾）、上海粢饭团。
注意事项：迪士尼需提前购票，热门项目建议买优速通。
武康路周末人多，建议工作日去。豫园周五周六晚有夜场。"""
    },
    {
        "id": "chengdu_guide",
        "title": "成都旅游攻略",
        "content": """成都以悠闲的生活节奏和美食闻名。最佳旅游季节是春秋两季（3-6月，9-11月）。
夏季闷热，冬季阴冷少阳光。
必去景点：大熊猫繁育研究基地（建议早上8点到达，上午熊猫最活跃，门票55元）、
宽窄巷子（体验成都慢生活，免门票）、锦里古街（紧邻武侯祠）、
武侯祠（三国文化圣地）、杜甫草堂、都江堰（世界文化遗产，距市区1小时）、
青城山（道教名山，与都江堰一起玩）、人民公园（喝盖碗茶体验成都生活）。
交通：地铁覆盖主要景点，去都江堰可坐城际高铁（30分钟）。
美食：火锅（小龙坎、大龙燚、蜀大侠）、串串香（马路边边）、
担担面、龙抄手、钟水饺、甜水面、兔头、钵钵鸡、冒菜。
注意事项：熊猫基地需提前预约购票。吃辣度可以跟店家说"微辣"或"微微辣"。
成都人喝茶聊天是文化，建议在人民公园体验一下。"""
    },
    {
        "id": "xian_guide",
        "title": "西安旅游攻略",
        "content": """西安是十三朝古都，历史遗迹丰富。最佳旅游季节是春秋两季（3-5月，9-10月）。
夏季炎热，冬季干冷。
必去景点：兵马俑（世界第八大奇迹，建议请讲解员，距市区1小时车程）、
陕西历史博物馆（免费但需提前预约，馆藏极丰富，建议预留3-4小时）、
大雁塔（玄奘译经处，晚上有音乐喷泉）、西安城墙（中国现存最完整的古城墙，
建议租自行车骑行一圈，约2小时）、回民街（美食集中地）、华清宫、
碑林博物馆（书法爱好者必去）。
交通：地铁2号线连接南北主要景点，兵马俑可坐游5路公交或城际高铁。
美食：肉夹馍（樊记、子午路张记）、凉皮、羊肉泡馍（老孙家、同盛祥）、
biangbiang面、胡辣汤、甑糕、柿子饼、酸汤水饺。
注意事项：陕历博极其难约，建议提前3天在公众号预约。
兵马俑建议早上去人少。城墙骑行注意防晒。回民街注意区分主街和巷子里的老店。"""
    },
    {
        "id": "hangzhou_guide",
        "title": "杭州旅游攻略",
        "content": """杭州以西湖闻名天下，风景如画。最佳旅游季节是春季（3-5月）和秋季（9-10月），
春天可赏花，秋天桂花飘香。夏季荷花盛开但炎热，冬季断桥残雪别有韵味。
必去景点：西湖（免费，建议租自行车环湖或坐游船，断桥-白堤-苏堤-雷峰塔一线）、
灵隐寺（千年古刹，门票75元含飞来峰）、西溪湿地（城市湿地，可坐摇橹船）、
龙井村（看茶园品龙井茶）、河坊街（古街区，小吃和手工艺）、
宋城（看宋城千古情演出，需单独购票）、六和塔（观钱塘江）。
交通：地铁1号线到西湖，共享单车在景区很方便。
美食：西湖醋鱼、龙井虾仁、东坡肉、叫化鸡、片儿川、葱包桧、
知味观小笼、龙井茶。
注意事项：西湖周末人非常多，建议工作日去或早起避开人群。
灵隐寺要先买飞来峰门票再买灵隐寺门票。龙井村可以免费品茶但注意别被忽悠买高价茶。"""
    },
    {
        "id": "yunnan_guide",
        "title": "云南旅游攻略",
        "content": """云南是多民族聚居的旅游大省，自然风光和民族文化丰富。最佳旅游季节是春秋两季，
但云南四季如春，全年适合旅行。雨季在6-8月，可能影响出行。
必去景点：大理（洱海环湖、大理古城、崇圣寺三塔、喜洲古镇）、
丽江（丽江古城、玉龙雪山、束河古镇、蓝月谷）、
昆明（滇池、石林、翠湖公园、云南民族村）、
香格里拉（普达措国家公园、松赞林寺、独克宗古城）、
西双版纳（热带雨林、野象谷、傣族园）。
交通：城市间可坐高铁或飞机。大理到丽江有火车（约2小时）。
丽江到香格里拉有高铁（约1.5小时）。景区内建议包车或拼车。
美食：过桥米线、汽锅鸡、鲜花饼、野生菌火锅（雨季最佳）、
烤乳扇、破酥粑粑、纳西烤鱼、傣味烧烤。
注意事项：玉龙雪山海拔4506米，注意高原反应，建议提前买氧气瓶。
大理和丽江紫外线强，注意防晒。野生菌季节（6-9月）一定要去正规餐厅吃。
香格里拉海拔3200米，到达当天不要剧烈运动。"""
    },
    {
        "id": "travel_tips",
        "title": "旅行通用知识",
        "content": """旅行准备通用建议：
1. 证件：国内旅行带身份证，部分边境地区需要边防证。出境旅行提前办护照和签证。
2. 保险：建议每次旅行都购买旅游意外险，特别是户外活动（登山、潜水等）。
3. 打包：按天数准备衣物，带一件备用外套。手机充电宝、常用药品（感冒药、肠胃药、创可贴）。
4. 预订：热门景点提前在官方渠道预约/购票。酒店建议提前预订，旺季价格翻倍。
5. 交通：长途建议高铁或飞机，短途地铁/公交。打车建议用网约车App。
6. 安全：贵重物品随身携带，不去偏僻地方。记好当地报警电话。
7. 健康：注意饮食卫生，不喝生水。高原地区注意高反，海边注意防晒。
8. 文化：尊重当地风俗，特别是在少数民族地区和宗教场所。
9. 省钱：错峰出行（避开节假日），住青旅或民宿，景区自带水和干粮。
10. 应急：保存当地紧急联系人电话，告知家人行程，手机保持电量充足。"""
    },
    {
        "id": "season_guide",
        "title": "四季旅行目的地推荐",
        "content": """按季节推荐国内旅行目的地：
春季（3-5月）：杭州（赏花）、婺源（油菜花）、林芝（桃花）、扬州（烟花三月下扬州）、
武汉（樱花）、伊犁（杏花沟）。适合赏花、踏青。
夏季（6-8月）：青岛（海滨避暑）、大连、威海、呼伦贝尔（草原）、
九寨沟、青海湖、贵阳（避暑之都）。适合避暑、看海。
秋季（9-11月）：北京（秋高气爽）、喀纳斯（金秋）、额济纳（胡杨林）、
腾冲（银杏村）、婺源（晒秋）。适合赏秋、摄影。
冬季（12-2月）：哈尔滨（冰雪大世界）、三亚（避寒）、西双版纳（温暖）、
长白山（滑雪+温泉）、拉萨（晒太阳）。适合滑雪、避寒。
全年适合：成都、大理、昆明（四季如春）、厦门、苏州。"""
    },
]


class KnowledgeBase:
    """RAG 知识库：使用 Embedding 语义检索，无 Embedding 时降级为关键词匹配"""

    def __init__(self, client=None, embedding_model_id=""):
        self.client = client
        self.embedding_model_id = embedding_model_id
        self.docs = KNOWLEDGE_DOCS
        self.embeddings_file = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "knowledge_embeddings.json"
        )
        self.doc_embeddings = []
        self._init_embeddings()

    def _get_embedding(self, text):
        """调用 Embedding API 获取文本向量"""
        resp = self.client.embeddings.create(
            model=self.embedding_model_id,
            input=text,
        )
        return resp.data[0].embedding

    @staticmethod
    def _cosine_similarity(vec1, vec2):
        """计算两个向量的余弦相似度"""
        dot = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = math.sqrt(sum(a * a for a in vec1))
        norm2 = math.sqrt(sum(b * b for b in vec2))
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return dot / (norm1 * norm2)

    def _init_embeddings(self):
        """初始化文档向量：优先加载缓存，否则用 API 生成"""
        if not self.client or not self.embedding_model_id:
            return

        if os.path.exists(self.embeddings_file):
            try:
                with open(self.embeddings_file, "r", encoding="utf-8") as f:
                    cached = json.load(f)
                    if len(cached) == len(self.docs):
                        self.doc_embeddings = cached
                        print("[知识库] 已加载缓存的文档向量")
                        return
            except Exception:
                pass

        print("[知识库] 正在生成文档向量...")
        for doc in self.docs:
            try:
                emb = self._get_embedding(doc["content"])
                self.doc_embeddings.append(emb)
            except Exception as e:
                print(f"[知识库] 生成向量失败：{e}")
                self.doc_embeddings.append(None)

        if any(self.doc_embeddings):
            try:
                with open(self.embeddings_file, "w", encoding="utf-8") as f:
                    json.dump(self.doc_embeddings, f)
                print(f"[知识库] 文档向量已缓存到 {self.embeddings_file}")
            except Exception:
                pass

    def search(self, query, top_k=3):
        """搜索知识库，返回最相关的文档片段"""
        if self.doc_embeddings and any(self.doc_embeddings):
            return self._semantic_search(query, top_k)
        return self._keyword_search(query, top_k)

    def _semantic_search(self, query, top_k=3):
        """使用 Embedding 语义检索"""
        try:
            query_emb = self._get_embedding(query)
        except Exception:
            return self._keyword_search(query, top_k)

        scored = []
        for i, doc_emb in enumerate(self.doc_embeddings):
            if doc_emb is None:
                continue
            score = self._cosine_similarity(query_emb, doc_emb)
            scored.append((score, self.docs[i]))

        scored.sort(key=lambda x: x[0], reverse=True)
        results = []
        for score, doc in scored[:top_k]:
            if score > 0.3:
                results.append({
                    "title": doc["title"],
                    "content": doc["content"],
                    "relevance": f"{score:.2f}",
                })
        return results if results else self._keyword_search(query, top_k)

    def _keyword_search(self, query, top_k=3):
        """关键词匹配（降级方案）"""
        query_chars = set(query.lower())
        query_words = [w for w in query.lower().split() if len(w) > 1]

        scored = []
        for doc in self.docs:
            content = doc["content"].lower()
            title = doc["title"].lower()
            score = 0
            for word in query_words:
                if word in content:
                    score += 2
                if word in title:
                    score += 5
            for char in query_chars:
                if char in title:
                    score += 1
            scored.append((score, doc))

        scored.sort(key=lambda x: x[0], reverse=True)
        results = []
        for score, doc in scored[:top_k]:
            if score > 0:
                results.append({
                    "title": doc["title"],
                    "content": doc["content"],
                    "relevance": "keyword",
                })
        if not results:
            for doc in self.docs[:top_k]:
                results.append({
                    "title": doc["title"],
                    "content": doc["content"],
                    "relevance": "default",
                })
        return results

    def search_formatted(self, query, top_k=3):
        """搜索并格式化为字符串（供 Agent 工具使用）"""
        results = self.search(query, top_k)
        if not results:
            return "未找到相关知识。"

        output = []
        for r in results:
            output.append(f"【{r['title']}】(相关度:{r['relevance']})\n{r['content']}")
        return "\n\n---\n\n".join(output)

    def list_docs(self):
        """列出知识库中所有文档"""
        return [{"id": d["id"], "title": d["title"]} for d in self.docs]

    def add_doc(self, title, content):
        """添加新文档到知识库"""
        doc_id = title.lower().replace(" ", "_")
        self.docs.append({"id": doc_id, "title": title, "content": content})
        if self.client and self.embedding_model_id:
            try:
                emb = self._get_embedding(content)
                self.doc_embeddings.append(emb)
                self._save_cache()
            except Exception:
                self.doc_embeddings.append(None)
        print(f"[知识库] 已添加文档：{title}")
