# -*- coding: utf-8 -*-
"""模板质量升级层：补齐必填/选填、条件显示与示例语句，聚焦住院大病历。"""

import copy


DEFAULT_TEMPLATE_TYPE = "住院大病历"
DEFAULT_TEMPLATE_TITLE = "住院大病历"

GENERIC_UNITS = {
    "LDH": "U/L",
}

PERSONAL_HISTORY_FIELDS = {
    "年龄", "种族", "吸烟", "饮酒", "吸烟史", "饮酒史", "中草药使用",
    "职业及环境暴露", "职业暴露", "月经婚育史", "个人史",
}

FAMILY_HISTORY_FIELDS = {
    "家族史", "家族肿瘤史", "前列腺癌家族史", "其他肿瘤家族史", "遗传病史",
}


GENERIC_REQUIRED_BY_SECTION = {
    "主诉": {"主诉内容", "持续时间"},
}


DISEASE_CONFIG = {
    "前列腺癌": {
        "required_by_section": {
            "主诉": {"主诉内容", "持续时间"},
            "现病史": {
                "排尿困难", "血尿", "骨痛", "PSA检测值", "PSA检测时间", "既往穿刺",
                "尿频", "尿急", "尿痛", "尿线变细", "尿流中断", "排尿不尽感", "尿潴留",
                "夜尿增多", "血精", "下肢水肿", "勃起功能障碍", "体重下降", "乏力",
            },
            "既往史": {"前列腺癌家族史", "其他肿瘤家族史", "BRCA基因突变", "内分泌治疗史", "手术史", "合并症"},
            "个人史": {"年龄", "吸烟", "饮酒"},
            "家族史": {"家族肿瘤史"},
            "体格检查": {"DRE结果", "盆腔淋巴结", "骨压痛", "下肢水肿", "神经功能", "ECOG评分"},
            "辅助检查": {"PSA", "fPSA/tPSA", "PSAD", "MRI PI-RADS", "穿刺病理Gleason", "骨扫描"},
            "初步诊断": {"诊断", "危险分层", "临床分期", "ISUP分组", "转移状态", "基因检测"},
            "诊疗计划": {"治疗策略", "ADT方案", "ARPI选择", "放疗计划", "随访计划", "遗传咨询"},
        },
        "units": {
            "持续时间": "天",
            "PSA检测值": "ng/mL",
            "年龄": "岁",
            "PSA": "ng/mL",
            "PSAD": "ng/mL/cm³",
        },
        "option_overrides": {
            "种族": ["汉族", "非洲裔", "其他"],
            "DRE结果": ["未查", "正常", "可疑结节", "质硬"],
            "MRI PI-RADS": ["未查", "1", "2", "3", "4", "5"],
            "骨扫描": ["未查", "阴性", "阳性"],
            "治疗策略": ["主动监测", "根治性手术", "根治性放疗", "根治性放疗联合ADT", "ADT联合ARPI", "化疗", "姑息治疗"],
            "ADT方案": ["LHRH激动剂", "LHRH拮抗剂", "手术去势"],
            "ARPI选择": ["阿比特龙", "恩扎卢胺", "阿帕他胺", "达罗他胺", "瑞维鲁胺"],
            "转移状态": ["局限", "局部晚期", "寡转移", "广泛转移", "未评估"],
            "危险分层": ["极低危", "低危", "中危", "高危", "极高危", "转移性", "未分层"],
        },
        "examples": {
            "主诉内容": "进行性排尿困难",
            "持续时间": "3",
            "排尿困难": "有，排尿等待、尿线变细、排尿不尽",
            "血尿": "无肉眼血尿",
            "骨痛": "无",
            "PSA检测值": "12.6",
            "PSA检测时间": "2026-11-20",
            "既往穿刺": "有，2026-11 行 12 针穿刺",
            "尿频": "无",
            "尿急": "无",
            "尿痛": "无",
            "尿线变细": "有",
            "尿流中断": "无",
            "排尿不尽感": "有",
            "尿潴留": "无",
            "夜尿增多": "夜尿 3~4 次",
            "血精": "无",
            "下肢水肿": "无",
            "勃起功能障碍": "无",
            "体重下降": "近 3 个月下降 2 kg",
            "乏力": "有，轻度",
            "前列腺癌家族史": "父亲 68 岁确诊前列腺癌",
            "其他肿瘤家族史": "母亲乳腺癌",
            "BRCA基因突变": "未检测",
            "内分泌治疗史": "无",
            "手术史": "无前列腺手术史",
            "合并症": "高血压、2 型糖尿病",
            "年龄": "72",
            "种族": "汉族",
            "吸烟": "无",
            "饮酒": "无",
            "家族肿瘤史": "父亲前列腺癌",
            "中草药使用": "无",
            "DRE结果": "质硬结节",
            "盆腔淋巴结": "无",
            "骨压痛": "无",
            "神经功能": "无",
            "ECOG评分": "1",
            "PSA": "12.6",
            "fPSA/tPSA": "0.10",
            "PSAD": "0.18",
            "MRI PI-RADS": "4",
            "穿刺病理Gleason": "4+5=9 分，ISUP 5 组",
            "骨扫描": "未见明确骨转移",
            "诊断": "前列腺腺癌",
            "危险分层": "高危",
            "临床分期": "cT2cN0M0",
            "ISUP分组": "5",
            "转移状态": "局限",
            "基因检测": "有",
            "治疗策略": "ADT联合ARPI",
            "ADT方案": "LHRH激动剂",
            "ARPI选择": "恩扎卢胺",
            "放疗计划": "前列腺+精囊 78 Gy/39 次",
            "随访计划": "PSA 每 3 个月，影像按危险度安排",
            "遗传咨询": "有",
        },
        "conditions": {
            "PSA检测时间": {"section": "现病史", "field": "PSA检测值", "operator": "not_empty"},
            "fPSA/tPSA": {"section": "辅助检查", "field": "PSA", "operator": "not_empty"},
            "PSAD": {"section": "辅助检查", "field": "PSA", "operator": "not_empty"},
            "穿刺病理Gleason": {"section": "现病史", "field": "既往穿刺", "operator": "eq", "value": "有"},
            "神经功能": {"section": "现病史", "field": "骨痛", "operator": "eq", "value": "有"},
            "ISUP分组": {"section": "现病史", "field": "既往穿刺", "operator": "eq", "value": "有"},
            "ADT方案": {"section": "诊疗计划", "field": "治疗策略", "operator": "in", "values": ["根治性放疗联合ADT", "ADT联合ARPI"]},
            "ARPI选择": {"section": "诊疗计划", "field": "治疗策略", "operator": "in", "values": ["ADT联合ARPI"]},
            "放疗计划": {"section": "诊疗计划", "field": "治疗策略", "operator": "in", "values": ["根治性放疗", "根治性放疗联合ADT"]},
            "遗传咨询": {"section": "初步诊断", "field": "基因检测", "operator": "eq", "value": "有"},
        },
        "card_examples": {
            "PSA筛查": "70 岁男性，tPSA 12.6 ng/mL，建议结合 MRI 及穿刺评估。",
            "PSA灰区": "tPSA 6.8 ng/mL，fPSA/tPSA 0.10，PSAD 0.18，建议 MRI/PI-RADS 评估。",
            "前列腺穿刺活检": "PI-RADS 4 分，行 12 针系统+靶向穿刺，阳性 5 针，Gleason 4+5=9。",
            "Gleason评分": "穿刺病理 Gleason 4+5=9 分，ISUP 5 组。",
            "危险分层": "cT2cN0M0，PSA 12.6，Gleason 4+5=9，高危。",
            "ADT治疗": "戈舍瑞林 10.8 mg 皮下注射，每 12 周 1 次，监测睾酮 < 50 ng/dL。",
        },
    },
    "社区获得性肺炎": {
        "required_by_section": {
            "主诉": {"主诉内容", "持续时间"},
            "现病史": {"发热", "最高体温", "咳嗽", "咳痰及痰液性质", "胸痛", "呼吸困难", "意识障碍", "低血压或休克", "近期抗菌药物使用", "中医四诊信息"},
            "既往史": {"基础疾病", "近期住院史", "抗菌药物过敏史"},
            "个人史": {"吸烟史", "饮酒史", "职业及环境暴露"},
            "家族史": set(),
            "体格检查": {"体温", "呼吸频率", "血压", "意识状态", "肺部听诊", "多肺叶浸润体征"},
            "辅助检查": {"胸部X线", "白细胞计数", "氧合指数", "血尿素氮", "血小板计数", "CURB-65评分", "PSI分级", "病原学检查", "排除其他疾病检查"},
            "初步诊断": {"西医诊断", "中医诊断及证型", "病情严重程度分层"},
            "诊疗计划": {"治疗路径选择", "抗感染方案", "中医方药", "中医特色疗法", "老年患者延续治疗", "病情监测与随访"},
        },
        "units": {
            "持续时间": "天",
            "最高体温": "℃",
            "体温": "℃",
            "呼吸频率": "次/分",
            "白细胞计数": "×10⁹/L",
            "血尿素氮": "mmol/L",
            "血小板计数": "×10⁹/L",
            "CURB-65评分": "分",
        },
        "option_overrides": {
            "基础疾病": ["慢性阻塞性肺疾病", "心力衰竭", "糖尿病", "慢性肝病", "慢性肾病", "脑血管疾病", "恶性肿瘤", "免疫抑制状态"],
            "中医特色疗法": ["穴位贴敷", "中药灌肠", "针刺"],
        },
        "examples": {
            "主诉内容": "发热伴咳嗽咳痰",
            "持续时间": "5",
            "发热": "有，最高 39.2℃",
            "最高体温": "39.2",
            "咳嗽": "有，阵发性",
            "咳痰及痰液性质": "黄稠痰",
            "胸痛": "无",
            "呼吸困难": "无",
            "意识障碍": "无",
            "低血压或休克": "无",
            "近期抗菌药物使用": "无",
            "中医四诊信息": "发热重、微恶寒、口渴、舌红苔薄黄、脉浮数",
            "基础疾病": "2 型糖尿病",
            "近期住院史": "无",
            "抗菌药物过敏史": "无",
            "吸烟史": "从不吸烟",
            "饮酒史": "无",
            "职业及环境暴露": "无特殊",
            "体温": "39.2",
            "呼吸频率": "26",
            "血压": "118/72",
            "意识状态": "清醒",
            "肺部听诊": "右下肺可闻湿啰音",
            "多肺叶浸润体征": "无",
            "胸部X线": "右下肺斑片状渗出影",
            "白细胞计数": "13.5",
            "氧合指数": "320",
            "血尿素氮": "6.8",
            "血小板计数": "186",
            "CURB-65评分": "2",
            "PSI分级": "Ⅲ级",
            "病原学检查": "痰培养及涂片待报",
            "排除其他疾病检查": "无肺结核、肿瘤依据",
            "西医诊断": "社区获得性肺炎",
            "中医诊断及证型": "痰热壅肺证",
            "病情严重程度分层": "轻中症",
            "治疗路径选择": "西医规范治疗＋中医辨证",
            "抗感染方案": "呼吸喹诺酮或 β-内酰胺类，待病原学调整",
            "中医方药": "麻杏石甘汤合千金苇茎汤加减",
            "中医特色疗法": "穴位贴敷",
            "老年患者延续治疗": "无",
            "病情监测与随访": "体温、呼吸、指氧每 4 小时，48~72 小时评估疗效",
        },
        "conditions": {
            "最高体温": {"section": "现病史", "field": "发热", "operator": "eq", "value": "有"},
            "中医方药": {"section": "诊疗计划", "field": "治疗路径选择", "operator": "in", "values": ["单用中医辨证治疗", "西医规范治疗＋中医辨证", "西医规范治疗基础上联合中医辨证治疗"]},
            "中医特色疗法": {"section": "诊疗计划", "field": "治疗路径选择", "operator": "in", "values": ["单用中医辨证治疗", "西医规范治疗＋中医辨证", "西医规范治疗基础上联合中医辨证治疗"]},
        },
        "card_examples": {
            "CURB-65评分": "72 岁、呼吸 26 次/分、BUN 6.8 mmol/L，CURB-65 计 2 分。",
            "PSI分级": "年龄 72 岁，合并糖尿病，PSI Ⅲ级。",
            "中医证候分型（3类8证）": "发热重、黄稠痰、舌红苔黄腻、脉滑数，辨为痰热壅肺证。",
            "中西医结合治疗策略": "轻中症，西医规范治疗基础上联合中医辨证治疗。",
            "社区获得性肺炎临床诊断标准": "社区发病，胸部 X 线示右下肺新发浸润影，伴发热、咳嗽、咳痰。",
            "穴位贴敷疗法": "取肺俞、天突、膻中，每日 1 次，10 天为 1 疗程。",
            "重症CAP主要标准与次要标准": "呼吸 32 次/分，PaO2/FiO2 230，符合重症 CAP。",
        },
    },
}


