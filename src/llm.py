# -*- coding: utf-8 -*-
"""DeepSeek 调用服务：key 存本地，chat 与结构化生成统一走这里。"""

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

from src.symptoms import ensure_common_symptoms
from src.template_quality import ILLNESS_BASIC_FIELDS
from src.provenance import verify_generated_sources


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SECRETS_PATH = PROJECT_ROOT / ".streamlit" / "secrets.toml"
API_URL = "https://api.deepseek.com/chat/completions"


def load_server_api_key() -> str:
    # 公网只读演示实例可显式关闭服务器公共 Key，避免匿名/公共账号消耗管理员额度。
    if str(os.environ.get("PLATFORM_DISABLE_SERVER_KEY", "")).strip().lower() in {"1", "true", "yes", "on"}:
        return ""
    try:
        import streamlit as st

        if getattr(st, "secrets", None) and st.secrets.get("DEEPSEEK_API_KEY"):
            return str(st.secrets["DEEPSEEK_API_KEY"]).strip()
    except Exception:
        pass

    env_key = os.environ.get("DEEPSEEK_API_KEY")
    if env_key:
        return env_key.strip()

    if not SECRETS_PATH.exists():
        return ""
    text = SECRETS_PATH.read_text(encoding="utf-8")
    match = re.search(r'DEEPSEEK_API_KEY\s*=\s*["\']([^"\']+)["\']', text)
    return match.group(1).strip() if match else ""


def load_api_key(user: str | None = None) -> str:
    """优先当前用户自己的 Key；未配置时才回退到服务器公共 Key。"""
    if user:
        try:
            from src import keyvault

            personal = keyvault.get_user_key(user)
            if personal:
                return personal
        except Exception:
            pass
    return load_server_api_key()


def api_key_source(user: str | None = None) -> str:
    if user:
        try:
            from src import keyvault

            if keyvault.get_user_key(user):
                return "personal"
        except Exception:
            pass
    return "server" if load_server_api_key() else "none"


