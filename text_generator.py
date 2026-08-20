"""
书法文案生成器
支持本地模板生成和可选的大语言模型API生成（DeepSeek/SiliconFlow等OpenAI兼容接口）
"""

import random
import json
import requests

# ==================== 常用汉字-含义映射表 ====================
CHARACTER_DICT = {
    "懒": {"keyword": "懒惰", "type": "negative"},
    "贪": {"keyword": "贪婪", "type": "negative"},
    "怒": {"keyword": "愤怒", "type": "negative"},
    "愁": {"keyword": "忧愁", "type": "negative"},
    "骄": {"keyword": "骄傲", "type": "negative"},
    "怠": {"keyword": "怠慢", "type": "negative"},
    "躁": {"keyword": "躁动", "type": "negative"},
    "悔": {"keyword": "悔恨", "type": "negative"},
    "疑": {"keyword": "猜疑", "type": "negative"},
    "妄": {"keyword": "妄想", "type": "negative"},
    "懦": {"keyword": "懦弱", "type": "negative"},
    "卑": {"keyword": "自卑", "type": "negative"},
    "馁": {"keyword": "气馁", "type": "negative"},
    "惰": {"keyword": "惰性", "type": "negative"},
    "哀": {"keyword": "悲哀", "type": "negative"},
    "怨": {"keyword": "怨恨", "type": "negative"},
    "嫉": {"keyword": "嫉妒", "type": "negative"},
    "伪": {"keyword": "虚伪", "type": "negative"},
    "浮": {"keyword": "浮躁", "type": "negative"},
    "愁": {"keyword": "愁苦", "type": "negative"},
    "惧": {"keyword": "恐惧", "type": "negative"},
    "怯": {"keyword": "胆怯", "type": "negative"},
    "颓": {"keyword": "颓废", "type": "negative"},
    "丧": {"keyword": "沮丧", "type": "negative"},
    "烦": {"keyword": "烦躁", "type": "negative"},
    "忧": {"keyword": "忧虑", "type": "negative"},
    "骄": {"keyword": "骄纵", "type": "negative"},
    "奢": {"keyword": "奢靡", "type": "negative"},
    "怯": {"keyword": "怯懦", "type": "negative"},
    "狭": {"keyword": "狭隘", "type": "negative"},
    "漠": {"keyword": "冷漠", "type": "negative"},
    "偏": {"keyword": "偏执", "type": "negative"},
    "执": {"keyword": "固执", "type": "negative"},
    "迷": {"keyword": "迷茫", "type": "negative"},
    "困": {"keyword": "困顿", "type": "negative"},
    "乏": {"keyword": "匮乏", "type": "negative"},
    "散": {"keyword": "涣散", "type": "negative"},
    "废": {"keyword": "荒废", "type": "negative"},
    "虚": {"keyword": "虚妄", "type": "negative"},
    "躁": {"keyword": "急躁", "type": "negative"},
}

# ==================== 模板组件库 ====================

# 开头短语
OPENINGS = [
    "同志们！",
    "朋友们！",
    "同志们，朋友们！",
    "各位同志！",
    "战友们！",
    "同志们，战友们！",
]

# 问题触发因素
TRIGGERS = [
    "陷入负面心情",
    "遭遇挫折困境",
    "面对艰难险阻",
    "放松思想警惕",
    "丧失前进斗志",
    "被消极情绪笼罩",
    "迷失前进方向",
    "遭遇人生低谷",
    "面对重重困难",
    "放松自我要求",
]

# 问题陈述模板
PROBLEM_TEMPLATES = [
    "人一旦{trigger}，就容易滋生{keyword}！",
    "当{trigger}，{keyword}便乘虚而入！",
    "一旦{trigger}，{keyword}就会悄然蔓延！",
    "人若{trigger}，{keyword}便如杂草丛生！",
    "当人{trigger}，{keyword}便趁势滋长！",
    "一旦开始{trigger}，{keyword}便难以遏制！",
    "人一旦{trigger}，便容易陷入{keyword}的泥潭！",
    "当{trigger}占据心头，{keyword}便肆意生长！",
]

# 后果短语对 (effect1, effect2)
CONSEQUENCES = [
    ("消磨斗志", "阻碍奋斗"),
    ("腐蚀意志", "瓦解决心"),
    ("吞噬激情", "麻痹神经"),
    ("消散热情", "磨灭信念"),
    ("侵蚀精神", "消解力量"),
    ("吞噬理想", "消融信念"),
    ("消磨毅力", "瓦解意志"),
    ("腐蚀品格", "消弭志气"),
    ("侵蚀灵魂", "消磨锐气"),
    ("吞噬希望", "消散豪情"),
]

# 后果陈述模板
CONSEQUENCE_TEMPLATES = [
    "{keyword}{e1}，{e2}！",
    "{keyword}{e1}，更{e2}！",
    "{keyword}不仅{e1}，还{e2}！",
]

# 呼吁前缀
WARNING_PREFIXES = [
    "切莫被坏情绪裹挟",
    "切莫让消极吞噬斗志",
    "切莫向困难低头",
    "切莫被{keyword}拖垮",
    "切莫让颓废占据心头",
    "切莫被消极念头支配",
    "切莫让{keyword}吞噬意志",
    "切莫在困境中沉沦",
]