ILLNESS_BASIC_FIELDS = [
    {
        "field": "发病情况",
        "type": "textarea",
        "question": "发病情况",
        "reason": "时间、地点、起病缓急、前驱症状、诱因",
        "required": True,
        "group": "现病史基本要素",
        "placeholder": "请记录发病时间、地点、起病缓急、前驱症状、可能的原因或诱因",
    },
    {
        "field": "主要症状特点及发展变化",
        "type": "textarea",
        "question": "主要症状特点及发展变化",
        "reason": "部位、性质、持续时间、程度、缓解加剧因素、演变",
        "required": True,
        "group": "现病史基本要素",
        "placeholder": "按发生先后顺序描述主要症状的部位、性质、持续时间、程度、缓解或加剧因素及演变",
    },
    {
        "field": "伴随症状及与主症关系",
        "type": "textarea",
        "question": "伴随症状及与主症关系",
        "reason": "伴随症状及其与主要症状的先后、相互关系",
        "required": True,
        "group": "现病史基本要素",
        "placeholder": "记录伴随症状，并说明伴随症状与主要症状之间的相互关系",
    },
]


ILLNESS_EXAMPLES = {
    "前列腺癌": {
        "发病情况": "3 个月前无明显诱因出现排尿费力，逐渐加重，无明确前驱症状。",
        "主要症状特点及发展变化": "排尿困难进行性加重，表现为排尿等待、尿线变细、排尿不尽，伴夜尿增多；无肉眼血尿及骨痛。",
        "伴随症状及与主症关系": "尿频、尿急与排尿困难同时出现，无发热、腰痛及肉眼血尿。",
    },
    "社区获得性肺炎": {
        "发病情况": "5 天前受凉后出现发热、咳嗽，起病较急。",
        "主要症状特点及发展变化": "发热最高 39.2℃，伴阵发性咳嗽、黄稠痰，活动后稍感气促。",
        "伴随症状及与主症关系": "发热时伴畏寒、乏力，咳嗽与胸痛无明显关联。",
    },
}


