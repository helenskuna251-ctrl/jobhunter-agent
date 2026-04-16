"""
app.py — Streamlit Web 界面主入口

作用：
    整个应用的前端界面，用 Streamlit 框架构建。
    用户在这里输入 JD、上传截图、查看分析结果、管理技能追踪。

知识点：
    1. Streamlit 基础：
       - st.sidebar：左侧边栏，放输入控件
       - st.tabs：主区域的标签页切换
       - st.columns：水平分栏布局
       - st.session_state：跨交互的状态保持（Streamlit 每次用户操作都会重新执行整个脚本）
    2. session_state 是关键：
       Streamlit 的运行模式是"每次交互重跑整个 .py 文件"。
       如果不用 session_state 保存数据，变量每次都会被重新初始化。
       所以我们把 agent 实例、JD 文本、分析结果都存在 session_state 里。
    3. 进度条：st.progress() 给用户反馈当前进度，避免长时间等待时焦虑。
    4. HistoryManager：分析结果存到 JSON 文件，下次打开页面自动恢复。

运行方式：
    在终端执行 streamlit run app.py（不能直接 python app.py）
"""

import io
import base64
import streamlit as st
from streamlit_paste_button import paste_image_button as pbi
from agent import JobHunterAgent
from ocr import extract_text_from_image
from tracker import SkillTracker, HistoryManager

st.set_page_config(page_title="JobHunter Agent", page_icon="🎯", layout="wide")
st.title("🎯 JobHunter Agent — AI 求职助手")

# 初始化
if "agent" not in st.session_state:
    st.session_state.agent = JobHunterAgent()
if "jd_text" not in st.session_state:
    st.session_state.jd_text = ""
if "results" not in st.session_state:
    history = HistoryManager()
    latest = history.get_latest()
    if latest:
        st.session_state.results = latest["results"]
    else:
        st.session_state.results = {
            "match": "", "greeting": "", "interview": "",
            "company": "", "skill_map": "", "skill_gap": "",
        }

agent = st.session_state.agent

# ========== 侧边栏 ==========
with st.sidebar:
    st.header("📋 输入区")

    position = st.text_input("目标岗位", value="AI 应用工程师", placeholder="输入岗位名称")

    if st.button("🗺️ 生成技能图谱", use_container_width=True):
        with st.spinner("正在生成技能图谱..."):
            result = agent.run_single_tool("generate_skill_map", position=position)
            st.session_state.results["skill_map"] = result
        st.success("技能图谱已生成！")

    st.divider()

    st.subheader("JD 输入")
    input_method = st.radio("选择输入方式", ["截图粘贴", "文件上传", "文本粘贴"], horizontal=True)

    if input_method == "截图粘贴":
        # Ctrl+V 直接粘贴截图，和 Claude 一样的体验
        paste_result = pbi(
            label="📋 点击这里，然后 Ctrl+V 粘贴截图",
            text_color="#ffffff",
            background_color="#FF4B4B",
            hover_background_color="#FF6B6B",
        )
        if paste_result.image_data is not None:
            st.image(paste_result.image_data, caption="已粘贴", use_container_width=True)
            if st.button("🔍 识别文字"):
                with st.spinner("正在识别截图中的文字..."):
                    # 将 PIL Image 转为 bytes，供 OCR 使用
                    buf = io.BytesIO()
                    paste_result.image_data.save(buf, format="PNG")
                    buf.seek(0)
                    image_base64 = base64.b64encode(buf.read()).decode("utf-8")
                    from llm import vision_completion
                    from ocr import EXTRACT_PROMPT

                    text = vision_completion(image_base64, EXTRACT_PROMPT)
                    st.session_state.jd_text = text
                st.success("识别完成！")

    elif input_method == "文件上传":
        uploaded = st.file_uploader("上传 JD 截图", type=["png", "jpg", "jpeg"])
        if uploaded:
            st.image(uploaded, caption="已上传", use_container_width=True)
            if st.button("🔍 识别文字"):
                with st.spinner("正在识别截图中的文字..."):
                    uploaded.seek(0)
                    text = extract_text_from_image(uploaded)
                    st.session_state.jd_text = text
                st.success("识别完成！")
    else:
        jd_input = st.text_area("粘贴 JD 内容", height=200, placeholder="将 JD 文本粘贴到这里...")
        if jd_input:
            st.session_state.jd_text = jd_input

    if st.session_state.jd_text:
        with st.expander("📄 当前 JD 内容", expanded=False):
            st.text(st.session_state.jd_text[:500] + ("..." if len(st.session_state.jd_text) > 500 else ""))

    st.divider()

    company_name = st.text_input("公司名称", placeholder="输入公司名")

    col1, col2 = st.columns(2)
    with col1:
        run_all = st.button("🚀 一键全分析", use_container_width=True, type="primary")
    with col2:
        if st.button("🏢 搜索公司", use_container_width=True):
            if company_name:
                with st.spinner("正在搜索公司背景..."):
                    result = agent.run_single_tool("search_company", company_name=company_name)
                    st.session_state.results["company"] = result

