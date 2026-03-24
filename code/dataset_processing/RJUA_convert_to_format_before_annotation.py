"""
RJUA 数据集处理脚本
功能：将 preprocessing_before_annotation 文件夹下的RJUA_clean.jsonl数据集转化为打标注的数据形式。
"""
import json
import re

def convert_context(old_context):
    """
    将旧版 context 字符串转化为包含 Doc[i] 和 [j] 句子索引的新格式
    """
    # 匹配 "Context:" 或 "Context：" 及其后面的文本块，直到下一个 Context 或字符串结尾
    pattern = re.compile(r'(?:^|\n)Context([:：])\s*(.*?)(?=(?:\nContext[:：]|$))', re.DOTALL)
    matches = pattern.findall(old_context)
    
    new_context = "\n"
    for i, (colon, text) in enumerate(matches):
        text = text.strip()
        # 按中文句号、问号、感叹号分句，使用 positive lookbehind (?<=...) 以保留标点符号
        sentences = re.split(r'(?<=[。！？])', text)
        # 过滤掉分句后可能产生的纯空格/空字符串
        sentences = [s.strip() for s in sentences if s.strip()]
        
        # 修改点：拼接单篇 Doc 内的句子，在 [j] 和句子 s 之间加一个空格
        formatted_sentences = "".join([f"[{j}] {s}" for j, s in enumerate(sentences)])
        new_context += f"Doc[{i}]{colon}{formatted_sentences}\n"
        
    # 去除末尾多余的换行符
    return new_context.rstrip('\n')

def process_dataset(input_file, output_file):
    """
    逐行读取 JSONL 文件并转化格式
    """
    processed_count = 0
    with open(input_file, 'r', encoding='utf-8') as infile, \
         open(output_file, 'w', encoding='utf-8') as outfile:
        
        for line in infile:
            if not line.strip():
                continue
                
            data = json.loads(line)
            
            # 修改点：让序号从 1 开始累加，生成类似于 'RJUA-1' 的 id
            processed_count += 1
            new_id = f"RJUA-{processed_count}"
            
            # 构建新的数据字典，剔除 disease 和 advice
            new_data = {
                "id": new_id,
                "question": data.get("question", ""),
                "context": convert_context(data.get("context", "")),
                "answer": data.get("answer", "")
            }
            
            # 写入新文件
            outfile.write(json.dumps(new_data, ensure_ascii=False) + '\n')
            
    print(f"✅ 转化完成！共处理了 {processed_count} 条数据。")
    print(f"📁 新数据集已保存至: {output_file}")

if __name__ == "__main__":
    # 请确保原文件与脚本在同一目录下，或填写绝对路径
    input_filename = r'/Users/liaoyanghaoyu/Desktop/GenProve-2/data/process/preprocessing/RJUA_clean.jsonl'
    output_filename = 'RJUA_format_before_annotation.jsonl'
    
    process_dataset(input_filename, output_filename)