CONCEPT_CARDS = {
    "B症状": {
        "name": "B症状",
        "title": "B症状：淋巴瘤三大全身症状",
        "定义": "B症状是淋巴瘤的三大全身症状，包括发热、盗汗、体重下降，提示肿瘤负荷较高、预后较差。",
        "要点": [
            "发热：体温超过38.5℃，且需排除感染等其他发热原因，才算 B 症状中的发热项。",
            "盗汗：夜间明显出汗、湿透衣物，不是普通出汗。",
            "体重下降：6个月内不明原因下降超过体重的10%，需排除节食、糖尿病等原因。",
        ],
        "临床意义": "B症状与预后相关，并决定 Ann Arbor 分期写 A 还是 B，因此问诊时必须重点确认。",
        "如何记录": "逐项记录有无发热、盗汗、体重下降，并写明是否已排除其他原因。",
        "易错点": "普通感冒发热、主观怕热或轻微出汗不能直接算 B 症状。",
        "示例": "近 6 个月体重下降 8 kg，伴夜间盗汗，体温 38.8℃，已排除感染。",
    },
    "LDH": {
        "name": "LDH",
        "title": "LDH：乳酸脱氢酶与肿瘤负荷",
        "定义": "LDH 是乳酸脱氢酶，存在于多种细胞内，细胞快速增殖或损伤时会释放入血。",
        "要点": [
            "参考范围：成人通常约 120~250 U/L，必须以本实验室正常上限为准。",
            "预后切点：LDH 高于本实验室正常上限，IPI 评分计 1 分；数值越高，常提示肿瘤负荷越大、增殖越快。",
            "临床意义：用于 DLBCL 危险分层、方案选择和疗效监测，是 IPI 的不良预后因素之一。",
        ],
        "病理生理": "淋巴瘤细胞增殖快、糖酵解旺盛，细胞破坏增多，使胞内 LDH 释放入血；肿瘤负荷越大，LDH 升高越明显。",
        "临床意义": "LDH 升高与较高肿瘤负荷和较差预后相关，是 IPI 的核心指标之一。",
        "如何记录": "记录具体数值、单位及本实验室正常上限，例如“LDH 320 U/L（正常上限 250 U/L）”。",
        "易错点": "不同实验室参考范围不同；溶血、肝脏疾病、心肌损伤等也可使 LDH 升高。",
        "示例": "LDH 320 U/L，高于本实验室正常上限 250 U/L。",
    },
    "ECOG评分": {
        "name": "ECOG评分",
        "title": "体力状态评分",
        "定义": "0~5 分评价患者活动能力",
        "临床意义": "判断治疗耐受性与预后",
        "如何记录": "0 活动正常，1 轻症，2 卧床<50%",
        "易错点": "与 Karnofsky 评分方向相反",
        "示例": "ECOG 1 分，能从事轻体力活动。",
    },
    "PSA": {
        "name": "PSA",
        "title": "前列腺特异抗原",
        "定义": "前列腺癌筛查与监测标志物",
        "临床意义": "用于早筛、危险分层与复发监测",
        "如何记录": "记录 tPSA、检测时间及年龄分层参考",
        "易错点": "炎症、导尿等也可致 PSA 升高",
        "示例": "tPSA 12.6 ng/mL。",
    },
    "Gleason评分": {
        "name": "Gleason评分",
        "title": "前列腺癌病理分级",
        "定义": "主要结构+次要结构评分相加",
        "临床意义": "决定 ISUP 分组与治疗强度",
        "如何记录": "如 4+5=9 分，ISUP 5 组",
        "易错点": "7 分需区分 3+4 与 4+3",
        "示例": "Gleason 4+5=9 分。",
    },
    "ADT": {
        "name": "ADT",
        "title": "雄激素剥夺治疗",
        "定义": "药物或手术去势降低雄激素",
        "临床意义": "前列腺癌内分泌治疗基础",
        "如何记录": "记录药物、剂型与睾酮水平",
        "易错点": "与去势抵抗概念不同",
        "示例": "戈舍瑞林 10.8 mg，每 12 周一次。",
    },
    "ARPI": {
        "name": "ARPI",
        "title": "雄激素受体通路抑制剂",
        "定义": "阿比特龙、恩扎卢胺等新型内分泌药",
        "临床意义": "强化内分泌治疗、延长生存",
        "如何记录": "记录具体药物及是否联用泼尼松",
        "易错点": "阿比特龙需与泼尼松联用",
        "示例": "恩扎卢胺 160 mg，每日一次。",
    },
    "IPI评分": {
        "name": "IPI评分",
        "title": "淋巴瘤国际预后指数",
        "定义": "年龄、LDH、ECOG、分期、结外受累",
        "临床意义": "评估侵袭性淋巴瘤预后",
        "如何记录": "逐项计分并给出总分与危险组",
        "易错点": "5 项各 1 分，总分 0~5",
        "示例": "IPI 3 分，高中危。",
    },
    "Ann Arbor分期": {
        "name": "Ann Arbor分期",
        "title": "淋巴瘤分期系统",
        "定义": "按受累区域及横膈两侧分期",
        "临床意义": "决定治疗策略与预后",
        "如何记录": "记录 I~IV 期及 B 症状",
        "易错点": "需结合全身症状标记 A/B",
        "示例": "Ann Arbor Ⅲ B 期。",
    },
    "GCB亚型": {
        "name": "GCB亚型",
        "title": "生发中心 B 细胞样亚型",
        "定义": "DLBCL 免疫组化分 GCB 与 non-GCB",
        "临床意义": "提示不同分子特征与预后",
        "如何记录": "按免疫组化套餐判读",
        "易错点": "GCB 与 non-GCB 非同一套标记",
        "示例": "免疫组化提示 GCB 亚型。",
    },
    "R-CHOP21方案": {
        "name": "R-CHOP21方案",
        "title": "DLBCL 一线化疗方案",
        "定义": "利妥昔单抗+环磷酰胺+多柔比星+长春新碱+泼尼松",
        "临床意义": "DLBCL 标准一线治疗",
        "如何记录": "记录周期数、剂量及疗程间隔",
        "易错点": "21 天为一个周期，需评估心功能",
        "示例": "R-CHOP21 方案，每 21 天一次。",
    },
    "CURB-65评分": {
        "name": "CURB-65评分",
        "title": "肺炎严重度评分",
        "定义": "意识、尿素氮、呼吸、血压、年龄",
        "临床意义": "评估社区获得性肺炎严重度",
        "如何记录": "逐项计分并说明是否住院",
        "易错点": "0~1 分可门诊，≥3 分高危",
        "示例": "CURB-65 计 2 分。",
    },
    "PSI分级": {
        "name": "PSI分级",
        "title": "肺炎严重指数分级",
        "定义": "按年龄、合并症、体征与检查评分",
        "临床意义": "肺炎严重度与治疗场所判断",
        "如何记录": "记录总分及 I~V 级",
        "易错点": "与 CURB-65 用途不同",
        "示例": "PSI Ⅲ级。",
    },
    "DRE": {
        "name": "DRE",
        "title": "直肠指检",
        "定义": "经直肠触诊前列腺",
        "临床意义": "发现结节、质地异常",
        "如何记录": "记录大小、质地、结节及压痛",
        "易错点": "不能单独作为前列腺癌筛查",
        "示例": "DRE 可及质硬结节。",
    },
    "PI-RADS": {
        "name": "PI-RADS",
        "title": "前列腺 MRI 评分",
        "定义": "前列腺多参数 MRI 1~5 分",
        "临床意义": "指导是否靶向穿刺",
        "如何记录": "记录病灶位置及评分",
        "易错点": "PI-RADS 3 分需结合其他指标",
        "示例": "PI-RADS 4 分。",
    },
    "ISUP分组": {
        "name": "ISUP分组",
        "title": "前列腺癌病理分组",
        "定义": "由 Gleason 评分转为 1~5 组",
        "临床意义": "危险分层核心指标",
        "如何记录": "记录 ISUP 分组与 Gleason",
        "易错点": "ISUP 5 组预后最差",
        "示例": "ISUP 5 组。",
    },
}


