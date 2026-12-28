# -*- coding: utf-8 -*-
"""常见症状种子库：保证任何疾病都不会漏掉最核心的症状。"""

COMMON_SYMPTOMS = {
    "前列腺癌": [
        ("排尿困难", "yesno", "有无排尿困难", "下尿路梗阻的典型表现"),
        ("尿线变细", "yesno", "尿线是否变细", "尿道受压可致尿流变细"),
        ("尿流中断", "yesno", "是否尿流中断", "膀胱出口梗阻表现"),
        ("排尿不尽感", "yesno", "有无排尿不尽感", "膀胱排空功能受损"),
        ("尿潴留", "yesno", "有无尿潴留", "梗阻加重可致急性尿潴留"),
        ("尿频", "yesno", "有无尿频", "下尿路症状，前列腺癌常见"),
        ("尿急", "yesno", "有无尿急", "下尿路刺激症状"),
        ("夜尿增多", "yesno", "有无夜尿增多", "下尿路刺激/梗阻常见表现"),
        ("尿痛", "yesno", "有无尿痛", "需鉴别感染或局部刺激"),
        ("血尿", "yesno", "有无血尿", "前列腺癌侵犯或炎症可致血尿"),
        ("血精", "yesno", "有无血精", "精囊或前列腺受累可致血精"),
        ("骨痛", "yesno", "有无骨痛", "前列腺癌易发生骨转移"),
        ("下肢水肿", "yesno", "有无下肢水肿", "局部压迫或晚期低蛋白可致"),
        ("勃起功能障碍", "yesno", "有无勃起功能障碍", "与疾病及治疗相关，影响生活质量"),
        ("体重下降", "yesno", "有无体重下降", "提示肿瘤负荷或晚期消耗"),
        ("乏力", "yesno", "有无乏力", "全身消耗或内分泌治疗相关"),
    ],
    "社区获得性肺炎": [
        ("发热", "yesno", "有无发热", "CAP 最常见的全身症状之一"),
        ("寒战", "yesno", "有无寒战", "常与发热伴随，提示感染"),
        ("咳嗽", "yesno", "有无咳嗽", "CAP 最常见的呼吸道症状"),
        ("咳痰", "yesno", "有无咳痰", "痰液性状有助于病因判断"),
        ("胸痛", "yesno", "有无胸痛", "胸膜受累可致胸痛"),
        ("咯血", "yesno", "有无咯血", "需警惕重症或特殊病原体"),
        ("呼吸困难", "yesno", "有无呼吸困难", "提示病情较重"),
    ],
}


def ensure_common_symptoms(framework: dict, disease_name: str) -> dict:
    seeds = COMMON_SYMPTOMS.get(disease_name, [])
    if not seeds:
        return framework
    sections = framework.setdefault("sections", [])
    target = next((section for section in sections if section.get("name") == "现病史"), None)
    if target is None:
        target = {"name": "现病史", "items": []}
        sections.insert(1, target)
    items = target.setdefault("items", [])
    existing = {item.get("field") for item in items}
    for field, widget_type, question, reason in seeds:
        if field in existing:
            continue
        items.append(
            {
                "field": field,
                "type": widget_type,
                "question": question,
                "reason": reason,
                "card": "",
                "options": [],
            }
        )
    return framework
