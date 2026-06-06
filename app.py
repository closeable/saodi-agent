import os
import time
from pathlib import Path

import streamlit as st


def load_dotenv(env_path: Path) -> None:
    """加载 .env 文件到环境变量，支持 KEY=value 格式（可带引号）"""
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        # 跳过空行、注释行、不含等号的行
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        # 去除首尾引号
        value = value.strip().strip('"').strip("'")
        # 仅在未设置时才写入，避免覆盖已有环境变量
        os.environ.setdefault(key, value)


# 加载同级目录下的 .env 配置文件
load_dotenv(Path(__file__).resolve().parent / ".env")

from agent.react_agent import ReactAgent

# ==================== 页面标题 ====================
st.title("智扫通机器人智能客服")
st.divider()

# ==================== Agent 初始化 ====================
if "agent" not in st.session_state:
    try:
        st.session_state["agent"] = ReactAgent()
        st.session_state.pop("agent_error", None)
    except Exception as e:
        # 初始化失败时记录错误信息，页面将提示用户检查配置
        st.session_state["agent"] = None
        st.session_state["agent_error"] = str(e)

# 初始化失败则展示错误提示并停止运行
if st.session_state.get("agent") is None:
    st.error("Agent 初始化失败，请检查配置后刷新页面。")
    st.code(st.session_state.get("agent_error", "未知错误"))
    st.markdown(
        "1. 复制 `.env.example` 为 `.env`\n"
        "2. 填入 `DASHSCOPE_API_KEY`（[阿里云百炼](https://bailian.console.aliyun.com/)）\n"
        "3. 在 `config/agent.yml` 中配置高德 `gaodekey`（天气/定位功能需要）"
    )
    st.stop()

# ==================== 会话状态管理 ====================
if "message" not in st.session_state:
    # 首次加载时初始化空消息列表
    st.session_state["message"] = []

# 渲染历史消息
for message in st.session_state["message"]:
    st.chat_message(message["role"]).write(message["content"])

# ==================== 用户交互 ====================
prompt = st.chat_input()

if prompt:
    # 展示用户发送的消息
    st.chat_message("user").write(prompt)
    st.session_state["message"].append({"role": "user", "content": prompt})

    response_messages = []
    with st.spinner("智能客服思考中..."):
        # 调用 Agent 获取流式响应
        res_stream = st.session_state["agent"].execute_stream(prompt)

        def capture(generator, cache_list):
            """消费流式响应，逐字输出以实现打字机效果"""
            for chunk in generator:
                cache_list.append(chunk)
                # 逐字输出，模拟打字机动画
                for char in chunk:
                    time.sleep(0.01)
                    yield char

        st.chat_message("assistant").write_stream(capture(res_stream, response_messages))
        # 保存最终完整回复到会话历史
        st.session_state["message"].append({"role": "assistant", "content": response_messages[-1]})
        st.rerun()
