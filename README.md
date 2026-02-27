# 🏠 智能租房AI Agent V2

基于Claude大模型的全自动租房推荐系统，V2版本新增ReAct思考模式、长短期记忆系统、工具模块和任务规划能力。

## ✨ V2新特性

1. **ReAct模式** - 思考(Thought) → 行动(Action) → 观察(Observation) 循环
2. **长短期记忆** - 记住用户偏好、历史查询、收藏房源
3. **工具系统** - Function Call风格的工具调用
4. **任务规划** - 自动拆解复杂查询为可执行任务

## 版本对比

| 特性 | V1 | V2 |
|------|-----|-----|
| 推理模式 | 线性流程 | ReAct循环 |
| 记忆 | 无 | 长短期记忆 |
| 工具调用 | 硬编码 | Function Call风格 |
| 任务规划 | 固定步骤 | 动态拆解 |
| 可扩展性 | 一般 | 高 |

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

#### V1 模式 (线性流程)
```bash
# 交互模式
python main.py

# 直接查询
python main.py "我想在朝阳区租一个一室一厅，预算4000左右"
```

#### V2 模式 (ReAct + 记忆系统)
```bash
# 交互模式 (推荐)
python main.py --v2

# 直接查询
python main.py --v2 "我想在朝阳区租一个一室一厅，预算4000左右"

# 运行功能测试
python main.py --test
```

#### 其他命令
```bash
# 运行示例演示
python main.py --demo

# 显示帮助
python main.py --help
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

### 示例2: Agent V2 使用

```python
from agent_v2 import HouseRentingAgentV2

# 创建V2 Agent (带记忆功能)
agent = HouseRentingAgentV2(user_id="user123")

# 第一次查询
result = agent.search("海淀区两室一厅，预算7000")
print(f"找到 {result.total_found} 套房源")

# 查看用户画像（Agent记住了你的偏好）
profile = agent.get_user_profile()
print(f"偏好区域: {profile.preferred_districts}")

# 记录反馈
agent.record_feedback("house_123", "like")  # 喜欢
agent.record_feedback("house_456", "skip")  # 不喜欢

# 第二次查询会自动考虑历史偏好
result2 = agent.search("两室一厅，近地铁")  # 自动使用海淀区
```

### 示例3: ReAct模式详细跟踪

```python
from react_agent import ReActAgent

agent = ReActAgent(user_id="user456")

# 运行ReAct循环（会打印思考过程）
result = agent.run("朝阳区一室一厅，预算4000", verbose=True)

print(f"执行了 {result['steps']} 步")
print("思考历史:")
for thought in result['thought_history']:
    print(f"  - {thought['thought']}")
```

### 示例4: 直接使用工具

```python
from tools import get_tool_registry

registry = get_tool_registry()

# 搜索房源
result = registry.execute("search_houses", {
    "location": "朝阳区",
    "max_price": 5000,
    "room_type": "1bedroom"
})
print(f"找到 {result['result']['count']} 套房源")

# 价格分析
result = registry.execute("analyze_price", {
    "house_id": "test123",
    "house_price": 4500,
    "area": 60,
    "district": "朝阳区"
})
print(f"价格评估: {result['result']['assessment']}")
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
├── agent.py                 # V1 主Agent模块
├── agent_v2.py              # V2 主Agent模块 (ReAct)
├── memory.py                # 记忆系统 (长短期记忆)
├── tools.py                 # 工具模块 (Function Call)
├── planner.py               # 任务规划模块
├── react_agent.py           # ReAct循环实现
├── requirement_analyzer.py  # 需求分析器
├── data_source.py           # 数据源接口
├── decision_engine.py       # 决策引擎
├── recommender.py           # 推荐生成器
├── models.py                # 数据模型
├── config.py                # 配置管理
├── main.py                  # 程序入口
├── test_v2.py               # V2功能测试
├── architecture_v2.md       # V2架构设计文档
├── requirements.txt         # 依赖列表
├── .env.example             # 环境变量示例
└── README.md                # 项目说明
```

## 🔧 开发计划

### V1 已完成
- [x] 核心架构设计
- [x] 需求分析模块
- [x] 模拟数据源
- [x] 决策引擎
- [x] 推荐生成器

### V2 已完成
- [x] 长短期记忆系统
- [x] 工具模块 (Function Call)
- [x] 任务规划模块
- [x] ReAct思考循环
- [x] Agent V2整合

### 待开发
- [ ] 真实数据源接入
- [ ] 房源详情页面爬取
- [ ] Web界面 (Gradio/Streamlit)
- [ ] 多Agent协作

## 📄 License

MIT License
