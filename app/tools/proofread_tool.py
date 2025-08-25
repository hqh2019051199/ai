import re
import concurrent.futures
from collections import defaultdict
from transformers import pipeline
import ahocorasick  # 用于高效字符串匹配
from app.library.rule_base import political_rules, political_terms, grammar_rules
from app.library.sensitive_lexicon import core_terms, conditional_terms, variants_terms
from config import create_sync_client_qw
import json


class PoliticalTermChecker:
    def __init__(self):
        # 初始化政治术语库
        self.political_terms = political_terms
        self._build_term_index()
        
        # 政治规则库
        self.political_rules = political_rules

        # 初始化模型
        self.model_name = "qwen3-235b-a22b"
        self.client = create_sync_client_qw()

    def _build_term_index(self):
        """构建术语快速索引"""
        self.term_automaton = ahocorasick.Automaton()
        for term, data in self.political_terms.items():
            self.term_automaton.add_word(term, (term, "main"))
            for alias in data["alias"]:
                self.term_automaton.add_word(alias, (term, "alias"))
            for error in data["常见错误"]:
                self.term_automaton.add_word(error, (term, "error"))
        self.term_automaton.make_automaton()

    def check_terms(self, text):
        """政治术语检测"""
        results = []
        for end, (term, typ) in self.term_automaton.iter(text):
            start = end - len(term) + 1
            if typ == "error":
                results.append({
                    "type": "political_term_error",
                    "error": term,
                    "correction": self.political_terms[term].get("correction", term),
                    # "position": (start, end)
                })
        return results

    def check_rules(self, text):
        """政治规则检测"""
        errors = []
        print("text::::", text)
        for rule in self.political_rules:
            for match in rule["pattern"].finditer(text):
                errors.append({
                    "type": "political_rule",
                    "error": match.group(),
                    "correction": rule["correction"],
                    # "position": match.span()
                })
        return errors

class GrammarChecker:
    def __init__(self):
        self.grammar_rules = grammar_rules
        self.model_name = "qwen3-235b-a22b"
        self.client = create_sync_client_qw()

    def check(self, text):
        """语法错误检测"""
        errors = []
        # 规则检查
        for rule in self.grammar_rules:
            for match in rule["pattern"].finditer(text):
                errors.append({
                    "type": "grammar_rule",
                    "error": match.group(),
                    "correction": match.expand(rule["correction"]),
                    # "position": match.span()
                })
        
        # 模型检查
        model = self.model_name

        prompt = """
                    用户输入: {text}
                    请检查用户输入的文本中是否存在语法错误，并给出修正建议。返回一个列表, 列表中的元素为字典, 每个字典代表一个错误.
                    严格以如下格式输出:
                    [
                        {
                            "error": "",
                            "correction": ""
                        },
                    ]
                """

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
            "temperature": 0.95,
        }

        api_params["extra_body"] = {"enable_thinking": False}

        response = self.client.chat.completions.create(**api_params)
        print('response ==============================> ', response)

        res = response.choices[0].message.content

        print('full_result ==============================> ', res)
        pattern = r'```json\s*(.*?)\s*```'
        matches = re.findall(pattern, res, re.DOTALL)
        if matches:
            res =  matches[0].strip()
        if res:
            try:
                res = json.loads(res)
                for err in res:
                    errors.append({
                        "type": "grammar_model",
                        "error": err["error"],
                        "correction": err["correction"],
                    })
            except json.JSONDecodeError as e:
                print(f"JSON 解码错误: {e}")

        return errors


class SpellChecker:
    def __init__(self):
        self.model_name = "qwen3-235b-a22b"
        self.client = create_sync_client_qw()

    def check(self, text):
        """拼写检查"""
        errors = []

        # 模型检查
        model = self.model_name

        prompt = """
                用户输入: {text}
                请检查用户输入的文本中是否存在拼写错误，并给出修正建议。返回一个列表, 列表中的元素为字典, 每个字典代表一个错误.
                严格以如下格式输出:
                [{
                    "error": "",
                    "correction": ""
                }]
            """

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
            "temperature": 0.95,
        }

        api_params["extra_body"] = {"enable_thinking": False}

        response = self.client.chat.completions.create(**api_params)
        print('response ==============================> ', response)

        res = response.choices[0].message.content

        print('full_result ==============================> ', res)
        pattern = r'```json\s*(.*?)\s*```'
        matches = re.findall(pattern, res, re.DOTALL)
        if matches:
            res =  matches[0].strip()
        if res:
            try:
                res = json.loads(res)
                for err in res:
                    errors.append({
                        "type": "spell_model",
                        "error": err["error"],
                        "correction": err["correction"],
                    })
            except json.JSONDecodeError as e:
                print(f"JSON 解码错误: {e}")
           
        return errors


