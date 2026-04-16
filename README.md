# JobHunter Agent · AI 求职助手

> 纯 Python 手写 ReAct Agent,不依赖 LangChain / LangGraph 框架,完整实现 Thought-Action-Observation 循环与 function calling 工具调用。

**项目定位**:个人求职辅助工具 + Agent 底层原理验证实践

---

## 一、核心特性

### 1. 手写 ReAct Agent,完整掌握底层原理

和 LangChain 的 `create_react_agent` 不同,本项目**从零实现 ReAct 推理循环**:

- 基于 OpenAI function calling 的工具调用协议
- 最大迭代次数控制(MAX_ITERATIONS = 10),防止死循环
- 完整的 messages 状态管理(system → user → assistant → tool → assistant...)
- LLM 自主决策:是直接回答,还是调用哪个工具、什么时候停止

**为什么手写**:使用 LangChain 能快速出活,但对 Agent 内部机制(何时终止、如何拼回 tool 结果、token 成本控制)是黑盒。手写一遍能真正理解 Agent 的本质,未来调试和优化框架方案时更得心应手。

### 2. 面向真实求职场景的工具集

Agent 可调用的工具(在 `tools.py` 中定义):

- **简历-JD 匹配度分析**:对比用户简历与招聘 JD,输出匹配度评分与缺失技能
- **打招呼话术生成**:根据匹配度和 JD 要点,生成发给 HR 的首次开场白
- **面试问题准备**:基于 JD 和简历,预测可能的面试问题
- **缺失技能追踪**:将 JD 中用户没有的技能存档,作为后续学习计划

### 3. Streamlit Web 界面

基于 Streamlit 构建多功能交互界面,支持:

- 上传招聘信息截图(调用 OCR 提取文字)
- 粘贴 JD 文本
- 查看历史分析记录
- 多轮对话

### 4. 分层架构设计

```
JobHunter/
├── agent.py       # ReAct Agent 核心(手写推理循环)
├── llm.py         # LLM 封装(解耦模型,换模型只需改 base_url)
├── tools.py       # 工具定义 + function calling schema
├── prompts.py     # System prompt + 工具说明
├── ocr.py         # 招聘信息截图识别
├── tracker.py     # 历史记录与技能追踪
├── app.py         # Streamlit UI
├── config.py      # 配置
└── resume.yaml    # 示例简历数据
```

---

## 二、系统架构

```
用户输入(JD 文本 / 截图)
        ↓
    Streamlit UI (app.py)
        ↓
   ReAct Agent (agent.py)
        ↓
┌───────────────────────────┐
│  for i in range(10):      │
│    LLM 决策 → 调工具? →  │
│    执行工具 → 结果入 msg  │
│    继续循环 / 终止         │
└───────────────────────────┘
        ↓
    工具层 (tools.py)
    ├── JD 匹配度分析
    ├── 打招呼生成
    ├── 面试题准备
    └── 技能追踪
        ↓
    LLM 层 (llm.py → DeepSeek API)
        ↓
    最终回复
```

---

## 三、技术栈

| 类别       | 技术                         |
| ---------- | ---------------------------- |
| Agent 框架 | **无,纯 Python 手写**        |
| LLM        | DeepSeek API                 |
| Web 界面   | Streamlit                    |
| OCR        | 调用 OCR 服务识别招聘截图    |
| 数据格式   | YAML(简历) + JSON(历史/追踪) |

**依赖极简**:仅 4 个 Python 包

```
openai>=1.0.0
streamlit>=1.30.0
pyyaml>=6.0
python-dotenv>=1.0.0
```

---

## 四、设计思路

### 为什么选择手写 ReAct,不用 LangChain?

**原因 1:学习目的**
2026 年主流 Agent 框架(LangChain / LangGraph / AutoGen)都是对底层循环的封装。手写一遍才能理解:

- LLM 如何通过 function calling 决定调用哪个工具
- tool 返回结果如何拼回 messages 传递给下一轮 LLM
- 何时终止循环(LLM 不再返回 tool_calls)
- 如何控制 token 成本(通过 MAX_ITERATIONS 限制)

**原因 2:可控性**
自己写的代码,调试路径清晰,出错能直接定位。框架封装虽快,但出问题时排错链路长。

### 为什么分层架构?

- **解耦 LLM 层**:`llm.py` 封装了 API 调用,换模型(GLM / Qwen / OpenAI)只需改 `base_url`,不影响业务逻辑
- **解耦工具层**:`tools.py` 独立定义工具与 schema,方便扩展新工具
- **解耦 UI 层**:`app.py` 的 Streamlit 只负责渲染,业务逻辑在 agent 和 tools 里

---

## 五、快速开始

### 1. 克隆项目

```bash
git clone https://github.com/helenskuna251-ctrl/jobhunter-agent.git
cd jobhunter-agent
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置环境变量

创建 `.env` 文件:

```
DEEPSEEK_API_KEY=你的 DeepSeek API Key
```

### 4. 填写你的简历

修改 `resume.yaml`,替换为你自己的教育、技能、项目信息。

### 5. 运行

```bash
streamlit run app.py
```

浏览器会自动打开本地页面。

---

## 六、已知限制与下一步

### 当前限制

- 工具种类还少(4 个),未来可扩展更多求职相关工具(薪资调研、公司背景调研等)
- 未接入真实招聘平台 API,JD 需要手动粘贴或截图
- 历史记录是本地 JSON,未做多用户隔离

### 下一步规划

- 接入 DuckDuckGo Search 工具,Agent 可自主搜索公司背景
- 增加"多次分析对比"功能,追踪自己投递历史
- 支持导出面试准备文档(Markdown / PDF)

---

## 七、项目演进

| 阶段     | 时间       | 动作                                   |
| -------- | ---------- | -------------------------------------- |
| 构思     | 2026.03 中 | 发现求职过程中重复性高,用 Agent 自动化 |
| 核心实现 | 2026.03.31 | 手写 ReAct 循环 + 4 个工具             |
| UI 完善  | 2026.04    | Streamlit 多页面 + OCR 支持            |
| 持续使用 | 2026.04+   | 作为日常求职辅助工具                   |

---

## 八、相关项目

- [AutoRAG · 汽车售后智能问答系统](https://github.com/helenskuna251-ctrl/autorag-rag) — RAG 工程实践,完整评测体系
- [LangGraph Agent · 汽车智能客服系统](https://github.com/helenskuna251-ctrl/langgraph-agent) — 基于 LangGraph 的多 Agent 编排

---

## 作者

**helenskuna251-ctrl** · 2026 届应届生

**求职方向**:AI 应用工程师 / RAG 工程师 / LLM 应用开发(汽车行业背景优先,坐标杭州)

**背景**:主修汽车服务工程,2025.12 起自学转向 AI 应用开发,4 个月内独立完成 3 个项目(AutoRAG + LangGraph Agent + JobHunter Agent)。

> 这个项目既是面试作品,也是我日常在用的求职工具。如果您是招聘方,欢迎通过这个项目了解我对 Agent 底层机制的理解。