def upgrade_framework(framework: dict, disease: str) -> dict:
    """为现有/新生成的框架补齐模板类型、必填标记、示例和条件显示。"""
    framework = copy.deepcopy(framework or {})
    framework.setdefault("template_type", DEFAULT_TEMPLATE_TYPE)
    framework.setdefault("title", DEFAULT_TEMPLATE_TITLE)
    framework = _ensure_illness_structure(framework, disease)
    framework = _split_personal_family_history(framework)

    config = DISEASE_CONFIG.get(disease, {})
    required_by_section = config.get("required_by_section", GENERIC_REQUIRED_BY_SECTION)
    examples = config.get("examples", {})
    conditions = config.get("conditions", {})
    units = config.get("units", {})
    option_overrides = config.get("option_overrides", {})

    for section in framework.get("sections", []):
        section_name = section.get("name", "")
        required_fields = required_by_section.get(section_name, set())
        for item in section.get("items", []):
            field = item.get("field", "")
            if "required" not in item:
                item["required"] = field in required_fields
            if not item.get("example") and field in examples:
                item["example"] = examples[field]
            if field in conditions and not item.get("show_when"):
                item["show_when"] = copy.deepcopy(conditions[field])
            if item.get("type") == "number" and field in units:
                item["unit"] = units[field]
            if item.get("type") == "number" and field in GENERIC_UNITS and "unit" not in item:
                item["unit"] = GENERIC_UNITS[field]
            if field in option_overrides:
                item["options"] = copy.deepcopy(option_overrides[field])
            if not item.get("placeholder") and item.get("type") == "text":
                item["placeholder"] = item.get("example") or "请输入规范表述"
    return framework