class SensitiveWordDetector:
    def __init__(self):
        # 多级敏感词库
        self.sensitive_words = {
            "core": set(core_terms),  # 核心敏感词
            "conditional": set(conditional_terms),  # 条件敏感词
            "variants": set(variants_terms)  # 变体敏感词
        }
        self._build_automaton()

        self.model_name = "qwen3-235b-a22b"
        self.client = create_sync_client_qw()
        

    def _build_automaton(self):
        """构建AC自动机"""
        self.automaton = ahocorasick.Automaton()
        for category, words in self.sensitive_words.items():
            for word in words:
                self.automaton.add_word(word, (word, category))
        self.automaton.make_automaton()

    def detect(self, text):
        """敏感词检测"""

        # 精确匹配
        exact_matches = []
        for end, (word, cat) in self.automaton.iter(text):
            start = end - len(word) + 1
            exact_matches.append({
                "word": word,
                "category": cat,
            })
        
        # 语义检测
        semantic_result = []
        model = self.model_name
        print('model ==============================> ', model)

        prompt = """
                用户输入: {text}
                敏感词列表: {core_terms + conditional_terms + variants_terms}
                请检查用户输入的文本中是否存在敏感词，并给出修正建议。返回一个列表, 列表中的元素为字典, 每个字典代表一个错误.
                严格以如下格式输出:
                [{
                    "error": "",
                    "correction": ""
                }]
            """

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
            "temperature": 0.95,
        }

        api_params["extra_body"] = {"enable_thinking": False}

        response = self.client.chat.completions.create(**api_params)
        print('response ==============================> ', response)

        res = response.choices[0].message.content

        print('full_result ==============================> ', res)
        pattern = r'```json\s*(.*?)\s*```'
        matches = re.findall(pattern, res, re.DOTALL)
        if matches:
            res =  matches[0].strip()
        if res:
            try:
                res = json.loads(res)
                for err in res:
                    semantic_result.append({
                        "type": "spell_model",
                        "error": err["error"],
                        "correction": err["correction"],
                    })
            except json.JSONDecodeError as e:
                print(f"JSON 解码错误: {e}")
        
        return {
            "exact_matches": exact_matches,
            "semantic_risk": semantic_result
        }

class TextProofreadingSystem:
    def __init__(self):
        self.political_checker = PoliticalTermChecker()
        self.grammar_checker = GrammarChecker()
        self.spell_checker = SpellChecker()
        self.sensitive_detector = SensitiveWordDetector()
        
        # 缓存系统
        self.cache = defaultdict(dict)

    def preprocess(self, text):
        """文本预处理"""
        # 标准化、分词等
        return text.strip()

    def parallel_check(self, text):
        """并行检测"""
        with concurrent.futures.ThreadPoolExecutor() as executor:
            political_future1 = executor.submit(
                self.political_checker.check_terms, text)
            political_future2 = executor.submit(
                self.political_checker.check_rules, text)
            
            grammar_future = executor.submit(
                self.grammar_checker.check, text)

            spell_future = executor.submit(
                self.spell_checker.check, text)

            sensitive_future = executor.submit(
                self.sensitive_detector.detect, text)
            
            return {
                "political": political_future1.result() + political_future2.result(),
                "grammar": grammar_future.result(),
                "spell": spell_future.result(),
                "sensitive": sensitive_future.result()
            }

    def integrate_results(self, results):
        """结果整合与排序"""
        # 按错误类型分类
        error_groups = defaultdict(list)
        
        # 政治类错误
        for error in results["political"]:
            error_groups["political"].append(error)
            
        # 语法类错误
        for error in results["grammar"]:
            error_groups["grammar"].append(error)
            
        # 拼写建议
        if results["spell"]:
            error_groups["spell"].append(results["spell"])
            
        # 敏感词
        if results["sensitive"]["exact_matches"] or results["sensitive"]["semantic_risk"]:
            error_groups["sensitive"].append(results["sensitive"])
            
        return dict(error_groups)

    def proofread(self, text):
        """主校对流程"""
        # 预处理
        cleaned_text = self.preprocess(text)
        
        # 检查缓存
        if cleaned_text in self.cache:
            return self.cache[cleaned_text]
        
        # 并行检测
        raw_results = self.parallel_check(cleaned_text)
        
        # 结果整合
        final_results = self.integrate_results(raw_results)
        
        # 缓存结果
        self.cache[cleaned_text] = final_results
        return final_results

    def update_models(self):
        """模型更新接口"""
        # 这里可以添加定时更新逻辑
        pass
