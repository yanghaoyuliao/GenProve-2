"""
BioASQ 数据集处理脚本
功能：将每个问题的 snippets 按 document 分组，合并相同 document 下的 text，
      智能去重（跳过已包含在已合并文本中的 text），输出为 jsonl 文件。
"""

import json
import re
import sys


def normalize_for_compare(text: str) -> str:
    """
    用于【包含关系判断】的标准化：
    - 去首尾空白
    - 统一空格
    - 去除所有末尾标点（句号、逗号等）以消除有无标点带来的误判
    """
    text = text.strip()
    text = re.sub(r'\s+', ' ', text)
    text = text.rstrip('.,;:!? ')
    return text


def ensure_sentence_end(text: str) -> str:
    """
    确保文本末尾有句号。
    若已有句尾标点（.!?）则不重复添加。
    """
    text = text.strip()
    if text and text[-1] not in '.!?':
        text += '.'
    return text


def is_contained(short: str, long_text: str) -> bool:
    """
    判断 short 是否包含在 long_text 中（均标准化后比较）。
    """
    return normalize_for_compare(short) in normalize_for_compare(long_text)


def merge_texts(texts: list) -> str:
    """
    合并文本列表：
    1. 标准化后去除完全重复的文本
    2. 按文本长度升序排列，便于短文本优先被判断为被包含
    3. 逐条检查包含关系：
       - 新文本已被合并结果包含 → 跳过
       - 合并结果被新文本包含   → 用新文本替换
       - 无包含关系             → 补全标点后追加
    """
    if not texts:
        return ""

    # Step 1: 去除标准化后完全重复的条目，保留首次出现的原始文本
    seen = []
    unique_texts = []
    for t in texts:
        norm = normalize_for_compare(t)
        if norm not in seen:
            seen.append(norm)
            unique_texts.append(t.strip())

    if len(unique_texts) == 1:
        return ensure_sentence_end(unique_texts[0])

    # Step 2: 按长度升序排列
    unique_texts.sort(key=lambda x: len(normalize_for_compare(x)))

    # Step 3: 逐条合并，每次用标准化内容判断包含关系
    merged = unique_texts[0]

    for text in unique_texts[1:]:
        norm_text = normalize_for_compare(text)
        norm_merged = normalize_for_compare(merged)

        if norm_text in norm_merged:
            # 新文本已被包含在已合并文本中，跳过
            continue
        elif norm_merged in norm_text:
            # 已合并文本被新文本包含，直接替换（取更长的）
            merged = text
        else:
            # 无包含关系：确保已合并文本末尾有句号，再追加新文本
            merged = ensure_sentence_end(merged) + ' ' + text.lstrip()

    return ensure_sentence_end(merged)


def process_question(question: dict) -> dict:
    """处理单个问题：合并 snippets 中相同 document 的 text"""
    snippets = question.get("snippets", [])

    # 按 document 分组，保留首次出现顺序
    doc_order = []
    doc_snippets = {}

    for snippet in snippets:
        doc = snippet.get("document", "")
        if doc not in doc_snippets:
            doc_order.append(doc)
            doc_snippets[doc] = []
        doc_snippets[doc].append(snippet)

    # 合并每个 document 的 text
    merged_snippets = []
    for doc in doc_order:
        snips = doc_snippets[doc]
        texts = [s.get("text", "") for s in snips]
        merged_text = merge_texts(texts)

        # 以第一个 snippet 为基础，更新 text 和 offset 范围
        base = dict(snips[0])
        base["text"] = merged_text
        if len(snips) > 1:
            base["offsetInBeginSection"] = min(s.get("offsetInBeginSection", 0) for s in snips)
            base["offsetInEndSection"] = max(s.get("offsetInEndSection", 0) for s in snips)
        merged_snippets.append(base)

    # 保留所有原始字段，替换 snippets
    result = {k: v for k, v in question.items() if k != "snippets"}
    result["snippets"] = merged_snippets
    return result


def main(input_path: str, output_path: str):
    print(f"读取数据集: {input_path}")
    with open(input_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    questions = data.get("questions", [])
    print(f"共 {len(questions)} 条问题，开始处理...")

    with open(output_path, "w", encoding="utf-8") as out_f:
        for i, question in enumerate(questions):
            processed = process_question(question)
            out_f.write(json.dumps(processed, ensure_ascii=False) + "\n")
            if (i + 1) % 100 == 0:
                print(f"  已处理 {i + 1} / {len(questions)}")

    print(f"处理完成，结果已保存至: {output_path}")

    # 统计
    original_total = sum(len(q.get("snippets", [])) for q in questions)
    with open(output_path, "r", encoding="utf-8") as f:
        processed_questions = [json.loads(line) for line in f]
    merged_total = sum(len(q.get("snippets", [])) for q in processed_questions)
    print(f"\n统计：")
    print(f"  原始 snippets 总数: {original_total}")
    print(f"  合并后 snippets 总数: {merged_total}")
    print(f"  合并/去重了 {original_total - merged_total} 条 snippets")


if __name__ == "__main__":
    if len(sys.argv) == 3:
        input_file = sys.argv[1]
        output_file = sys.argv[2]
    else:
        input_file = r"/Users/liaoyanghaoyu/Desktop/GenProve-2/code/dataset_processing/training11b_clean.json"
        output_file = "training11b_clean_processed.jsonl"

    main(input_file, output_file)