def _ensure_illness_structure(framework: dict, disease: str) -> dict:
    """在现病史最前面固定插入发病情况、主要症状特点、伴随症状三大基本要素。"""
    sections = framework.setdefault("sections", [])
    target = next((section for section in sections if section.get("name") == "现病史"), None)
    if target is None:
        target = {"name": "现病史", "items": []}
        sections.insert(1, target)

    items = target.setdefault("items", [])
    generic_fields = {field["field"] for field in ILLNESS_BASIC_FIELDS}
    disease_examples = ILLNESS_EXAMPLES.get(disease, {})

    existing_by_field = {item.get("field"): item for item in items}
    generic_items = []
    for field in ILLNESS_BASIC_FIELDS:
        existing = existing_by_field.get(field["field"])
        if existing:
            # 保留审核人编辑过的 reason / sources / card，不用模板默认值覆盖。
            item = copy.deepcopy(existing)
            for key, value in field.items():
                item.setdefault(key, copy.deepcopy(value))
        else:
            item = copy.deepcopy(field)
        if not item.get("example") and disease_examples.get(item["field"]):
            item["example"] = disease_examples[item["field"]]
        generic_items.append(item)

    rest = [item for item in items if item.get("field") not in generic_fields]
    for item in rest:
        item.setdefault("group", "疾病重点问诊")
    target["items"] = generic_items + rest
    return framework