# 正能量行动短语对 (action1, action2)
POSITIVE_ACTIONS = [
    ("自力更生", "艰苦奋斗"),
    ("奋发图强", "勇往直前"),
    ("砥砺前行", "百折不挠"),
    ("自强不息", "砥砺奋进"),
    ("迎难而上", "坚忍不拔"),
    ("昂首阔步", "勇毅前行"),
    ("振奋精神", "开拓进取"),
    ("坚定信念", "砥砺斗志"),
    ("重整旗鼓", "奋起直追"),
    ("奋发有为", "锐意进取"),
]

# 行动号召模板
ACTION_TEMPLATES = [
    "{prefix}，振作精神，{a1}，{a2}！",
    "{prefix}，挺起脊梁，{a1}，{a2}！",
    "{prefix}，昂扬斗志，{a1}，{a2}！",
    "{prefix}，重整旗鼓，{a1}，{a2}！",
    "{prefix}，振奋精神，{a1}，{a2}！",
]

# 结尾口号（可选）
CLOSINGS = [
    "",
    "奋斗不止，生生不息！",
    "前进路上，我们不屈不挠！",
    "前路漫漫，唯有奋斗！",
    "征途之上，唯有前行！",
    "道阻且长，行则将至！",
]


def get_character_info(character):
    """从字典中获取汉字信息，找不到则返回None"""
    return CHARACTER_DICT.get(character)


def generate_local(character, meaning=None):
    """
    使用本地模板系统生成书法文案
    character: 要写的汉字（如"懒"）
    meaning: 可选，手动输入的含义（如"懒惰"），如果为None则从字典查找
    """
    info = get_character_info(character)
    if info:
        keyword = info["keyword"]
    elif meaning:
        keyword = meaning
    else:
        keyword = character

    opening = random.choice(OPENINGS)
    trigger = random.choice(TRIGGERS)
    problem = random.choice(PROBLEM_TEMPLATES).format(trigger=trigger, keyword=keyword)

    effect = random.choice(CONSEQUENCES)
    consequence = random.choice(CONSEQUENCE_TEMPLATES).format(
        keyword=keyword, e1=effect[0], e2=effect[1]
    )

    prefix_template = random.choice(WARNING_PREFIXES)
    prefix = prefix_template.format(keyword=keyword)
    action = random.choice(POSITIVE_ACTIONS)
    action_template = random.choice(ACTION_TEMPLATES)
    template_verbs = ["振作精神", "挺起脊梁", "昂扬斗志", "重整旗鼓", "振奋精神"]
    chosen_verb = next((v for v in template_verbs if v in action_template), "")
    for _ in range(5):
        if chosen_verb not in action[0] and chosen_verb not in action[1]:
            break
        action = random.choice(POSITIVE_ACTIONS)
    call_to_action = action_template.format(
        prefix=prefix, a1=action[0], a2=action[1]
    )

    closing = random.choice(CLOSINGS)

    parts = [opening, problem, consequence, call_to_action]
    if closing:
        parts.append(closing)

    return "".join(parts)


def generate_multiple(character, meaning=None, count=3):
    """生成多条不重复的文案"""
    results = []
    seen = set()
    attempts = 0
    while len(results) < count and attempts < count * 10:
        text = generate_local(character, meaning)
        if text not in seen:
            seen.add(text)
            results.append(text)
        attempts += 1
    return results


def generate_with_api(character, meaning, api_url, api_key, model_name):
    """
    使用OpenAI兼容的大语言模型API生成文案
    支持DeepSeek、SiliconFlow等平台
    """
    system_prompt = (
        "你是一位专业的书法文案创作者，擅长写有年代感、正能量的书法配文。"
        "文案风格要求：以'同志们'开头，充满革命年代的正能量色彩，"
        "讨论汉字所代表的负面品质的危害，然后呼吁大家振作精神、积极奋斗。"
        "文案要简短有力，不超过100字，使用感叹号结尾。"
        "常用词汇：自力更生、艰苦奋斗、奋发图强、砥砺前行、百折不挠等。"
    )

    user_prompt = f'请为书法字"{character}"写一段正能量文案。'
    if meaning:
        user_prompt += f'这个字代表"{meaning}"的含义。'
    user_prompt += '要求有年代感、正能量色彩，风格类似：同志们！人一旦陷入负面心情，就容易滋生懒惰！懒惰消磨斗志，阻碍奋斗！切莫被坏情绪裹挟，振作精神，自力更生，艰苦奋斗！'

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": model_name,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.8,
        "max_tokens": 200,
        "stream": False,
    }

    try:
        response = requests.post(api_url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"].strip()
        return content
    except requests.exceptions.Timeout:
        raise Exception("API请求超时，请检查网络连接")
    except requests.exceptions.ConnectionError:
        raise Exception("无法连接API服务器，请检查网络")
    except requests.exceptions.HTTPError as e:
        raise Exception(f"API请求失败: {e}")
    except (KeyError, IndexError) as e:
        raise Exception(f"API返回格式异常: {e}")
    except Exception as e:
        raise Exception(f"生成失败: {e}")


def generate(character, meaning=None, mode="local", api_config=None):
    """
    统一生成入口
    mode: "local" 使用本地模板, "api" 使用大模型API
    api_config: dict with keys: api_url, api_key, model_name
    """
    if mode == "api" and api_config:
        return generate_with_api(
            character,
            meaning,
            api_config.get("api_url", ""),
            api_config.get("api_key", ""),
            api_config.get("model_name", ""),
        )
    else:
        return generate_local(character, meaning)
