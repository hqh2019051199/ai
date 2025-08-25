import re
import json

from config import create_sync_client_qw
from app.library.tone import TONE_LIST


def tone_filter(text):
    """语气词过滤"""
    errors = []
    client = create_sync_client_qw()
    # 模型检查
    model = "qwen3-235b-a22b"
    # model = "qwen3-235b-a22b-instruct-2507"

    prompt = """
        用户输入: {text}
        语气词列表: {tone_list}
        找出用户输入文本中所有的语气词, 并严格按照如下格式返回:
        ```json
            [
                {
                    "word": "啊",
                    "start": 4,
                    "end": 5,
                }, 
                {
                    "word": "啦",
                    "start": 6,
                    "end": 7,
                }, 
                ......
            ]
        ```
    """.replace("{tone_list}", json.dumps(TONE_LIST, ensure_ascii=False))

    messages = [{
            "role": "system",
            "content": "你是一个专业的文本审查助手"
        }, {
            "role": "user",
            "content": prompt.replace("{text}", text)
        }]

    api_params = {
        "model": model,
        "messages": messages,
        "stream": False,
        "temperature": 0.7,
    }

    api_params["extra_body"] = {"enable_thinking": False}

    response = client.chat.completions.create(**api_params)
    print('response ==============================> ', response)

    res = response.choices[0].message.content

    pattern = r'```json\s*(.*?)\s*```'
    matches = re.findall(pattern, res, re.DOTALL)
    res_list = []
    if matches:
        res =  matches[0].strip()
    if res:
        res = json.loads(res)
        for tone_word in res:
            fix_word = _fix_indices(tone_word, text, search_radius=5)
            res_list.append(fix_word)

    return res_list


def typos_correct(text):
    """错别字纠正"""
    client = create_sync_client_qw()
    # 模型检查
    model = "qwen3-235b-a22b"
    # model = "qwen3-235b-a22b-instruct-2507"

    prompt = """
        用户输入: {text}
        找出用户输入文本中存在的错别字词或者错误表述, 并严格按照如下格式返回:
        ```json
            [
                {
                    "word": "吃烦",
                    "correct_word": "吃饭",
                    "start": 4,
                    "end": 6,
                }, 
                ......
            ]
        ```
    """.replace("{tone_list}", json.dumps(TONE_LIST, ensure_ascii=False))

    messages = [{
            "role": "system",
            "content": "你是一个专业的文本审查助手"
        }, {
            "role": "user",
            "content": prompt.replace("{text}", text)
        }]

    api_params = {
        "model": model,
        "messages": messages,
        "stream": False,
        "temperature": 0.6,
    }

    api_params["extra_body"] = {"enable_thinking": False}

    response = client.chat.completions.create(**api_params)
    print('response ==============================> ', response)

    res = response.choices[0].message.content

    pattern = r'```json\s*(.*?)\s*```'
    matches = re.findall(pattern, res, re.DOTALL)
    res_list = []
    if matches:
        res =  matches[0].strip()
    if res:
        res = json.loads(res)
        print('res ==============================> ', res)
        for error_word in res:
            fix_word = _fix_indices(error_word, text, search_radius=5)
            res_list.append(fix_word)

    return res_list


def sensitive_filter(text, sensitive_words):
    """敏感词过滤"""
    errors = []
    client = create_sync_client_qw()
    # 模型检查
    model = "qwen3-235b-a22b"
    # model = "qwen3-235b-a22b-instruct-2507"

    prompt = """
        用户输入: {text}
        语气词列表: {sensitive_words}
        找出用户输入文本中所有的敏感词, 并严格按照如下格式返回:
        ```json
            [
                {
                    "word": "你是猪",
                    "start": 4,
                    "end": 7,
                }, 
                {
                    "word": "我不是猪",
                    "start": 10,
                    "end": 14,
                }, 
                ......
            ]
        ```
    """.replace("{sensitive_words}", json.dumps(sensitive_words, ensure_ascii=False))

    messages = [{
            "role": "system",
            "content": "你是一个专业的文本审查助手"
        }, {
            "role": "user",
            "content": prompt.replace("{text}", text)
        }]

    api_params = {
        "model": model,
        "messages": messages,
        "stream": False,
        "temperature": 0.7,
    }

    api_params["extra_body"] = {"enable_thinking": False}

    response = client.chat.completions.create(**api_params)
    print('response ==============================> ', response)

    res = response.choices[0].message.content

    pattern = r'```json\s*(.*?)\s*```'
    matches = re.findall(pattern, res, re.DOTALL)
    res_list = []
    if matches:
        res =  matches[0].strip()
    if res:
        res = json.loads(res)
        for tone_word in res:
            fix_word = _fix_indices(tone_word, text, search_radius=5)
            res_list.append(fix_word)

    return res_list



def _fix_indices(word, text, search_radius=5):
    word_content = word['word']
    start = word['start']
    end = word['end']

    # 如果当前位置匹配正确就直接返回
    print(text[start:end])
    if text[start:end] == word_content:
        return word

    # 在[start-search_radius, end+search_radius]范围内搜索 word
    found = False
    left = max(0, start - search_radius)
    right = min(len(text), end + search_radius)
    print(f"🔍 在范围 {left}-{right} 内搜索 '{word_content}'")

    for i in range(left, right - len(word_content) + 1):
        print(f"🔍 检查位置 {i}")
        print(text[i:i + len(word_content)])
        if text[i:i + len(word_content)] == word_content:
            word['start'] = i
            word['end'] = i + len(word_content)
            found = True
            break

    if not found:
        print(f"⚠️ 无法在文本中找到 '{word_content}' (原始范围: {start}-{end})")

    return word

