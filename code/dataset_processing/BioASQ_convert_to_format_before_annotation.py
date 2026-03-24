"""
BioASQ 数据集处理脚本
功能：将 preprocessing_before_annotation 文件夹下的BioASQ.jsonl数据集转化为打标注的数据形式。
"""

import json
import spacy
from tqdm import tqdm

def process_bioasq_fast(input_file, output_file):
    # 1. 加载模型并禁用不必要的组件（提速关键）
    print("⏳ 正在加载 en_core_web_trf 模型...")
    # 如果你有显卡，可以取消下面这行的注释来开启 GPU 加速
    # spacy.require_gpu() 
    nlp = spacy.load("en_core_web_trf", disable=["ner", "lemmatizer"])
    
    # 2. 读取原始数据并提取所有需要断句的文本
    print("📦 正在读取 JSONL 数据并提取 Document...")
    raw_items = []
    flat_texts = []       # 扁平化存储所有待处理的 Document 文本
    text_mapping = []     # 记录 flat_texts 中的文本属于第几个 raw_item
    
    with open(input_file, 'r', encoding='utf-8') as fin:
        for idx, line in enumerate(fin):
            if not line.strip():
                continue
            
            item = json.loads(line)
            raw_items.append(item)
            
            # 按 document 将 snippets 归类
            doc_texts = {}
            snippets = item.get("snippets", [])
            for snip in snippets:
                doc_url = snip.get("document", "")
                text = snip.get("text", "")
                if doc_url not in doc_texts:
                    doc_texts[doc_url] = []
                doc_texts[doc_url].append(text)
            
            # 将合并后的长文本压入批量处理列表
            for doc_url, texts in doc_texts.items():
                merged_text = " ".join(texts)
                flat_texts.append(merged_text)
                text_mapping.append(idx) # 记住这个文本归属于当前的 item (idx)

    print(f"✅ 读取完毕！共有 {len(raw_items)} 个问题，提取出 {len(flat_texts)} 个文档段落等待断句。")
    
    # 3. 核心提速区：使用 nlp.pipe 批量断句
    print("🚀 开始批量断句处理 (Batch Processing)...")
    processed_docs = []
    # batch_size=32，可根据你的内存/显存大小调整为 16 或 64
    for doc in tqdm(nlp.pipe(flat_texts, batch_size=32), total=len(flat_texts), desc="模型处理进度"):
        processed_docs.append(doc)
        
    # 4. 组装结果并写入新文件
    print("🧩 正在组装并写入新文件...")
    
    # 创建一个字典，按 item_idx 把处理好的 doc 重新归拢
    item_to_docs = {i: [] for i in range(len(raw_items))}
    for doc, item_idx in zip(processed_docs, text_mapping):
        item_to_docs[item_idx].append(doc)
        
    with open(output_file, 'w', encoding='utf-8') as fout:
        for idx, item in enumerate(raw_items):
            question = item.get("body", "")
            answer = item.get("ideal_answer", [])
            
            context_parts = []
            # 遍历归属于当前问题的已经断好句的 doc
            for doc_idx, doc in enumerate(item_to_docs[idx]):
                sent_parts = []
                for sent_idx, sent in enumerate(doc.sents):
                    sent_parts.append(f"[{sent_idx}] {sent.text.strip()}")
                
                # 拼接 \nDoc[i]: 
                doc_str = f"\nDoc[{doc_idx}]: " + " ".join(sent_parts)
                context_parts.append(doc_str)
                
            final_context = "".join(context_parts)
            
            # 生成新数据项格式
            new_item = {
                "id": f"BioASQ-{idx + 1}",
                "question": question,
                "context": final_context,
                "answer": answer
            }
            
            # 写入 jsonl
            fout.write(json.dumps(new_item, ensure_ascii=False) + "\n")
            
    print(f"🎉 处理完成！共转化了 {len(raw_items)} 条数据。新文件已保存至: {output_file}")

if __name__ == "__main__":
    # 输入文件路径和输出文件路径
    INPUT_FILE = "BioASQ.jsonl"
    OUTPUT_FILE = "BioASQ_processed.jsonl"
    
    process_bioasq_fast(INPUT_FILE, OUTPUT_FILE)