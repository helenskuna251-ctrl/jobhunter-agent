import json
import yaml
from llm import chat_completion
from config import RESUME_PATH
from prompts import (
    JD_MATCH_PROMPT,
    GREETING_PROMPT,
    INTERVIEW_PROMPT,
    SKILL_MAP_PROMPT,
    SKILL_GAP_PROMPT,
    COMPANY_SEARCH_PROMPT,
)


def _load_resume() -> str:
    """加载简历 YAML 并转为格式化文本"""
    with open(RESUME_PATH, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return yaml.dump(data, allow_unicode=True, default_flow_style=False)


def generate_skill_map(position: str) -> str:
    """生成目标岗位的通用技能图谱"""
    prompt = SKILL_MAP_PROMPT.format(position=position)
    result = chat_completion([{"role": "user", "content": prompt}])
    return result["message"].content


def analyze_jd_match(jd_text: str) -> str:
    """分析 JD 与简历的匹配度"""
    resume_text = _load_resume()
    prompt = JD_MATCH_PROMPT.format(jd_text=jd_text, resume_text=resume_text)
    result = chat_completion([{"role": "user", "content": prompt}])
    return result["message"].content


def generate_greeting(jd_text: str) -> str:
    """根据 JD 生成 BOSS 直聘打招呼话术"""
    resume_text = _load_resume()
    prompt = GREETING_PROMPT.format(jd_text=jd_text, resume_text=resume_text)
    result = chat_completion([{"role": "user", "content": prompt}])
    return result["message"].content


def predict_interview(jd_text: str) -> str:
    """根据 JD 预测面试题并生成参考答案"""
    resume_text = _load_resume()
    prompt = INTERVIEW_PROMPT.format(jd_text=jd_text, resume_text=resume_text)
    result = chat_completion([{"role": "user", "content": prompt}])
    return result["message"].content


def search_company(company_name: str) -> str:
    """搜索公司背景信息"""
    prompt = COMPANY_SEARCH_PROMPT.format(company_name=company_name)
    result = chat_completion([{"role": "user", "content": prompt}])
    return result["message"].content


def analyze_skill_gap(jd_text: str) -> str:
    """分析技能差距并保存未掌握技能到追踪器"""
    from tracker import SkillTracker

    resume_text = _load_resume()
    prompt = SKILL_GAP_PROMPT.format(jd_text=jd_text, resume_text=resume_text)
    result = chat_completion([{"role": "user", "content": prompt}], temperature=0.3)
    content = result["message"].content

    # 解析 JSON 结果，保存未掌握技能
    try:
        clean = content.strip()
        if "```json" in clean:
            clean = clean.split("```json")[1].split("```")[0].strip()
        elif "```" in clean:
            clean = clean.split("```")[1].split("```")[0].strip()
        data = json.loads(clean)

        # 用 LLM 提取的岗位名作为来源，提取失败则降级用 JD 前 30 字
        job_title = data.get("job_title", "") or jd_text[:30]
        # 最多入库 5 个技能，与提示词中的数量约束配套（代码层兜底）
        gap_skills = [s["name"] for s in data.get("gap_skills", [])][:5]
        if gap_skills:
            tracker = SkillTracker()
            tracker.add_skills(gap_skills, source_jd=job_title)

    except (json.JSONDecodeError, KeyError):
        pass  # JSON 解析失败不影响结果展示

    return content


# Agent 可用的工具函数映射
TOOL_FUNCTIONS = {
    "generate_skill_map": generate_skill_map,
    "analyze_jd_match": analyze_jd_match,
    "generate_greeting": generate_greeting,
    "predict_interview": predict_interview,
    "search_company": search_company,
    "analyze_skill_gap": analyze_skill_gap,
}

# OpenAI function calling 格式的工具描述
TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "generate_skill_map",
            "description": "生成目标岗位的通用技能图谱，包含核心技能、工具技能和软技能",
            "parameters": {
                "type": "object",
                "properties": {
                    "position": {
                        "type": "string",
                        "description": "目标岗位名称，如 AI应用工程师、Python开发工程师",
                    }
                },
                "required": ["position"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_jd_match",
            "description": "分析 JD 与求职者简历的匹配度，输出匹配评分和差距分析",
            "parameters": {
                "type": "object",
                "properties": {
                    "jd_text": {
                        "type": "string",
                        "description": "职位描述 JD 的完整文本",
                    }
                },
                "required": ["jd_text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_greeting",
            "description": "根据 JD 生成 3 条 BOSS 直聘打招呼话术",
            "parameters": {
                "type": "object",
                "properties": {
                    "jd_text": {
                        "type": "string",
                        "description": "职位描述 JD 的完整文本",
                    }
                },
                "required": ["jd_text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "predict_interview",
            "description": "根据 JD 预测面试题目并生成参考答案",
            "parameters": {
                "type": "object",
                "properties": {
                    "jd_text": {
                        "type": "string",
                        "description": "职位描述 JD 的完整文本",
                    }
                },
                "required": ["jd_text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_company",
            "description": "搜索并返回指定公司的背景信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "company_name": {
                        "type": "string",
                        "description": "要搜索的公司名称",
                    }
                },
                "required": ["company_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_skill_gap",
            "description": "分析 JD 要求的技能与求职者简历之间的差距，并记录未掌握技能",
            "parameters": {
                "type": "object",
                "properties": {
                    "jd_text": {
                        "type": "string",
                        "description": "职位描述 JD 的完整文本",
                    }
                },
                "required": ["jd_text"],
            },
        },
    },
]