def _split_personal_family_history(framework: dict) -> dict:
    """把旧的「个人史家族史」拆成「个人史」和「家族史」两个段落。"""
    sections = framework.get("sections", [])
    new_sections = []
    for section in sections:
        if section.get("name") != "个人史家族史":
            new_sections.append(section)
            continue
        personal = {"name": "个人史", "items": []}
        family = {"name": "家族史", "items": []}
        for item in section.get("items", []):
            field = item.get("field", "")
            question = item.get("question", "")
            if field in FAMILY_HISTORY_FIELDS or "家族" in field or "家族" in question or "亲属" in question:
                family["items"].append(item)
            else:
                personal["items"].append(item)
        if personal["items"]:
            new_sections.append(personal)
        if family["items"]:
            new_sections.append(family)
    framework["sections"] = new_sections
    return framework


def upgrade_cards(cards: list[dict], disease: str) -> list[dict]:
    """为知识卡片补齐可直接套用的示例，便于卡片跳转时学习。"""
    card_examples = DISEASE_CONFIG.get(disease, {}).get("card_examples", {})
    cards = copy.deepcopy(cards or [])
    for card in cards:
        if not card.get("示例"):
            card["示例"] = card_examples.get(card.get("name", ""), "")
    return cards


def ensure_concept_cards(framework: dict, cards: list[dict]) -> list[dict]:
    """给问诊项里出现的缩写/专业概念自动补知识卡片，并回填 card 引用。"""
    cards = copy.deepcopy(cards or [])
    existing = {card.get("name"): card for card in cards}

    for section in framework.get("sections", []):
        for item in section.get("items", []):
            text = " ".join(
                [
                    str(item.get("field", "")),
                    str(item.get("question", "")),
                    str(item.get("reason", "")),
                ]
            )
            for concept_name, concept in CONCEPT_CARDS.items():
                if concept_name not in text:
                    continue
                if item.get("card") and item["card"] in existing:
                    continue
                if concept_name in existing:
                    item["card"] = concept_name
                    continue
                new_card = copy.deepcopy(concept)
                cards.append(new_card)
                existing[concept_name] = new_card
                item["card"] = concept_name
    return cards


def is_item_visible(item: dict, answers: dict) -> bool:
    condition = item.get("show_when")
    if not condition:
        return True
    value = answers.get((condition.get("section"), condition.get("field")))
    operator = condition.get("operator", "eq")

    if operator == "not_empty":
        return value not in (None, "", [])
    if operator == "in":
        expected = condition.get("values", [])
        if isinstance(value, list):
            return any(part in expected for part in value)
        return value in expected
    if operator == "eq":
        return str(value) == str(condition.get("value"))
    if operator == "gte":
        try:
            return float(value) >= float(condition.get("value"))
        except (TypeError, ValueError):
            return False
    return True
