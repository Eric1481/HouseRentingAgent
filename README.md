# 🏠 智能租房AI Agent

基于Claude大模型的全自动租房推荐系统，能够理解用户自然语言需求，智能分析房源数据，综合多维度因素输出最优推荐。

## ✨ 核心特性

- **自然语言理解**: 理解用户的口语化租房需求
- **全自动推理**: Agent自主决定何时调用数据API、何时使用大模型分析
- **多维度决策**: 综合价格、位置、优惠、设施、交通等因素评分
- **智能推荐**: 输出Top 5最优房源，附带详细推荐理由
- **可扩展架构**: 支持接入真实租房平台API

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                      HouseRentingAgent                       │
├─────────────┬─────────────┬─────────────┬───────────────────┤
│  需求分析器  │  数据源接口  │  决策引擎    │   推荐生成器      │
│ Requirement │  DataSource │  Decision   │   Recommender     │
│  Analyzer   │             │   Engine    │                   │
├─────────────┴─────────────┴─────────────┴───────────────────┤
│                     Anthropic Claude API                     │
└─────────────────────────────────────────────────────────────┘
```

### 工作流程

1. **需求解析**: 使用Claude将自然语言转换为结构化需求参数
2. **数据获取**: 调用数据源API获取候选房源
3. **综合评分**: 决策引擎多维度评估每个房源
4. **智能推荐**: 生成Top 5推荐及自然语言解释

## 🚀 快速开始

### 1. 安装依赖

```bash
# 确保已激活虚拟环境
source .venv/Scripts/activate

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置API密钥

```bash
# 方式1: 环境变量
export ANTHROPIC_API_KEY='your-api-key'

# 方式2: 复制并编辑 .env 文件
cp .env.example .env
# 编辑 .env 文件，填入你的API密钥
```

### 3. 运行程序

```bash
# 交互模式
python main.py

# 直接查询
python main.py "我想在朝阳区租一个一室一厅，预算4000左右"

# 运行示例演示
python main.py --demo
```

## 📖 使用示例

### 示例1: 基本查询

```python
from agent import search_houses, chat_houses

# 方式1: 获取结构化结果
result = search_houses("朝阳区一室一厅，预算4000，近地铁")
print(f"找到 {result.total_found} 套房源")
for house in result.recommendations:
    print(f"{house.title}: {house.match_score}分")

# 方式2: 获取格式化文本
report = chat_houses("朝阳区一室一厅，预算4000，近地铁")
print(report)
```

### 示例2: 复杂需求

```python
from agent import HouseRentingAgent

agent = HouseRentingAgent()

# 第一轮查询
result = agent.search("海淀区两室一厅，精装修，预算7000")

# 细化需求
result2 = agent.refine_search("希望离中关村软件园近一点，有优惠优先")
```

## ⚙️ 配置说明

### 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `ANTHROPIC_API_KEY` | Claude API密钥 | 必填 |
| `ANTHROPIC_MODEL` | 使用的模型 | claude-3-5-sonnet-20241022 |
| `DATA_SOURCE_TYPE` | 数据源类型 | mock |
| `WEIGHT_PRICE` | 价格权重 | 0.35 |
| `WEIGHT_LOCATION` | 位置权重 | 0.25 |
| `WEIGHT_DISCOUNT` | 优惠权重 | 0.15 |
| `WEIGHT_FACILITY` | 设施权重 | 0.15 |
| `WEIGHT_TRANSPORT` | 交通权重 | 0.10 |

### 接入真实数据源

修改 `DATA_SOURCE_TYPE=api` 并实现 `APIDataSource` 类:

```python
# data_source.py
class APIDataSource:
    def search(self, params: Dict[str, Any]) -> List[HouseListing]:
        # 实现你的API调用逻辑
        response = requests.get(
            f"{self.base_url}/search",
            params=params,
            headers={"Authorization": f"Bearer {self.api_key}"}
        )
        data = response.json()
        return [HouseListing(**item) for item in data["listings"]]
```

## 📊 决策引擎评分逻辑

决策引擎从5个维度评估房源，综合加权得出匹配度分数(0-10):

| 维度 | 权重 | 评估要点 |
|------|------|----------|
| 价格 | 35% | 预算符合度、性价比 |
| 位置 | 25% | 区域匹配、地标距离 |
| 优惠 | 15% | 优惠力度、节省金额 |
| 设施 | 15% | 周边配套、生活便利度 |
| 交通 | 10% | 地铁距离、公交线路 |

## 🛠️ 项目结构

```
HouseRentingAgent/
├── agent.py              # 主Agent模块
├── requirement_analyzer.py  # 需求分析器
├── data_source.py        # 数据源接口
├── decision_engine.py    # 决策引擎
├── recommender.py        # 推荐生成器
├── models.py             # 数据模型
├── config.py             # 配置管理
├── main.py               # 程序入口
├── requirements.txt      # 依赖列表
├── .env.example          # 环境变量示例
└── README.md             # 项目说明
```

## 🔧 开发计划

- [x] 核心架构设计
- [x] 需求分析模块
- [x] 模拟数据源
- [x] 决策引擎
- [x] 推荐生成器
- [ ] 真实数据源接入
- [ ] 房源详情页面爬取
- [ ] 历史记录与收藏功能
- [ ] Web界面

## 📄 License

MIT License
