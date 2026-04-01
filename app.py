"""Gradio Web UI for the Novel Writing Agent."""

import os
import re
import tempfile

import gradio as gr
from dotenv import load_dotenv

from agent import NovelAgent

load_dotenv()

novel_agent = NovelAgent(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("OPENAI_BASE_URL"),
    model_name=os.getenv("MODEL_NAME", "gpt-4o"),
)

# ---------------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------------

def start_story(background, protagonist, supporting_characters, initial_plot):
    """Validate inputs, call agent.start_story, return updated UI state."""
    missing = []
    if not background.strip():
        missing.append("剧情背景")
    if not protagonist.strip():
        missing.append("主角设定")
    if not initial_plot.strip():
        missing.append("初始剧情")
    if missing:
        gr.Warning(f"请填写以下必填项：{'、'.join(missing)}")
        return gr.skip(), gr.skip(), gr.skip(), gr.skip(), gr.skip(), gr.skip()

    reply = novel_agent.start_story(
        background=background.strip(),
        protagonist=protagonist.strip(),
        supporting_characters=supporting_characters.strip() or "暂无配角设定，由作家自由发挥",
        initial_plot=initial_plot.strip(),
    )

    history = [gr.ChatMessage(role="assistant", content=reply)]

    return (
        history,                   # chatbot
        reply,                     # novel_editor
        gr.update(visible=False),  # setup_panel
        gr.update(visible=True),   # chat_panel
        gr.update(visible=True),   # action_row
        "",                        # msg textbox clear
    )


def chat_respond(message, history, editor_text):
    """Handle follow-up messages to progress the story."""
    if not message.strip():
        return history, editor_text, ""
    reply = novel_agent.chat(message.strip())
    history = history + [
        gr.ChatMessage(role="user", content=message),
        gr.ChatMessage(role="assistant", content=reply),
    ]
    # Append new content to the editor
    separator = "\n\n" if editor_text.strip() else ""
    updated_editor = editor_text + separator + reply
    return history, updated_editor, ""


def reset_story():
    """Reset everything and go back to the setup panel."""
    novel_agent.reset()
    return (
        [],                        # chatbot
        "",                        # novel_editor
        gr.update(visible=True),   # setup_panel
        gr.update(visible=False),  # chat_panel
        gr.update(visible=False),  # action_row
        "",                        # background
        "",                        # protagonist
        "",                        # supporting_characters
        "",                        # initial_plot
    )


# Regex to match metadata blocks wrapped in ---
_METADATA_RE = re.compile(r"\n?---\n.*?\n---\n?", re.DOTALL)


def _strip_metadata(text: str) -> str:
    """Remove all ---...--- metadata blocks from text."""
    return _METADATA_RE.sub("", text).strip()


def save_novel(editor_text):
    """Save the editor content (with user edits) as a txt file.

    Metadata blocks between --- markers are stripped before saving.
    """
    text = _strip_metadata(editor_text)
    if not text:
        gr.Warning("还没有小说内容可以保存")
        return None

    tmp = tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".txt",
        prefix="novel_",
        delete=False,
        encoding="utf-8",
    )
    tmp.write(text)
    tmp.close()
    return tmp.name


# ---------------------------------------------------------------------------
# UI Layout
# ---------------------------------------------------------------------------

