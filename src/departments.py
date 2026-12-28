# -*- coding: utf-8 -*-
"""科室与病种导航配置，参考国内医院临床分科与常见病种分类，可随时编辑。"""

DEPARTMENTS = [
    {
        "name": "泌尿外科",
        "icon": "🫘",
        "categories": [
            {"name": "泌尿系肿瘤", "diseases": ["前列腺癌", "膀胱癌", "肾癌", "肾盂输尿管癌"]},
            {"name": "尿石症", "diseases": ["肾结石", "输尿管结石"]},
            {"name": "前列腺与尿控", "diseases": ["前列腺增生", "前列腺炎", "压力性尿失禁"]},
        ],
    },
    {
        "name": "呼吸与危重症医学科",
        "icon": "🫁",
        "categories": [
            {"name": "呼吸道感染", "diseases": ["社区获得性肺炎", "重症肺炎", "肺结核"]},
            {"name": "气道疾病", "diseases": ["慢性阻塞性肺疾病", "支气管哮喘", "支气管扩张"]},
            {"name": "间质性肺病", "diseases": ["特发性肺纤维化", "结节病"]},
            {"name": "肺血管病", "diseases": ["肺栓塞", "肺动脉高压"]},
            {"name": "肺肿瘤", "diseases": ["肺癌"]},
        ],
    },
    {
        "name": "心血管内科",
        "icon": "❤️",
        "categories": [
            {"name": "冠心病", "diseases": ["心绞痛", "急性心肌梗死"]},
            {"name": "心力衰竭与心肌病", "diseases": ["心力衰竭", "扩张型心肌病", "肥厚型心肌病"]},
            {"name": "心律失常", "diseases": ["心房颤动", "室性心律失常"]},
            {"name": "高血压", "diseases": ["原发性高血压", "继发性高血压"]},
        ],
    },
    {
        "name": "消化内科",
        "icon": "🫃",
        "categories": [
            {"name": "食管疾病", "diseases": ["胃食管反流病"]},
            {"name": "胃十二指肠疾病", "diseases": ["消化性溃疡", "慢性胃炎"]},
            {"name": "肠道疾病", "diseases": ["炎症性肠病", "肠易激综合征"]},
            {"name": "肝胆疾病", "diseases": ["肝硬化", "自身免疫性肝病"]},
            {"name": "胰腺疾病", "diseases": ["急性胰腺炎", "慢性胰腺炎"]},
        ],
    },
    {
        "name": "内分泌科",
        "icon": "🩸",
        "categories": [
            {"name": "糖尿病与代谢", "diseases": ["糖尿病", "肥胖症", "血脂异常"]},
            {"name": "甲状腺疾病", "diseases": ["甲状腺功能亢进症", "甲状腺功能减退症", "甲状腺结节"]},
            {"name": "骨代谢疾病", "diseases": ["骨质疏松症", "甲状旁腺功能亢进症"]},
        ],
    },
    {
        "name": "血液科",
        "icon": "🧬",
        "categories": [
            {"name": "淋巴瘤", "diseases": ["弥漫大B细胞淋巴瘤", "滤泡性淋巴瘤", "套细胞淋巴瘤", "霍奇金淋巴瘤", "外周T细胞淋巴瘤"]},
            {"name": "白血病", "diseases": ["急性髓系白血病", "急性淋巴细胞白血病", "慢性淋巴细胞白血病", "慢性髓性白血病"]},
            {"name": "浆细胞疾病", "diseases": ["多发性骨髓瘤", "淀粉样变性"]},
            {"name": "贫血与出凝血疾病", "diseases": ["缺铁性贫血", "再生障碍性贫血", "免疫性血小板减少症"]},
        ],
    },
    {
        "name": "肾内科",
        "icon": "💧",
        "categories": [
            {"name": "肾小球疾病", "diseases": ["肾病综合征", "IgA肾病", "膜性肾病"]},
            {"name": "肾小管间质疾病", "diseases": ["急性间质性肾炎", "慢性间质性肾炎"]},
            {"name": "慢性肾脏病与透析", "diseases": ["慢性肾脏病", "尿毒症"]},
        ],
    },
    {
        "name": "神经内科",
        "icon": "🧠",
        "categories": [
            {"name": "脑血管病", "diseases": ["脑梗死", "脑出血", "短暂性脑缺血发作"]},
            {"name": "癫痫与运动障碍", "diseases": ["癫痫", "帕金森病"]},
            {"name": "头痛与认知障碍", "diseases": ["偏头痛", "阿尔茨海默病"]},
            {"name": "神经免疫", "diseases": ["重症肌无力", "多发性硬化"]},
        ],
    },
    {
        "name": "骨科",
        "icon": "🦴",
        "categories": [
            {"name": "创伤", "diseases": ["骨折", "关节脱位"]},
            {"name": "关节外科", "diseases": ["骨关节炎", "股骨头坏死"]},
            {"name": "脊柱外科", "diseases": ["腰椎间盘突出症", "颈椎病"]},
        ],
    },
    {
        "name": "肿瘤内科",
        "icon": "🎗️",
        "categories": [
            {"name": "消化道肿瘤", "diseases": ["胃癌", "结直肠癌", "肝癌", "食管癌"]},
            {"name": "乳腺肿瘤", "diseases": ["乳腺癌"]},
            {"name": "其他实体瘤", "diseases": ["胰腺癌"]},
        ],
    },
    {
        "name": "普外科",
        "icon": "🩺",
        "categories": [
            {"name": "肝胆胰脾", "diseases": ["胆囊结石", "胆总管结石"]},
            {"name": "胃肠外科", "diseases": ["阑尾炎", "肠梗阻"]},
            {"name": "疝与腹壁", "diseases": ["腹股沟疝", "切口疝"]},
        ],
    },
    {
        "name": "妇产科",
        "icon": "🤰",
        "categories": [
            {"name": "产科", "diseases": ["妊娠期高血压", "妊娠期糖尿病"]},
            {"name": "妇科肿瘤", "diseases": ["子宫肌瘤", "宫颈癌", "卵巢癌", "子宫内膜癌"]},
            {"name": "生殖内分泌", "diseases": ["多囊卵巢综合征", "异常子宫出血"]},
        ],
    },
]


def all_departments():
    return DEPARTMENTS


def get_department(name: str):
    return next((d for d in DEPARTMENTS if d["name"] == name), None)


def department_diseases(dept: dict):
    if "categories" in dept:
        return [disease for category in dept["categories"] for disease in category["diseases"]]
    return dept.get("diseases", [])


def department_categories(dept: dict):
    return dept.get("categories", [])


def category_diseases(dept: dict, category_name: str):
    for category in department_categories(dept):
        if category["name"] == category_name:
            return category["diseases"]
    return []


def department_of(disease: str):
    for dept in DEPARTMENTS:
        if disease in department_diseases(dept):
            return dept["name"]
    return None


def category_of(disease: str):
    for dept in DEPARTMENTS:
        for category in department_categories(dept):
            if disease in category["diseases"]:
                return category["name"]
    return None


def category_generic_disease(category_name: str):
    return f"{category_name}（通用）"


def all_diseases():
    return [(dept["name"], disease) for dept in DEPARTMENTS for disease in department_diseases(dept)]