def _request(key: str, messages: list[dict], temperature: float, max_tokens: int, timeout: int):
    payload = {
        "model": "deepseek-chat",
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"], None
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        return None, _parse_error(body)


def _parse_error(body: str) -> str:
    try:
        data = json.loads(body)
        return data.get("error", {}).get("message", body[:200])
    except Exception:
        return body[:200]


def test_key(key: str) -> tuple[bool, str]:
    content, error = _request(key, [{"role": "user", "content": "只回复四个字：连接正常"}], 0, 10, 60)
    if error:
        return False, error
    return True, content.strip()


def chat(messages: list[dict], temperature: float = 0.2, max_tokens: int = 2000, api_key: str | None = None) -> str:
    content, error = _request(api_key or load_api_key(), messages, temperature, max_tokens, 180)
    if error:
        raise RuntimeError(error)
    return content


def _split_text(text: str, size: int) -> list[str]:
    return [text[i : i + size] for i in range(0, len(text), size)]


def extract_json(text: str) -> dict:
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("未返回 JSON")
    return json.loads(text[start : end + 1])


def _chat_json(messages: list[dict], max_tokens: int, api_key: str | None = None) -> dict:
    last_error = None
    for _ in range(2):
        raw = chat(messages, temperature=0.2, max_tokens=max_tokens, api_key=api_key)
        try:
            return extract_json(raw)
        except Exception as exc:
            last_error = exc
            messages = messages + [
                {"role": "assistant", "content": raw},
                {"role": "user", "content": "上一输出不是合法 JSON，请只重新输出完整、合法的 JSON，不要任何解释。"},
            ]
    raise ValueError(f"AI 返回的 JSON 无法解析：{last_error}")


def _reconcile_refs(framework: dict, cards: list[dict]) -> dict:
    names = [card.get("name", "") for card in cards]
    for section in framework.get("sections", []):
        for item in section.get("items", []):
            ref = item.get("card")
            if not ref:
                continue
            if ref in names:
                continue
            matched = next((name for name in names if ref in name or name in ref), "")
            item["card"] = matched
    return framework


def _pack_notes(notes: list[str], budget: int = 48000) -> str:
    """指南很长时在每段之间均匀分配提示预算，避免只截到前半本。"""
    combined = "\n".join(notes)
    if len(combined) <= budget:
        return combined
    per_note = max(160, budget // max(1, len(notes)))
    return "\n".join(note[:per_note] for note in notes)


def analyze_guideline(full_text: str, disease_name: str, api_key: str | None = None, department_name: str = "") -> dict:
    """通读整份指南：先分段提炼，再汇总生成疾病画像、病历框架与知识卡片。"""
    specialty = f"{department_name}专科" if department_name else "该疾病相关专科"
    chunks = _split_text(full_text, 14000)
    notes = []
    for index, chunk in enumerate(chunks, 1):
        content = chat(
            [
                {
                    "role": "system",
                    "content": (
                        f"你是{specialty}的高年资临床医师，正在带着病历书写教学任务通读《{disease_name}》相关指南。"
                        "请从给出的片段中提炼与病历撰写直接相关的事实要点。"
                        "只能依据这段原文，不得用记忆补充，也不要套用其他疾病的模板。"
                        "本段最多提炼 8 条最关键的要点，每条按一行输出："
                        "「要点：…｜原文：…｜定位：…」。"
                        "“原文”必须是本片段中连续的一段原话，逐字抄录，不改写、不拼接、不加省略号；"
                        "优先选择能支持诊断标准、阈值、检查、治疗或病历记录要求的句子。"
                        "“定位”抄录附近的小标题、章节或页码线索，没有就写“未标注”。"
                        "每条要点和引文尽量精炼，全部输出不超过约 1000 字。"
                        "如本段只是目录、参考文献或没有可用内容，输出“无”。"
                    ),
                },
                {
                    "role": "user",
                    "content": f"指南片段（第 {index}/{len(chunks)} 段）：\n{chunk}",
                },
            ],
            temperature=0.1,
            max_tokens=1800,
            api_key=api_key,
        )
        # 每段单独设上限，保留来自全文各章节的要点；不再用 combined[:30000] 直接丢弃后半本指南。
        notes.append(f"【第{index}/{len(chunks)}段】\n{content.strip()[:1300]}")

    combined = _pack_notes(notes)

    cards_schema = {
        "cards": [
            {
                "name": "PSA",
                "title": "一句话说明这张卡讲什么",
                "定义": "...",
                "要点": ["本概念包含的分项说明，每项一行"],
                "病理生理": "关键指标的病理生理机制，没有则留空",
                "方式": "...",
                "正常值": "...",
                "阈值": "...",
                "临床意义": "...",
                "如何记录": "...",
                "监测": "...",
                "易错点": "...",
                "示例": "一句话可直接套用的病历表述示例，没有则留空",
                "关联": ["其他卡片名"],
                "sources": [
                    {
                        "guideline": "从上传材料的来源名称中原样选择一个",
                        "edition": "原文出现的版本/年份，没有留空",
                        "locator": "原文中的小标题/章节/页码，没有留空",
                        "quote": "逐字摘录的支持这张卡片的原句，不超过 80 字",
                    }
                ],
            }
        ]
    }
    cards_data = _chat_json(
        [
            {
                "role": "system",
                "content": (
                    f"你是{specialty}的高年资临床带教老师。根据下面已通读整份指南的要点，为《{disease_name}》生成最重要的 6 张概念卡片。"
                    "多份指南以【来源：xxx】分隔，请综合；冲突时优先较新版本或中国指南。"
                    "每张卡只讲一个概念：name 不能包含“与、及、或、／”等连接词，禁止把两个概念合并成一张卡。"
                    "例如：ADT治疗 与 去势抵抗 是两张卡；PSA 与 Gleason评分 是两张卡；TNM分期 与 危险分层 是两张卡。"
                    "每张卡必须有 name 和 title（一句话主题）；内容按 定义/方式/正常值/阈值/临床意义/如何记录/监测/易错点，没有的留空。"
                    "示例必须是一句可直接写进病历的规范表述，不超过 35 字，没有则留空。"
                    "凡问诊项中会出现的缩写或专业名词（如 B症状、PSA、ECOG、IPI、R-CHOP、CURB-65、GCB 等），必须生成一张同名解释卡，用通俗语言讲清楚它是什么、临床意义和如何记录。"
                    "一个概念包含多个分项时（如 B症状包含发热/盗汗/体重下降，CURB-65 包含 5 项），要点字段必须逐项解释，每项说明判断标准和为什么关注。"
                    "关键化验指标（如 LDH）必须写病理生理、参考范围、预后切点和为什么关注，不能只写“与预后有关”。"
                    "所有事实只能来自已通读要点，禁止用记忆补充。每张卡的 sources 最多两条，必须给出能从原文逐字命中的原句；"
                    "如果拿不到原句，sources 必须为 []，绝不能编造指南名、版本、页码或引文。"
                    "原文没有涉及的通用解释可以保留为待核验草稿，但不得写成“指南推荐”。"
                    "所有文字极简，每条不超过 20 字，title 不超过 12 字；宁可减少卡片数量，也必须保证 JSON 完整合法。只输出 JSON，结构如下："
                    f"{json.dumps(cards_schema, ensure_ascii=False)}"
                ),
            },
            {"role": "user", "content": f"病种：{disease_name}\n已通读要点：\n{combined}"},
        ],
        6000,
        api_key=api_key,
    )

    cards = cards_data.get("cards", [])
    card_names = [card.get("name", "") for card in cards]

    framework_schema = {
        "disease_profile": {
            "overview": "疾病概述",
            "key_concepts": ["核心概念列表"],
            "diagnosis_points": "诊断要点",
            "treatment_framework": "治疗框架",
        },
        "record_framework": {
            "template_type": "住院大病历",
            "title": "住院大病历",
            "sections": [
                {
                    "name": "现病史",
                    "items": [
                        {
                            "field": "发病情况",
                            "type": "textarea",
                            "question": "发病情况",
                            "reason": "时间、地点、起病缓急、前驱症状、诱因",
                            "card": "",
                            "options": [],
                            "required": True,
                            "example": "3 天前无明显诱因出现……",
                            "show_when": {},
                        },
                        {
                            "field": "主要症状特点及发展变化",
                            "type": "textarea",
                            "question": "主要症状特点及发展变化",
                            "reason": "部位、性质、持续时间、程度、缓解加剧因素、演变",
                            "card": "",
                            "options": [],
                            "required": True,
                            "example": "……部位、性质、持续时间及演变。",
                            "show_when": {},
                        },
                        {
                            "field": "伴随症状及与主症关系",
                            "type": "textarea",
                            "question": "伴随症状及与主症关系",
                            "reason": "伴随症状及其与主要症状的先后、相互关系",
                            "card": "",
                            "options": [],
                            "required": True,
                            "example": "……与主要症状的先后及相互关系。",
                            "show_when": {},
                        },
                        {
                            "field": "排尿困难",
                            "type": "yesno",
                            "question": "有无排尿困难",
                            "reason": "为什么问这个",
                            "card": "PSA",
                            "options": [],
                            "required": True,
                            "example": "一句可直接套用的规范示例",
                            "show_when": {},
                            "sources": [
                                {
                                    "guideline": "来源名称，无依据则整个 sources 留空数组",
                                    "edition": "版本/年份",
                                    "locator": "小标题/章节/页码",
                                    "quote": "逐字摘录的支持该问诊项的原句，不超过 80 字",
                                }
                            ],
                        }
                    ],
                }
            ]
        },
    }
    framework = _chat_json(
        [
            {
                "role": "system",
                "content": (
                    f"你是{specialty}的高年资临床带教老师。根据要点和下面的概念卡片清单，为《{disease_name}》生成疾病画像和标准病历框架。"
                    "多份指南以【来源：xxx】分隔，请综合；冲突时优先较新版本或中国指南。"
                    "病历框架固定为：主诉/现病史/既往史/个人史/家族史/体格检查/辅助检查/初步诊断/诊疗计划；个人史与家族史必须分成两个独立段落，家族史只放家族、亲属、遗传相关项目。"
                    "现病史必须先按顺序包含「发病情况」「主要症状特点及发展变化」「伴随症状及与主症关系」三个 textarea 必填字段，再列出疾病重点问诊项；这三个字段的示例要体现该病怎么问、问什么。"
                    "items 是该疾病必须询问的细项，要体现疾病重点；除现病史三大基本要素外，现病史重点问诊不超过 8 项，其他段落最多 6 项，只保留最必要，不要追求全面。"
                    "现病史优先覆盖上传材料明确写到的最常见症状；平台可另外补充通用问诊项用于病历完整性，"
                    "但不得把临床常识伪装成指南依据：没有逐字原文的条目 sources 留空。"
                    "item 的 type 只能取：yesno、text、number（可带 unit）、select（options 为选项）、multiselect（options 为选项）。"
                    "每个 item 必须有 reason（为什么问）；question 不超过 15 字，reason 不超过 20 字。"
                    "每个 item 必须标记 required：核心必问为 true，次要/补充为 false；主诉、核心症状、关键检查、诊断与治疗方案应设为 true。"
                    "每个 item 必须给出 example：一句可直接写进病历的规范示例，不超过 30 字；不知道就写“请填写”。"
                    "仅在能从原文逐字抄出依据时给 item 填写 sources（格式同下）；否则 sources 为 []。禁止编造引文、版本或页码。"
                    "存在逻辑依赖的字段才填 show_when（例如选了“有”才出现的下级字段），否则留空对象 {}；格式为 {\"section\":\"所在段名\",\"field\":\"依赖字段名\",\"operator\":\"eq/in/not_empty\",\"value\":\"有\"} 或 {\"operator\":\"in\",\"values\":[\"选项1\"]}。"
                    "主诉固定 主诉内容(text)+持续时间(number 天)。"
                    f"item 的 card 只能从下面卡片名里选，没有合适的填空字符串。卡片名：{json.dumps(card_names, ensure_ascii=False)}"
                    "问诊项若使用缩写或专业名词，必须引用同名卡片；如果卡片清单里没有该缩写，card 留空，平台会自动补解释卡。"
                    "所有文字极简，确保 JSON 完整合法，不要截断。只输出 JSON，结构如下："
                    f"{json.dumps(framework_schema, ensure_ascii=False)}"
                ),
            },
            {"role": "user", "content": f"病种：{disease_name}\n已通读要点：\n{combined}"},
        ],
        8192,
        api_key=api_key,
    )

    record_framework = _reconcile_refs(framework.get("record_framework", {}), cards)
    record_framework = ensure_common_symptoms(record_framework, disease_name)
    result = {
        "disease_profile": framework.get("disease_profile", {}),
        "record_framework": record_framework,
        "cards": cards,
    }
    # 只有在上传原文里逐字命中的引文才保留，模型自报的指南名以真实材料名为准。
    result, _ = verify_generated_sources(result, full_text)
    return result