with gr.Blocks(title="AI 小说写作助手") as app:

    gr.Markdown(
        "# AI 小说写作助手\n"
        "> 基于 LangChain + OpenAI 的交互式小说创作工具。\n"
        "> 先填写故事设定，然后通过对话推进剧情。"
    )

    # ---- Phase 1: Setup Panel ----
    with gr.Column(visible=True) as setup_panel:
        gr.Markdown("## 故事设定")

        background = gr.Textbox(
            label="剧情背景 *",
            placeholder="例如：2077年的赛博朋克世界，科技巨头控制着城市的一切，底层人民在霓虹灯下的贫民窟中挣扎求生...",
            lines=3,
        )
        protagonist = gr.Textbox(
            label="主角设定 *",
            placeholder="例如：林夜，28岁，曾是顶尖黑客，一次意外后失去了所有记忆，性格冷静但内心孤独...",
            lines=3,
        )
        supporting_characters = gr.Textbox(
            label="配角设定（选填）",
            placeholder="例如：苏瑶 — 地下信息贩子，表面冷酷实则重情义；陈博远 — 科技巨头CEO，野心勃勃的幕后黑手...",
            lines=3,
        )
        initial_plot = gr.Textbox(
            label="初始剧情 *",
            placeholder="例如：主角在一个废弃仓库中醒来，身边只有一个加密U盘和一张写着地址的纸条...",
            lines=3,
        )

        start_btn = gr.Button("开始创作", variant="primary", size="lg")

        gr.Markdown("### 快速模板")
        with gr.Row():
            eg_cyberpunk = gr.Button("赛博朋克", size="sm")
            eg_wuxia = gr.Button("武侠江湖", size="sm")
            eg_mystery = gr.Button("悬疑推理", size="sm")
            eg_campus = gr.Button("校园青春", size="sm")

    # ---- Phase 2: Chat + Editor ----
    with gr.Column(visible=False) as chat_panel:

        with gr.Row(equal_height=True):
            # Left: Chat for directing the story
            with gr.Column(scale=1):
                gr.Markdown("### 剧情对话")
                chatbot = gr.Chatbot(height=480)
                with gr.Row():
                    msg = gr.Textbox(
                        placeholder="输入剧情指引，例如：让主角遇到一个神秘人...",
                        show_label=False,
                        scale=8,
                    )
                    send_btn = gr.Button("发送", variant="primary", scale=1)

            # Right: Editable novel content
            with gr.Column(scale=1):
                gr.Markdown("### 小说正文（可自由编辑）")
                novel_editor = gr.Textbox(
                    label="",
                    show_label=False,
                    lines=25,
                    max_lines=50,
                    interactive=True,
                    placeholder="小说内容将在这里显示，你可以随时编辑...",
                )

    # ---- Bottom actions ----
    with gr.Row(visible=False) as action_row:
        reset_btn = gr.Button("重新开始新故事", variant="secondary")
        save_btn = gr.Button("保存小说为 TXT", variant="secondary")

    save_file = gr.File(label="下载小说", visible=False)

    # ---- Wiring ----

    # Start story
    start_btn.click(
        start_story,
        inputs=[background, protagonist, supporting_characters, initial_plot],
        outputs=[chatbot, novel_editor, setup_panel, chat_panel, action_row, msg],
    )

    # Chat
    send_btn.click(
        chat_respond,
        inputs=[msg, chatbot, novel_editor],
        outputs=[chatbot, novel_editor, msg],
    )
    msg.submit(
        chat_respond,
        inputs=[msg, chatbot, novel_editor],
        outputs=[chatbot, novel_editor, msg],
    )

    # Reset
    reset_btn.click(
        reset_story,
        outputs=[chatbot, novel_editor, setup_panel, chat_panel, action_row,
                 background, protagonist, supporting_characters, initial_plot],
    )

    # Save novel (from editor, preserving user edits)
    def do_save(editor_text):
        path = save_novel(editor_text)
        if path is None:
            return gr.skip()
        return gr.update(value=path, visible=True)

    save_btn.click(do_save, inputs=[novel_editor], outputs=[save_file])

    # ---- Example template callbacks ----
    def fill_cyberpunk():
        return (
            "2077年，科技巨头统治着新东京。人体改造技术泛滥，记忆可以被买卖，底层人民在霓虹灯下的暗巷中苟活。",
            "林夜，28岁，曾经是暗网上赫赫有名的黑客\u201c幽灵\u201d。一次任务后失去了全部记忆，只记得自己的名字。性格沉稳冷静，直觉极强。",
            "苏瑶 — 地下信息贩子，外冷内热，是林夜失忆前的搭档；陈博远 — 「天枢集团」CEO，表面儒雅实则野心勃勃。",
            "林夜在一个废弃仓库中醒来，身边只有一个加密U盘和一张写着神秘地址的纸条。窗外传来无人机巡逻的嗡鸣声。",
        )

    def fill_wuxia():
        return (
            "架空古代，武林中正邪对立。江湖传闻一本失传的「天罡剑谱」重现于世，引发各方势力争夺。",
            "叶孤城，25岁，幼年家族被灭，被一位隐世高人救下并收为弟子。在终南山苦修十年剑法，性格寡言但心怀正义。",
            "柳如烟 — 魔教圣女，武功高强但厌倦杀戮；张天远 — 武当掌门，表面正派实则城府极深。",
            "叶孤城下山时在一座茶馆中偶遇一场追杀，一个受伤的老人将一卷残破的卷轴塞入他手中后便气绝身亡。",
        )

    def fill_mystery():
        return (
            "现代，苏格兰高地上一座与世隔绝的古堡。暴风雪切断了所有通讯和交通，十位受邀的客人被困其中。",
            "沈默，32岁，犯罪心理学教授。观察力敏锐，逻辑缜密，但有轻微社交恐惧。受到一封匿名邀请函来到古堡。",
            "庄园主韩伯爵 — 古堡的神秘主人，无人见过其真容；林小棠 — 活泼的旅行博主，似乎隐藏着什么秘密。",
            "晚宴上，灯光突然熄灭，重新亮起时，一位客人倒在血泊中，而所有房间的门都从内部反锁着。",
        )

    def fill_campus():
        return (
            "现代都市，一所百年名校「青山中学」。学校表面光鲜，但学生会拥有着不同寻常的权力和秘密。",
            "苏晓晓，17岁，因父亲工作调动转学而来。性格开朗直率，有正义感，擅长绘画。",
            "顾言 — 学生会长，成绩和外貌都完美的\u201c校园王子\u201d，但似乎对苏晓晓格外关注；周小鱼 — 苏晓晓的同桌，话痨但重义气。",
            "转学第一天，苏晓晓误闯了学生会的禁区，在那里发现了一本记录着全校学生秘密的笔记本。",
        )

    eg_cyberpunk.click(fill_cyberpunk, outputs=[background, protagonist, supporting_characters, initial_plot])
    eg_wuxia.click(fill_wuxia, outputs=[background, protagonist, supporting_characters, initial_plot])
    eg_mystery.click(fill_mystery, outputs=[background, protagonist, supporting_characters, initial_plot])
    eg_campus.click(fill_campus, outputs=[background, protagonist, supporting_characters, initial_plot])


if __name__ == "__main__":
    app.launch(server_name="0.0.0.0", server_port=7860)