# ========== 一键全分析 ==========
if run_all:
    jd = st.session_state.jd_text
    if not jd:
        st.error("请先输入或上传 JD 内容！")
    else:
        progress = st.progress(0, text="开始分析...")

        with st.spinner("分析匹配度..."):
            st.session_state.results["match"] = agent.run_single_tool("analyze_jd_match", jd_text=jd)
        progress.progress(25, text="匹配分析完成")

        with st.spinner("生成打招呼话术..."):
            st.session_state.results["greeting"] = agent.run_single_tool("generate_greeting", jd_text=jd)
        progress.progress(50, text="话术生成完成")

        with st.spinner("预测面试题..."):
            st.session_state.results["interview"] = agent.run_single_tool("predict_interview", jd_text=jd)
        progress.progress(75, text="面试题预测完成")

        with st.spinner("分析技能差距..."):
            st.session_state.results["skill_gap"] = agent.run_single_tool("analyze_skill_gap", jd_text=jd)
        progress.progress(100, text="全部分析完成！")

        if company_name:
            with st.spinner("搜索公司背景..."):
                st.session_state.results["company"] = agent.run_single_tool("search_company", company_name=company_name)

        history = HistoryManager()
        history.save_record(jd, st.session_state.results)

        st.success("✅ 全部分析完成！结果已自动保存")

# ========== 主区域 Tabs ==========
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📊 匹配分析", "💬 打招呼话术", "🎤 面试准备",
    "🏢 公司背景", "🗺️ 技能图谱", "📈 技能追踪"
])

with tab1:
    if st.session_state.results["match"]:
        st.markdown(st.session_state.results["match"])
    else:
        st.info("点击「一键全分析」或输入 JD 后开始分析")

with tab2:
    if st.session_state.results["greeting"]:
        st.markdown(st.session_state.results["greeting"])
    else:
        st.info("分析后将在这里显示打招呼话术")

with tab3:
    if st.session_state.results["interview"]:
        st.markdown(st.session_state.results["interview"])
    else:
        st.info("分析后将在这里显示预测面试题")

with tab4:
    if st.session_state.results["company"]:
        st.markdown(st.session_state.results["company"])
    else:
        st.info("输入公司名称后点击搜索")

with tab5:
    if st.session_state.results["skill_map"]:
        st.markdown(st.session_state.results["skill_map"])
    else:
        st.info("在侧边栏输入目标岗位，点击「生成技能图谱」")

with tab6:
    st.subheader("技能追踪面板")

    tracker = SkillTracker()
    stats = tracker.get_stats()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("总技能数", stats["total"])
    c2.metric("已掌握", stats["mastered"])
    c3.metric("学习中", stats["learning"])
    c4.metric("未掌握", stats["gap"])

    skills = tracker.get_all()
    if skills:
        for idx, skill in enumerate(skills):
            col_name, col_status, col_source = st.columns([3, 2, 4])
            with col_name:
                st.write(f"**{skill['name']}**")
            with col_status:
                new_status = st.selectbox(
                    "状态",
                    ["未掌握", "学习中", "已掌握"],
                    index=["未掌握", "学习中", "已掌握"].index(skill["status"]),
                    key=f"status_{idx}",
                    label_visibility="collapsed",
                )
                if new_status != skill["status"]:
                    tracker.update_status(skill["name"], new_status)
                    st.rerun()
            with col_source:
                sources = ", ".join(skill.get("source", []))
                if sources:
                    st.caption(f"来源：{sources}")

        st.divider()
        if st.button("🗑️ 清空所有技能记录", type="secondary"):
            tracker.clear_all()
            st.rerun()
    else:
        st.info("暂无追踪技能。分析 JD 后，未掌握的技能会自动记录在这里。")

    if st.session_state.results["skill_gap"]:
        with st.expander("📋 最近一次差距分析详情"):
            st.markdown(st.session_state.results["skill_gap"])