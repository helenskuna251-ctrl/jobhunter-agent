"""
tracker.py — 技能追踪与历史记录模块

作用：
    1. SkillTracker：管理用户的技能差距数据（增删改查 + 智能去重）
       每次分析 JD 后，未掌握的技能会自动记录在这里，持久化到 JSON 文件。
    2. HistoryManager：保存每次"一键全分析"的结果，
       关闭浏览器后再打开，上次的分析结果还能看到。

知识点：
    1. JSON 持久化：用 json.dump/load 将 Python 数据结构存为 JSON 文件。
       比数据库简单得多，适合小规模数据（几十到几百条记录）。
    2. 智能去重：_normalize() 函数将技能名称标准化后比较，
       "Python编程"和"Python"会被识别为同一技能，避免重复记录。
    3. 正则表达式：re.sub() 用于去掉括号中的内容，如"RAG（检索增强生成）"→"RAG"
    4. 类的设计：__init__ 中加载数据，每次修改后调 _save() 写回文件，
       保证内存数据和文件数据始终一致。
"""

import json
import os
import re
from datetime import datetime
from config import DATA_DIR

# 两个 JSON 文件的路径
TRACKER_PATH = os.path.join(DATA_DIR, "skill_tracker.json")
HISTORY_PATH = os.path.join(DATA_DIR, "history.json")


def _normalize(name: str) -> str:
    """
    技能名称标准化，用于去重比较。

    处理逻辑：
    1. 转小写："Python" → "python"
    2. 去括号："RAG（检索增强生成）" → "rag"
    3. 去冗余后缀："Python编程" → "python"、"Java开发" → "java"

    这样 "Python编程"、"Python开发"、"python" 都会被识别为同一技能。
    """
    s = name.strip().lower()
    # 正则表达式：匹配中英文括号及其内容，替换为空
    # [（(] 匹配左括号，.+? 匹配括号内内容（非贪婪），[）)] 匹配右括号
    s = re.sub(r"[（(].+?[）)]", "", s).strip()
    # 去掉常见的中文冗余后缀
    s = s.replace("编程", "").replace("开发", "").replace("语言", "")
    s = s.replace("框架", "").replace("技术", "").replace("工具", "")
    return s.strip()


class SkillTracker:
    """
    技能追踪管理器。

    数据结构（skill_tracker.json）：
    [
      {
        "name": "Docker",           # 技能名称
        "status": "未掌握",          # 状态：未掌握 / 学习中 / 已掌握
        "source": ["某某公司AI工程师..."],  # 来源（从哪些 JD 发现的）
        "added_at": "2024-01-01T...",      # 首次添加时间
        "updated_at": "2024-01-01T..."     # 最后更新时间
      }
    ]
    """

    def __init__(self):
        self.path = TRACKER_PATH
        self.skills = self._load()  # 启动时从文件加载数据到内存

    def _load(self) -> list[dict]:
        """从 JSON 文件加载技能列表"""
        if not os.path.exists(self.path):
            return []  # 文件不存在则返回空列表
        with open(self.path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save(self):
        """将内存中的数据保存到 JSON 文件"""
        os.makedirs(os.path.dirname(self.path), exist_ok=True)  # 确保 data/ 目录存在
        with open(self.path, "w", encoding="utf-8") as f:
            # ensure_ascii=False：让中文直接显示而不是转义为 \uXXXX
            # indent=2：格式化输出，方便人工查看文件
            json.dump(self.skills, f, ensure_ascii=False, indent=2)

    def _find_existing(self, name: str) -> dict | None:
        """
        通过标准化名称查找已有技能。

        例如：传入"Python编程"，会找到已存在的"Python"记录并返回。
        找不到则返回 None。
        """
        target = _normalize(name)
        for s in self.skills:
            if _normalize(s["name"]) == target:
                return s
        return None

    def add_skills(self, skill_names: list[str], source_jd: str = ""):
        """
        批量添加技能，智能去重。

        逻辑：
        - 新技能 → 添加到列表，状态默认"未掌握"
        - 已存在的技能 → 只追加来源（记录哪些 JD 也要求了这个技能）
        """
        now = datetime.now().isoformat()
        for name in skill_names:
            name = name.strip()
            if not name:
                continue

            existing = self._find_existing(name)
            if existing:
                # 已存在 → 只追加来源，不重复添加
                if source_jd and source_jd not in existing["source"]:
                    existing["source"].append(source_jd)
                    existing["updated_at"] = now
            else:
                # 新技能 → 创建记录
                self.skills.append({
                    "name": name,
                    "status": "未掌握",
                    "source": [source_jd] if source_jd else [],
                    "added_at": now,
                    "updated_at": now,
                })
        self._save()  # 写回文件

    def update_status(self, skill_name: str, status: str):
        """更新技能状态：未掌握 → 学习中 → 已掌握"""
        now = datetime.now().isoformat()
        for s in self.skills:
            if s["name"] == skill_name:
                s["status"] = status
                s["updated_at"] = now
                self._save()
                return True
        return False

    def get_all(self) -> list[dict]:
        """返回全部技能列表"""
        return self.skills

    def get_gap_skills(self) -> list[dict]:
        """只返回未掌握的技能"""
        return [s for s in self.skills if s["status"] == "未掌握"]

    def get_stats(self) -> dict:
        """返回统计数据，用于 UI 展示统计卡片"""
        total = len(self.skills)
        mastered = sum(1 for s in self.skills if s["status"] == "已掌握")
        learning = sum(1 for s in self.skills if s["status"] == "学习中")
        gap = sum(1 for s in self.skills if s["status"] == "未掌握")
        return {"total": total, "mastered": mastered, "learning": learning, "gap": gap}

    def delete_skill(self, skill_name: str) -> bool:
        """删除一个技能"""
        before = len(self.skills)
        self.skills = [s for s in self.skills if s["name"] != skill_name]
        if len(self.skills) < before:
            self._save()
            return True
        return False

    def clear_all(self):
        """清空所有技能记录"""
        self.skills = []
        self._save()


class HistoryManager:
    """
    分析结果历史记录管理器。

    解决的问题：关闭浏览器后，之前的匹配分析、话术、面试题等结果全丢了。
    现在每次"一键全分析"完成后自动保存，下次打开页面自动恢复上次的结果。

    数据结构（history.json）：
    [
      {
        "jd_summary": "JD 前 100 字...",
        "results": {"match": "...", "greeting": "...", ...},
        "created_at": "2024-01-01T..."
      }
    ]
    """

    def __init__(self):
        self.path = HISTORY_PATH
        self.history = self._load()

    def _load(self) -> list[dict]:
        if not os.path.exists(self.path):
            return []
        with open(self.path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.history, f, ensure_ascii=False, indent=2)

    def save_record(self, jd_text: str, results: dict):
        """保存一次分析结果"""
        self.history.append({
            "jd_summary": jd_text[:100],  # 只存 JD 前 100 字作为标识
            "results": results,
            "created_at": datetime.now().isoformat(),
        })
        # 只保留最近 20 条，防止文件无限增长
        if len(self.history) > 20:
            self.history = self.history[-20:]
        self._save()

    def get_latest(self) -> dict | None:
        """获取最近一次分析结果，用于页面初始化时恢复数据"""
        return self.history[-1] if self.history else None

    def get_all(self) -> list[dict]:
        """获取全部历史记录"""
        return self.history